# -*- coding: utf-8 -*-
"""
Tzr布吉岛 高级模式 - 物品栏槽位屏幕识别模块（窗口区域抓取版）
=================================================================
- 用 mss 抓整屏（能看到 MC 的 OpenGL 硬件渲染内容，PrintWindow 抓不到 GPU 内容），
  再用 GetWindowRect 定位 MC 窗口的屏幕位置，从抓屏中裁剪出窗口区域 → 窗口乱放位置也识别准确。
- 在窗口区域画面内自动定位底部热栏（9 格），9 等分检测当前高亮选中槽位。
- 识别结果写入调用方 state dict：slot=1..9（0=未识别），ts=时间戳。
- 独立守护线程；start()/stop() 启停；不读取/修改任何游戏文件与内存，纯画面观测。
"""
import threading
import time
import ctypes
import os
import sys
from ctypes import wintypes

try:
    import mss
except Exception:
    mss = None
try:
    import numpy as np
except Exception:
    np = None

_STOP = threading.Event()
_THREAD = None
_LOCK = threading.Lock()
_STATE = {"slot": 0, "ts": 0.0, "hwnd": 0, "loc": "", "cap": ""}
_SELF_NAME = (os.path.basename(sys.executable) or "").lower()

_user32 = ctypes.windll.user32
_kernel32 = ctypes.windll.kernel32
_psapi = ctypes.windll.psapi
try:
    _gdi32 = ctypes.windll.gdi32
except Exception:
    _gdi32 = None


class _BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG),
                ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
                ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                ("biClrImportant", wintypes.DWORD)]


def _proc_of(hwnd):
    try:
        pid = wintypes.DWORD()
        _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        hP = _kernel32.OpenProcess(0x1000, False, pid.value)
        if hP:
            try:
                b = ctypes.create_unicode_buffer(256)
                _psapi.GetModuleBaseNameW(hP, None, b, 256)
                return (b.value or "").lower()
            finally:
                _kernel32.CloseHandle(hP)
    except Exception:
        pass
    return ""


def find_mc_hwnd():
    """找到 MC 游戏主窗口句柄。
    先排除软件自身窗口（标题含 布吉岛3.2 或进程=当前exe）→ ①标题含 布吉岛/minecraft/mc/我的世界
    或进程 javaw/java → 取面积最大；②无匹配则兜底取可见窗口面积最大者（游戏窗口通常最大）。
    MC 游戏窗口一般比软件窗口大，兜底抓游戏而非软件。"""
    strong = []
    weak = []
    @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def cb(h, lp):
        if not _user32.IsWindowVisible(h):
            return True
        try:
            b = ctypes.create_unicode_buffer(512)
            _user32.GetWindowTextW(h, b, 512)
            t = (b.value or "").lower()
        except Exception:
            t = ""
        p = _proc_of(h).lower()
        if _SELF_NAME and _SELF_NAME in p:
            return True
        if ("布吉岛3.2" in t) or ("tzr布吉岛3" in t) or ("布吉岛 3.2" in t):
            return True
        try:
            rc = wintypes.RECT()
            _user32.GetWindowRect(h, ctypes.byref(rc))
            area = (rc.right - rc.left) * (rc.bottom - rc.top)
        except Exception:
            area = 0
        if area < 200 * 200:
            return True
        is_title = ("布吉岛" in t) or ("minecraft" in t) or ("我的世界" in t) or t.startswith("mc")
        is_proc = p in ("javaw.exe", "java.exe")
        if is_title or is_proc:
            strong.append((area, h))
        else:
            weak.append((area, h))
        return True
    try:
        _user32.EnumWindows(cb, 0)
    except Exception:
        return None
    if strong:
        strong.sort(key=lambda x: x[0], reverse=True)
        return strong[0][1]
    if weak:
        weak.sort(key=lambda x: x[0], reverse=True)
        return weak[0][1]
    return None


