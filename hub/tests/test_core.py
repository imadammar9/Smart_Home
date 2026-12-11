import sys, pathlib
from datetime import date
import pytest
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "custom_components" / "shc"))
import core
from core import Gateway, BadCode, Locked, Forbidden, GatewayError


class Env:
    def __init__(self): self.t = 1000.0; self.d = date(2026, 12, 5)
    def clock(self): return self.t
    def today(self): return self.d


@pytest.fixture
def env(): return Env()

@pytest.fixture
def gw(env):
    g = Gateway(clock=env.clock, today=env.today)
    g.add_booking("Lina Haddad", "2026-12-04", "2026-12-07", "482913")
    g.add_booking("Omar Khalil", "2026-12-09", "2026-12-12", "730156")
    return g


def test_login_ok_and_session(gw):
    token, b = gw.login("482913", "1.1.1.1")
    assert b["guest"] == "Lina Haddad" and gw.session(token)["id"] == b["id"]

def test_code_with_spaces(gw):
    assert gw.login("482 913", "1.1.1.1")[1]["guest"] == "Lina Haddad"

def test_upcoming_code_refused(gw):
    with pytest.raises(BadCode): gw.login("730156", "1.1.1.1")

def test_wrong_and_empty_code(gw):
    for c in ("000000", "", "abc", None):
        with pytest.raises(BadCode): gw.login(c, "9.9.9.%s" % c)

def test_session_ends_after_checkout(gw, env):
    token, _ = gw.login("482913", "1.1.1.1")
    env.d = date(2026, 12, 8)
    with pytest.raises(BadCode): gw.session(token)
    with pytest.raises(BadCode): gw.login("482913", "1.1.1.1")

def test_upcoming_becomes_active(gw, env):
    env.d = date(2026, 12, 9)
    assert gw.login("730156", "1.1.1.1")[1]["guest"] == "Omar Khalil"

def test_lockout_per_address(gw, env):
    for _ in range(core.MAX_FAILS):
        with pytest.raises(BadCode): gw.login("111111", "2.2.2.2")
    with pytest.raises(Locked): gw.login("482913", "2.2.2.2")      # right code, still paused
    assert gw.login("482913", "3.3.3.3")                            # other phones unaffected
    env.t += core.LOCK_SECONDS + 1
    assert gw.login("482913", "2.2.2.2")

def test_global_lock(gw, env):
    for i in range(core.GLOBAL_MAX_FAILS):
        with pytest.raises(BadCode): gw.login("111111", f"10.0.0.{i}")
    with pytest.raises(Locked): gw.login("482913", "4.4.4.4")
    env.t += core.GLOBAL_LOCK_SECONDS + 1
    assert gw.login("482913", "4.4.4.4")

def test_delete_booking_ends_sessions(gw):
    token, b = gw.login("482913", "1.1.1.1")
    assert gw.delete_booking(b["id"])
    with pytest.raises(BadCode): gw.session(token)

def test_logout(gw):
    token, _ = gw.login("482913", "1.1.1.1"); gw.logout(token)
    with pytest.raises(BadCode): gw.session(token)

def test_unknown_token(gw):
    for t in (None, "", "nope"):
        with pytest.raises(BadCode): gw.session(t)

def test_session_cap(gw):
    tokens = [gw.login("482913", "1.1.1.1")[0] for _ in range(core.MAX_SESSIONS_PER_BOOKING + 2)]
    with pytest.raises(BadCode): gw.session(tokens[0])
    assert gw.session(tokens[-1])

def test_add_booking_rules(gw):
    b = gw.add_booking("New Guest", "2026-12-20", "2026-12-22")
    assert len(b["code"]) == 6 and b["code"].isdigit()
    with pytest.raises(GatewayError): gw.add_booking("X", "2026-12-22", "2026-12-20")
    with pytest.raises(GatewayError): gw.add_booking("", "2026-12-20", "2026-12-22")
    with pytest.raises(GatewayError): gw.add_booking("X", "2026-12-20", "2026-12-22", "482913")  # in use
    with pytest.raises(GatewayError): gw.add_booking("X", "2026-12-20", "2026-12-22", "12ab")
    with pytest.raises(ValueError): gw.add_booking("X", "tomorrow", "2026-12-22")

def test_roundtrip(gw, env):
    g2 = Gateway(gw.as_dict(), clock=env.clock, today=env.today)
    assert g2.login("482913", "1.1.1.1")

ALLOWED = {"light.living", "cover.curtain", "climate.ac", "scene.evening"}

def test_calls_allowed():
    c = Gateway.check_call
    assert c("light", "turn_on", {"entity_id": "light.living", "brightness": 999}, ALLOWED) == {"entity_id": ["light.living"], "brightness": 255}
    assert c("cover", "set_cover_position", {"entity_id": ["cover.curtain"], "position": "40"}, ALLOWED)["position"] == 40
    assert c("climate", "set_temperature", {"entity_id": "climate.ac", "temperature": 99}, ALLOWED)["temperature"] == 30.0
    assert c("climate", "set_hvac_mode", {"entity_id": "climate.ac", "hvac_mode": "cool"}, ALLOWED)
    assert c("scene", "turn_on", {"entity_id": "scene.evening"}, ALLOWED)

