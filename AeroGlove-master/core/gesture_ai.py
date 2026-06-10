import json
import os
import math

class GestureAI:
    def __init__(self, db_path="gestures.json"):
        self.db_path = db_path
        self.gestures = self._load_db()

    def _load_db(self):
        if os.path.exists(self.db_path):
            try:
                with open(self.db_path, "r") as f:
                    return json.load(f)
            except:
                pass
        return {}

    def _save_db(self):
        with open(self.db_path, "w") as f:
            json.dump(self.gestures, f)

    def _normalize(self, landmarks):
        base_x, base_y = landmarks[0].x, landmarks[0].y
        points = []
        for lm in landmarks:
            points.append([lm.x - base_x, lm.y - base_y])
        
        scale_factor = math.hypot(points[9][0], points[9][1])
        if scale_factor == 0:
            scale_factor = 1.0
            
        normalized = [[p[0]/scale_factor, p[1]/scale_factor] for p in points]
        return normalized

    def learn(self, landmarks, command_name):
        norm_points = self._normalize(landmarks)
        self.gestures[command_name] = norm_points
        self._save_db()

    def predict(self, landmarks, threshold=0.12): 
        if not self.gestures:
            return None
            
        norm_points = self._normalize(landmarks)
        best_match = None
        min_dist = float('inf')
        
        for name, saved_points in self.gestures.items():
            dist = 0
            for i in range(21):
                dist += math.hypot(norm_points[i][0] - saved_points[i][0], norm_points[i][1] - saved_points[i][1])
            dist = dist / 21
            
            if dist < min_dist:
                min_dist = dist
                best_match = name
                
        if min_dist < threshold:
            return best_match
        return None