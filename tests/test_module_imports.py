"""Exercise the actual subscription block and the HA package conditions."""
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

import jinja2
import yaml

PACKAGES = Path(__file__).resolve().parents[1] / "packages"


def template(name):
    return yaml.safe_load((PACKAGES / f"epaper_{name}_package.yaml").read_text())["template"][-1]


class ModuleTests(unittest.TestCase):
    def test_subscriptions(self):
        src = (PACKAGES / "e1003/core.yaml").read_text()
        block = src[src.index("        if(mask & (ELISA))"):src.index("        std::string feeds;")]
        sensors = yaml.safe_load((PACKAGES / "e1003/homeassistant.yaml").read_text())
        self.assertFalse(any(s["platform"] == "homeassistant" for items in sensors.values() for s in items))
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "check"
            subprocess.run(["g++", "-std=c++17", "-x", "c++", "-", "-o", exe], check=True,
                           text=True, input=r"""
#include <cassert>
#include <set>
#include <string>
#define id(x) #x
int main(){
  constexpr unsigned START=1, HOME=2, MAXIM=4, WEATHER=8, ELISA=16, CLOCK=32;
  for(unsigned mask=1;mask<64;++mask){
    std::set<std::string> seen;
    auto text=[&](auto name,auto,auto){assert(seen.insert(name).second);};
    auto number=text;
""" + block + r"""
    assert(seen.count("home_rooms_json")==bool(mask&HOME));
    assert(seen.count("energy_flow_json")==bool(mask&HOME));
    assert(seen.count("solar_house")==bool(mask&HOME));
    assert(seen.count("epaper_timetable_json")==bool(mask&MAXIM));
    assert(seen.count("elisa_rmv_json")==bool(mask&ELISA));
    assert(seen.count("start_dashboard_json")==bool(mask&(START|CLOCK)));
    assert(seen.count("epaper_weather_hourly")==bool(mask&WEATHER));
    assert(seen.count("epaper_weather_daily")==bool(mask&(WEATHER|MAXIM)));
    assert(seen.count("weather_outdoor_temperature")==bool(mask&(WEATHER|MAXIM|CLOCK)));
    unsigned expected=11*bool(mask&HOME)+7*bool(mask&MAXIM)+bool(mask&ELISA)
       +2*bool(mask&(START|CLOCK))+7*bool(mask&WEATHER)
       +bool(mask&(WEATHER|MAXIM))+2*bool(mask&(WEATHER|MAXIM|CLOCK));
    assert(seen.size()==expected);
  }
}
""")
            subprocess.run([exe], check=True)

    def test_shared_packages(self):
        env = jinja2.Environment()
        env.tests["match"] = lambda value, pattern: re.match(pattern, value)
        union = env.from_string(template("modules")["sensor"][0]["state"])
        def demand(*values):
            sensors = [dict(entity_id=f"sensor.display_{i}_e1003_datenmodule", state=v)
                       for i, v in enumerate(values)]
            return union.render(states=dict(sensor=sensors)).strip()
        self.assertEqual(demand(), "legacy")
        self.assertEqual(demand("unavailable"), "idle")
        self.assertEqual(demand("start,", "home,start,"), "start,home")
        for package, feed in [("home","home"), ("energy","home"), ("start","start"),
                              ("rmv","elisa"), ("maxim_termine","maxim")]:
            condition = env.from_string(template(package)["conditions"][0]["value_template"])
            for state, expected in [(demand(), True), ("idle", False), ("wetter", False),
                                    (demand("wetter,", feed), True)]:
                self.assertEqual(condition.render(states=lambda _: state).strip(), str(expected))
