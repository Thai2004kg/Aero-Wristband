from collections import Counter, deque
from dataclasses import dataclass
import math
import numpy as np


@dataclass
class LandmarkPoint:
    """Lightweight point object compatible with MediaPipe landmark access style."""
    x: float
    y: float
    z: float = 0.0


class DynamicHandAnalyzer:
    """
    Convert per-frame hand landmarks into short-term motion features.

    Purpose:
    - Smooth noisy MediaPipe landmarks.
    - Stabilize finger count by majority voting over recent frames.
    - Provide movement deltas over a short sequence instead of one static frame.
    """

    def __init__(self, max_frames=15, smooth_alpha=0.35, stable_window=7):
        self.max_frames = max_frames
        self.smooth_alpha = smooth_alpha
        self.raw_history = deque(maxlen=max_frames)
        self.smooth_history = deque(maxlen=max_frames)
        self.finger_history = deque(maxlen=stable_window)
        self._last_smoothed = None

    def reset(self):
        self.raw_history.clear()
        self.smooth_history.clear()
        self.finger_history.clear()
        self._last_smoothed = None

    def update(self, landmarks):
        if not landmarks:
            self.reset()
            return None

        raw_points = self._to_points(landmarks)
        smoothed_points = self._smooth_points(raw_points)

        self.raw_history.append(raw_points)
        self.smooth_history.append(smoothed_points)

        fingers_now = self.get_open_fingers(smoothed_points)
        self.finger_history.append(fingers_now)
        stable_fingers = self.get_stable_fingers()

        return {
            "landmarks": smoothed_points,
            "fingers_now": fingers_now,
            "stable_fingers": stable_fingers,
            "ready": len(self.smooth_history) >= min(6, self.max_frames),
            "index_delta": self.get_point_delta(8),
            "middle_delta": self.get_point_delta(12),
            "palm_delta": self.get_point_delta(9),
            "two_finger_close": self.is_two_finger_close(smoothed_points),
            "history_size": len(self.smooth_history),
        }

    def _to_points(self, landmarks):
        points = []
        for lm in landmarks:
            points.append(LandmarkPoint(
                x=float(lm.x),
                y=float(lm.y),
                z=float(getattr(lm, "z", 0.0))
            ))
        return points

    def _smooth_points(self, points):
        if self._last_smoothed is None:
            self._last_smoothed = [LandmarkPoint(p.x, p.y, p.z) for p in points]
            return [LandmarkPoint(p.x, p.y, p.z) for p in points]

        alpha = self.smooth_alpha
        smoothed = []
        for p, old in zip(points, self._last_smoothed):
            smoothed.append(LandmarkPoint(
                x=(alpha * p.x) + ((1 - alpha) * old.x),
                y=(alpha * p.y) + ((1 - alpha) * old.y),
                z=(alpha * p.z) + ((1 - alpha) * old.z),
            ))

        self._last_smoothed = [LandmarkPoint(p.x, p.y, p.z) for p in smoothed]
        return smoothed

    def get_open_fingers(self, landmarks):
        """Count raised fingers excluding thumb, matching the old project logic."""
        if not landmarks or len(landmarks) < 21:
            return 0

        count = 0
        # Index, middle, ring, pinky: tip is above PIP joint in image coordinates.
        if landmarks[8].y < landmarks[6].y:
            count += 1
        if landmarks[12].y < landmarks[10].y:
            count += 1
        if landmarks[16].y < landmarks[14].y:
            count += 1
        if landmarks[20].y < landmarks[18].y:
            count += 1
        return count

    def get_stable_fingers(self):
        if not self.finger_history:
            return 0

        value, count = Counter(self.finger_history).most_common(1)[0]
        # If the vote is not strong enough yet, use the latest value to avoid too much delay.
        if count >= max(3, len(self.finger_history) // 2 + 1):
            return value
        return self.finger_history[-1]

    def get_point_delta(self, point_index, frames=6):
        """
        Return dx, dy movement of a landmark across recent frames.
        Positive y means hand moved downward in camera image coordinates.
        """
        if len(self.smooth_history) < frames:
            return (0.0, 0.0)

        recent = list(self.smooth_history)[-frames:]
        first_half = recent[:frames // 2]
        last_half = recent[frames // 2:]

        first_x = float(np.mean([frame[point_index].x for frame in first_half]))
        first_y = float(np.mean([frame[point_index].y for frame in first_half]))
        last_x = float(np.mean([frame[point_index].x for frame in last_half]))
        last_y = float(np.mean([frame[point_index].y for frame in last_half]))

        return (last_x - first_x, last_y - first_y)

    def is_two_finger_close(self, landmarks):
        if not landmarks or len(landmarks) < 13:
            return False

        dx = landmarks[8].x - landmarks[12].x
        dy = landmarks[8].y - landmarks[12].y
        distance = math.hypot(dx, dy)
        return distance < 0.09
