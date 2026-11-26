# -*- coding: utf-8 -*-
"""
原生 Windows 输入模块（ctypes），完全不依赖 pynput：
- 监听：GetAsyncKeyState 轮询物理按键状态（鼠标 左/右/中/侧键X1,X2；键盘全键）。
  不装钩子、不建线程、不需要消息队列，游戏全屏/管理员环境下也能读到物理按键。
  由 tkinter 用 after() 周期调用 poll()。
- 模拟：鼠标用 mouse_event，键盘用 keybd_event，接口简单稳定。
"""
import ctypes
import os
import threading
import time
from ctypes import wintypes

user32 = ctypes.WinDLL("user32", use_last_error=True)  # use_last_error 使 get_last_error() 能真实读到错误码

# ---- 钩子相关 API 显式声明原型（必须）：64 位下若不声明 argtypes，
# ctypes 默认按 int 传参，回调指针被截断成 32 位 → SetWindowsHookExW 返回0/无效句柄 → 钩子装不上 ----
user32.SetWindowsHookExW.argtypes = (ctypes.c_int, ctypes.c_void_p, wintypes.HINSTANCE, wintypes.DWORD)
user32.SetWindowsHookExW.restype = ctypes.c_void_p
user32.CallNextHookEx.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_uint, ctypes.c_void_p)
user32.CallNextHookEx.restype = ctypes.c_void_p
user32.GetMessageW.argtypes = (ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT)
user32.GetMessageW.restype = wintypes.BOOL
user32.TranslateMessage.argtypes = (ctypes.POINTER(wintypes.MSG),)
user32.TranslateMessage.restype = wintypes.BOOL
user32.DispatchMessageW.argtypes = (ctypes.POINTER(wintypes.MSG),)
user32.DispatchMessageW.restype = ctypes.c_void_p

# kernel32 退出绑定：TerminateProcess 必须显式声明 argtypes——不声明时 64 位伪句柄 -1
# 会被当作 32 位 int 截断再提升为无效句柄，TerminateProcess 返回 0 且不抛异常，进程残留。
_k32 = ctypes.WinDLL("kernel32", use_last_error=True)
_k32.TerminateProcess.argtypes = (wintypes.HANDLE, wintypes.UINT)
_k32.TerminateProcess.restype = wintypes.BOOL
_k32.GetCurrentProcess.restype = wintypes.HANDLE

# 退出请求标志：软件关闭流程置位后，轮询线程（原生线程）检测到立即结束进程。
# 主线程 tk 回调内 os._exit 在本环境实测无法终止进程，故统一由监听线程执行退出。
EXIT_REQUESTED = [False]

# ---- 鼠标常量 ----
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP = 0x0040
MOUSEEVENTF_XDOWN = 0x0080
MOUSEEVENTF_XUP = 0x0100
MOUSEEVENTF_MOVE = 0x0001
XBUTTON1 = 0x0001
XBUTTON2 = 0x0002

VK_LEFT = 0x01
VK_RIGHT = 0x02
VK_MIDDLE = 0x04
VK_XBUTTON1 = 0x05
VK_XBUTTON2 = 0x06
VK_BY_NAME = {VK_LEFT: "left", VK_RIGHT: "right", VK_MIDDLE: "middle",
              VK_XBUTTON1: "x1", VK_XBUTTON2: "x2"}

# ---- 键盘常量 ----
KEYEVENTF_KEYUP = 0x0002

# 键名(界面/鱼竿用) -> 虚拟键码
NAME_TO_VK = {
    "Space": 0x20, "Enter": 0x0D, "Tab": 0x09, "Esc": 0x1B,
    "Backspace": 0x08, "Delete": 0x2E,
    "Shift": 0x10, "Ctrl": 0x11, "Alt": 0x12,
    "Up": 0x26, "Down": 0x28, "Left": 0x25, "Right": 0x27,
    "Home": 0x24, "End": 0x23, "Page_up": 0x21, "Page_down": 0x22,
    "/": 0xBF,
}
for _c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
    NAME_TO_VK[_c] = ord(_c)
for _d in "0123456789":
    NAME_TO_VK[_d] = ord(_d)
for _i in range(1, 13):
    NAME_TO_VK["F%d" % _i] = 0x6F + _i

