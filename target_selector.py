from collections import deque
import time

class TargetSelector:
    def __init__(self, time_tolerance, min_lock_frames):
        self.time_tolerance = time_tolerance
        self.min_lock_frames = min_lock_frames
        self.prev_target_center = None
        self.prev_target_box = None
        self.smoothed_target_center = None
        self.prev_target_type = None
        self.last_detection_time = None
        self.recent_detections = deque(maxlen=min_lock_frames)

    def distance(self, p1, p2):
        return ((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2) ** 0.5

    def box_center(self, box):
        return ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)

    def select_target(self, heads, bodies, current_time, center_x, center_y):
        LOCK_THRESHOLD = 100
        target_box = None

        if self.prev_target_box is not None:
            all_boxes = heads + bodies
            close_boxes = [box for box in all_boxes if self.distance(self.box_center(box), self.prev_target_center) < LOCK_THRESHOLD]
            if close_boxes:
                target_box = min(close_boxes, key=lambda box: self.distance(self.box_center(box), self.prev_target_center))
                self.prev_target_type = 'head' if target_box in heads else 'body'
                self.last_detection_time = current_time
            else:
                if self.last_detection_time and current_time - self.last_detection_time <= self.time_tolerance:
                    target_box = self.prev_target_box
                else:
                    target_box = None
                    self.last_detection_time = None
        else:
            self.last_detection_time = None

        if target_box is None:
            self.recent_detections.append((heads, bodies))
            if len(self.recent_detections) == self.min_lock_frames:
                consistent_heads = set.intersection(*[set(h) for h, b in self.recent_detections])
                consistent_bodies = set.intersection(*[set(b) for h, b in self.recent_detections])
                all_consistent = list(consistent_heads) + list(consistent_bodies)
                if all_consistent:
                    if consistent_heads:
                        target_box = min(consistent_heads, key=lambda box: self.distance(self.box_center(box), (center_x, center_y)))
                        self.prev_target_type = 'head'
                    else:
                        target_box = min(consistent_bodies, key=lambda box: self.distance(self.box_center(box), (center_x, center_y)))
                        self.prev_target_type = 'body'
                    self.last_detection_time = current_time

        if target_box is not None:
            current_center = self.box_center(target_box)
            if self.smoothed_target_center is None or self.distance(current_center, self.prev_target_center) > 50:
                self.smoothed_target_center = current_center
            else:
                alpha = 0.2 if self.distance(current_center, self.prev_target_center) < 10 else 0.5
                self.smoothed_target_center = (
                    alpha * current_center[0] + (1 - alpha) * self.smoothed_target_center[0],
                    alpha * current_center[1] + (1 - alpha) * self.smoothed_target_center[1]
                )
            self.prev_target_center = current_center
            self.prev_target_box = target_box
        else:
            self.smoothed_target_center = None

        return (target_box, self.smoothed_target_center) if target_box is not None else None