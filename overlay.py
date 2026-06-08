import win32gui
import win32con
import win32api
import threading
import time
from window_utils import get_cs2_window_region

class Overlay:
    def __init__(self):
        self.bounding_boxes = []
        self.lock = threading.Lock()
        self.hwnd = None
        self.ready_event = threading.Event()

    def start(self):
        threading.Thread(target=self._overlay_thread_func, daemon=True).start()

    def _overlay_window_proc(self, hwnd, msg, wparam, lparam):
        if msg == win32con.WM_PAINT:
            hdc, ps = win32gui.BeginPaint(hwnd)
            pen = win32gui.CreatePen(win32con.PS_SOLID, 2, win32api.RGB(0, 255, 0))
            old_pen = win32gui.SelectObject(hdc, pen)
            brush = win32gui.GetStockObject(win32con.NULL_BRUSH)
            old_brush = win32gui.SelectObject(hdc, brush)
            with self.lock:
                for box in self.bounding_boxes:
                    x1, y1, x2, y2 = box
                    win32gui.Rectangle(hdc, x1, y1, x2, y2)
            win32gui.SelectObject(hdc, old_pen)
            win32gui.SelectObject(hdc, old_brush)
            win32gui.DeleteObject(pen)
            win32gui.EndPaint(hwnd, ps)
            return 0
        elif msg == win32con.WM_DESTROY:
            win32gui.PostQuitMessage(0)
            return 0
        return win32gui.DefWindowProc(hwnd, msg, wparam, lparam)

    def _overlay_thread_func(self):
        wc = win32gui.WNDCLASS()
        wc.lpfnWndProc = self._overlay_window_proc
        wc.lpszClassName = 'CS2Overlay'
        wc.hbrBackground = win32gui.GetStockObject(win32con.BLACK_BRUSH)
        win32gui.RegisterClass(wc)
        
        cs2_region = get_cs2_window_region()
        if cs2_region is None:
            print("Game window not found, overlay not created")
            return
        
        style = win32con.WS_POPUP
        ex_style = (win32con.WS_EX_LAYERED | win32con.WS_EX_TRANSPARENT |
                    win32con.WS_EX_TOPMOST | win32con.WS_EX_NOACTIVATE)
        
        self.hwnd = win32gui.CreateWindowEx(
            ex_style, wc.lpszClassName, 'CS2 Overlay', style,
            cs2_region['left'], cs2_region['top'], cs2_region['width'], cs2_region['height'],
            None, None, None, None
        )
        
        win32gui.SetLayeredWindowAttributes(self.hwnd, win32api.RGB(0, 0, 0), 0, win32con.LWA_COLORKEY)
        win32gui.ShowWindow(self.hwnd, win32con.SW_SHOW)
        print("Overlay window created")
        self.ready_event.set()
        win32gui.InvalidateRect(self.hwnd, None, True)
        win32gui.UpdateWindow(self.hwnd)
        win32gui.PumpMessages()

    def update_boxes(self, boxes):
        with self.lock:
            self.bounding_boxes = boxes
        if self.hwnd and win32gui.IsWindow(self.hwnd):
            win32gui.InvalidateRect(self.hwnd, None, True)

    def stop(self):
        if self.hwnd and win32gui.IsWindow(self.hwnd):
            win32gui.PostMessage(self.hwnd, win32con.WM_CLOSE, 0, 0)

    def update_position(self, stop_event):
        while not stop_event.is_set():
            cs2_region = get_cs2_window_region()
            if cs2_region and self.hwnd and win32gui.IsWindow(self.hwnd):
                win32gui.MoveWindow(
                    self.hwnd, cs2_region['left'], cs2_region['top'],
                    cs2_region['width'], cs2_region['height'], True
                )
            time.sleep(1)