# 虚拟键码 -> 热键标识 k:XXX（轮询监听用）
_SPECIAL_VK = {
    0x20: "SPACE", 0x0D: "ENTER", 0x09: "TAB", 0x1B: "ESC",
    0x08: "BACKSPACE", 0x2E: "DELETE",
    0x10: "SHIFT", 0xA0: "SHIFT", 0xA1: "SHIFT",
    0x11: "CTRL", 0xA2: "CTRL", 0xA3: "CTRL",
    0x12: "ALT", 0xA4: "ALT", 0xA5: "ALT",
    0x26: "UP", 0x28: "DOWN", 0x25: "LEFT", 0x27: "RIGHT",
    0x24: "HOME", 0x23: "END", 0x21: "PAGE_UP", 0x22: "PAGE_DOWN",
}


def vk_to_repr(vk):
    if 0x41 <= vk <= 0x5A:      # A-Z
        return "k:" + chr(vk)
    if 0x30 <= vk <= 0x39:      # 0-9
        return "k:" + chr(vk)
    if 0x70 <= vk <= 0x7B:      # F1-F12
        return "k:F%d" % (vk - 0x6F)
    n = _SPECIAL_VK.get(vk)
    return ("k:" + n) if n else None


# ---- 底层读取 ----
_GetAsyncKeyState = user32.GetAsyncKeyState
_GetAsyncKeyState.restype = wintypes.SHORT


def _key_down(vk):
    return bool(_GetAsyncKeyState(vk) & 0x8000)


# ---- 模拟：鼠标 ----
_mouse_event = user32.mouse_event
_mouse_event.restype = None
_mouse_event.argtypes = (wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
                         wintypes.DWORD, ctypes.c_size_t)

_FLAGS_DOWN = {"left": MOUSEEVENTF_LEFTDOWN, "right": MOUSEEVENTF_RIGHTDOWN,
               "middle": MOUSEEVENTF_MIDDLEDOWN, "x1": MOUSEEVENTF_XDOWN,
               "x2": MOUSEEVENTF_XDOWN}
_FLAGS_UP = {"left": MOUSEEVENTF_LEFTUP, "right": MOUSEEVENTF_RIGHTUP,
             "middle": MOUSEEVENTF_MIDDLEUP, "x1": MOUSEEVENTF_XUP,
             "x2": MOUSEEVENTF_XUP}
_XDATA = {"x1": XBUTTON1, "x2": XBUTTON2}


def _send_mouse(flags, mouseData=0):
    # v54：恢复 v42 验证过的 mouse_event 注入。
    # 原因：曾为兼容 MC 1.21 改用 SendInput，但鼠标版 _INPUT 结构体（字段 u）与
    # 键盘版 _INPUT（字段 union）同模块重复定义、后定义覆盖先定义，运行 inp.u 抛
    # AttributeError，导致所有鼠标注入在打包环境静默失效（AC/通用/宏全没效果）。
    # 键盘注入走 inp.union 正常（扣字/转圈正常），与鼠标行为一致地回到稳定方案。
    _mouse_event(flags, 0, 0, mouseData, 0)


def mouse_press(name):
    _send_mouse(_FLAGS_DOWN.get(name, 0), _XDATA.get(name, 0))


def mouse_release(name):
    _send_mouse(_FLAGS_UP.get(name, 0), _XDATA.get(name, 0))


def mouse_click(name):
    mouse_press(name)
    mouse_release(name)


def mouse_move(dx, dy=0):
    """鼠标相对移动（像素）：持续向一个方向 dx 即可让游戏视角持续旋转（原地转圈）。"""
    _mouse_event(MOUSEEVENTF_MOVE, int(dx), int(dy), 0, 0)


# ---- 绝对定位与屏幕尺寸（半自动搭路用）----
user32.SetCursorPos.argtypes = (ctypes.c_int, ctypes.c_int)
user32.SetCursorPos.restype = ctypes.c_int
user32.GetSystemMetrics.argtypes = (ctypes.c_int,)
user32.GetSystemMetrics.restype = ctypes.c_int


def mouse_set_pos(x, y):
    """鼠标绝对定位到屏幕坐标 (x, y)（物理像素）。用于把准星钉到屏幕中心（半自动搭路）。"""
    user32.SetCursorPos(int(x), int(y))


def screen_size():
    """返回当前主屏幕宽高 (w, h)（物理像素）。适配市面常见分辨率（1080P/2K/4K/带鱼屏等）。"""
    w = user32.GetSystemMetrics(0)   # SM_CXSCREEN
    h = user32.GetSystemMetrics(1)   # SM_CYSCREEN
    return w, h


class _POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


user32.GetCursorPos.argtypes = (ctypes.POINTER(_POINT),)
user32.GetCursorPos.restype = ctypes.c_int


def get_cursor_pos():
    """返回当前鼠标绝对坐标 (x, y)（物理像素）。录制鼠标移动轨迹用。"""
    pt = _POINT()
    if user32.GetCursorPos(ctypes.byref(pt)):
        return int(pt.x), int(pt.y)
    return 0, 0