@pytest.mark.parametrize("domain,service,data", [
    ("lock", "unlock", {"entity_id": "lock.front_door"}),
    ("switch", "turn_off", {"entity_id": "switch.water_heater"}),
    ("light", "turn_on", {"entity_id": "light.other"}),
    ("light", "turn_on", {"entity_id": "lock.front_door"}),
    ("light", "turn_on", {"entity_id": ["light.living", "lock.front_door"]}),
    ("light", "turn_on", {"entity_id": "all"}),
    ("light", "turn_on", {}),
    ("light", "turn_on", {"entity_id": "light.living", "flash": "long"}),
    ("light", "turn_on", {"entity_id": "light.living", "brightness": "bright"}),
    ("climate", "set_hvac_mode", {"entity_id": "climate.ac", "hvac_mode": "boom"}),
    ("climate", "set_preset_mode", {"entity_id": "climate.ac"}),
    ("homeassistant", "restart", {}),
    ("script", "turn_on", {"entity_id": "script.shc_checkout"}),
    ("light", "turn_on", "light.living"),
    ("light", "turn_on", {"entity_id": [["light.living"]]}),
])
def test_calls_refused(domain, service, data):
    with pytest.raises(Forbidden): Gateway.check_call(domain, service, data, ALLOWED)

def test_default_entities():
    d = core.default_guest_entity
    assert d("light.x") and d("cover.x") and d("climate.x") and d("scene.evening") and d("binary_sensor.leak", "moisture")
    assert not d("lock.front") and not d("switch.heater") and not d("scene.checkout") and not d("binary_sensor.door", "door") and not d("camera.x")


# ----- TV adverts and currency -----
def test_ad_names_are_made_here_and_only_media_is_kept():
    name = core.new_ad_name("Summer Offer.JPG", [])
    assert core.is_ad_name(name) and name.endswith(".jpg") and "Summer" not in name
    assert core.ad_kind("clip.MP4") == "video" and core.ad_kind("a.webp") == "image"
    for bad in ("page.html", "run.js", "x.svg", "noext", "../../secrets.yaml", "a.jpg.exe"):
        with pytest.raises(GatewayError):
            core.new_ad_name(bad, [])


def test_ad_limit_counts_only_our_files():
    ours = [core.new_ad_name("a.png", []) for _ in range(core.AD_MAX_FILES)]
    with pytest.raises(GatewayError):
        core.new_ad_name("b.png", ours)
    assert core.new_ad_name("b.png", ours[:-1] + ["notes.txt"])


def test_only_names_we_made_can_be_listed_or_deleted():
    assert core.is_ad_name("0123456789ab.mp4")
    for bad in ("../0123456789ab.mp4", "0123456789ab.html", "0123456789AB.mp4", "short.jpg", "0123456789ab.mp4/..", ""):
        assert not core.is_ad_name(bad)
    assert core.list_ads(["b23456789abc.mp4", "readme.txt", "a23456789abc.jpg"]) == [
        {"name": "a23456789abc.jpg", "kind": "image"}, {"name": "b23456789abc.mp4", "kind": "video"}]


def test_renamed_files_are_refused_by_their_first_bytes():
    assert core.ad_looks_right("a.jpg", b"\xff\xd8\xff\xe0rest")
    assert core.ad_looks_right("a.png", b"\x89PNG\r\n\x1a\nrest")
    assert core.ad_looks_right("a.webp", b"RIFF\x00\x00\x00\x00WEBPVP8 ")
    assert core.ad_looks_right("a.mp4", b"\x00\x00\x00\x20ftypisom")
    assert core.ad_looks_right("a.webm", b"\x1a\x45\xdf\xa3rest")
    assert not core.ad_looks_right("a.jpg", b"<html><script>")
    assert not core.ad_looks_right("a.mp4", b"MZ\x90\x00\x03\x00\x00\x00")


def test_dinar_rates_use_the_pegs_and_the_source():
    rates = {r["code"]: r["jod"] for r in core.jod_rates({"EUR": 0.86, "GBP": 0.75})}
    assert rates == {"USD": 0.709, "EUR": 0.824, "GBP": 0.945, "SAR": 0.189}
    # no source, or nonsense from it: the pegged ones still show
    assert [r["code"] for r in core.jod_rates(None)] == ["USD", "SAR"]
    assert [r["code"] for r in core.jod_rates({"EUR": "x", "GBP": 0})] == ["USD", "SAR"]


def test_guest_info_keeps_only_safe_values():
    info = core.clean_info({"wifi": " Home ", "review": "javascript:alert(1)", "checkout": "25:00", "extra": "x", "msg": "m" * 400})
    assert info["wifi"] == "Home" and info["review"] == "" and info["checkout"] == "" and "extra" not in info
    assert len(info["msg"]) == 280
    ok = core.clean_info({"review": "https://g.page/r/abc/review", "checkout": "11:30"})
    assert ok["review"] == "https://g.page/r/abc/review" and ok["checkout"] == "11:30" and ok["msg_at"] == 0


def test_message_time_changes_only_with_the_message():
    a = core.clean_info({"msg": "Towels are in the wardrobe"}, {}, now=100)
    assert a["msg_at"] == 100
    assert core.clean_info({"msg": "Towels are in the wardrobe", "wifi": "x"}, a, now=200)["msg_at"] == 100
    assert core.clean_info({"msg": "Late check-out is fine"}, a, now=300)["msg_at"] == 300
    assert core.clean_info({"msg": ""}, a, now=400)["msg_at"] == 0
