import unittest
import os
import tempfile
from datetime import date
from study_supervisor.services.database import DatabaseService
from study_supervisor.models.session import StudySession

class TestDatabaseService(unittest.TestCase):
    def setUp(self):
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        self.temp_db.close()
        self.db = DatabaseService(db_path=self.temp_db.name)

    def tearDown(self):
        if os.path.exists(self.temp_db.name):
            try:
                os.remove(self.temp_db.name)
            except Exception:
                pass

    def test_settings_ops(self):
        self.db.set_setting("daily_goal_hours", "5")
        val = self.db.get_setting("daily_goal_hours")
        self.assertEqual(val, "5")

        # Test default value
        self.assertEqual(self.db.get_setting("non_existent_key", "default_val"), "default_val")

    def test_session_save_and_retrieve(self):
        session = StudySession(
            task_name="Unit Testing",
            planned_seconds=3600,
            actual_seconds=1800,
            status="COMPLETED",
            notes="Passed all tests"
        )
        row_id = self.db.save_session(session)
        self.assertGreater(row_id, 0)

        today_sessions = self.db.get_today_sessions()
        self.assertEqual(len(today_sessions), 1)
        self.assertEqual(today_sessions[0].task_name, "Unit Testing")
        self.assertEqual(today_sessions[0].actual_seconds, 1800)

        summary = self.db.get_today_summary()
        self.assertEqual(summary.total_seconds, 1800)
        self.assertEqual(summary.total_sessions, 1)

if __name__ == "__main__":
    unittest.main()
