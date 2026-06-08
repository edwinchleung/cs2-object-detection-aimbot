TARGET_FPS = 120
FRAME_INTERVAL = 1.0 / TARGET_FPS
TIME_TOLERANCE = 0.3  # Seconds to tolerate a missing target
MIN_LOCK_FRAMES = int(TARGET_FPS * 0.1)   # Min frames to confirm a new target