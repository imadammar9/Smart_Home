"""Guest gateway logic for Smart Home Co. No Home Assistant imports, so it can be tested alone.

Bookings carry a door code. A guest signs in with that code during the stay and gets a
session token. The token can read and control only the guest devices, with only safe actions.
"""
from __future__ import annotations

import hmac
import re
import secrets
import time
from datetime import date

MAX_FAILS = 5           # wrong codes from one address before a pause
LOCK_SECONDS = 60
GLOBAL_MAX_FAILS = 30   # wrong codes from everyone in the window before a pause for all
GLOBAL_WINDOW = 600
GLOBAL_LOCK_SECONDS = 300
MAX_SESSIONS_PER_BOOKING = 6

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
# TV adverts the host uploads. Names are made here, never taken from the upload.
AD_KINDS = {"jpg": "image", "jpeg": "image", "png": "image", "webp": "image", "mp4": "video", "webm": "video"}
AD_MAX_BYTES = {"image": 8 * 1024 * 1024, "video": 150 * 1024 * 1024}
AD_MAX_FILES = 12
# The dinar is pegged to the dollar, and the riyal is pegged to the dollar too.
JOD_PER_USD = 0.709
SAR_PER_USD = 3.75

READ_ONLY_CLASSES = {"moisture", "smoke", "gas"}
DEFAULT_SCENE_WORDS = ("welcome", "evening", "movie", "sleep")


class GatewayError(Exception):
    status = 400


class BadCode(GatewayError):
    status = 401


class Locked(GatewayError):
    status = 429


class Forbidden(GatewayError):
    status = 403


def _bad():
    raise ValueError("value not allowed")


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


INFO_TEXT = {"wifi": 120, "pass": 120, "phone": 120, "msg": 280}


def clean_info(new: dict, old: dict | None = None, now: float | None = None) -> dict:
    """What the host may store for guests: short texts, a web link for reviews, a check-out time, one message.

    The message carries the time it was last changed, so a TV can tell a new message from one already read.
    """
    old = old or {}
    out = {k: str(new.get(k, "") or "").strip()[:n] for k, n in INFO_TEXT.items()}
    review = str(new.get("review", "") or "").strip()
    out["review"] = review if re.fullmatch(r"https://[^\s\"'<>]{4,300}", review) else ""
    checkout = str(new.get("checkout", "") or "").strip()
    out["checkout"] = checkout if re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", checkout) else ""
    if not out["msg"]:
        out["msg_at"] = 0
    elif out["msg"] == old.get("msg"):
        out["msg_at"] = int(old.get("msg_at") or 0)
    else:
        out["msg_at"] = int(now if now is not None else time.time())
    return out


class Gateway:
    def __init__(self, data: dict | None = None, clock=time.time, today=date.today):
        data = data or {}
        self.bookings: list[dict] = list(data.get("bookings", []))
        self.info: dict = dict(data.get("info", {}))
        self._clock = clock
        self._today = today
        self._sessions: dict[str, dict] = {}   # token -> {"booking": id}
        self._fails: dict[str, list[float]] = {}
        self._global_fails: list[float] = []
        self._global_lock_until = 0.0

    # ----- storage -----
    def as_dict(self) -> dict:
        return {"bookings": self.bookings, "info": self.info}

    # ----- bookings (host side) -----
    def status(self, booking: dict) -> str:
        today = self._today().isoformat()
        if today < booking["from"]:
            return "upcoming"
        if today > booking["to"]:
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
    def login(self, code: str, address: str) -> tuple[str, dict]:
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


# ----- TV adverts and currency (no guest data involved) -----
def ad_kind(name: str) -> str | None:
    """'image' or 'video' for a file name we are willing to keep, else None."""
    ext = str(name).rsplit(".", 1)[-1].lower() if "." in str(name) else ""
    return AD_KINDS.get(ext)


def is_ad_name(name: str) -> bool:
    """True only for names this module made: 12 hex characters and a known ending."""
    stem, _, ext = str(name).partition(".")
    return len(stem) == 12 and all(c in "0123456789abcdef" for c in stem) and ext in AD_KINDS


def new_ad_name(original: str, existing: list[str]) -> str:
    """Pick a safe stored name for an upload, or raise if it is not a picture or video."""
    kind = ad_kind(original)
    if kind is None:
        raise GatewayError("Adverts must be JPG, PNG, WebP, MP4 or WebM.")
    if len([n for n in existing if is_ad_name(n)]) >= AD_MAX_FILES:
        raise GatewayError(f"There are already {AD_MAX_FILES} adverts. Remove one first.")
    ext = str(original).rsplit(".", 1)[-1].lower()
    return f"{secrets.token_hex(6)}.{ext}"


def ad_looks_right(name: str, head: bytes) -> bool:
    """Check the first bytes match the file ending, so a renamed file is refused."""
    ext = str(name).rsplit(".", 1)[-1].lower()
    if ext in ("jpg", "jpeg"):
        return head[:3] == b"\xff\xd8\xff"
    if ext == "png":
        return head[:8] == b"\x89PNG\r\n\x1a\n"
    if ext == "webp":
        return head[:4] == b"RIFF" and head[8:12] == b"WEBP"
    if ext == "mp4":
        return head[4:8] == b"ftyp"
    if ext == "webm":
        return head[:4] == b"\x1a\x45\xdf\xa3"
    return False


def list_ads(names: list[str]) -> list[dict]:
    """The adverts a TV should show, oldest name order kept stable."""
    return [{"name": n, "kind": ad_kind(n)} for n in sorted(names) if is_ad_name(n)]


def jod_rates(per_usd: dict | None) -> list[dict]:
    """What one unit of each currency is worth in dinars.

    per_usd is how many euros, pounds and so on one dollar buys (from the rate source).
    Dollar and riyal need no source because of the pegs.
    """
    out = [{"code": "USD", "jod": round(JOD_PER_USD, 3)}]
    for code in ("EUR", "GBP"):
        try:
            value = float((per_usd or {}).get(code))
        except (TypeError, ValueError):
            continue
        if 0.1 < value < 10:
            out.append({"code": code, "jod": round(JOD_PER_USD / value, 3)})
    out.append({"code": "SAR", "jod": round(JOD_PER_USD / SAR_PER_USD, 3)})
    return out
