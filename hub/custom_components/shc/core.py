"""Guest gateway logic for Smart Home Co. No Home Assistant imports, so it can be tested alone.

Bookings carry a door code. A guest signs in with that code during the stay and gets a
session token. The token can read and control only the guest devices, with only safe actions.

When the guest page is reachable from the internet, sign-in also needs the property's link key.
The key travels in the QR code and in the link the host sends, so a stranger who only knows the
web address cannot try door codes at all.
"""
from __future__ import annotations

import hmac
import secrets
import time
from datetime import date, datetime, time as dtime, timedelta

MAX_FAILS = 5           # wrong codes from one address before a pause
LOCK_SECONDS = 60
GLOBAL_MAX_FAILS = 30   # wrong codes from everyone in the window before a pause for all
GLOBAL_WINDOW = 600
GLOBAL_LOCK_SECONDS = 300
MAX_SESSIONS_PER_BOOKING = 6
MAX_TRACKED_ADDRESSES = 2000  # cap on remembered addresses, so strangers cannot fill the memory

HVAC_MODES = {"off", "cool", "heat", "auto", "heat_cool", "dry", "fan_only"}
# domain -> service -> allowed extra fields with a cleaner for each
ALLOWED = {
    "light": {
        "turn_on": {"brightness": lambda v: max(1, min(255, int(v)))},
        "turn_off": {},
        "toggle": {},
    },
    "cover": {
        "open_cover": {},
        "close_cover": {},
        "stop_cover": {},
        "set_cover_position": {"position": lambda v: max(0, min(100, int(v)))},
    },
    "climate": {
        "turn_on": {},
        "turn_off": {},
        "set_temperature": {"temperature": lambda v: max(16.0, min(30.0, float(v)))},
        "set_hvac_mode": {"hvac_mode": lambda v: v if v in HVAC_MODES else _bad()},
    },
    "scene": {"turn_on": {}},
}
READ_ONLY_CLASSES = {"moisture", "smoke", "gas"}
DEFAULT_SCENE_WORDS = ("welcome", "evening", "movie", "sleep")


class GatewayError(Exception):
    status = 400


class BadCode(GatewayError):
    status = 401


class NeedLink(GatewayError):
    """The request did not carry this property's link key."""
    status = 403


class Locked(GatewayError):
    status = 429


class Forbidden(GatewayError):
    status = 403


def _bad():
    raise ValueError("value not allowed")


def parse_time(value) -> dtime | None:
    """Read "15:00" from the settings. YAML turns an unquoted 15:00 into the number 900, so accept that too."""
    if value is None or value == "":
        return None
    if isinstance(value, int) and not isinstance(value, bool):
        hours, minutes = divmod(value, 60)
    else:
        hours, _, minutes = str(value).strip().partition(":")
        hours, minutes = int(hours), int(minutes or 0)
    return dtime(hours, minutes)


def default_guest_entity(entity_id: str, device_class: str | None = None) -> bool:
    """Which entities a guest gets when the installer has not listed them."""
    domain = entity_id.split(".", 1)[0]
    if domain in ("light", "cover", "climate"):
        return True
    if domain == "scene":
        return any(w in entity_id for w in DEFAULT_SCENE_WORDS)
    if domain == "binary_sensor":
        return device_class in READ_ONLY_CLASSES
    return False


