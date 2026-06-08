import threading
import queue
import time
import sys
import logging
import keyboard
from config import TIME_TOLERANCE, MIN_LOCK_FRAMES
from capture import capture_frames
from inference import load_model, perform_inference
from utils import get_enemy_detections
from target_selector import TargetSelector
from annotator import annotate_frame
from overlay import Overlay
from aiming import aim_at_target
from streaming import encode_and_emit, run_socketio

logging.getLogger("ultralytics").setLevel(logging.WARNING)

def process_frames(frame_queue, encode_queue, target_queue, overlay, target_selector, model, stop_event, player_team):
    while not stop_event.is_set():
        try:
            img_original = frame_queue.get(timeout=1.0)
            if img_original is None:
                overlay.update_boxes([])
                continue
            current_time = time.time()
        except queue.Empty:
            continue
        
        results, scale_x, scale_y = perform_inference(model, img_original)
        heads, bodies = get_enemy_detections(results, scale_x, scale_y, player_team)
        overlay.update_boxes(heads + bodies)
        center_x, center_y = img_original.shape[1] / 2, img_original.shape[0] / 2
        target_data = target_selector.select_target(heads, bodies, current_time, center_x, center_y)
        annotated_frame = annotate_frame(img_original, results, scale_x, scale_y, target_data)
        
        try:
            target_queue.put_nowait(target_data)
            encode_queue.put_nowait(annotated_frame)
        except queue.Full:
            pass

if __name__ == "__main__":
    print("Starting application...")
    stop_event = threading.Event()
    frame_queue = queue.Queue(maxsize=1)
    encode_queue = queue.Queue(maxsize=5)
    target_queue = queue.Queue(maxsize=1)
    player_team = 'ct'
    
    overlay = Overlay()
    overlay.start()
    if not overlay.ready_event.wait(timeout=5):
        print("Overlay failed to initialize within 5 seconds, exiting...")
        stop_event.set()
        sys.exit(1)
    
    model = load_model('my_models/yolo11scs2_custom.pt')
    target_selector = TargetSelector(TIME_TOLERANCE, MIN_LOCK_FRAMES)
    
    threads = [
        threading.Thread(target=capture_frames, args=(frame_queue, stop_event), daemon=True),
        threading.Thread(target=process_frames, args=(frame_queue, encode_queue, target_queue, overlay, target_selector, model, stop_event, player_team), daemon=True),
        threading.Thread(target=aim_at_target, args=(target_queue, stop_event), daemon=True),
        threading.Thread(target=encode_and_emit, args=(encode_queue, stop_event), daemon=True),
        threading.Thread(target=run_socketio, daemon=True),
        threading.Thread(target=overlay.update_position, args=(stop_event,), daemon=True),
        threading.Thread(target=lambda: (keyboard.wait('q'), print("Stop key pressed. Shutting down..."), stop_event.set()), daemon=False)
    ]
    
    for thread in threads:
        thread.start()
    
    try:
        while not stop_event.is_set():
            time.sleep(0.1)
    except KeyboardInterrupt:
        stop_event.set()
    finally:
        stop_event.set()
        overlay.stop()
        time.sleep(1)
        print("Application terminated.")
        sys.exit(0)