import mss
import cv2
import numpy as np
import time
import queue
from window_utils import get_cs2_window_region
from config import FRAME_INTERVAL

def capture_frames(frame_queue, stop_event):
    sct = mss.mss()
    last_capture_time = 0
    while not stop_event.is_set():
        current_time = time.time()
        if current_time - last_capture_time < FRAME_INTERVAL:
            time.sleep(0.001)
            continue
        cs2_region = get_cs2_window_region()
        if cs2_region is None:
            try:
                frame_queue.put_nowait(None)
            except queue.Full:
                pass
            time.sleep(0.1)
            continue
        screen = sct.grab(cs2_region)
        img = np.array(screen)
        img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
        try:
            frame_queue.put_nowait(img)
        except queue.Full:
            pass
        last_capture_time = current_time