def _dpi_scale(hwnd):
    """窗口 DPI 缩放系数：GetWindowRect 返回逻辑像素，mss 抓屏用物理像素，缩放≠100%时坐标错位。"""
    try:
        dpi = int(_user32.GetDpiForWindow(hwnd))
        if dpi > 0:
            return dpi / 96.0
    except Exception:
        pass
    return 1.0


def _capture_printwindow(hwnd):
    """PrintWindow + PW_RENDERFULLCONTENT 抓游戏窗口自身内容（不受其他窗口遮挡；Win8.1+支持GPU渲染内容）。
    软件窗口压在游戏上不再遮挡热栏。返回 BGR numpy 或 None。"""
    if np is None or not hwnd or _gdi32 is None:
        return None
    try:
        rc = wintypes.RECT()
        _user32.GetWindowRect(hwnd, ctypes.byref(rc))
        w = rc.right - rc.left
        h = rc.bottom - rc.top
        if w < 60 or h < 60:
            return None
        sc = _dpi_scale(hwnd)
        pw = max(1, int(w * sc))
        ph = max(1, int(h * sc))
        hwin = _user32.GetWindowDC(hwnd)
        if not hwin:
            return None
        try:
            hdc = _gdi32.CreateCompatibleDC(hwin)
            hbmp = _gdi32.CreateCompatibleBitmap(hwin, pw, ph)
            if not hbmp:
                return None
            try:
                _gdi32.SelectObject(hdc, hbmp)
                ok = _user32.PrintWindow(hwnd, hdc, 2)   # PW_RENDERFULLCONTENT
                if not ok:
                    ok = _user32.PrintWindow(hwnd, hdc, 0)
                if not ok:
                    return None
                bmi = _BITMAPINFOHEADER()
                bmi.biSize = ctypes.sizeof(_BITMAPINFOHEADER)
                bmi.biWidth = pw
                bmi.biHeight = -ph
                bmi.biPlanes = 1
                bmi.biBitCount = 32
                bmi.biCompression = 0
                buf = ctypes.create_string_buffer(pw * ph * 4)
                got = _gdi32.GetDIBits(hdc, hbmp, 0, ph, buf, ctypes.byref(bmi), 0)
                if not got:
                    return None
                arr = np.frombuffer(buf, dtype=np.uint8).reshape(ph, pw, 4)
                return arr[:, :, :3].copy()   # [B,G,R] (BGR内存序)
            finally:
                _gdi32.DeleteObject(hbmp)
        finally:
            _gdi32.DeleteDC(hdc)
            _user32.ReleaseDC(hwnd, hwin)
    except Exception:
        return None


def _img_valid(img):
    """画面是否有效：几乎单色(黑屏/空白)视为无效（PrintWindow 抓不到 MC OpenGL 内容时返回黑）。"""
    try:
        return float(img.std()) > 4.0
    except Exception:
        return False


def _capture_mss(hwnd):
    """mss 抓屏 + GetWindowRect 裁剪窗口区域（DPI 已修正）。能抓 MC GPU 渲染内容、窗口尺寸正确。"""
    if mss is None:
        return None
    try:
        rc = wintypes.RECT()
        _user32.GetWindowRect(hwnd, ctypes.byref(rc))
        sc = _dpi_scale(hwnd)
        w = int((rc.right - rc.left) * sc)
        h = int((rc.bottom - rc.top) * sc)
        if w < 60 or h < 60:
            return None
        with mss.mss() as sct:
            mon = sct.monitors[1]
            sw, sh = mon["width"], mon["height"]
            x0 = int(max(0, rc.left) * sc); y0 = int(max(0, rc.top) * sc)
            x1 = int(min(sw, rc.right) * sc); y1 = int(min(sh, rc.bottom) * sc)
            if x1 - x0 < 40 or y1 - y0 < 40:
                return None
            shot = np.array(sct.grab({"left": x0, "top": y0,
                                      "width": x1 - x0, "height": y1 - y0}))
        return shot[:, :, :3].copy()   # [B,G,R]
    except Exception:
        return None


