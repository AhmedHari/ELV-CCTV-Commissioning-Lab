import unittest
from elv import *


class Tests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads(Path("design.json").read_text())
        with open("commissioning.csv") as f:self.rows=list(csv.DictReader(f))
    def test_baseline(self):
        r=analyze(self.d)
        self.assertEqual(r["design_status"],"PASS")
        self.assertEqual(r["total_recording_mbps"],28)
        self.assertEqual(r["required_usable_tb"],4.869)
        self.assertEqual(r["switch_capacity"]["SW-ELV-01"]["watts"],70)
    def test_length(self):
        self.d["devices"][0]["length_m"]=100
        self.assertIn("cable length",analyze(self.d)["issues"][0])
    def test_duplicate_port_ip(self):
        self.d["devices"][1]["port"]=1;self.d["devices"][1]["ip"]=self.d["devices"][0]["ip"]
        self.assertEqual(len(analyze(self.d)["issues"]),2)
    def test_poe_reserve(self):
        self.d["switches"][0]["poe_budget_w"]=80
        self.assertIn("PoE reserve",analyze(self.d)["issues"][0])
    def test_device_power(self):
        self.d["devices"][0]["watts"]=31
        self.assertTrue(any("per-port" in x for x in analyze(self.d)["issues"]))
    def test_nvr_capacity(self):
        self.d["nvr"]["usable_tb"]=1;self.d["nvr"]["max_ingest_mbps"]=10
        self.assertEqual(len(analyze(self.d)["issues"]),2)
    def test_failure_stages(self):
        r=commissioning(self.d["devices"],self.rows)
        self.assertEqual(r["status"],"HOLD")
        self.assertEqual(r["passed"],4)
        self.assertTrue(r["results"]["CAM-03"].startswith("Cabling"))
        self.assertTrue(r["results"]["CAM-04"].startswith("Recording"))
    def test_clear_after_retest(self):
        for row in self.rows:row.update(wiremap="PASS",link_up="yes",stream_ok="yes",recording_ok="yes")
        self.assertEqual(commissioning(self.d["devices"],self.rows)["status"],"READY")
    def test_missing_duplicate(self):
        self.rows[-1]=self.rows[0].copy()
        self.assertEqual(len(commissioning(self.d["devices"],self.rows)["issues"]),4)


if __name__=="__main__":unittest.main()