# ---- 绝对定位与屏幕尺寸（半自动搭路用）----
user32.SetCursorPos.argtypes = (ctypes.c_int, ctypes.c_int)
user32.SetCursorPos.restype = ctypes.c_int
user32.GetSystemMetrics.argtypes = (ctypes.c_int,)
user32.GetSystemMetrics.restype = ctypes.c_int


def mouse_set_pos(x, y):
    """鼠标绝对定位到屏幕坐标 (x, y)（物理像素）。用于把准星钉到屏幕中心（半自动搭路）。"""
    user32.SetCursorPos(int(x), int(y))


def screen_size():
    """返回当前主屏幕宽高 (w, h)（物理像素）。适配市面常见分辨率（1080P/2K/4K/带鱼屏等）。"""
    w = user32.GetSystemMetrics(0)   # SM_CXSCREEN
    h = user32.GetSystemMetrics(1)   # SM_CYSCREEN
    return w, h


# ---- 模拟：键盘（SendInput，比 keybd_event 更底层，游戏兼容性更好）----
INPUT_KEYBOARD = 1


class _KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.POINTER(wintypes.ULONG))]


class _MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG),
                ("mouseData", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.POINTER(wintypes.ULONG))]


class _HARDWAREINPUT(ctypes.Structure):
    _fields_ = [("uMsg", wintypes.DWORD), ("wParamL", wintypes.WORD), ("wParamH", wintypes.WORD)]


class _INPUTUNION(ctypes.Union):
    _fields_ = [("ki", _KEYBDINPUT), ("mi", _MOUSEINPUT), ("hi", _HARDWAREINPUT)]


class _INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("union", _INPUTUNION)]


_SendInput = user32.SendInput
_SendInput.restype = wintypes.UINT
_SendInput.argtypes = (wintypes.UINT, ctypes.POINTER(_INPUT), ctypes.c_int)


def _inject_key(vk, up):
    inp = _INPUT()
    inp.type = INPUT_KEYBOARD
    inp.union.ki.wVk = vk
    inp.union.ki.wScan = 0
    inp.union.ki.dwFlags = KEYEVENTF_KEYUP if up else 0
    inp.union.ki.time = 0
    inp.union.ki.dwExtraInfo = None
    _SendInput(1, ctypes.byref(inp), ctypes.sizeof(_INPUT))


def key_press(vk):
    _inject_key(vk, False)


def key_release(vk):
    _inject_key(vk, True)


def key_click(vk, hold=0.015):
    """按一下键：按下后保持一小段再释放，避免游戏因“瞬间按下立即释放”而丢键。"""
    key_press(vk)
    if hold:
        time.sleep(hold)
    key_release(vk)


# ---- 模拟：可打印字符（按系统键盘布局自动补 Shift 等组合键，如 @ = Shift+2）----
_VkKeyScanW = user32.VkKeyScanW
_VkKeyScanW.restype = ctypes.c_short
_VkKeyScanW.argtypes = (wintypes.WCHAR,)
VK_SHIFT_K = 0x10
VK_CONTROL_K = 0x11
VK_MENU_K = 0x12   # Alt


def key_type_char(ch):
    """输入单个可打印字符，自动补 Shift/Ctrl/Alt（如 @ -> Shift+2）。
    组合键严格串行：先按下修饰键并保持，再按主键，再依次松开修饰键，保证“先 T 后 @”不混在一起。"""
    res = _VkKeyScanW(ch[0])
    if res == -1:
        return False
    vk = res & 0xFF
    mods = (res >> 8) & 0xFF
    held = []
    if mods & 1:
        key_press(VK_SHIFT_K); held.append(VK_SHIFT_K)
    if mods & 2:
        key_press(VK_CONTROL_K); held.append(VK_CONTROL_K)
    if mods & 4:
        key_press(VK_MENU_K); held.append(VK_MENU_K)
    if held:
        time.sleep(0.015)      # 修饰键按下后先稳住，避免与主键同时触发
    key_click(vk)              # 主键（内部已带按住保持）
    if held:
        time.sleep(0.015)
        for mvk in reversed(held):
            key_release(mvk)
            time.sleep(0.010)
    return True


KEYEVENTF_UNICODE = 0x0004