def capture_client(hwnd):
    """抓取 MC 窗口区域画面，返回 (img, method)。
    mss 优先（能抓 GPU 内容、窗口尺寸正确）；PrintWindow 仅作备用（防遮挡，但对 MC OpenGL 尺寸不可靠）。
    注意 mss 抓的是屏幕合成画面，软件窗口压在游戏上会遮挡热栏——识别失败时请移开软件。"""
    if np is None or not hwnd:
        return None, ""
    if mss is not None:
        try:
            img = _capture_mss(hwnd)
            if img is not None:
                return img, "mss"
        except Exception:
            pass
    img = _capture_printwindow(hwnd)
    if img is not None and _img_valid(img):
        return img, "printwindow"
    return None, "mss"



def _whitebox_score(gray):
    """评估热栏条带内最显著闭合白框的分数(0~1)：选中格四边白框→高分；未选中格无白框→低分。"""
    if gray is None:
        return 0.0
    try:
        h, w = gray.shape[:2]
        if h < 4 or w < 9:
            return 0.0
        n = 9
        base_cell = int(w / n)
        if base_cell < 3:
            return 0.0
        edge = max(2, int(base_cell * 0.07))
        slide = max(1, int(base_cell * 0.12))
        best = -1.0
        for i in range(n):
            xc = i * base_cell
            x0 = xc - slide
            while x0 <= xc + slide:
                x1 = x0 + base_cell
                if 0 <= x0 and x1 <= w:
                    cell = gray[:, x0:x1]
                    sc = min(float(cell[0:edge, :].mean()), float(cell[-edge:, :].mean()),
                             float(cell[:, 0:edge].mean()), float(cell[:, -edge:].mean()))
                    if sc > best:
                        best = sc
                x0 += max(1, int(base_cell * 0.03))
        return best if best > 0 else 0.0
    except Exception:
        return 0.0


