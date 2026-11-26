# -*- coding: utf-8 -*-
"""
Tzr布吉岛 瞄准辅助 - 识别线程模块（独立文件，不嵌 main.py 主体）
=================================================================
- 纯屏幕截图（mss）+ numpy 彩色标记识别 / OpenCV 模板匹配识别，把结果写入调用方提供的共享 dict。
- 独立守护线程运行；通过 start()/stop() 启停，不阻塞主线程、不创建独立进程，
  因此随主程序打成一个 exe 即可交付。
- 不读取/修改任何游戏文件与内存，纯屏幕观测。
"""
import os
import threading
import time

try:
    import mss
except Exception:
    mss = None
try:
    import numpy as np
except Exception:
    np = None
try:
    import cv2
except Exception:
    cv2 = None

global _STOP
_STOP = threading.Event()
_THREAD = None
_TEMPLATE_CACHE = {"path": None, "img": None, "ts": None}


def parse_color(h):
    try:
        h = str(h).lstrip("#")
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    except Exception:
        return (255, 0, 0)


def find_color_target(img, cfg):
    """按目标颜色找质心，返回 (found, dx, dy)。img 为 mss 返回的 BGRA numpy 数组。"""
    if np is None:
        return (False, 0, 0)
    try:
        tr, tg, tb = parse_color(cfg.get("color_hex", "#ff0000"))
        tol = max(1, int(cfg.get("color_tol", 60)))
        r = img[:, :, 2].astype(int)
        g = img[:, :, 1].astype(int)
        b = img[:, :, 0].astype(int)
        dist = np.abs(r - tr) + np.abs(g - tg) + np.abs(b - tb)
        mask = dist < tol * 3
        min_area = max(1, int(cfg.get("min_area", 30)))
        if int(mask.sum()) < min_area:
            return (False, 0, 0)
        ys, xs = np.nonzero(mask)
        cx = int(xs.mean())
        cy = int(ys.mean())
        h, w = mask.shape
        return (True, cx - w // 2, cy - h // 2)
    except Exception:
        return (False, 0, 0)


def _load_template(path):
    """按路径+修改时间缓存模板图，避免每帧重新读盘。"""
    if cv2 is None or not path:
        return None
    try:
        if not os.path.exists(path):
            return None
        mt = os.path.getmtime(path)
        if _TEMPLATE_CACHE["path"] == path and _TEMPLATE_CACHE["ts"] == mt:
            return _TEMPLATE_CACHE["img"]
        img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
        if img is None or img.shape[0] < 4 or img.shape[1] < 4:
            return None
        _TEMPLATE_CACHE.update({"path": path, "img": img, "ts": mt})
        return img
    except Exception:
        return None


def find_template_target(img, cfg):
    """多尺度模板匹配找目标，返回 (found, dx, dy)。模板须为目标特写小图（如玩家身体/头）。"""
    if cv2 is None:
        return (False, 0, 0)
    try:
        tpl = _load_template(cfg.get("template_path", ""))
        if tpl is None:
            return (False, 0, 0)
        if float(tpl.std()) < 15:
            return (False, 0, 0)
        gray = cv2.cvtColor(img[:, :, :3], cv2.COLOR_BGR2GRAY)
        if gray.shape[0] < 8 or gray.shape[1] < 8:
            return (False, 0, 0)
        smin = float(cfg.get("tmpl_scale_min", 0.7))
        smax = float(cfg.get("tmpl_scale_max", 1.3))
        thresh = float(cfg.get("tmpl_thresh", 0.72))
        tw0, th0 = tpl.shape[1], tpl.shape[0]
        best_score = -1.0
        best_loc = None
        best_w = best_h = 0
        n = 3
        for i in range(n):
            sc = smin + (smax - smin) * i / max(1, n - 1)
            tw = max(6, int(tw0 * sc))
            th = max(6, int(th0 * sc))
            if tw > gray.shape[1] or th > gray.shape[0]:
                continue
            rt = cv2.resize(tpl, (tw, th))
            res = cv2.matchTemplate(gray, rt, cv2.TM_CCOEFF_NORMED)
            mn, mx, mnl, mxl = cv2.minMaxLoc(res)
            if mx > best_score:
                best_score = float(mx)
                best_loc = mxl
                best_w = tw
                best_h = th
        if best_score < thresh or best_loc is None:
            return (False, 0, 0)
        cx = best_loc[0] + best_w // 2
        cy = best_loc[1] + best_h // 2
        h, w = gray.shape
        return (True, cx - w // 2, cy - h // 2)
    except Exception:
        return (False, 0, 0)


def _run(get_cfg, shared):
    if mss is None or np is None:
        try:
            shared.update({"target_found": False, "dx": 0, "dy": 0, "ts": time.time()})
        except Exception:
            pass
        return
    try:
        with mss.mss() as sct:
            mon = sct.monitors[1]
            w = mon["width"]
            h = mon["height"]
            while not _STOP.is_set():
                try:
                    cfg = get_cfg() or {}
                    mode = cfg.get("mode", "color")
                    default_frac = 0.8 if mode == "template" else 0.5
                    frac = max(0.2, min(0.9, float(cfg.get("center_frac", default_frac))))
                    bw = int(w * frac)
                    bh = int(h * frac)
                    x0 = (w - bw) // 2
                    y0 = (h - bh) // 2
                    shot = np.array(sct.grab({"left": x0, "top": y0, "width": bw, "height": bh}))
                    if mode == "template":
                        found, dx, dy = find_template_target(shot, cfg)
                    else:
                        found, dx, dy = find_color_target(shot, cfg)
                    dz = max(0, int(cfg.get("deadzone", 8)))
                    if found and abs(dx) < dz and abs(dy) < dz:
                        found, dx, dy = (False, 0, 0)
                    shared.update({"target_found": bool(found), "dx": int(dx),
                                   "dy": int(dy), "ts": time.time()})
                except Exception:
                    try:
                        shared.update({"target_found": False, "dx": 0, "dy": 0, "ts": time.time()})
                    except Exception:
                        pass
                time.sleep(0.02)
    except Exception:
        try:
            shared.update({"target_found": False, "dx": 0, "dy": 0, "ts": time.time()})
        except Exception:
            pass


def start(get_cfg, shared):
    """启动识别线程。get_cfg 为返回配置 dict 的回调，shared 为写入结果的共享 dict。"""
    global _THREAD
    if _THREAD is not None and _THREAD.is_alive():
        return _THREAD
    _STOP.clear()
    _THREAD = threading.Thread(target=_run, args=(get_cfg, shared), daemon=True)
    _THREAD.start()
    return _THREAD


def stop():
    """请求停止识别线程（不 join，避免阻塞退出）。"""
    _STOP.set()