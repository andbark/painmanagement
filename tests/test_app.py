import os
import tempfile
import unittest

os.environ["RUN_SCHEDULER"] = "0"
os.environ["TIMEZONE"] = "UTC"

import app as pain_app  # noqa: E402


class PainAppTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self._tmp.close()
        self.db_path = self._tmp.name

        pain_app.DB_PATH = self.db_path
        pain_app.init_db()
        self.client = pain_app.app.test_client()

    def tearDown(self):
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_index_loads(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Daily Pain Tracker", response.data)

    def test_manual_log_happy_path(self):
        response = self.client.post("/log", data={"pain_level": "5", "note": "stiff"})
        self.assertEqual(response.status_code, 302)

        logs = pain_app.fetch_logs()
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0]["pain_level"], 5)
        self.assertEqual(logs[0]["source"], "manual")

    def test_manual_log_rejects_out_of_range(self):
        response = self.client.post("/log", data={"pain_level": "11", "note": "too high"})
        self.assertEqual(response.status_code, 400)

    def test_sms_incoming_records_entry(self):
        response = self.client.post("/sms/incoming", data={"Body": "7 sore after walk"})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Recorded", response.data)

        logs = pain_app.fetch_logs()
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0]["pain_level"], 7)
        self.assertEqual(logs[0]["source"], "sms")

    def test_sms_incoming_invalid_message(self):
        response = self.client.post("/sms/incoming", data={"Body": "feeling rough"})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"couldn't find a pain level", response.data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