def auto_locate_hotbar(img):
    """在 MC 窗口画面内自动定位底部热栏。
    PrintWindow 抓的是游戏窗口自身内容（高分辨率屏画面可能很大），MC 热栏一定在窗口水平中央，
    因此热栏中心固定 = 画面宽/2，仅垂直扫描 y 定位热栏行（y 随 GUI 缩放/分辨率变化）。
    返回 (x, best_y, hotbar_w, hotbar_h)。"""
    if np is None or img is None:
        return None
    try:
        h, w = img.shape[:2]
        if h < 140 or w < 200:
            return None
        gray = np.dot(img[:, :, :3].astype(np.float64), [0.114, 0.587, 0.299])
        cell_w = max(8, int(w * 0.044))
        hotbar_w = cell_w * 9
        if hotbar_w < 60:
            return None
        hotbar_h = max(18, int(h * 0.085))
        x = max(0, w // 2 - int(4.5 * cell_w))
        y0 = int(h * 0.80)
        y1 = int(h * 0.985)
        step = max(1, int(h * 0.004))
        best_y = -1
        best_score = -1.0
        for y in range(y0, y1 + 1, step):
            if y + hotbar_h > h:
                continue
            roi = gray[y:y + hotbar_h, x:x + hotbar_w]
            sc = _whitebox_score(roi)
            if sc > best_score:
                best_score = sc
                best_y = y
        if best_y < 0:
            return None
        return (int(x), best_y, int(hotbar_w), hotbar_h)
    except Exception:
        return None


def detect_slot(roi):
    """roi 为热栏区域 BGR numpy，返回 (槽位1..9或0, 亮度分)。选中格高亮闭合边框显著。
    用"亮度"而非白色阈值——布吉岛/网易版选中格可能不是纯白，亮度检测适配任意高亮色。"""
    if np is None or roi is None:
        return (0, 0.0)
    try:
        h, w = roi.shape[:2]
        if h < 4 or w < 9:
            return (0, 0.0)
        gray = np.dot(roi[:, :, :3].astype(np.float64), [0.114, 0.587, 0.299])
        n = 9
        base_cell = int(w / n)
        if base_cell < 3:
            return (0, 0.0)
        edge = max(2, int(base_cell * 0.07))
        slide = max(1, int(base_cell * 0.12))
        scores = [-1.0] * n
        for i in range(n):
            xc = i * base_cell
            x0 = xc - slide
            while x0 <= xc + slide:
                x1 = x0 + base_cell
                if 0 <= x0 and x1 <= w:
                    cell = gray[:, x0:x1]
                    sc = min(float(cell[0:edge, :].mean()), float(cell[-edge:, :].mean()),
                             float(cell[:, 0:edge].mean()), float(cell[:, -edge:].mean()))
                    if sc > scores[i]:
                        scores[i] = sc
                x0 += max(1, int(base_cell * 0.03))
        mx = max(scores)
        idx = scores.index(mx)
        others = sorted(scores, reverse=True)
        second = others[1] if len(others) > 1 else 0.0
        # 画面中无足够亮的高亮框（热栏未找到/抓取错位）→ 返回0
        if mx < 70:
            return (0, 0.0)
        # 最好格与次好格差异不明显 → 疑似画面干扰，不误跳
        if mx - second < 12:
            return (0, 0.0)
        return (idx + 1, round(mx, 1))
    except Exception:
        return (0, 0.0)


def parse_region(s):
    try:
        parts = [int(p) for p in str(s).split(",")]
        if len(parts) == 4 and parts[2] > 8 and parts[3] > 4:
            return tuple(parts)
    except Exception:
        pass
    return None


def _run(get_cfg, state):
    if np is None or mss is None:
        try:
            with _LOCK:
                state.update({"slot": 0, "ts": time.time()})
        except Exception:
            pass
        return
    last_region = None
    while not _STOP.is_set():
        try:
            hwnd = find_mc_hwnd()
            if not hwnd:
                with _LOCK:
                    state.update({"slot": 0, "ts": time.time(), "hwnd": 0, "loc": ""})
            else:
                img, cap = capture_client(hwnd)
                if img is None:
                    with _LOCK:
                        state.update({"slot": 0, "ts": time.time(), "hwnd": hwnd, "loc": "", "cap": cap})
                else:
                    cfg = get_cfg() or {}
                    region = auto_locate_hotbar(img)
                    if region is None:
                        region = parse_region(cfg.get("slot_region", ""))
                    if region is not None:
                        last_region = region
                    if last_region is None:
                        with _LOCK:
                            state.update({"slot": 0, "ts": time.time(), "hwnd": hwnd, "loc": ""})
                    else:
                        x, y, rw, rh = last_region
                        roi = img[y:y + rh, x:x + rw]
                        slot, score = detect_slot(roi)
                        with _LOCK:
                            state.update({"slot": int(slot), "score": float(score),
                                          "ts": time.time(), "hwnd": hwnd,
                                          "img": "%dx%d" % (img.shape[1], img.shape[0]),
                                          "cap": cap,
                                          "loc": "%d,%d,%d,%d" % (x, y, rw, rh)})
        except Exception:
            try:
                with _LOCK:
                    state.update({"slot": 0, "ts": time.time()})
            except Exception:
                pass
        time.sleep(1.0)   # 每秒1次：抓屏+识别较重，高频会占用CPU拖慢连点线程；数字键/滚轮即时更新，识别仅每秒兜底


def start(get_cfg, state):
    global _THREAD, _STOP
    if _THREAD is not None and _THREAD.is_alive():
        return _THREAD
    _STOP.clear()
    _THREAD = threading.Thread(target=_run, args=(get_cfg, state), daemon=True)
    _THREAD.start()
    return _THREAD


def stop():
    _STOP.set()


def get_state():
    with _LOCK:
        return dict(_STATE)