class Gateway:
    def __init__(self, data: dict | None = None, clock=time.time, today=None, now=None,
                 checkin_time: dtime | None = None, checkout_time: dtime | None = None):
        """`now` returns the hub's local date and time. `today` is the older, date-only form.

        Without check-in and checkout times a code works for whole days, from the start of the
        check-in day to the end of the checkout day. With them it works from the check-in time
        to the checkout time.
        """
        data = data or {}
        self.bookings: list[dict] = list(data.get("bookings", []))
        self.info: dict = dict(data.get("info", {}))
        self.link_key: str = data.get("link_key") or secrets.token_urlsafe(16)
        self._clock = clock
        if now is None:
            now = (lambda: datetime.combine(today(), dtime.min)) if today else datetime.now
        self._now = now
        self.checkin_time = checkin_time
        self.checkout_time = checkout_time
        self._sessions: dict[str, dict] = {}   # token -> {"booking": id}
        self._fails: dict[str, list[float]] = {}
        self._global_fails: list[float] = []
        self._global_lock_until = 0.0

    # ----- storage -----
    def as_dict(self) -> dict:
        return {"bookings": self.bookings, "info": self.info, "link_key": self.link_key}

    # ----- link key (needed to sign in from the internet) -----
    def key_ok(self, key) -> bool:
        return isinstance(key, str) and hmac.compare_digest(key.encode(), self.link_key.encode())

    def new_link_key(self) -> str:
        """Replace the key. Old QR codes and links stop working; guests already signed in stay signed in."""
        self.link_key = secrets.token_urlsafe(16)
        return self.link_key

    # ----- bookings (host side) -----
    def status(self, booking: dict) -> str:
        now = self._now()
        start = datetime.combine(date.fromisoformat(booking["from"]), self.checkin_time or dtime.min)
        last_day = date.fromisoformat(booking["to"])
        if self.checkout_time:
            end = datetime.combine(last_day, self.checkout_time)
        else:
            end = datetime.combine(last_day + timedelta(days=1), dtime.min)
        if now < start:
            return "upcoming"
        if now >= end:
            return "past"
        return "inStay"

    def add_booking(self, guest: str, date_from: str, date_to: str, code: str | None = None) -> dict:
        guest = str(guest).strip()[:80]
        date.fromisoformat(date_from)
        date.fromisoformat(date_to)
        if not guest or date_to < date_from:
            raise GatewayError("Booking needs a guest name and checkout on or after check-in.")
        live_codes = {b["code"] for b in self.bookings if self.status(b) != "past"}
        if code is not None:
            code = str(code)
            if not (code.isdigit() and len(code) == 6) or code in live_codes:
                raise GatewayError("Door code must be 6 digits and not used by another booking.")
        else:
            code = self._new_code(live_codes)
        booking = {"id": secrets.token_hex(6), "guest": guest, "from": date_from, "to": date_to, "code": code}
        self.bookings.append(booking)
        return booking

    def delete_booking(self, booking_id: str) -> bool:
        before = len(self.bookings)
        self.bookings = [b for b in self.bookings if b["id"] != booking_id]
        self._sessions = {t: s for t, s in self._sessions.items() if s["booking"] != booking_id}
        return len(self.bookings) != before

    @staticmethod
    def _new_code(taken: set[str]) -> str:
        while True:
            code = f"{secrets.randbelow(1_000_000):06d}"
            if code not in taken:
                return code

    # ----- guest sign-in -----
    def login(self, code: str, address: str, key=None, need_key: bool = False) -> tuple[str, dict]:
        if need_key and not self.key_ok(key):
            # Not counted as a wrong code: a stranger without the key must not be able to lock guests out.
            raise NeedLink("Open this page from the QR code in the home or the link in your booking message.")
        now = self._clock()
        if now < self._global_lock_until:
            raise Locked("Too many tries. Wait and try again.")
        recent = [t for t in self._fails.get(address, []) if now - t < LOCK_SECONDS]
        self._fails[address] = recent
        if len(recent) >= MAX_FAILS:
            raise Locked("Too many tries. Wait one minute and try again.")
        code = "".join(ch for ch in str(code) if ch.isdigit())
        match = None
        for b in self.bookings:  # check every booking so timing does not reveal a match
            same = hmac.compare_digest(b["code"].encode(), code.encode())
            if same and self.status(b) == "inStay":
                match = b
        if match is None:
            recent.append(now)
            if len(self._fails) > MAX_TRACKED_ADDRESSES:
                self._fails = {a: ts for a, ts in self._fails.items() if ts and now - ts[-1] < LOCK_SECONDS}
            self._global_fails = [t for t in self._global_fails if now - t < GLOBAL_WINDOW] + [now]
            if len(self._global_fails) >= GLOBAL_MAX_FAILS:
                self._global_lock_until = now + GLOBAL_LOCK_SECONDS
                self._global_fails = []
            raise BadCode("That code is not active.")
        self._fails.pop(address, None)
        mine = [t for t, s in self._sessions.items() if s["booking"] == match["id"]]
        for old in mine[: max(0, len(mine) - MAX_SESSIONS_PER_BOOKING + 1)]:
            del self._sessions[old]
        token = secrets.token_urlsafe(32)
        self._sessions[token] = {"booking": match["id"]}
        return token, match

    def session(self, token: str | None) -> dict:
        """Return the booking for a token, or raise. Ends by itself after checkout."""
        s = self._sessions.get(token or "")
        booking = s and next((b for b in self.bookings if b["id"] == s["booking"]), None)
        if not booking or self.status(booking) != "inStay":
            self._sessions.pop(token or "", None)
            raise BadCode("Sign in again with your door code.")
        return booking

    def logout(self, token: str | None) -> None:
        self._sessions.pop(token or "", None)

    # ----- what a guest may do -----
    @staticmethod
    def check_call(domain: str, service: str, data: dict, allowed_entities: set[str]) -> dict:
        """Return cleaned service data, or raise Forbidden."""
        fields = ALLOWED.get(domain, {}).get(service)
        if fields is None or not isinstance(data, dict):
            raise Forbidden("That action is not available to guests.")
        ids = data.get("entity_id")
        ids = [ids] if isinstance(ids, str) else ids
        if not isinstance(ids, list) or not ids or len(ids) > 50:
            raise Forbidden("Name the device to control.")
        for eid in ids:
            if not isinstance(eid, str) or eid.split(".", 1)[0] != domain or eid not in allowed_entities:
                raise Forbidden("That device is not available to guests.")
        clean = {"entity_id": ids}
        for key, value in data.items():
            if key == "entity_id":
                continue
            if key not in fields:
                raise Forbidden("That setting is not available to guests.")
            try:
                clean[key] = fields[key](value)
            except (TypeError, ValueError):
                raise Forbidden("That value is not allowed.") from None
        return clean
