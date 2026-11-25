import unittest
from drone_analyst.extractor import parse_description
from drone_analyst.pipeline import run
from drone_analyst.simulator import build
from drone_analyst.agent import Agent
from drone_analyst.summary import summarize


def frame(i, hm, loc, desc, batt=90):
    return {"frame_id": i, "ts": f"2026-01-15T{hm}:00", "location": loc, "position": [0, 0],
            "altitude": 30, "battery": batt, "description": desc}


class Extraction(unittest.TestCase):
    def test_truck_logged_correctly(self):
        d = parse_description("Blue Ford F150 truck entering main gate")[0]
        self.assertEqual((d.kind, d.label, d.activity), ("truck", "blue ford f150", "entering"))

    def test_person_with_clothing(self):
        d = parse_description("Person in black hoodie near door")[0]
        self.assertEqual(d.label, "person in black hoodie")

    def test_multiple_objects(self):
        self.assertEqual(len(parse_description("White van entering; person walking")), 2)

    def test_no_objects(self):
        self.assertEqual(parse_description("Empty driveway, wind moving trees"), [])


class Alerts(unittest.TestCase):
    def setUp(self):
        self.alerts = []
        self.idx, self.ctx = run(build(), on_alert=self.alerts.append)

    def msgs(self, rule):
        return [a.message for a in self.alerts if a.rule == rule]

    def test_midnight_loitering(self):
        self.assertIn("Person loitering at Main Gate, 00:01.", self.msgs("loitering"))
        self.assertEqual([a.severity for a in self.alerts if a.rule == "loitering"], ["HIGH"])

    def test_loiter_cooldown_no_duplicates(self):
        self.assertEqual(len(self.msgs("loitering")), 1)

    def test_repeat_vehicle(self):
        self.assertTrue(any("entered 2 times" in m for m in self.msgs("repeat_vehicle")))

    def test_restricted_zone(self):
        self.assertTrue(any("Server Room" in m for m in self.msgs("restricted_zone")))

    def test_perimeter_breach(self):
        self.assertEqual(len(self.msgs("perimeter_breach")), 1)

    def test_low_battery(self):
        self.assertEqual(len(self.msgs("drone_battery")), 2)  # 19:30 and 23:15, past 2h cooldown

    def test_daytime_person_no_alert(self):
        self.assertFalse([a for a in self.alerts if a.ts[11:16] == "09:05"])

    def test_dwell_loitering_without_keyword(self):
        fs = [frame(i, f"14:0{i}", "Garage", "Person walking") for i in range(1, 4)]
        alerts = []
        run(fs, on_alert=alerts.append)
        self.assertEqual([a.rule for a in alerts], ["loitering"])
        self.assertEqual(alerts[0].severity, "MEDIUM")  # daytime


class Index(unittest.TestCase):
    def setUp(self):
        self.idx, self.ctx = run(build())

    def test_query_by_time(self):
        rows = self.idx.by_time("12:00", "12:30")
        self.assertEqual([r["ts"][11:16] for r in rows], ["12:00", "12:01", "12:30"])

    def test_query_by_object_truck(self):
        rows = self.idx.by_object("truck")
        self.assertEqual(len(rows), 5)
        self.assertTrue(all(r["kind"] == "truck" for r in rows))

    def test_fulltext_search(self):
        self.assertEqual(len(self.idx.search("fence")), 1)

    def test_every_frame_indexed(self):
        self.assertEqual(self.idx.count_frames(), len(build()))


class QA(unittest.TestCase):
    def setUp(self):
        self.idx, self.ctx = run(build())
        self.agent = Agent(self.idx, self.ctx)

    def test_show_truck_events(self):
        self.assertEqual(len(self.agent.ask("show all truck events").splitlines()), 5)

    def test_how_many_entries(self):
        self.assertIn("2 entries", self.agent.ask("how many times did the blue ford f150 enter?"))

    def test_objects(self):
        self.assertIn("blue ford f150", self.agent.ask("what objects were in the video?"))

    def test_time_window(self):
        self.assertIn("12:01", self.agent.ask("what happened between 12:00 and 12:30"))

    def test_summary_one_sentence(self):
        s = summarize(self.idx, self.ctx)
        self.assertEqual(s.count(". "), 0)
        self.assertIn("alerts", s)


if __name__ == "__main__":
    unittest.main()