def type_unicode(text):
    """用 SendInput KEYEVENTF_UNICODE 逐字输入 Unicode 文本（含中文）。
    不依赖剪贴板、不走输入法，直接向聚焦窗口发送字符，游戏聊天框普遍能识别。"""
    for ch in text:
        for up in (False, True):
            inp = _INPUT()
            inp.type = INPUT_KEYBOARD
            inp.union.ki.wVk = 0
            inp.union.ki.wScan = ord(ch)
            inp.union.ki.dwFlags = KEYEVENTF_UNICODE | (KEYEVENTF_KEYUP if up else 0)
            inp.union.ki.time = 0
            inp.union.ki.dwExtraInfo = None
            _SendInput(1, ctypes.byref(inp), ctypes.sizeof(_INPUT))
        time.sleep(0.012)   # 每字间隔，防止游戏丢字


# ---- 剪贴板（中文诗句等无法用键盘注入的文本，走剪贴板 + Ctrl+V 粘贴）----
CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002
_kernel32_cb = ctypes.windll.kernel32


def set_clipboard_text(text):
    """把文本写入系统剪贴板，成功返回 True。SetClipboardData 成功后由系统接管内存，不手动释放。"""
    data = (text + "\0").encode("utf-16-le")
    if not user32.OpenClipboard(None):
        return False
    try:
        user32.EmptyClipboard()
        h = _kernel32_cb.GlobalAlloc(GMEM_MOVEABLE, len(data))
        if not h:
            return False
        p = _kernel32_cb.GlobalLock(h)
        if not p:
            _kernel32_cb.GlobalFree(h)
            return False
        ctypes.memmove(p, data, len(data))
        _kernel32_cb.GlobalUnlock(h)
        if not user32.SetClipboardData(CF_UNICODETEXT, h):
            _kernel32_cb.GlobalFree(h)
            return False
        return True
    finally:
        user32.CloseClipboard()


# ---- 原生线程（绕开打包环境 threading.Thread 启动受限的问题）----
_kernel32 = ctypes.windll.kernel32
_kernel32.CreateThread.restype = wintypes.HANDLE
_kernel32.CreateThread.argtypes = (
    ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p,
    ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD))
_ThreadProc = ctypes.WINFUNCTYPE(ctypes.c_uint32, ctypes.c_void_p)
# 用准确的回调函数指针类型重设参数类型
_kernel32.CreateThread.argtypes = (
    ctypes.c_void_p, ctypes.c_size_t, _ThreadProc,
    ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD))
_native_refs = []   # 保持回调对象引用，防止被垃圾回收导致线程崩溃


def _create_native_thread(target):
    """启动一个后台线程执行 target（兼容旧调用名）。
    v53：恢复 v42 验证过的原生 CreateThread 方案（用户在 v42 上确认可用）。
    threading 版在打包 exe 环境下仍疑似受限，回退原生方案。
    线程内异常写日志到系统临时目录，便于定位。"""
    def _cb_run(_):
        try:
            target()
        except Exception:
            try:
                import io as _io, os as _os, traceback as _tb
                _p = _os.path.join(_os.environ.get("TEMP", "."), "tzr_native_err.log")
                with _io.open(_p, "a", encoding="utf-8") as _f:
                    _f.write(_tb.format_exc() + chr(10))
            except Exception:
                pass
        return 0
    _cb = _ThreadProc(_cb_run)
    _native_refs.append(_cb)   # 防止回调对象被垃圾回收
    _tid = wintypes.DWORD(0)
    _h = _kernel32.CreateThread(None, 0, _cb, None, 0, ctypes.byref(_tid))
    return _h


# ---- 轮询监听基类 ----
class _PollListener:
    def __init__(self):
        self._prev = {}
        self._running = False
        self._thread = None
        self._native_handle = None

    def start_threaded(self, interval=0.008):
        """独立线程轮询：不依赖界面消息循环，游戏全屏独占也能稳定及时捕获按键。
        使用 Windows 原生 CreateThread，保证打包成 exe 后线程也能正常启动。"""
        self.start()

        def run():
            self._loop(interval)

        self._native_handle = _create_native_thread(run)
        self._thread = True

    def _loop(self, interval):
        # time.sleep 会释放 GIL，避免长期占用导致界面线程卡死
        while self._running:
            if EXIT_REQUESTED[0]:
                # 原生线程路径：TerminateProcess（句柄类型已正确声明）优先，失败退回 os._exit
                try:
                    _k32.TerminateProcess(_k32.GetCurrentProcess(), 0)
                except Exception:
                    try:
                        os._exit(0)
                    except Exception:
                        pass
            try:
                self.poll()
            except Exception:
                pass
            time.sleep(interval)

    def stop(self):
        self._running = False

    def pump(self):
        self.poll()


