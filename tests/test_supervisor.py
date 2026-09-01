import unittest
import numpy as np
from study_supervisor.core.presence_detector import PresenceDetector, PresenceState

class TestPresenceDetector(unittest.TestCase):
    def test_presence_detector_initial(self):
        detector = PresenceDetector(away_threshold_seconds=10.0, min_consecutive_misses=2)
        self.assertEqual(detector.state, PresenceState.PRESENT)

    def test_null_frame_handling(self):
        detector = PresenceDetector()
        state, absent_secs = detector.process_gray_frame(None)
        self.assertEqual(state, PresenceState.UNAVAILABLE)

    def test_black_frame_absence(self):
        detector = PresenceDetector(away_threshold_seconds=0.1, min_consecutive_misses=1)
        # Create a blank black 200x200 grayscale frame (no face)
        black_frame = np.zeros((200, 200), dtype=np.uint8)
        
        state1, _ = detector.process_gray_frame(black_frame)
        self.assertIn(state1, [PresenceState.AWAY_WARNING, PresenceState.AWAY])

if __name__ == "__main__":
    unittest.main()
