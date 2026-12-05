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