class NativeMouseListener(_PollListener):
    def __init__(self, on_press_str):
        super().__init__()
        self._on = on_press_str

    def start(self):
        self._running = True
        self._prev = {vk: _key_down(vk) for vk in VK_BY_NAME}

    def poll(self):
        if not self._running:
            return
        for vk, name in VK_BY_NAME.items():
            down = _key_down(vk)
            if down and not self._prev.get(vk, False):
                try:
                    self._on(name)
                except Exception:
                    pass
            self._prev[vk] = down


class NativeKeyboardListener(_PollListener):
    def __init__(self, on_press_repr):
        super().__init__()
        self._on = on_press_repr

    def start(self):
        self._running = True
        self._prev = {vk: _key_down(vk) for vk in range(0x08, 0xFF)}

    def poll(self):
        if not self._running:
            return
        for vk in range(0x08, 0xFF):
            down = _key_down(vk)
            if down and not self._prev.get(vk, False):
                r = vk_to_repr(vk)
                if r:
                    try:
                        self._on(r)
                    except Exception:
                        pass
            self._prev[vk] = down


# ---- 鼠标滚轮监听（物理滚轮刻度累加，供"高级模式"槽位跟踪兜底）----
_WH_MOUSE_LL = 14
_WM_MOUSEWHEEL = 0x020A


class _MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("pt", wintypes.POINT),          # 偏移0
        ("mouseData", wintypes.DWORD),   # 偏移8：滚轮delta在高16位(±120)，低16位是XBUTTON信息
        ("dwFlags", wintypes.DWORD),     # 偏移12
        ("time", wintypes.DWORD),        # 偏移16
        ("dwExtraInfo", ctypes.c_ulonglong),  # 偏移24(对齐后)
    ]


_WHEEL_HOOKPROC = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_int, ctypes.c_uint,
                                     ctypes.POINTER(_MSLLHOOKSTRUCT))
_wheel_handle = None
_wheel_proc = None
_wheel_total = 0          # 累计滚轮原始刻度
_wheel_base = 0           # 上次读取时的累计值基准
_wheel_any = 0            # 钩子收到的任何鼠标事件数（诊断：判断钩子是否活着）
_wheel_install_err = 0    # SetWindowsHookExW 失败时的 GetLastError（诊断）
_wheel_lock = threading.Lock()


def _wheel_cb(nCode, wParam, lParam):
    global _wheel_total, _wheel_any
    try:
        if nCode >= 0:
            with _wheel_lock:
                _wheel_any += 1
            if wParam == _WM_MOUSEWHEEL:
                ms = lParam.contents
                md = ms.mouseData
            delta = (md >> 16) & 0xFFFF      # 滚轮delta在高16位(±120的倍数)
            if delta >= 32768:
                delta -= 65536
            with _wheel_lock:
                _wheel_total += delta
    except Exception:
        pass
    try:
        return ctypes.windll.user32.CallNextHookEx(_wheel_handle, nCode, wParam, lParam)
    except Exception:
        return 0


_wheel_thread = None


def _wheel_pump_thread():
    # WH_MOUSE_LL 低级钩子必须在该线程有消息泵（GetMessage）才会触发回调
    global _wheel_handle, _wheel_proc
    try:
        _wheel_proc = _WHEEL_HOOKPROC(_wheel_cb)
        _wheel_handle = user32.SetWindowsHookExW(_WH_MOUSE_LL, _wheel_proc, None, 0)
        if not _wheel_handle:
            global _wheel_install_err
            _wheel_install_err = ctypes.get_last_error()
            return
        msg = wintypes.MSG()
        while True:
            r = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
            if r == 0 or r == -1:
                break
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
    except Exception:
        pass


def install_wheel_hook():
    global _wheel_thread, _wheel_handle
    if _wheel_thread is not None and _wheel_thread.is_alive():
        return True
    for _i in range(3):
        try:
            _wheel_handle = None
            _wheel_thread = threading.Thread(target=_wheel_pump_thread, daemon=True)
            _wheel_thread.start()
            for _j in range(10):          # 最多等0.5s确认钩子安装成功
                time.sleep(0.05)
                if _wheel_handle:
                    return True
        except Exception:
            pass
        time.sleep(0.2)
    return False


def wheel_ticks_since(last):
    """自 last 基准以来滚动的格数（正=上滚一格+1，负=下滚一格-1），并推进基准。
    返回 (delta_ticks, new_total)。AC 不模拟滚轮，滚轮事件均为物理真实，无需区分注入。"""
    global _wheel_total, _wheel_base
    with _wheel_lock:
        cur = _wheel_total
    delta_ticks = int(round((cur - _wheel_base) / 120.0))
    _wheel_base = cur
    return delta_ticks, cur
