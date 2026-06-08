import win32gui

def get_cs2_window_region():
    hwnd = win32gui.FindWindow(None, "Counter-Strike 2")
    if hwnd == 0 or not win32gui.IsWindowVisible(hwnd):
        return None
    rect = win32gui.GetClientRect(hwnd)
    (left, top) = win32gui.ClientToScreen(hwnd, (0, 0))
    width = rect[2] - rect[0]
    height = rect[3] - rect[1]
    return {"left": left, "top": top, "width": width, "height": height}