from flask import Flask, render_template
from flask_socketio import SocketIO
import base64
import cv2
import time
import queue

app = Flask(__name__)
socketio = SocketIO(app, async_mode='threading')

@app.route('/')
def index():
    return render_template('index.html')

@socketio.on('connect')
def handle_connect():
    print('Client connected')

@socketio.on('disconnect')
def handle_disconnect():
    print('Client disconnected')

def encode_and_emit(encode_queue, stop_event):
    frame_count = 0
    last_report_time = time.time()
    while not stop_event.is_set():
        try:
            img_annotated = encode_queue.get(timeout=1.0)
            display_size = (1280, 720)
            img_display = cv2.resize(img_annotated, display_size, interpolation=cv2.INTER_AREA)
            encode_params = [cv2.IMWRITE_JPEG_QUALITY, 50]
            ret, buffer = cv2.imencode('.jpg', img_display, encode_params)
            frame = buffer.tobytes()
            encoded_frame = base64.b64encode(frame).decode('utf-8')
            socketio.emit('video_frame', {'image': encoded_frame})
            
            frame_count += 1
            current_time = time.time()
            elapsed = current_time - last_report_time
            if elapsed > 1.0:
                fps = frame_count / elapsed
                print(f"Stream FPS: {fps:.1f}")
                frame_count = 0
                last_report_time = current_time
        except queue.Empty:
            continue

def run_socketio():
    socketio.run(app, host='0.0.0.0', port=5000, debug=False, use_reloader=False)