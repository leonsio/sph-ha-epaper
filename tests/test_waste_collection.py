"""Render the production WCS block with V2 and V3 sensor/calendar data."""
from datetime import datetime, timedelta
from pathlib import Path
import json
import re
from types import SimpleNamespace
import unittest

import jinja2
from jinja2.sandbox import ImmutableSandboxedEnvironment
import yaml

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = yaml.safe_load((ROOT / "packages/epaper_start_package.yaml").read_text())["template"][0]
PAYLOAD = PACKAGE["sensor"][0]["attributes"]["payload"]
BLOCK = PAYLOAD[PAYLOAD.index("{% set waste = namespace"):PAYLOAD.index("{% set previous_raw")]


def render(sensors=None, events=(), excluded=(), selected=()):
    sensors = sensors or {}
    env = ImmutableSandboxedEnvironment(undefined=jinja2.StrictUndefined)
    env.tests["match"] = lambda value, regex: bool(re.match(regex, value))
    env.filters["to_json"] = json.dumps
    return json.loads(env.from_string(BLOCK + "{{ waste.items | to_json }}").render(
        waste_ids=list(sensors), waste_sensor_entities=list(selected), excluded=excluded,
        calendars=["calendar.waste"], waste_response={"calendar.waste": {"events": events}},
        expand=lambda e: [SimpleNamespace(name=e, state="1", attributes=sensors[e])] if e in sensors else [],
        now=lambda: datetime(2026, 12, 31, 12), timedelta=timedelta,
        strptime=lambda text, fmt, default: try_date(text, fmt, default),
    ))


def try_date(text, fmt, default):
    try:
        return datetime.strptime(text, fmt)
    except (ValueError, TypeError):
        return default


def event(name, date="2027-01-01"):
    return {"start": date, "summary": name}


def collection(name, kind, date="2027-01-01"):
    return {"type": name, "type_id": kind, "date": date}


class WasteCollectionTest(unittest.TestCase):
    def test_v3_types_and_metadata(self):
        paper = collection("Altpapier", "paper")
        bio = collection("Biomüll", "organic", "2027-01-03")
        data = {"sensor.new_paper": {
            "date": "2027-01-01", "daysTo": 1, "next_types": ["Altpapier"],
            "2027-01-01": "Altpapier", "upcoming": [paper], "collections": [paper],
            "last_update": "2026-12-31",
        }, "sensor.new_bio": {"upcoming": [bio]}}
        actual = render(data, [event("Papiertonne"), event("Bioabfall", "2027-01-03")])
        self.assertEqual(actual, [
            dict(name="Altpapier", type_id="paper", days=1, date="2027-01-01"),
            dict(name="Biomüll", type_id="organic", days=3, date="2027-01-03"),
        ])

    def test_custom_label_and_collection_fallback(self):
        paper = collection("Meine blaue, große Tonne", "paper")
        data = {"sensor.custom": {"date": "2027-01-01", "collections": [paper],
                                 "next_types": [paper["type"]], "2027-01-01": paper["type"]}}
        result = render(data, [event(paper["type"])])
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["type_id"], "paper")
        self.assertEqual(result[0]["name"], paper["type"])

    def test_v2_and_calendar_only(self):
        result = render({"sensor.old": {"2027-01-02": "Papiertonne, Gelbe Säcke",
                                        "Restmülltonne": "2027-01-03",
                                        "2026-12-30": "Grünabfall"}},
                        [event("Paper & Cardboard"), event("Garden Waste", "2027-01-04")])
        self.assertEqual([(x["type_id"], x["days"]) for x in result],
                         [("paper", 1), ("recyclables", 2), ("general_waste", 3), ("garden_waste", 4)])
        self.assertEqual(render(events=[event("Altpapier")])[0]["type_id"], "paper")

    def test_sensor_selection_and_exclusion(self):
        data = {"sensor.a": {"upcoming": [collection("Altpapier", "paper")]},
                "sensor.b": {"upcoming": [collection("Biomüll", "organic")]}}
        self.assertEqual(render(data, excluded=["sensor.a"])[0]["type_id"], "organic")
        self.assertEqual(render(data, selected=["sensor.a"])[0]["type_id"], "paper")
        self.assertEqual(len(render(data, selected=["sensor.a"])), 1)

    def test_v3_appointment_types_and_legacy_id(self):
        data = {"sensor.a": {"date": "2027-01-01", "collections": [collection("Papiertonne", "legacy_Papiertonne")],
                             "Altpapier": "2027-01-01", "Wertstoffe": "2027-01-04"}}
        self.assertEqual([(x["type_id"], x["days"]) for x in render(data)],
                         [("paper", 1), ("recyclables", 4)])

    def test_explicit_id_wins_over_alias_name(self):
        data = {"sensor.a": {"date": "2027-01-01", "collections": [collection("Restmüll", "paper")],
                             "next_types": ["Restmüll"], "2027-01-01": "Restmüll"}}
        result = render(data, [event("Restmüll")])
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["type_id"], "paper")

    def test_v2_generic_and_days_to_fallback(self):
        data = {"sensor.old": {"upcoming": [{"date": "2027-01-01", "type": "Papiertonne"}]},
                "sensor.old_days": {"daysTo": 2}}
        result = render(data)
        self.assertEqual(result[0]["type_id"], "paper")
        self.assertEqual(result[1]["days"], 2)

    def test_auto_discovery_defaults(self):
        variables = PACKAGE["actions"][0]["variables"]
        self.assertEqual(variables["waste_sensor_entities"], [])
        self.assertEqual(variables["waste_calendar_entities"], [])
        self.assertIn("integration_entities('waste_collection_schedule')", variables["waste_ids"])


if __name__ == "__main__":
    unittest.main()
