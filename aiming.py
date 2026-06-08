import time
import queue
import win32api
import win32con
import keyboard
from window_utils import get_cs2_window_region

def aim_at_target(target_queue, stop_event):
    last_target = None
    while not stop_event.is_set():
        try:
            target_data = target_queue.get_nowait()
            if target_data is not None:
                _, smoothed_center = target_data
                last_target = smoothed_center
            else:
                last_target = None
        except queue.Empty:
            pass
        
        if keyboard.is_pressed('alt') and last_target is not None:
            target_center_x, target_center_y = last_target
            cs2_region = get_cs2_window_region()
            if cs2_region is None:
                continue
            center_x = cs2_region['width'] / 2
            center_y = cs2_region['height'] / 2
            dx = target_center_x - center_x
            dy = target_center_y - center_y
            
            if abs(dx) < 10 and abs(dy) < 10:
                continue
            
            dist = (dx ** 2 + dy ** 2) ** 0.5
            k_min, k_max = 0.05, 0.5
            slowdown_dist = 200
            k = k_min + (k_max - k_min) * min(dist / slowdown_dist, 1.0)
            
            move_x = int(k * dx)
            move_y = int(k * dy)
            move_x = max(min(move_x, 20), -20)
            move_y = max(min(move_y, 20), -20)
            
            win32api.mouse_event(win32con.MOUSEEVENTF_MOVE, move_x, move_y, 0, 0)
        
        time.sleep(0.01)