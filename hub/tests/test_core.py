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


# ----- link key: needed to sign in from the internet -----

def test_link_key_needed_and_not_counted_as_wrong_code(gw):
    for key in (None, "", "wrong", 12345):
        for _ in range(core.GLOBAL_MAX_FAILS + 5):          # a stranger hammering the public link
            with pytest.raises(core.NeedLink): gw.login("482913", "6.6.6.6", key=key, need_key=True)
    assert gw.login("482913", "6.6.6.6", key=gw.link_key, need_key=True)   # the real guest is not locked out

def test_link_key_does_not_replace_the_code(gw):
    with pytest.raises(BadCode): gw.login("000000", "1.1.1.1", key=gw.link_key, need_key=True)
    with pytest.raises(BadCode): gw.login("730156", "1.1.1.1", key=gw.link_key, need_key=True)   # upcoming

def test_link_key_survives_restart_and_can_be_replaced(gw, env):
    g2 = Gateway(gw.as_dict(), clock=env.clock, today=env.today)
    assert g2.link_key == gw.link_key and len(gw.link_key) >= 20
    old = gw.link_key
    assert gw.new_link_key() != old
    with pytest.raises(core.NeedLink): gw.login("482913", "1.1.1.1", key=old, need_key=True)

def test_each_property_gets_its_own_key():
    assert Gateway().link_key != Gateway().link_key


# ----- check-in and checkout hours -----

from datetime import datetime, time as dtime

class Clock:
    def __init__(self): self.at = datetime(2026, 12, 4, 9, 0)
    def now(self): return self.at

@pytest.fixture
def timed():
    c = Clock()
    g = Gateway(now=c.now, checkin_time=dtime(15, 0), checkout_time=dtime(12, 0))
    g.add_booking("Lina Haddad", "2026-12-04", "2026-12-07", "482913")
    g.add_booking("Omar Khalil", "2026-12-07", "2026-12-09", "730156")   # arrives the day Lina leaves
    return g, c

def test_code_starts_at_checkin_time(timed):
    g, c = timed
    with pytest.raises(BadCode): g.login("482913", "1.1.1.1")              # 09:00 on arrival day
    c.at = datetime(2026, 12, 4, 15, 0)
    assert g.login("482913", "1.1.1.1")

def test_code_and_session_stop_at_checkout_time(timed):
    g, c = timed
    c.at = datetime(2026, 12, 7, 11, 59)
    token, _ = g.login("482913", "1.1.1.1")
    assert g.session(token)
    c.at = datetime(2026, 12, 7, 12, 0)
    with pytest.raises(BadCode): g.session(token)                          # signed-in phone is cut off
    with pytest.raises(BadCode): g.login("482913", "1.1.1.1")              # and the code is dead

def test_same_day_turnover_never_overlaps(timed):
    g, c = timed
    c.at = datetime(2026, 12, 7, 13, 0)                                    # between the two stays
    for code in ("482913", "730156"):
        with pytest.raises(BadCode): g.login(code, "9.9.9.9")
    c.at = datetime(2026, 12, 7, 15, 0)
    assert g.login("730156", "1.1.1.1")[1]["guest"] == "Omar Khalil"
    with pytest.raises(BadCode): g.login("482913", "1.1.1.1")

def test_whole_days_without_hours(env):
    g = Gateway(clock=env.clock, now=lambda: datetime(2026, 12, 7, 23, 59))
    g.add_booking("Lina Haddad", "2026-12-04", "2026-12-07", "482913")
    assert g.login("482913", "1.1.1.1")                                    # works to the end of checkout day

def test_parse_time():
    assert core.parse_time("15:00") == dtime(15, 0) and core.parse_time(" 9:30 ") == dtime(9, 30)
    assert core.parse_time(900) == dtime(15, 0)        # what YAML makes of an unquoted 15:00
    assert core.parse_time(None) is None and core.parse_time("") is None
    for bad in ("noon", "25:00", "12:99"):
        with pytest.raises(ValueError): core.parse_time(bad)
