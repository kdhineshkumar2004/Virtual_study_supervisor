import unittest
import time
from study_supervisor.core.timer import PrecisionTimer, TimerState

class TestPrecisionTimer(unittest.TestCase):
    def test_timer_lifecycle(self):
        timer = PrecisionTimer(duration_seconds=10)
        self.assertEqual(timer.state, TimerState.STOPPED)
        self.assertEqual(timer.get_remaining_seconds(), 10)

        timer.start()
        self.assertEqual(timer.state, TimerState.RUNNING)
        time.sleep(1.1)

        elapsed = timer.get_elapsed_seconds()
        self.assertGreaterEqual(elapsed, 1)

        timer.pause()
        self.assertEqual(timer.state, TimerState.PAUSED)
        paused_elapsed = timer.get_elapsed_seconds()
        time.sleep(0.5)
        # Elapsed should not increase while paused
        self.assertEqual(timer.get_elapsed_seconds(), paused_elapsed)

        timer.resume()
        self.assertEqual(timer.state, TimerState.RUNNING)
        time.sleep(0.5)

        timer.stop()
        self.assertEqual(timer.state, TimerState.STOPPED)
        self.assertEqual(timer.get_elapsed_seconds(), 0)

    def test_format_time(self):
        timer = PrecisionTimer()
        self.assertEqual(timer.format_time(65), "01:05")
        self.assertEqual(timer.format_time(3665), "01:01:05")
        self.assertEqual(timer.format_time(0), "00:00")

if __name__ == "__main__":
    unittest.main()
