# -*- coding: utf-8 -*-
"""
Tzr布吉岛3.2  —— 连点器(左/右) + 鱼竿(宏) + 转圈 + 诗情画意 + 自动搭路 + 瞄准辅助 + 自定义宏 配置工具
- 左键连点 / 右键连点：各自独立的启动键与点击间隔，开关式运行
- 鱼竿(宏)：可编辑的"按键 + 延迟"动作序列，可循环，开关式启动/停止
- 转圈：独立线程高频移动鼠标，视角瞬间高速水平旋转（可同时上下摇摆），开关式启动/停止
- 诗情画意：四模式——固定序列 / 随机诗句 / 嘴臭(金句随机不重复) / 自定义(按行随机)；T、@、空格 + 内容 + 回车，每轮间隔可调，本轮跑完再停
- 自动搭路(测试)：半自动搭路——把鼠标准星钉到屏幕中心(自动适配常见分辨率)，背对空处按住S后退 + 交替按A/D微调方向 + 右键放方块，开关式启动/停止
- 瞄准辅助(测试)：纯屏幕图像识别（aim_detector.py）——彩色标记找质心 / OpenCV 多尺度模板匹配，
  识别结果交给平滑跟随算法移动鼠标；识别跑在独立守护线程里，不读不写游戏文件与内存
- 6 个独立热键 + 瞄准键：左键连点 / 右键连点 / 鱼竿 / 转圈 / 诗情画意 / 自动搭路 / 瞄准辅助，
  支持绑定 鼠标左键/右键/中键/侧键(X1,X2)/键盘任意键
- 紧急停止键 F9：任何时候按下，强制停止全部功能（在独立监听线程中直接执行，低配电脑也不失灵）
- 强制退出键 F10：任何时候按下，自动释放模拟键并直接关闭软件（与游戏不冲突）
- 输入全部使用 Windows 原生(ctypes)：GetAsyncKeyState 独立线程轮询监听 + mouse_event/keybd_event 模拟，
  不装钩子、不依赖界面消息循环，游戏全屏独占时按键启停依然及时；建议以管理员身份运行。
"""
import time
import sys
import random
import os
import ctypes
import collections
import math
import wave, struct
import tkinter as tk
import tkinter.messagebox
from ctypes import wintypes
from tkinter import ttk

# 打包成单文件 exe 时，Tcl/Tk 的库目录必须指到 _MEIPASS 里，否则界面起不来
if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    _tk_base = os.path.abspath(sys._MEIPASS).replace(chr(92), "/")
    os.environ["TCL_LIBRARY"] = _tk_base + "/_tcl_data"
    os.environ["TK_LIBRARY"] = _tk_base + "/_tk_data"

import mouse_native
import aim_detector
try:
    from pynput.mouse import Listener as _P_MouseListener, Button as _P_MouseButton
except Exception:
    _P_MouseListener = None
    _P_MouseButton = None

# ---------------------------------------------------------------- 作者信息
# 开源发布时如需完全匿名，把下面三个值改成空字符串即可：
#   标题栏 QQ / QQ群、默认群宣文案、关于页的作者信息会一起变空，不用再翻别处。
AUTHOR_NAME    = "Jerho"
AUTHOR_QQ      = "3820179014"
AUTHOR_QQGROUP = "656511939"

# 出厂默认配置：作者当前设置好的整套参数，别人下载后首次打开即为这套默认
DEFAULT_CFG_JSON = (r'{"cps_left": "20.0", "cps_right": "50.0", "cpsmin_left": "17", "cpsmin_right": "40", "waveon_left": true, "waveon_right": true, "spin_speed": "15", "spin_amp": "15", "bridge_mode": "auto", "bridge_right": "13", "bridge_a": "55", "bridge_d": "55", "bridge_s": "100", "bridge_switch": "25", "bridge_right_cps": "50", "squat_shift": "80", "squat_switch": "10", "poem_gap": "2.3", "poem_mode": "custom", "poem_custom": "一起玩游戏QQ群@QQG@，群内有小南梁， 群内AC+鱼竿+诗情画意+转圈\n连麦起床q群@QQG@ | 起床战争 | | 群内AC+鱼竿+诗情画意+转圈 | | 群里有小南梁 | 无限大运车", "poem_custom_seq": false, "rod_std_ms": "50", "rod_loops": "0", "rod_color": "红", "rod_actions": [{"key": "左键", "delay": "10"}, {"key": "8", "delay": "1"}, {"key": "右键", "delay": "150"}, {"key": "1", "delay": "1"}], "display_left": "左键连点", "display_right": "右键连点", "display_rod": "鱼竿（宏）", "display_spin": "转圈", "display_poem": "诗情画意", "display_bridge": "自动搭路（测试中）", "display_pearl": "末影珍珠", "hk_left": null, "hk_right": null, "hk_rod": null, "hk_spin": null, "hk_poem": null, "hk_bridge": null, "hk_pearl": null, "pearl_key": "7", "egg_key": "7", "fire_key": "6", "firepearl_fire_key": "6", "firepearl_pearl_key": "7", "firepearl_gap": "120", "eggfire_egg_key": "7", "eggfire_fire_key": "6", "eggfire_gap": "60", "fx_hk_on": "1", "fx_log_on": "1", "fx_kill": "1", "fx_bed": "1", "fx_final": "1", "fx_log_path": "", "fx_kill_kw": "击杀,kill,slain,death,被击杀,击杀了", "fx_bed_kw": "床,bed,destroyed,摧毁,拆", "fx_final_kw": "最终击杀,决赛击杀,final,比赛结束", "fx_win": "1", "fx_win_screen": "1", "fx_win_kw": "victory,win,won,胜利,你赢,你赢了,赢得了,获胜,game over,win the game,you won", "fx_dur": "3", "macros": [{"id": 1, "name": "自定义宏1", "rows": [{"key": "左键", "delay": "10"}, {"key": "左键", "delay": "10"}, {"key": "右键", "delay": "150"}], "loops": "0", "use_std": false, "std_ms": "50", "hotkey": null}, {"id": 2, "name": "自定义宏2", "rows": [{"key": "左键", "delay": "10"}, {"key": "左键", "delay": "10"}, {"key": "右键", "delay": "150"}], "loops": "0", "use_std": false, "std_ms": "50", "hotkey": "k:R"}], "scripts": []}').replace("@QQG@", AUTHOR_QQGROUP)

APP_NAME = "Tzr布吉岛3.2"
EMERGENCY_STOP = "k:F9"   # 固定紧急停止键（监听线程直接停止，不依赖界面线程）
EMERGENCY_QUIT = "k:F10"  # 固定强制退出键（MC 无默认绑定，不冲突）
EMERGENCY_LOCK = "k:F12"  # 一键禁用/恢复全部功能快捷键（游戏内外打字防误触）
STATUS_BG = "#010101"     # 右上角状态面板透明背景色（transparentcolor 点击穿透，不挡游戏操作）


def resource_path(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


# ---------------------------------------------------------------- 系统占用采样（CPU/内存，纯 ctypes）
class _FILETIME(ctypes.Structure):
    _fields_ = [("dwLowDateTime", wintypes.DWORD), ("dwHighDateTime", wintypes.DWORD)]


class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD),
        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


_kernel32 = ctypes.windll.kernel32
try:
    _winmm = ctypes.windll.winmm
    _winmm.timeBeginPeriod(1)
except Exception:
    pass


def _ft_int(ft):
    return (ft.dwHighDateTime << 32) | ft.dwLowDateTime


def sample_system():
    """返回 (idle, kernel, user, 内存占用%)。CPU 占用需相邻两次采样求差。"""
    idle, kern, user = _FILETIME(), _FILETIME(), _FILETIME()
    _kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kern), ctypes.byref(user))
    mem = _MEMORYSTATUSEX()
    mem.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
    _kernel32.GlobalMemoryStatusEx(ctypes.byref(mem))
    return _ft_int(idle), _ft_int(kern), _ft_int(user), int(mem.dwMemoryLoad)


def cpu_pct(prev, cur):
    """由两次 sample_system 结果算系统 CPU 占用%；首次无基线返回 None。"""
    if prev is None:
        return None
    di = cur[0] - prev[0]
    dk = cur[1] - prev[1]
    du = cur[2] - prev[2]
    total = dk + du
    if total <= 0:
        return None
    busy = total - di            # kernel 段已包含 idle
    return max(0.0, min(100.0, busy * 100.0 / total))

# ---------------------------------------------------------------- 主题（精致浅色 · 莫兰迪低饱和）
BG      = "#f5f5f7"   # 浅中性灰背景
PANEL   = "#ffffff"   # 白卡片
FIELD   = "#ffffff"   # 字段底：统一白，去除文字下方的灰底阴影（干净简约）
FG      = "#1f1f1f"   # 近黑主文字
SUB     = "#6b6b6b"   # 次级文字
DIM     = "#9e9e9e"   # 弱文字
ACCENT  = "#4f6ef7"   # 单一主色：蓝
ACCENT2 = "#3d5ae0"   # 蓝深（悬停/按下）
RED     = "#e53935"   # 红（删除/警告）
GREEN   = "#43a047"   # 绿（成功）
BORDER  = "#ececec"   # 极浅边框
BTN_BG  = "#f0f0f2"   # 次级按钮底
BTN_HVR = "#e6e6ea"   # 次级按钮悬停
SEL_BG  = "#eef1ff"   # 选中底（浅蓝）
RED_BG  = "#fdecec"   # 删除按钮悬停浅红

# 全局等比缩放系数（窗口/文字/控件一起缩小）：1.0=原始，越小越小
ZOOM = 0.96


# ---------------------------------------------------------------- 圆角 UI 控件（简约风）
class RoundedCard(tk.Canvas):
    """圆角白卡片：画圆角矩形背景 + 内部内容区（.body）。
    用法与 Frame 一致：pack/grid 它，子控件 pack/grid 进 .body。"""
    def __init__(self, master, radius=16, fill="#ffffff", padx=12, pady=11,
                 bg=None, outline=None, auto_h=True, **kw):
        radius = int(radius * ZOOM); padx = int(padx * ZOOM); pady = int(pady * ZOOM)
        card_bg = bg if bg else PANEL
        super().__init__(master, bg=card_bg, highlightthickness=0, bd=0,
                         width=kw.pop("width", 0), height=kw.pop("height", 0))
        self.radius = radius
        self.fill = fill
        self.outline = outline if outline is not None else "#e0e0e5"
        self.auto_h = auto_h
        self.padx = padx
        self.pady = pady
        self._fixed_h = kw.pop("fixed_h", None)
        self.body = tk.Frame(self, bg=fill)
        self._win = self.create_window(padx, pady, window=self.body, anchor="nw")
        self._pending = False
        self.body.bind("<Configure>", self._on_body)
        self.bind("<Configure>", self._on_canvas)
        # 兜底：映射后/延迟一拍再排一次，覆盖页面切换、动态 pack 等场景
        self.bind("<Map>", lambda e: self._schedule())

    def _on_canvas(self, e=None):
        self._schedule()

    def _on_body(self, e=None):
        # body 内容变化（增减子控件、文本换行）都会触发；统一在 idle 时重排
        self._schedule()

    def _schedule(self):
        if getattr(self, "_pending", False):
            return
        self._pending = True
        try:
            self.after_idle(self._relayout)
        except Exception:
            self._pending = False

    def _relayout(self):
        self._pending = False
        w = self.winfo_width()
        if w < 2:
            return
        bw = max(w - self.padx * 2, 10)
        try:
            if self._fixed_h is not None:
                self.itemconfig(self._win, width=bw, height=self._fixed_h)
                ch = self._fixed_h + self.pady * 2
            else:
                # 只设宽度；高度显式同步为 body 的“最新请求高度”，保证动态内容/切页后正确
                rh = self.body.winfo_reqheight()
                bh = max(rh, 10) if self.auto_h else max(self.winfo_height() - self.pady * 2, 10)
                self.itemconfig(self._win, width=bw, height=bh)
                ch = rh + self.pady * 2 if self.auto_h else self.winfo_height()
        except Exception:
            return
        if self.auto_h and self._fixed_h is None and ch > 2 and abs(ch - self.winfo_height()) > 1:
            self.configure(height=ch)
            # 高度改变会再次触发 <Configure> → 再排一次后重画
            self._schedule()
        self._paint()

    def _paint(self):
        w, h = self.winfo_width(), self.winfo_height()
        if w < 2 or h < 2:
            return
        # 整体内缩 1px 绘制，避免底边/右边描边画在 Canvas 边界外被裁掉
        self.delete("bg")
        g = 1
        x0, y0, x1, y1 = g, g, w - 1 - g, h - 1 - g
        r = max(6, min(self.radius, (x1 - x0) // 2, (y1 - y0) // 2))
        f = self.fill
        self.create_rectangle(x0 + r, y0, x1 - r, y1, fill=f, outline=f, tags="bg")
        self.create_rectangle(x0, y0 + r, x1, y1 - r, fill=f, outline=f, tags="bg")
        self.create_arc(x0, y0, x0 + 2 * r, y0 + 2 * r, start=90, extent=90, fill=f, outline=f, tags="bg")
        self.create_arc(x1 - 2 * r, y0, x1, y0 + 2 * r, start=0, extent=90, fill=f, outline=f, tags="bg")
        self.create_arc(x1 - 2 * r, y1 - 2 * r, x1, y1, start=270, extent=90, fill=f, outline=f, tags="bg")
        self.create_arc(x0, y1 - 2 * r, x0 + 2 * r, y1, start=180, extent=90, fill=f, outline=f, tags="bg")
        self.tag_lower("bg")
        oc = self.outline
        if oc:
            wd = 1
            self.create_line(x0 + r, y0, x1 - r, y0, fill=oc, width=wd, tags="bg")
            self.create_line(x0 + r, y1, x1 - r, y1, fill=oc, width=wd, tags="bg")
            self.create_line(x0, y0 + r, x0, y1 - r, fill=oc, width=wd, tags="bg")
            self.create_line(x1, y0 + r, x1, y1 - r, fill=oc, width=wd, tags="bg")
            self.create_arc(x0, y0, x0 + 2 * r, y0 + 2 * r, start=90, extent=90, style="arc",
                            outline=oc, width=wd, tags="bg")
            self.create_arc(x1 - 2 * r, y0, x1, y0 + 2 * r, start=0, extent=90, style="arc",
                            outline=oc, width=wd, tags="bg")
            self.create_arc(x1 - 2 * r, y1 - 2 * r, x1, y1, start=270, extent=90, style="arc",
                            outline=oc, width=wd, tags="bg")
            self.create_arc(x0, y1 - 2 * r, x0 + 2 * r, y1, start=180, extent=90, style="arc",
                            outline=oc, width=wd, tags="bg")
            self.tag_lower("bg")

    def pack(self, *a, **k):
        """子控件 pack 进 .body 即可；对外 pack 用于把卡片放外层。"""
        tk.Canvas.pack(self, *a, **k)

    def grid(self, *a, **k):
        tk.Canvas.grid(self, *a, **k)

    def grid_forget(self):
        tk.Canvas.grid_forget(self)

    def pack_forget(self):
        tk.Canvas.pack_forget(self)


def card_panel(master, padx=12, py=(10, 10), radius=14, inner_padx=11, inner_pady=9, expand=False):
    """创建圆角白卡片并返回其内部 body（用法同 Frame，子控件 pack 进返回值即可）。
    外层 Canvas 已自动 pack(fill=x)。body 的 pack/pack_forget/grid 已委托给外层卡片，
    因此可像普通 Frame 一样 pack_forget/重 pack（含 before/after 其它圆角卡片）。"""
    box = RoundedCard(master, radius=radius, fill="#ffffff",
                      padx=inner_padx, pady=inner_pady, auto_h=not expand,
                      bg=master.cget("bg") if hasattr(master, "cget") else PANEL)
    body = box.body
    body.card_box = box

    def _conv(k):
        for _key in ("before", "after"):
            if _key in k and hasattr(k[_key], "card_box"):
                k[_key] = k[_key].card_box

    def _pack(*a, **k):
        _conv(k)
        return tk.Canvas.pack(box, *a, **k)

    def _pforget(*a, **k):
        return tk.Canvas.pack_forget(box, *a, **k)

    def _grid(*a, **k):
        _conv(k)
        return tk.Canvas.grid(box, *a, **k)

    def _gforget(*a, **k):
        return tk.Canvas.grid_forget(box, *a, **k)

    body.pack = _pack
    body.pack_forget = _pforget
    body.grid = _grid
    body.grid_forget = _gforget
    box.pack(fill="both" if expand else "x", padx=padx, pady=py,
             expand=expand)
    return body


def _round_rect_pts(x1, y1, x2, y2, r):
    return [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
            x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]


def rounded_button(parent, text, command, accent=False, danger=False,
                   radius=10, padx=11, pady=2, font=None, width=None):
    """圆角按钮：Canvas 画圆角 + 文字。返回 (canvas, 更新函数)。"""
    base = ACCENT if accent else (RED if danger else BTN_BG)
    hover = ACCENT2 if accent else (RED_BG if danger else BTN_HVR)
    fg = "white" if (accent or danger) else SUB
    font = font or ("Microsoft YaHei", 15)
    try:
        _pbg = parent.cget("bg")
    except Exception:
        _pbg = BG
    cv = tk.Canvas(parent, bg=_pbg, highlightthickness=0, bd=0)
    # 估算文字宽高
    tmp = tk.Label(parent, text=text, font=font)
    tw = tmp.winfo_reqwidth()
    th = tmp.winfo_reqheight()
    tmp.destroy()
    cw = width if width else max(max(tw, 40) + padx * 2, 52)
    ch = max(th, 18) + pady * 2
    cv.configure(width=cw, height=ch)
    r = radius
    cur = {"bg": base, "fg": fg}
    def draw(bg, fgcol):
        cur["bg"], cur["fg"] = bg, fgcol
        cv.delete("all")
        _draw_round_bg(cv, cw, ch, max(3, min(r, cw // 2, ch // 2)), bg)
        cv.create_text(cw / 2, ch / 2, text=text, fill=fgcol, font=font)
    draw(base, fg)
    # 尺寸变化（grid 拉伸）时按当前状态重绘，圆角始终贴合
    def on_configure(e):
        nonlocal cw, ch
        cw, ch = e.width, e.height
        draw(cur["bg"], cur["fg"])
    cv.bind("<Configure>", on_configure)
    cv.bind("<Button-1>", lambda e: command())
    cv.bind("<Enter>", lambda e: draw(hover, cur["fg"]))
    cv.bind("<Leave>", lambda e: draw(base, cur["fg"]))
    def set_text(t):
        nonlocal text
        text = t
        draw(base, cur["fg"])
    cv.set_text = set_text
    def config(**kw):
        nonlocal text
        if "text" in kw:
            text = kw["text"]
            draw(base, cur["fg"])
        if "fg" in kw:
            cur["fg"] = kw["fg"]
            draw(cur["bg"], cur["fg"])
        if "state" in kw and kw["state"] == "disabled":
            cv.unbind("<Button-1>")
            draw(BTN_BG, DIM)
        elif "state" in kw and kw["state"] == "normal":
            cv.bind("<Button-1>", lambda e: command())
            cur["bg"], cur["fg"] = base, fg
            draw(base, fg)
    cv.config = config
    # 注意：不覆盖原生 configure，保留 Canvas 正常布局能力
    return cv

def make_marquee(parent, text, color=None, bg=None, height=46):
    """横向跑马灯：文字从右往左循环滚动，宽度不足时静止显示。"""
    from tkinter.font import Font
    color = color or RED
    bg = bg or PANEL
    f = ("Microsoft YaHei", 16)
    fnt = Font(family="Microsoft YaHei", size=13)
    pad = "　　　　　　"
    full = text + pad
    tw = fnt.measure(full)
    cv = tk.Canvas(parent, height=height, bg=bg, highlightthickness=0, bd=0)
    st = {"x": 0}

    def tick():
        w = cv.winfo_width()
        if w > 1:
            cv.delete("all")
            if tw <= w - 4:
                cv.create_text(2, height / 2, text=text, anchor="w", fill=color, font=f)
            else:
                st["x"] -= 1
                if st["x"] < -tw:
                    st["x"] = w
                cv.create_text(st["x"], height / 2, text=full, anchor="w", fill=color, font=f)
        cv.after(30, tick)

    cv.after(120, tick)
    return cv



def style_entry(entry, radius=8):
    """输入框：无边框白底、聚焦时高亮蓝边（微弱）。"""
    entry.configure(bg="#ffffff", fg=FG, relief="flat",
                    highlightthickness=1, highlightbackground=BORDER,
                    highlightcolor=ACCENT, insertbackground=FG)
    entry.bind("<FocusIn>", lambda e: entry.configure(highlightbackground=ACCENT,
                                                      highlightthickness=1))
    entry.bind("<FocusOut>", lambda e: entry.configure(highlightbackground=BORDER,
                                                       highlightthickness=1))
    return entry


def style_spinbox(spin, radius=8):
    spin.configure(bg="#ffffff", fg=FG, relief="flat",
                   highlightthickness=1, highlightbackground=BORDER,
                   highlightcolor=ACCENT, insertbackground=FG,
                   buttonbackground="#ffffff")
    spin.bind("<FocusIn>", lambda e: spin.configure(highlightbackground=ACCENT))
    spin.bind("<FocusOut>", lambda e: spin.configure(highlightbackground=BORDER))
    return spin


def _draw_round_bg(cv, w, h, r, fill, outline=None):
    """用矩形+四角圆弧画圆角背景，任何 tk 版本都可靠渲染。返回 None。"""
    out = outline if outline else fill
    cv.create_rectangle(r, 0, w - r, h, fill=fill, outline=out, tags="bg")
    cv.create_rectangle(0, r, w, h - r, fill=fill, outline=out, tags="bg")
    cv.create_arc(0, 0, 2 * r, 2 * r, start=90, extent=90, fill=fill, outline=out, tags="bg")
    cv.create_arc(w - 2 * r, 0, w, 2 * r, start=0, extent=90, fill=fill, outline=out, tags="bg")
    cv.create_arc(w - 2 * r, h - 2 * r, w, h, start=270, extent=90, fill=fill, outline=out, tags="bg")
    cv.create_arc(0, h - 2 * r, 2 * r, h, start=180, extent=90, fill=fill, outline=out, tags="bg")
    cv.tag_lower("bg")


def rounded_spinbox(parent, width=8, font=None, **spin_kw):
    """圆角输入框：Canvas 画圆角白底（rectangle+arc）+ 无箭头 Entry，任何 tk 版本都渲染为干净圆角矩形。
    返回 (容器, entry)；entry 兼容 get/insert/delete/set，textvariable 直接生效。"""
    font = font or ("Microsoft YaHei", 18)
    radius = 8
    h = 38
    w = width * 12 + 30
    try:
        _pbg = parent.cget("bg")
    except Exception:
        _pbg = BG
    box = tk.Canvas(parent, bg=_pbg, highlightthickness=0, bd=0,
                    width=w, height=h)
    # 去掉 Spinbox 专用参数（本实现用 Entry，无需箭头步进）
    for _k in ("from_", "to", "increment", "buttonbackground", "format",
               "values", "repeatdelay", "repeatinterval", "wrap"):
        spin_kw.pop(_k, None)
    entry = tk.Entry(box, font=font, relief="flat", bd=0,
                     bg="#ffffff", fg=FG, insertbackground=FG,
                     highlightthickness=0, justify="center",
                     width=width, **spin_kw)
    # Entry 内缩，四角让给圆角背景
    entry.place(x=radius + 1, y=1, width=w - 2 * radius - 2, height=h - 2)

    def _redraw():
        box.delete("bg")
        _draw_round_bg(box, w, h, radius, "#ffffff", "#d3d4d9")

    box.bind("<Configure>", lambda e: _redraw())
    _redraw()
    def _on_focus(_):
        box.delete("bg")
        _draw_round_bg(box, w, h, radius, "#ffffff", ACCENT)
    def _on_blur(_):
        _redraw()
    entry.bind("<FocusIn>", _on_focus)
    entry.bind("<FocusOut>", _on_blur)
    # Entry 兼容 set()
    if not hasattr(entry, "set"):
        def _set(v):
            entry.delete(0, "end")
            entry.insert(0, v)
        entry.set = _set
    box.spin = entry
    return box, entry


KEY_CHOICES = [

    "左键", "右键", "中键", "前侧键(X1)", "后侧键(X2)",
    "Space", "Enter", "Tab", "Esc", "Backspace", "Delete",
    "Shift", "Ctrl", "Alt",
    "A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M",
    "N", "O", "P", "Q", "R", "S", "T", "U", "V", "W", "X", "Y", "Z",
    "0", "1", "2", "3", "4", "5", "6", "7", "8", "9",
    "F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9", "F10", "F11", "F12",
]

_MOUSE_NAMES = {
    "左键": "left", "右键": "right", "中键": "middle",
    "前侧键(X1)": "x1", "后侧键(X2)": "x2",
}

COLOR_CHOICES = ["红", "蓝", "绿", "黄", "紫", "黑"]
COLOR_MAP = {"红": "#e11d48", "蓝": "#3b82f6", "绿": "#10b981",
             "黄": "#f59e0b", "紫": "#8b5cf6", "黑": "#111827"}

FUNCS = {
    "left":  {"title": "左键", "button": "left"},
    "right": {"title": "右键", "button": "right"},
    "rod":   {"title": "鱼竿", "button": None},
    "spin":  {"title": "转圈", "button": None},
    "poem":  {"title": "诗情画意", "button": None},
    "bridge": {"title": "自动搭路（测试中）", "button": None},
    "pearl":  {"title": "末影珍珠", "button": None},
    "egg":    {"title": "搭路蛋", "button": None},
    "fire":   {"title": "烈焰弹", "button": None},
    "firepearl": {"title": "烈焰弹+珍珠", "button": None},
    "eggfire": {"title": "搭桥蛋+烈焰弹", "button": None},
}

# 诗情画意：一轮固定按键序列（T、@、两个空格、6、4，最后回车），循环执行
POEM_SEQ = ["T", "@", "Space", "Space", "6", "4", "Enter"]
POEM_KEY_GAP = 120   # 每个键之间的间隔(毫秒)，模拟人手输入避免游戏丢键

POEM_MODE_FIXED = "fixed"      # 模式一：固定序列 T @ 空格 空格 6 4 回车
POEM_MODE_RANDOM = "random"    # 模式二：T @ 空格 + 随机诗句 + 回车
POEM_MODE_INSULT = "insult"    # 模式三：T @ 空格 + 嘴臭金句（随机不重复）+ 回车
POEM_MODE_CUSTOM = "custom"    # 模式四：T @ 空格 + 自定义内容随机 + 回车
POEM_MODE_QJC = "qjc"          # 模式五：T @ 空格 + 齐静春语句（按顺序，断点续传）+ 回车
POEM_MODE_DAX = "dax"          # 模式六：T @ 空格 + 大爱仙尊语句（按顺序，断点续传）+ 回车
POEM_SEQ_RANDOM = ["T", "@", "Space", "%%POEM%%", "Enter"]
POEM_SEQ_INSULT = ["T", "@", "Space", "%%INSULT%%", "Enter"]
POEM_SEQ_CUSTOM = ["T", "@", "Space", "%%CUSTOM%%", "Enter"]
POEM_SEQ_QJC = ["T", "@", "Space", "%%QJC%%", "Enter"]
POEM_SEQ_DAX = ["T", "@", "Space", "%%DAX%%", "Enter"]

_POEMS_FALLBACK = [
    "山有木兮木有枝，心悦君兮君不知。",
    "青青子衿，悠悠我心。",
    "但愿人长久，千里共婵娟。",
    "海内存知己，天涯若比邻。",
    "会当凌绝顶，一览众山小。",
]
_INSULTS_FALLBACK = [
    "你蹲家三分钟，中间全被占完了。",
    "搭桥搭得歪歪扭扭，像在画曲线。",
    "这就是起床战争的宿命吗。",
    "手速跟不上，就别怪别人快。",
    "这波操作我愿称之为送。",
]
# 自定义模式未填写内容时的默认群宣文案（两行）
CUSTOM_FALLBACK = [
    "一起玩游戏QQ群" + AUTHOR_QQGROUP + "，群内有小南梁， 群内AC+鱼竿+诗情画意+转圈",
    "连麦起床q群" + AUTHOR_QQGROUP + " | 起床战争 | | 群内AC+鱼竿+诗情画意+转圈 | | 群里有小南梁 | 无限大运车",
]


def load_insults():
    """从 exe 内置资源或同目录读取嘴臭金句清单；失败时返回兜底列表。"""
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.abspath(__file__))
    try:
        with open(os.path.join(base, "起床战争阴阳金句100条_长句版_无序号.txt"), encoding="utf-8") as f:
            lines = [ln.strip() for ln in f if ln.strip()]
        return lines or list(_INSULTS_FALLBACK)
    except Exception:
        return list(_INSULTS_FALLBACK)


INSULTS = load_insults()


def load_poems():
    """从 exe 内置资源或同目录读取诗句清单；失败时返回兜底列表。"""
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.abspath(__file__))
    try:
        with open(os.path.join(base, "诗句清单.txt"), encoding="utf-8") as f:
            lines = [ln.strip() for ln in f if ln.strip()]
        return lines or list(_POEMS_FALLBACK)
    except Exception:
        return list(_POEMS_FALLBACK)


POEMS = load_poems()


def load_qjc():
    """读取齐静春语句清单（按顺序，断点续传）；失败返回空列表。"""
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.abspath(__file__))
    try:
        with open(os.path.join(base, "齐静春.txt"), encoding="utf-8") as f:
            return [ln.strip() for ln in f if ln.strip()]
    except Exception:
        return []


def load_dax():
    """读取大爱仙尊语句清单（按顺序，断点续传）；失败返回空列表。"""
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.abspath(__file__))
    try:
        with open(os.path.join(base, "大爱仙尊.txt"), encoding="utf-8") as f:
            return [ln.strip() for ln in f if ln.strip()]
    except Exception:
        return []


QJC = load_qjc()
DAX = load_dax()

_MOUSE_DISP = {"m:left": "左键", "m:right": "右键", "m:middle": "中键",
               "m:x1": "前侧键(X1)", "m:x2": "后侧键(X2)"}
_KB_DISP = {"k:SPACE": "空格", "k:ENTER": "回车", "k:TAB": "Tab", "k:ESC": "Esc",
            "k:SHIFT": "Shift", "k:CTRL": "Ctrl", "k:ALT": "Alt",
            "k:BACKSPACE": "退格", "k:DELETE": "Delete",
            "k:UP": "↑", "k:DOWN": "↓", "k:LEFT": "←", "k:RIGHT": "→",
            "k:HOME": "Home", "k:END": "End", "k:PAGE_UP": "PgUp", "k:PAGE_DOWN": "PgDn"}


def _bind_scroll_recursive(widget, content_ref, visited=None):
    """递归给 widget 及其所有子控件绑定滚轮：统一滚动整页 content。
    这样鼠标停在卡片内任何控件（含 Combobox/Entry/Frame）上滚轮都能滚动页面，
    彻底绕开子控件对滚轮事件的拦截。"""
    if visited is None:
        visited = set()
    try:
        if widget._w in visited:
            return
        visited.add(widget._w)
    except Exception:
        return
    def _h(e, c=content_ref):
        try:
            c.yview_scroll(-1 if e.delta > 0 else 1, "units")
        except Exception:
            pass
        return ""   # 不 break：让事件继续传播到全局绑定，保证滚动
    try:
        widget.bind("<MouseWheel>", _h)
    except Exception:
        pass
    for child in widget.winfo_children():
        _bind_scroll_recursive(child, content_ref, visited)


def resolve_action(name):
    """键名称 -> (kind, target)；鼠标 target 为名字符串，键盘 target 为 VK 码。"""
    name = (name or "").strip()
    if name in _MOUSE_NAMES:
        return ("mouse", _MOUSE_NAMES[name])
    if name == "@":
        # @ 在键盘上是 Shift+2 组合键，交给 key_type_char 按真实组合输入
        return ("char", "@")
    # 键盘键名对大小写不敏感：兼容 "SHIFT"/"shift"/"Shift"、数字/F 键等
    vk = mouse_native.NAME_TO_VK.get(name)
    if vk is None:
        vk = mouse_native.NAME_TO_VK.get(name.upper())
    if vk is None:
        vk = mouse_native.NAME_TO_VK.get(name.lower())
    if vk is None:
        vk = mouse_native.NAME_TO_VK.get(name.title())
    if vk is not None:
        return ("key", vk)
    return None


def hotkey_display(repr_str):
    if not repr_str:
        return "(未绑定)"
    if repr_str in _MOUSE_DISP:
        return _MOUSE_DISP[repr_str]
    if repr_str in _KB_DISP:
        return _KB_DISP[repr_str]
    if repr_str.startswith("k:"):
        return repr_str[2:]
    return repr_str


# ---------------------------------------------------------------- 主应用
class App:
    def __init__(self, root):
        self.root = root
        # 让 ttk.Combobox 下拉菜单弹出的选项字与输入框内文字一样大
        try:
            root.option_add("*TCombobox*Listbox.font", ("Microsoft YaHei", 17))
            root.option_add("*TCombobox*Listbox.Background", "#ffffff")
            root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
            root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
        except Exception:
            pass
        root.title(APP_NAME)
        try:
            mouse_native.install_wheel_hook()
        except Exception:
            pass
        root.configure(bg=BG)
        root.resizable(False, False)
        # 全局等比缩放：缩放所有以 pt 为单位的字号（窗口与控件随之一起缩小）
        try:
            self.root.tk.call("tk", "scaling", ZOOM * 1.0)
        except Exception:
            pass
        self.ZOOM = ZOOM
        self._closing = False
        # ---- 瞄准辅助（纯屏幕识别，独立守护线程，不读写游戏内存）----
        self._aim_widgets = []        # 受“启用开关”统一控制的控件
        self.aim_hk = None            # 瞄准触发键（按住跟随，松开停止）
        self._aim_toggle_on = False   # 当前是否处于跟随状态
        self._aim_on = False
        self._aim_shared = {"target_found": False, "dx": 0, "dy": 0, "ts": 0.0}
        self._aim_last_ts = 0.0
        self._aim_sx = 0.0
        self._aim_sy = 0.0

        self.on_state = {"left": False, "right": False, "rod": False, "spin": False,
                         "poem": False, "bridge": False, "pvp": False, "pearl": False,
                         "egg": False, "fire": False, "firepearl": False, "eggfire": False}
        self._toasts = []   # 右下角提示框队列
        self._fx_screen_stop = True   # 胜利屏幕检测线程停止标志
        self._fx_screen_started = False  # 胜利屏检线程是否已启动（防重复）
        self.macros = []               # 多宏：list of macro dict
        self.scripts = []              # 脚本自定义：list of script dict（录制/手动动作序列）
        self._recording = False        # 是否正在录制

        # ---- 瞄准辅助（PVP辅助页，独立子进程）----
        self._rec_steps = []           # 录制中的原始步骤 [{t,ms,dx,dy,btn,key,down}]
        self._rec_start_t = 0.0
        self._rec_last_pos = (0, 0)
        self._cfg = self._load_cfg()   # 持久化配置（原始 dict 或 {}）
        self.interval = {"left": 50, "right": 50}
        self.rod_actions = []
        self.macro_display_name = "自定义宏"
        self.nav_label = {}
        self.rod_loops = 0
        self.rod_stop_after_round = False   # 鱼竿：请求“本轮跑完后再停”
        self.spin_dir = "right"             # 转圈方向：right=视角向右转，left=向左转
        self.spin_speed = 30                # 转圈速度：每 2ms 鼠标相对移动像素（默认30）
        self.spin_swing = True              # 上下摇摆：转圈同时视角上下摆动
        self.spin_swing_amp = 15            # 摇摆幅度（像素，默认15）
        self._spin_phase = 0.0              # 摇摆正弦相位
        self.poem_stop_after_round = False  # 诗情画意：请求“本轮跑完后再停”
        self.poem_mode = POEM_MODE_FIXED      # 诗情画意当前模式（默认固定序列）
        self._poem_pool = []                  # 随机诗句剩余下标池（不重复）
        self._insult_pool = []                # 嘴臭金句剩余下标池（不重复）
        self._custom_pool = []                # 自定义内容剩余池（不重复）

        self.hotkeys = {"left": None, "right": None, "rod": None, "spin": None,
                        "poem": None, "bridge": None, "pvp": None, "pearl": None,
                        "egg": None, "fire": None, "firepearl": None, "eggfire": None}
        self._hks_disabled = False   # F12 禁用全部功能快捷键（打字防误触）
        self.capture_for = None
        self._last_sim_left = 0.0   # 连点器最近一次模拟左键的时刻，供 PVP 识别忽略
        self._suppress = {}   # {热键标识: 抑制截止时间}，只屏蔽“被模拟的那个键”自身

        # 自动搭路（半自动）：A/D/S 三键各自按时长按键循环 + 独立高频线程右键放方块，节奏由用户自调
        self.bridge_auto_center = True   # 保留兼容
        self.bridge_gap_ms = 45          # 循环内单键之间的固定停顿(毫秒)
        self.bridge_right_ms = 25        # 右键连点间隔(毫秒) = 40 CPS
        self._ac_hold_ms = 20             # AC 连点最小按下时长(ms)：1.21 基岩版需按下保持一小段才识别，过短点击会被吞
        self.bridge_right_hold_ms = 8    # 右键每次按住时长(毫秒)，防游戏丢键
        self.bridge_a_ms = 35            # 左 A 按住时长(ms)，可调
        self.bridge_d_ms = 35            # 右 D 按住时长(ms)，可调
        self.bridge_s_ms = 60            # 后 S 后退按住时长(ms)，可调(0=不后退)
        self.bridge_switch_ms = 60       # 切换延迟(ms)：每个键按完后等多久再切下一个键
        self.bridge_mode = "semi"

        # 信息页监控数据
        self._sys_prev = None
        self.click_count = {"left": 0, "right": 0}   # 连点器输出计数
        self._last_info_t = 0.0   # 监控页上次刷新时刻（防切页后差值跳变）
        self.hand_click_count = {"left": 0, "right": 0}  # 真实手点计数（监听线程累计）
        self._cps_prev_click = {"left": 0, "right": 0}
        self._cps_prev_hand = {"left": 0, "right": 0}
        self._cps_hist = {"left": collections.deque([0] * 30, maxlen=30),
                          "right": collections.deque([0] * 30, maxlen=30)}

        self._build_ui()
        self._apply_cfg_after_build()   # 应用持久化设置到控件与绑定键
        self._fit_fixed()        # 固定窗口尺寸（按最高页面），切页不再缩放
        self._show_page("home")  # 构建后默认进入主页（按键绑定）

        # 原生轮询监听（鼠标 + 键盘）
        self.mouse_listener = mouse_native.NativeMouseListener(self._on_mouse_press)
        self.keyboard_listener = mouse_native.NativeKeyboardListener(self._on_kb_press)
        self._poll_threaded = False
        try:
            # 优先独立线程轮询：不被界面循环/游戏全屏拖慢，按键捕获稳定及时
            self.mouse_listener.start_threaded()
            self.keyboard_listener.start_threaded()
            self._poll_threaded = True
        except Exception as e:
            print("独立线程轮询启动失败，回退界面轮询:", repr(e))
            try:
                self.mouse_listener.start()
            except Exception as e2:
                print("鼠标监听启动失败:", repr(e2))
            try:
                self.keyboard_listener.start()
            except Exception as e2:
                print("键盘监听启动失败:", repr(e2))
            self._pump_loop()

        root.title(APP_NAME + ("　·　独立线程检测" if self._poll_threaded else "　·　兼容模式(界面轮询)"))
        try:
            root.iconbitmap(resource_path("icon.ico"))
        except Exception:
            pass
        root.protocol("WM_DELETE_WINDOW", self._on_close)
        # 先隐藏主窗口，等界面全部构建完再显示，避免启动时白屏闪烁
        self.root.withdraw()

    def _pump_loop(self):
        if self._closing:
            return
        try:
            self.mouse_listener.poll()
            self.keyboard_listener.poll()
        except Exception:
            pass
        if not self._closing:
            self.root.after(8, self._pump_loop)

    # ========================================================== 界面
    def _draw_head_badge(self, cv, w, h):
        """顶部圆角胶囊：APP_NAME + 主色圆点。"""
        cv.delete("all")
        if w < 10 or h < 10:
            return
        # 圆角胶囊底
        pts = _round_rect_pts(2, 4, w - 2, h - 2, 14)
        cv.create_polygon(pts, smooth=True, fill="#ffffff", outline=BORDER)
        # 主色圆点
        cv.create_oval(14, h / 2 - 5, 24, h / 2 + 5, fill=ACCENT, outline="")
        cv.create_text(36, h / 2, text=APP_NAME, font=("Microsoft YaHei", 16, "bold"),
                       fill=FG, anchor="w")

    def _build_ui(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        # 简洁细滚动条：窄、圆角滑块、浅色无槽底
        style.configure("TScrollbar", background="#e8e8ec", troughcolor="#ffffff",
                        bordercolor="#ffffff", lightcolor="#ffffff", darkcolor="#ffffff",
                        arrowcolor="#ffffff", arrowsize=0, relief="flat", width=6)
        style.map("TScrollbar", background=[("active", "#c8c8d0")])
        style.configure("TCombobox",
                        fieldbackground=FIELD, background="#ffffff",
                        foreground=FG, bordercolor=BORDER, lightcolor=BORDER,
                        arrowcolor=SUB, padding=3)
        style.map("TCombobox",
                  fieldbackground=[("readonly", FIELD), ("disabled", FIELD)],
                  foreground=[("readonly", FG), ("disabled", FG), ("focus", FG)],
                  background=[("readonly", "#ffffff"), ("disabled", "#ffffff")],
                  selectbackground=[("readonly", SEL_BG), ("disabled", SEL_BG)],
                  selectforeground=[("readonly", FG), ("disabled", FG)],
                  bordercolor=[("focus", ACCENT)])
        style.configure("TSpinbox",
                        fieldbackground=FIELD, background="#ffffff",
                        foreground=FG, bordercolor=BORDER, lightcolor=BORDER,
                        arrowcolor=SUB, padding=3)
        style.map("TSpinbox", bordercolor=[("focus", ACCENT)])

        self.win_w = int(920 * ZOOM)

        # 顶部通栏标题（简约圆角胶囊）
        self._head = tk.Frame(self.root, bg=BG)
        self._head.pack(fill="x", padx=15, pady=(16, 10))
        head_badge = tk.Canvas(self._head, bg=BG, highlightthickness=0, bd=0, height=40)
        head_badge.pack(side="left")
        head_badge.bind("<Configure>", lambda e: self._draw_head_badge(head_badge, e.width, e.height))
        tk.Label(self._head, text="QQ " + AUTHOR_QQ + "　·　QQ群 " + AUTHOR_QQGROUP, font=("Microsoft YaHei", 14, "bold"),
                 bg=BG, fg=SUB).pack(side="right", pady=(10, 0))

        # 主体：左侧竖向导航 + 右侧白色内容卡片
        wrap = tk.Frame(self.root, bg=BG)
        wrap.pack(fill="both", expand=True, padx=11, pady=(0, 2))

        self._sidebar = tk.Canvas(wrap, bg="#ffffff", width=176,
                                  highlightthickness=0, bd=0)
        self._sidebar.pack(side="left", fill="y", padx=(0, 12))
        self._sidebar_inner = tk.Frame(self._sidebar, bg="#ffffff")
        self._sidebar_win = self._sidebar.create_window((0, 0), window=self._sidebar_inner,
                                                        anchor="nw")
        self._sidebar.bind("<Configure>",
                           lambda e: self._sidebar.itemconfig(self._sidebar_win, width=e.width))
        tk.Label(self._sidebar_inner, text="功能导航", bg="#ffffff", fg=DIM,
                 font=("Microsoft YaHei", int(15 * ZOOM), "bold")).pack(anchor="w", padx=int(12 * ZOOM), pady=(int(12 * ZOOM), int(6 * ZOOM)))

        self.nav_setter = {}
        navs = [("home", "主页"), ("info", "信息"), ("poem", "诗情画意"),
                ("clicker", "AC左右"), ("rod", "鱼竿"), ("spin", "转圈"),
                ("bridge", "自动搭路（测试中）"), ("pvp", "PVP辅助（测试中）"),
                ("general", "通用功能"),
                ("fx", "光效设置"), ("macro", "自定义宏"), ("about", "关于")]
        for nk, nl in navs:
            self._nav_item(self._sidebar_inner, nk, nl)
        tk.Label(self._sidebar_inner, text="紧急全停：F9　|　强制退出：F10", bg="#ffffff", fg=RED,
                 font=("Microsoft YaHei", int(11 * ZOOM), "bold")).pack(side="bottom", pady=(int(4 * ZOOM), 0))
        tk.Label(self._sidebar_inner, text="F12 关停并禁用（打字使用）", bg="#ffffff", fg=RED,
                 font=("Microsoft YaHei", int(11 * ZOOM), "bold")).pack(side="bottom", pady=(0, int(8 * ZOOM)))

        self.content = tk.Canvas(wrap, bg=PANEL, highlightthickness=0, bd=0)
        self.content.pack(side="left", fill="both", expand=True)
        # 右侧可见滚动条：滚轮与拖动都生效，保证内容超高时一定能看到下面
        self._vbar = ttk.Scrollbar(wrap, orient="vertical", command=self.content.yview, style="TScrollbar")
        self._vbar.pack(side="right", fill="y")
        self.content.configure(yscrollcommand=self._vbar.set)
        self.content_inner = tk.Frame(self.content, bg=PANEL)
        _cw = self.content.create_window((0, 0), window=self.content_inner, anchor="nw")
        self.content.bind("<Configure>", lambda e: self.content.itemconfig(_cw, width=e.width))
        # 页面内容动态增减（如诗情选“自定义模式”展开文本框、宏增删）时，
        # content_inner 高度变化即自动重算滚动区；内容不足一屏时锁为可视高度，不产生空滚。
        def _sync_region(e=None):
            try:
                vis = self.content.winfo_height()
                h = max(self.content_inner.winfo_reqheight() + 24, vis)
                w = self.content.winfo_width()
                self.content.configure(scrollregion=(0, 0, w, h))
            except Exception:
                pass
        self.content_inner.bind("<Configure>", lambda e: self.content.after_idle(_sync_region))
        self._sync_content_region = _sync_region
        def _wheel_dispatch(e):
            """统一滚轮分发：鼠标在某个宏/脚本卡片内部时滚该卡片内部，
            否则滚整页 content。返回 True 表示已滚（应 break），False 表示滚了整页。"""
            try:
                x, y = e.x_root, e.y_root
                for _card in (list(self.macros) + list(self.scripts)):
                    _sc = _card.get("body_sc")
                    if _sc is None or _sc is _card.get("body"):
                        continue
                    try:
                        _bb = _sc.bbox("all")
                        if not _bb or _bb[3] <= _sc.winfo_height():
                            continue  # 内容未超高，不抢滚
                        rx, ry = _sc.winfo_rootx(), _sc.winfo_rooty()
                        rw, rh = _sc.winfo_width(), _sc.winfo_height()
                        if rx <= x <= rx + rw and ry <= y <= ry + rh:
                            _sc.yview_scroll(-1 if e.delta > 0 else 1, "units")
                            return True
                    except Exception:
                        continue
            except Exception:
                pass
            self.content.yview_scroll(-1 if e.delta > 0 else 1, "units")
            return False
        def _cwheel(e):
            _wheel_dispatch(e)
        # 全局常驻绑定：鼠标在页面任何位置（含卡片内）滚轮都滚动页面；
        # 在卡片内滚卡片内部滚动条，在卡片外滚整页。
        self.root.bind_all("<MouseWheel>", _cwheel)
        # ttk.Combobox 默认滚轮会切换选项并拦截事件。统一改走同一个坐标判断，
        # 禁止切换下拉值；返回 break 让事件不再传到 bind_all，避免内外重复滚动。
        def _cbox_wheel(e):
            _wheel_dispatch(e)
            return "break"
        self.root.bind_class("TCombobox", "<MouseWheel>", _cbox_wheel)

        # 各页面
        self.home_frame = tk.Frame(self.content_inner, bg=PANEL)
        self._build_home_tab(self.home_frame)
        self.info_frame = tk.Frame(self.content_inner, bg=PANEL)
        self._build_info_tab(self.info_frame)
        self.poem_frame = tk.Frame(self.content_inner, bg=PANEL)
        self._build_poem_tab(self.poem_frame)
        self.clicker_frame = tk.Frame(self.content_inner, bg=PANEL)
        self._build_clicker_tab(self.clicker_frame)
        self.rod_frame = tk.Frame(self.content_inner, bg=PANEL)
        self._build_rod_tab(self.rod_frame)
        self.spin_frame = tk.Frame(self.content_inner, bg=PANEL)
        self._build_spin_tab(self.spin_frame)
        self.bridge_frame = tk.Frame(self.content_inner, bg=PANEL)
        self._build_bridge_tab(self.bridge_frame)
        self.macro_frame = tk.Frame(self.content_inner, bg=PANEL)
        self._build_macro_tab(self.macro_frame)
        self.pvp_frame = tk.Frame(self.content_inner, bg=PANEL)
        self._build_pvp_tab(self.pvp_frame)
        self.general_frame = tk.Frame(self.content_inner, bg=PANEL)
        self._build_general_tab(self.general_frame)
        self.fx_frame = tk.Frame(self.content_inner, bg=PANEL)
        self._build_fx_tab(self.fx_frame)
        self.about_frame = tk.Frame(self.content_inner, bg=PANEL)
        self._build_about_tab(self.about_frame)
        self.pages = {"home": self.home_frame, "info": self.info_frame,
                      "poem": self.poem_frame, "clicker": self.clicker_frame,
                      "rod": self.rod_frame, "spin": self.spin_frame,
                      "bridge": self.bridge_frame, "pvp": self.pvp_frame,
                      "general": self.general_frame,
                      "fx": self.fx_frame, "macro": self.macro_frame, "about": self.about_frame}
        self._current_page = None

        # 光效自动启动：默认勾选的“胜利”屏检 + “日志监听”直接生效，不用手动再点
        self.root.after(500, self._fx_auto_start)

        self.lbl_status = tk.Label(self.root,
                                   text="就绪：在“主页”点击“点击绑定”，再按下鼠标键或键盘键即可设定启动键；游戏中按 F9 紧急全停，F10 强制退出软件。",
                                   bg=BG, fg=DIM, anchor="w", font=("Microsoft YaHei", 17))
        self.lbl_status.pack(fill="x", padx=12, pady=(6, 10))

    def _nav_item(self, parent, key, text):
        """左侧导航的一整行圆角按钮，返回选中状态设置函数。"""
        NH = max(36, int(44 * ZOOM))          # 导航项高度（容纳放大后的文字）
        NR = max(8, int(11 * ZOOM))           # 圆角
        NP = max(1, int(2 * ZOOM))            # 项间垂直间距
        NX = max(5, int(7 * ZOOM))            # 左右留白
        row = tk.Canvas(parent, bg="#ffffff", highlightthickness=0, bd=0, height=NH)
        row.pack(fill="x", padx=NX, pady=NP)
        row.pack_propagate(False)
        st = {"active": False, "hover": False}

        def draw():
            row.delete("all")
            w = row.winfo_width() or 140
            h = NH
            r = NR
            if st["active"]:
                bg, fgc = ACCENT, "white"
            elif st["hover"]:
                bg, fgc = SEL_BG, FG
            else:
                bg, fgc = "#ffffff", SUB
            pts = _round_rect_pts(1, 1, w - 2, h - 2, r)
            row.create_polygon(pts, smooth=True, fill=bg, outline="")
            # 圆点指示
            if st["active"]:
                row.create_oval(int(15 * ZOOM), h / 2 - 4, int(23 * ZOOM), h / 2 + 4, fill="white", outline="")
            row.create_text(int(32 * ZOOM), h / 2, text=text, fill=fgc,
                            font=("Microsoft YaHei", max(14, int(15 * ZOOM)), "bold"), anchor="w")

        def setter(a):
            st["active"] = a
            draw()

        row.bind("<Configure>", lambda e: draw())
        row.bind("<Button-1>", lambda e, k=key: self._show_page(k))
        row.bind("<Enter>", lambda e: (st.__setitem__("hover", True), draw()))
        row.bind("<Leave>", lambda e: (st.__setitem__("hover", False), draw()))
        draw()
        self.nav_setter[key] = setter
        self.nav_label[key] = row

    def _round_all_inputs(self):
        """遍历所有 Spinbox/Entry/Text，统一现代简约风格：白底、细边框、聚焦主色高亮。"""
        for w in self.root.winfo_children():
            self._round_walk(w)

    def _round_walk(self, w):
        if w.winfo_class() in ("TSpinbox",):
            # rounded_spinbox 内部 Spinbox（父为 Canvas）保持无边框，避免破坏圆角
            try:
                if isinstance(w.master, tk.Canvas):
                    return
            except Exception:
                pass
            try:
                w.configure(bg="#ffffff", fg=FG, relief="flat",
                            highlightthickness=1, highlightbackground=BORDER,
                            highlightcolor=ACCENT, insertbackground=FG,
                            buttonbackground="#ffffff")
                w.bind("<FocusIn>", lambda e: w.configure(highlightbackground=ACCENT),
                       add="+")
                w.bind("<FocusOut>", lambda e: w.configure(highlightbackground=BORDER),
                       add="+")
            except Exception:
                pass
        elif w.winfo_class() in ("TEntry", "Entry", "Text"):
            try:
                # 诗情画意「自定义内容」大文本框：无边框、与卡片同色，直接融入，不出现长方形
                if getattr(self, "var_custom_text", None) is w:
                    w.configure(bg=FIELD, fg=FG, relief="flat", bd=0,
                                highlightthickness=0, insertbackground=ACCENT)
                else:
                    w.configure(bg="#ffffff", fg=FG, relief="flat",
                                highlightthickness=1, highlightbackground=BORDER,
                                highlightcolor=ACCENT, insertbackground=FG)
                    w.bind("<FocusIn>", lambda e: w.configure(highlightbackground=ACCENT),
                           add="+")
                    w.bind("<FocusOut>", lambda e: w.configure(highlightbackground=BORDER),
                           add="+")
            except Exception:
                pass
        for c in w.winfo_children():
            self._round_walk(c)

    def _fit_fixed(self):
        """窗口高度对齐左侧导航（到底部F9/F10为止）；内容超高由右侧统一滑轮滚动。"""
        self.root.update_idletasks()
        self.root.geometry("%dx%d" % (self.win_w, 1000))
        self.root.update_idletasks()
        head_h = self._head.winfo_reqheight()
        self._sidebar_inner.update_idletasks()
        side_h = self._sidebar_inner.winfo_reqheight() + int(16 * ZOOM)
        status_h = self.lbl_status.winfo_reqheight()
        h = head_h + side_h + status_h + int(8 * ZOOM)
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        x = (sw - self.win_w) // 2
        y = max(6, (sh - h) // 2 - int(12 * ZOOM))
        self.root.geometry("%dx%d+%d+%d" % (self.win_w, h, x, y))
        self.root.minsize(self.win_w, h)
        self.root.maxsize(self.win_w, h)
        # 强制重新布局，让右侧内容区占满剩余高度
        self.root.update_idletasks()
        self.root.update()
        self.content.configure(height=side_h)
        self.content.update_idletasks()
        bb = self.content.bbox("all")
        reg_h = max((bb[3] if bb else 0) + 24, side_h)   # 内容不足时锁定为可视高度，避免空滚
        self.content.configure(scrollregion=(0, 0, bb[2] if bb else 0, reg_h))

    def _show_page(self, key):
        """左侧选择、右侧显示对应内容；窗口尺寸固定，不随页面变化。"""
        if self._current_page == key:
            return
        for f in self.pages.values():
            f.pack_forget()
        for s in self.nav_setter.values():
            s(False)
        self.pages[key].pack(fill="both", expand=True)
        self.root.update_idletasks()
        self._round_all_inputs()
        bb = self.content.bbox("all")
        vis = self.content.winfo_height()
        reg_h = max((bb[3] if bb else 0) + 24, vis)      # 内容不足时不提供空滚；底部留 24px
        self.content.configure(scrollregion=(0, 0, bb[2] if bb else 0, reg_h))
        self.content.yview_moveto(0)              # 切页回到顶部
        self.nav_setter[key](True)
        self._current_page = key
        if key == "info":
            self._info_refresh()
        if key == "rod" and getattr(self, "rod_unlocked", False):
            self.root.after(30, self._repack_actions)
            self.root.after(160, self._repack_actions)

    # ---------------------------------------------------------- 主页（按键绑定）
    def _build_home_tab(self, frame):
        padx = 16
        toprow = tk.Frame(frame, bg=PANEL); toprow.pack(fill="x", padx=padx, pady=(12, 2))
        tk.Label(toprow, text="快捷键绑定", font=("Microsoft YaHei", 18, "bold"),
                 bg=PANEL, fg=FG).pack(side="left", anchor="w")
        self.var_topmost = tk.BooleanVar(value=True)
        _tm = tk.Checkbutton(toprow, text="面板置顶", variable=self.var_topmost,
                             command=self._toggle_topmost, bg=PANEL, fg=FG,
                             selectcolor=PANEL, activebackground=PANEL,
                             activeforeground=ACCENT, font=("Microsoft YaHei", 13))
        _tm.pack(side="right", anchor="e", padx=(10, 0))
        # 右上角状态面板改为：主窗口显示后再创建。此前在窗口未映射时创建，
        # transparentcolor 透明背景渲染失败，导致启动时看不到，要手动切颜色才显示。
        self.root.after(700, self._build_status_panel)
        make_marquee(frame,
                     "全局生效 · 各功能可同时绑定，每个键“按一次启动、再按一次停止”　|　支持鼠标左/右/中键、侧键X1/X2、键盘任意键　|　F9紧急停 · F10退出　|　F12 关停并禁用（打字使用）",
                     color=RED, bg=PANEL, height=46).pack(fill="x", padx=padx, pady=(2, 6))

        self.btn_hotkey = {}
        self.btn_reset = {}
        self.btn_rename = {}
        self.lbl_state = {}
        self._name_labels = {}
        self.home_order = []
        self._home_lines = {}
        # 内容直接铺开，由右侧外层统一滑轮滚动
        self.home_body = tk.Frame(frame, bg=PANEL)
        self.home_body.pack(fill="both", expand=True, padx=padx)
        for c in range(2):
            self.home_body.grid_columnconfigure(c, weight=1, uniform="hb")
        # 固定功能行（2列），显示名可自定义并持久化
        cfg = self._cfg if isinstance(self._cfg, dict) else {}
        self._raw_disp = {}
        for tag, name in [("left", "左键连点"), ("right", "右键连点"), ("rod", "鱼竿（宏）"),
                          ("spin", "转圈"), ("poem", "诗情画意"), ("bridge", "自动搭路（测试中）"),
                          ("pearl", "末影珍珠"),
                          ("egg", "搭路蛋"), ("fire", "烈焰弹"),
                          ("firepearl", "烈焰弹+珍珠"),
                          ("eggfire", "搭桥蛋+烈焰弹")]:
            disp = cfg.get("display_" + tag, name)
            self._raw_disp[tag] = disp
            self.home_order.append(tag)
            self._home_lines[tag] = self._build_home_line(tag, disp, is_macro=False)
        # 底部提示
        tk.Label(self.home_body,
                 text="提示：鼠标侧键(X1/X2) 需在罗技 G HUB 设为“默认/无功能”，系统才能识别；游戏内请切英文输入法。",
                 font=("Microsoft YaHei", 12), bg=PANEL, fg=DIM, wraplength=800, justify="left"
                 ).grid(row=99, column=0, columnspan=2, sticky="w", padx=2, pady=(6, 8))
        self.home_body.grid_rowconfigure(99, minsize=2)
        self._repack_home()

    @staticmethod
    def _fmt_name(s):
        s = (s or "")[:10]
        if not s:
            return ""
        return "\n".join(s[i:i + 5] for i in range(0, len(s), 5))

    def _build_home_line(self, tag, name, is_macro=False):
        line = RoundedCard(self.home_body, radius=16, padx=11, pady=2)
        self._home_lines[tag] = line
        line.configure(width=440, height=112)
        line._fixed_h = 112
        line.pack_propagate(False)
        top = tk.Frame(line.body, bg="#ffffff"); top.pack(fill="x", pady=(2, 0))
        self.lbl_state[tag] = tk.Label(top, text="●停", bg="#ffffff", fg=DIM,
                                       font=("Microsoft YaHei", 15, "bold"), width=3, anchor="w")
        self.lbl_state[tag].pack(side="left", anchor="w")
        self._name_labels[tag] = tk.Label(top, text=name[:10], bg="#ffffff", fg=FG,
                                          font=("Microsoft YaHei", 16, "bold"),
                                          justify="left", anchor="w")
        self._name_labels[tag].pack(side="left", padx=(10, 0), anchor="w")
        btnrow = tk.Frame(line.body, bg="#ffffff"); btnrow.pack(fill="x", pady=(8, 0))
        btnrow.configure(height=58)
        for _c in range(3):
            btnrow.grid_columnconfigure(_c, weight=1, uniform="hb")
        def bind_cb(t=tag):
            self._begin_capture(t)
        self.btn_hotkey[tag] = rounded_button(btnrow, "点击绑定", bind_cb, accent=True,
                                              radius=9, padx=8, pady=6, width=96)
        self.btn_hotkey[tag].grid(row=0, column=0, padx=3, pady=0, sticky="nsew")
        def reset_cb(t=tag):
            self._reset_one(t)
        self.btn_reset[tag] = rounded_button(btnrow, "重置", reset_cb, radius=9, padx=8, pady=6, width=96)
        self.btn_reset[tag].grid(row=0, column=1, padx=3, pady=0, sticky="nsew")
        def rename_cb(t=tag):
            self._rename_item(t)
        self.btn_rename[tag] = rounded_button(btnrow, "改名", rename_cb, radius=9, padx=8, pady=6, width=96)
        self.btn_rename[tag].grid(row=0, column=2, padx=3, pady=0, sticky="nsew")
        return line

    def _repack_home(self):
        for tag in list(self._home_lines):
            self._home_lines[tag].grid_forget()
        for i, tag in enumerate(self.home_order):
            line = self._home_lines.get(tag)
            if line is not None:
                line.grid(row=i // 2, column=i % 2, padx=4, pady=4, sticky="nsew")
        if hasattr(self, "content"):
            self.content.update_idletasks()
            self.content.configure(scrollregion=self.content.bbox("all"))

    def _add_home_macro_row(self, m):
        if not hasattr(self, "home_body") or self.home_body is None:
            return
        tag = "macro%d" % m["id"]
        if tag in self._home_lines:
            return
        self.home_order.append(tag)
        self._build_home_line(tag, m["name"], is_macro=True)
        m["name_lbl"] = self._name_labels.get(tag)
        self._repack_home()
        self._refresh_macro_hint(m)

    def _add_home_script_row(self, s):
        if not hasattr(self, "home_body") or self.home_body is None:
            return
        tag = "script%d" % s["id"]
        if tag in self._home_lines:
            return
        self.home_order.append(tag)
        self._build_home_line(tag, s["name"], is_macro=True)
        s["name_lbl"] = self._name_labels.get(tag)
        self._repack_home()
        self._refresh_script_hint(s)

    def _find_home_name_lbl(self, tag):
        line = self._home_lines.get(tag)
        if line is None:
            return None
        left = line.winfo_children()[0]
        kids = left.winfo_children()
        return kids[1] if len(kids) > 1 else None

    # ---------------------------------------------------------- 信息（实时监控）    # ---------------------------------------------------------- 信息（实时监控）
    def _build_info_tab(self, frame):
        padx = 18
        tk.Label(frame, text="信息 · 实时监控", font=("Microsoft YaHei", 17, "bold"),
                 bg=PANEL, fg=FG).pack(anchor="w", padx=padx, pady=(18, 2))
        tk.Label(frame, text="CPU / 内存为整台电脑的实时占用；左键 / 右键 CPS = 每秒点击次数：没开连点时统计你手动点击，开了连点统计连点输出，每秒刷新。",
                 font=("Microsoft YaHei", 17), bg=PANEL, fg=SUB, wraplength=680, justify="left"
                 ).pack(anchor="w", padx=padx)

        gauges = tk.Frame(frame, bg=PANEL)
        gauges.pack(fill="x", padx=padx, pady=(12, 4))
        self.gauge = {}
        for gk, gn in (("cpu", "CPU 占用率"), ("mem", "内存占用率")):
            card = tk.Frame(gauges, bg="#ffffff", highlightthickness=0,
                            width=300, height=190)
            card.pack(side="left", fill="x", expand=True, padx=(0, 10))
            card.pack_propagate(False)
            tk.Label(card, text=gn, bg=FIELD, fg=FG,
                     font=("Microsoft YaHei", 14, "bold")).pack(pady=(10, 0))
            cv = tk.Canvas(card, width=130, height=130, bg=FIELD, highlightthickness=0)
            cv.pack()
            self.gauge[gk] = cv

        charts = tk.Frame(frame, bg=PANEL)
        charts.pack(fill="x", padx=padx, pady=(4, 4))
        self.chart = {}
        self.chart_title = {}
        for ck, cn, col in (("left", "左键 CPS 监控", ACCENT), ("right", "右键 CPS 监控", "#c08a3e")):
            card = tk.Frame(charts, bg="#ffffff", highlightthickness=0,
                            height=180)
            card.pack(side="left", fill="x", expand=True, padx=(0, 10))
            trow = tk.Frame(card, bg=FIELD)
            trow.pack(fill="x", padx=9, pady=(8, 0))
            tk.Label(trow, text=cn, bg=FIELD, fg=FG,
                     font=("Microsoft YaHei", 14, "bold")).pack(side="left")
            self.chart_title[ck] = tk.Label(trow, text="当前 0　最高 0", bg=FIELD, fg=col,
                                            font=("Microsoft YaHei", 15, "bold"))
            self.chart_title[ck].pack(side="right")
            cv = tk.Canvas(card, height=120, bg=FIELD, highlightthickness=0)
            cv.pack(fill="x", padx=6, pady=(4, 10))
            self.chart[ck] = (cv, col)

        tk.Label(frame, text="说明：显卡(GPU)占用率系统没有公开接口，本工具不提供；停在本页直接点鼠标左/右键即可看到“手点”CPS，启动连点后显示“连点”CPS。",
                 font=("Microsoft YaHei", 16), bg=PANEL, fg=DIM).pack(anchor="w", padx=padx, pady=(6, 16))

    def _draw_gauge(self, cv, pct, color):
        cv.delete("all")
        x0, y0, x1, y1 = 12, 12, 118, 118
        cv.create_arc(x0, y0, x1, y1, start=0, extent=359.9, style="arc",
                      outline=BORDER, width=11)
        if pct is not None and pct > 0:
            cv.create_arc(x0, y0, x1, y1, start=90, extent=-pct * 3.6, style="arc",
                          outline=color, width=11)
        txt = "--" if pct is None else "%d%%" % int(round(pct))
        cv.create_text(65, 65, text=txt, fill=FG, font=("Microsoft YaHei", 15, "bold"))

    def _draw_chart(self, cv, data, color):
        cv.delete("all")
        cv.update_idletasks()
        w = cv.winfo_width() or 300
        h = 118
        m = 8
        base = h - m
        cv.create_line(m, base, w - m, base, fill=BORDER, width=1)
        vals = list(data)
        vmax = max([10] + vals) * 1.15
        n = len(vals)
        pts = []
        for i, v in enumerate(vals):
            x = m + (w - 2 * m) * i / max(1, n - 1)
            y = base - (v / vmax) * (h - 2 * m)
            pts += [x, y]
        if len(pts) >= 4:
            cv.create_line(*pts, fill=color, width=2, smooth=False)
            cv.create_line(pts[0], base, pts[0], pts[1], fill=color, width=2)
            cv.create_line(pts[-2], pts[-1], pts[-2], base, fill=color, width=2)

    def _info_refresh(self):
        if self._closing or self._current_page != "info":
            return
        try:
            cur = sample_system()
            cpu = cpu_pct(self._sys_prev, cur)
            self._sys_prev = cur
            mem = cur[3]
            self._draw_gauge(self.gauge["cpu"], cpu, ACCENT)
            self._draw_gauge(self.gauge["mem"], float(mem), GREEN)
            _now = time.time()
            _gap = _now - self._last_info_t
            self._last_info_t = _now
            for ck in ("left", "right"):
                # 连点运行时统计连点器输出；未运行时统计你真实手点，两种情况图表都会动
                nc = self.click_count[ck]
                nh = self.hand_click_count[ck]
                dc = max(0, nc - self._cps_prev_click[ck])
                dh = max(0, nh - self._cps_prev_hand[ck])
                self._cps_prev_click[ck] = nc
                self._cps_prev_hand[ck] = nh
                # 中途离开监控页再回来：刷新间隔超长，本次只重置基准，不把离开期间的累积次数当瞬时CPS
                if _gap > 1.6:
                    dc = 0
                    dh = 0
                cps = dc if self.on_state.get(ck, False) else dh
                self._cps_hist[ck].append(cps)
                cv, col = self.chart[ck]
                self._draw_chart(cv, self._cps_hist[ck], col)
                tag_txt = "连点" if self.on_state.get(ck, False) else "手点"
                self.chart_title[ck].config(
                    text="%s %d　最高 %d" % (tag_txt, cps, max(self._cps_hist[ck])))
        except Exception:
            pass
        self.root.after(1000, self._info_refresh)

    # ---------------------------------------------------------- PVP辅助（瞄准辅助）
    def _build_pvp_tab(self, frame):
        padx = 18
        tk.Label(frame, text="PVP辅助（测试中）",
                 font=("Microsoft YaHei", 16, "bold"),
                 bg=PANEL, fg=FG).pack(anchor="w", padx=padx, pady=(16, 2))
        tk.Label(frame,
                 text="瞄准辅助：屏幕识别目标，按一下瞄准键即开始平滑跟随视角，再按一下关闭。与 AC 完全独立（不干预 AC 开关与点击），想开 AC 请到 AC 页用自己的快捷键。",
                 font=("Microsoft YaHei", 16), bg=PANEL, fg=DIM, wraplength=700,
                 justify="left").pack(anchor="w", padx=padx, pady=(0, 8))

        self.var_aim_on = tk.BooleanVar(value=False)
        self.var_aim_color = tk.StringVar(value="红")
        self.var_aim_gain = tk.StringVar(value="3")
        self.var_aim_cap = tk.StringVar(value="12")
        self.var_aim_dead = tk.StringVar(value="8")
        self.var_aim_slow = tk.StringVar(value="120")
        self.var_aim_h_only = tk.BooleanVar(value=False)
        self.var_aim_mode = tk.StringVar(value="模板匹配")

        c1 = card_panel(frame, padx=padx, py=(8, 6))
        tk.Label(c1, text="瞄准辅助",
                 font=("Microsoft YaHei", 16, "bold"),
                 bg=FIELD, fg=FG).pack(anchor="w", padx=9, pady=(0, 4))
        self.chk_aim_on = tk.Checkbutton(
            c1, text="启用瞄准辅助（屏幕识别，按住触发键跟随）",
            variable=self.var_aim_on, command=self._on_aim_toggle,
            font=("Microsoft YaHei", 15), bg=FIELD, fg=FG,
            activebackground=FIELD, selectcolor=FIELD)
        self.chk_aim_on.pack(anchor="w", padx=9)
        self._aim_widgets.append(self.chk_aim_on)

        r = tk.Frame(c1, bg=FIELD)
        r.pack(anchor="w", padx=9, pady=(8, 4))
        tk.Label(r, text="识别目标颜色",
                 font=("Microsoft YaHei", 15), bg=FIELD, fg=FG).pack(side="left")
        self.cmb_aim_color = ttk.Combobox(
            r, textvariable=self.var_aim_color,
            values=[*("红", "黄", "绿", "蓝", "紫", "青", "橙", "粉", "白")],
            state="readonly", width=8,
            font=("Microsoft YaHei", 14))
        self.cmb_aim_color.pack(side="left", padx=8)
        self._aim_widgets.append(self.cmb_aim_color)
        self._make_tip(r, "？", "给目标身上放一块高亮色块（如红色羊毛）当标记，软件按此颜色在屏幕中心区域找质心。\n游戏需窗口/无边框模式，全屏独占无法截屏。\n⚠ 自动视角跟随属服务器违规功能，有封号风险，仅作本地技术演示。")

        r3 = tk.Frame(c1, bg=FIELD)
        r3.pack(anchor="w", padx=9, pady=(8, 4))
        tk.Label(r3, text="识别方式",
                 font=("Microsoft YaHei", 15), bg=FIELD, fg=FG).pack(side="left")
        self.cmb_aim_mode = ttk.Combobox(
            r3, textvariable=self.var_aim_mode,
            values=["模板匹配", "彩色标记"],
            state="readonly", width=9,
            font=("Microsoft YaHei", 14))
        self.cmb_aim_mode.pack(side="left", padx=8)
        self.cmb_aim_mode.bind("<<ComboboxSelected>>", lambda e: self._on_aim_mode_change())
        self._aim_widgets.append(self.cmb_aim_mode)
        self._make_tip(r3, "？",
                       "模板匹配：截一张目标的特写小图（身体/头）当模板，软件在屏幕里找它，不用放标记，但受视角/距离影响；\n彩色标记：给目标放一块高亮色块，最稳定。")

        r4 = tk.Frame(c1, bg=FIELD)
        r4.pack(anchor="w", padx=9, pady=(4, 6))
        self.btn_aim_tpl = tk.Button(r4, text="选择模板图片", command=self._choose_aim_template,
                                     font=("Microsoft YaHei", 14), bg=ACCENT, fg="white",
                                     activebackground=ACCENT)
        self.btn_aim_tpl.pack(side="left")
        self.lbl_aim_tpl = tk.Label(r4, text=self._aim_tpl_text(),
                                    font=("Microsoft YaHei", 14), bg=FIELD, fg=DIM)
        self.lbl_aim_tpl.pack(side="left", padx=8)
        self._aim_widgets.append(self.btn_aim_tpl)

        r2 = tk.Frame(c1, bg=FIELD)
        r2.pack(anchor="w", padx=9, pady=(6, 4))
        self.btn_aim_hk = tk.Button(r2, text="点击绑定瞄准键（一键开关）", command=self._bind_aim_hk,
                                    font=("Microsoft YaHei", 14), bg=ACCENT, fg="white",
                                    activebackground=ACCENT)
        self.btn_aim_hk.pack(side="left")
        self.lbl_aim_hk = tk.Label(r2, text=self._aim_hk_text(),
                                   font=("Microsoft YaHei", 15), bg=FIELD, fg=ACCENT)
        self.lbl_aim_hk.pack(side="left", padx=10)
        self._aim_widgets.append(self.btn_aim_hk)

        c2 = card_panel(frame, padx=padx, py=(8, 6))
        tk.Label(c2, text="平滑跟随参数",
                 font=("Microsoft YaHei", 16, "bold"),
                 bg=FIELD, fg=FG).pack(anchor="w", padx=9, pady=(0, 6))
        self._aim_param_row(c2, "跟随增益", "var_aim_gain", "1", "20", "单帧位移倍数，越大转得越快")
        self._aim_param_row(c2, "单帧最大位移(px)", "var_aim_cap", "1", "60", "每帧鼠标最多移动像素，防止瞬间硬锁")
        self._aim_param_row(c2, "死区(px)", "var_aim_dead", "0", "60", "中心死区：偏移小于该值视为已对准")
        self._aim_param_row(c2, "减速阈值(px)", "var_aim_slow", "10", "300", "距离小于该值开始减速，越近越慢，模拟人手")
        self.chk_aim_h = tk.Checkbutton(
            c2, text="仅水平跟随（关闭上下垂直转动）",
            variable=self.var_aim_h_only,
            font=("Microsoft YaHei", 15), bg=FIELD, fg=FG,
            activebackground=FIELD, selectcolor=FIELD)
        self.chk_aim_h.pack(anchor="w", padx=9, pady=(2, 0))
        self._aim_widgets.append(self.chk_aim_h)

        c3 = card_panel(frame, padx=padx, py=(8, 8))
        tk.Label(c3, text="运行状态",
                 font=("Microsoft YaHei", 16, "bold"),
                 bg=FIELD, fg=FG).pack(anchor="w", padx=9)
        self.lbl_aim_state = tk.Label(c3, text="未启用",
                                      font=("Microsoft YaHei", 15), bg=FIELD, fg="#c8c8c8")
        self.lbl_aim_state.pack(anchor="w", padx=9, pady=(4, 6))
        tk.Label(c3,
                 text="说明：识别子进程独立运行，不读取/修改任何游戏文件与内存，纯屏幕观测。识别进程崩溃不影响 AC、宏、鱼竿等其他功能。",
                 font=("Microsoft YaHei", 14), bg=FIELD, fg=DIM, wraplength=700,
                 justify="left").pack(anchor="w", padx=9)
        tk.Label(c3, text="⚠ 仅屏幕图像识别，不修改游戏；但自动视角跟随属服务器违规功能，存在封号风险，仅作技术演示。",
                 font=("Microsoft YaHei", 14), bg=FIELD, fg=RED, wraplength=700,
                 justify="left").pack(anchor="w", padx=9, pady=(6, 2))

        self._set_aim_param_state("disabled")

    # ---------------------------------------------------------- 瞄准辅助
    def _aim_dir(self):
        if getattr(sys, "frozen", False):
            return os.path.dirname(sys.executable)
        return os.path.dirname(os.path.abspath(__file__))

    def _aim_exe(self):
        p = os.path.join(self._aim_dir(), "aim_proc.exe")
        return p if os.path.exists(p) else None

    def _aim_num(self, s, d):
        try:
            return float(str(s).strip())
        except Exception:
            return d

    def _aim_get_cfg(self):
        cm = {"红": "#ff0000", "黄": "#ffff00", "绿": "#00ff00", "蓝": "#0000ff",
              "紫": "#a000ff", "青": "#00ffff", "橙": "#ff8800", "粉": "#ff66cc",
              "白": "#ffffff"}
        try:
            col = cm.get(self.var_aim_color.get(), "#ff0000")
        except Exception:
            col = "#ff0000"
        try:
            dz = int(self._aim_num(self.var_aim_dead.get(), 8))
        except Exception:
            dz = 8
        cfg = {"color_hex": col, "color_tol": 60, "min_area": 30,
               "center_frac": 0.5, "deadzone": dz}
        try:
            if self.var_aim_mode.get() == "模板匹配":
                cfg["mode"] = "template"
                cfg["template_path"] = os.path.join(self._app_dir(), "aim_template.png")
                cfg["tmpl_scale_min"] = 0.7
                cfg["tmpl_scale_max"] = 1.3
                cfg["tmpl_thresh"] = 0.72
        except Exception:
            pass
        return cfg

    def _aim_write_cfg(self):
        import json as _j
        cm = {"红": "#ff0000", "黄": "#ffff00", "绿": "#00ff00", "蓝": "#0000ff",
              "紫": "#a000ff", "青": "#00ffff", "橙": "#ff8800", "粉": "#ff66cc",
              "白": "#ffffff"}
        col = cm.get(self.var_aim_color.get(), "#ff0000")
        cfg = {"mode": "color", "color_hex": col, "color_tol": 60, "min_area": 30,
               "center_frac": 0.5,
               "deadzone": int(self._aim_num(self.var_aim_dead.get(), 8))}
        try:
            with open(os.path.join(self._aim_dir(), "aim_cfg.json"), "w", encoding="utf-8") as f:
                _j.dump(cfg, f)
        except Exception:
            pass

    def _aim_hk_text(self):
        hk = getattr(self, "aim_hk", None)
        return hotkey_display(hk) if hk else "未绑定"

    def _aim_hk_down(self):
        hk = getattr(self, "aim_hk", None)
        if not hk:
            return False
        try:
            if hk.startswith("k:"):
                vk = mouse_native.NAME_TO_VK.get(hk[2:])
                return vk is not None and mouse_native._key_down(vk)
            if hk.startswith("m:"):
                vk = {"side1": 5, "side2": 6}.get(hk[2:])
                return vk is not None and mouse_native._key_down(vk)
        except Exception:
            return False
        return False

    def _aim_hk_toast(self):
        try:
            self._toast("瞄准辅助 启动" if getattr(self, "_aim_toggle_on", False) else "瞄准辅助 关闭")
        except Exception:
            pass
        try:
            self._touch_aim_status()
        except Exception:
            pass

    def _aim_tpl_text(self):
        tpath = os.path.join(self._app_dir(), "aim_template.png")
        if os.path.exists(tpath):
            try:
                from PIL import Image
                im = Image.open(tpath)
                return f"已加载模板 {im.width!s}×{im.height!s}（aim_template.png）"
            except Exception:
                return "已加载模板（aim_template.png）"
        return "未设置模板（目标的特写小图，如玩家身体/头）"

    def _bind_aim_hk(self):
        self.capture_for = "aim"
        self._capture_start = time.time()
        self.lbl_status.config(text="请按下要作为瞄准开关的键（侧键或键盘键）…按 Esc 取消")
        self.root.focus_force()

    def _choose_aim_template(self):
        try:
            from tkinter import filedialog
            path = filedialog.askopenfilename(
                title="选择目标模板图片（目标的特写小图，如玩家身体/头）",
                filetypes=[("图片", "*.png *.jpg *.jpeg *.bmp *.gif")])
            if not path:
                return
            import shutil
            tpath = os.path.join(self._app_dir(), "aim_template.png")
            shutil.copyfile(path, tpath)
            try:
                self.lbl_aim_tpl.config(text=self._aim_tpl_text(), fg="#00ff9c")
            except Exception:
                pass
        except Exception:
            pass

    def _on_aim_mode_change(self):
        try:
            self._save_cfg()
        except Exception:
            pass
        try:
            self._touch_aim_status()
        except Exception:
            pass

    def _on_aim_toggle(self):
        on = bool(getattr(self, "var_aim_on", None) and self.var_aim_on.get())
        try:
            if on:
                self._aim_start()
                self._toast("瞄准辅助 启动")
                self._set_aim_param_state("normal")
            else:
                self._aim_stop()
                self._toast("瞄准辅助 关闭")
                self._set_aim_param_state("disabled")
        except Exception:
            pass
        try:
            self._refresh_status_panel()
        except Exception:
            pass
        self._save_cfg()

    def _set_aim_param_state(self, state):
        for w in list(getattr(self, "_aim_widgets", [])):
            if w is self.chk_aim_on:
                continue
            try:
                w.configure(state=state)
            except Exception:
                pass
        try:
            if state == "disabled":
                self.lbl_aim_hk.config(text=self._aim_hk_text(), fg="#c8c8c8")
                return
            self.lbl_aim_hk.config(text=self._aim_hk_text(), fg=ACCENT)
        except Exception:
            pass

    def _aim_param_row(self, parent, label, varkey, lo, hi, tip):
        r = tk.Frame(parent, bg=FIELD)
        r.pack(anchor="w", padx=9, pady=4)
        tk.Label(r, text=label,
                 font=("Microsoft YaHei", 15), bg=FIELD, fg=FG).pack(side="left")
        box, entry = rounded_spinbox(r, width=5, from_=int(lo), to=int(hi), increment=1,
                                     textvariable=getattr(self, varkey))
        box.pack(side="left", padx=8)
        self._aim_widgets.append(entry)
        self._make_tip(r, "？", tip)

    def _aim_start(self):
        try:
            import aim_detector
            self._aim_shared = {"target_found": False, "dx": 0, "dy": 0, "ts": 0.0}
            aim_detector.start(self._aim_get_cfg, self._aim_shared)
            self._aim_last_ts = 0.0
            self._aim_on = False
            self.root.after(30, self._aim_poll)
        except Exception:
            self._aim_on = False

    def _aim_stop(self):
        try:
            import aim_detector
            aim_detector.stop()
        except Exception:
            pass
        self._aim_on = False
        self._aim_toggle_on = False
        try:
            self._aim_shared = {"target_found": False, "dx": 0, "dy": 0, "ts": 0.0}
        except Exception:
            pass

    def _aim_poll(self):
        if not getattr(self, "var_aim_on", None) or not self.var_aim_on.get():
            return
        try:
            st = getattr(self, "_aim_shared", {})
            ts = st.get("ts", 0.0)
            if ts != self._aim_last_ts:
                self._aim_last_ts = ts
                fresh = (time.time() - ts) < 0.5
                hold = bool(getattr(self, "_aim_toggle_on", False))
                self.aim_hold = hold
                if hold and fresh and st.get("target_found"):
                    if not self._aim_on:
                        self._aim_on = True
                        self._touch_aim_status()
                    self._aim_smooth(st.get("dx", 0), st.get("dy", 0))
                else:
                    self._aim_sx = 0.0
                    self._aim_sy = 0.0
                    if self._aim_on:
                        self._aim_on = False
                        self._touch_aim_status()
        except Exception:
            pass
        self.root.after(30, self._aim_poll)

    def _aim_smooth(self, dx, dy):
        try:
            gain = self._aim_num(self.var_aim_gain.get(), 3)
            cap = self._aim_num(self.var_aim_cap.get(), 12)
            slow = self._aim_num(self.var_aim_slow.get(), 120)
            if getattr(self, "var_aim_h_only", None) and self.var_aim_h_only.get():
                dy = 0
            dist = (float(dx) ** 2 + float(dy) ** 2) ** 0.5
            # 目标偏移按跟随增益放大
            tx = float(dx) * gain
            ty = float(dy) * gain
            # 接近对准时线性减速，模拟人手而不是瞬间硬锁
            if 0 < dist < slow:
                f = dist / slow
                tx *= f
                ty *= f
            # 单帧位移上限
            tx = max(-cap, min(cap, tx))
            ty = max(-cap, min(cap, ty))
            sx = getattr(self, "_aim_sx", 0.0)
            sy = getattr(self, "_aim_sy", 0.0)
            self._aim_sx = sx + (tx - sx) * 0.55
            self._aim_sy = sy + (ty - sy) * 0.55
            mx = int(self._aim_sx)
            my = int(self._aim_sy)
            if mx or my:
                mouse_native.mouse_move(mx, my)
                return
        except Exception:
            pass

    def _touch_aim_status(self):
        try:
            if getattr(self, "_status_lbls", {}).get("aim") is not None:
                lbl = self._status_lbls["aim"]
                st = bool(getattr(self, "_aim_toggle_on", False))
                lbl.config(text="瞄准辅助 %s" % ("启动" if st else "关闭"),
                           fg=("#00ff9c" if st else "#c8c8c8"))
            if getattr(self, "lbl_aim_state", None) is not None:
                if not self.var_aim_on.get():
                    self.lbl_aim_state.config(text="未启用", fg="#c8c8c8")
                    return
                if getattr(self, "_aim_toggle_on", False):
                    self.lbl_aim_state.config(text="运行中：识别目标中，正在平滑对准", fg="#00ff9c")
                    return
                self.lbl_aim_state.config(text="已开启：按瞄准键启动跟随（再按一次关闭）", fg="#c8c8c8")
                return
        except Exception:
            pass


    def _app_dir(self):
        try:
            if getattr(sys, "frozen", False):
                return os.path.dirname(sys.executable)
            return os.path.dirname(os.path.abspath(__file__))
        except Exception:
            return os.getcwd()








    # ---- 识别子进程管理 ----












    # ---------------------------------------------------------- 关于（公告）
    def _build_about_tab(self, frame):
        padx = 24
        card = card_panel(frame, padx=19, py=24, inner_padx=14, inner_pady=14)
        tk.Label(card, text=APP_NAME, font=("Microsoft YaHei", 16, "bold"),
                 bg=FIELD, fg=ACCENT).pack(pady=(24, 10))
        for ln in ("当前软件版本：V3.0", "作者：" + AUTHOR_NAME,
                   "QQ：" + AUTHOR_QQ, "QQ群：" + AUTHOR_QQGROUP):
            tk.Label(card, text=ln, bg=FIELD, fg=SUB,
                     font=("Microsoft YaHei", 16)).pack(pady=0)
        tk.Frame(card, bg=BORDER, height=1).pack(fill="x", padx=51, pady=12)
        tips = [
            "1. 建议左键不超过 25cps、右键不超过 40cps；延迟参考：左键约 40ms，右键约 20ms。",
            "2. 如被封号概不负责，本软件仅供学习参考。",
            "3. 鱼竿推荐用法：敌人过远时用鱼竿；敌人靠近后关闭鱼竿、开左键连点；",
            "    敌人再拉远时关闭左键、继续鱼竿，如此远近轮换为最佳方案。",
        ]
        for t in tips:
            tk.Label(card, text=t, bg=FIELD, fg=FG, anchor="w", justify="left",
                     wraplength=500, font=("Microsoft YaHei", 16)
                     ).pack(anchor="w", padx=51, pady=1)
        tk.Label(card, text="（原启动公告已移入本页，进入软件不再弹窗）",
                 bg=FIELD, fg=DIM, font=("Microsoft YaHei", 16)).pack(pady=(18, 0))

    def _make_cps_dual(self, parent, ck):
        # 一条轨道上两个把手：上限(主CPS) + 下限(波动)。中间高亮即波动范围。
        low = self.var_cps_min[ck]
        high = self.var_cps[ck]
        wave = self.wave_on[ck]
        w = 260
        cv = tk.Canvas(parent, width=w, height=36, bg=FIELD, highlightthickness=0)
        cv.pack(side="left", padx=(0, 10))
        x0, x1 = 10, w - 10
        y = 18

        def cps_to_x(v):
            v = max(1.0, min(100.0, float(v)))
            return x0 + (v - 1.0) / 99.0 * (x1 - x0)

        def x_to_cps(x):
            v = 1.0 + (x - x0) / (x1 - x0) * 99.0
            return max(1.0, min(100.0, round(v)))

        def redraw():
            cv.delete("all")
            cv.create_line(x0, y, x1, y, fill="#c5cad3", width=6)
            hi = cps_to_x(high.get())
            lo = cps_to_x(low.get())
            if lo > hi:
                lo = hi
            # 两个把手始终显示：左=下限，右=上限，中间即波动范围（自动判断）
            cv.create_line(lo, y, hi, y, fill="#7c6bff", width=6)
            cv.create_oval(lo - 7, y - 7, lo + 7, y + 7,
                           fill="#ffffff", outline="#9aa4b1", width=2)
            cv.create_oval(hi - 7, y - 7, hi + 7, y + 7,
                           fill="#ffffff", outline="#7c6bff", width=2)

        def on_drag(event):
            lo_v = max(1.0, float(low.get()))
            hi_v = max(1.0, float(high.get()))
            lo = cps_to_x(lo_v)
            hi = cps_to_x(hi_v)
            if lo > hi:
                lo = hi
            # 固定模式：只允许单值(lo=hi)，拖到哪就设哪
            try:
                if self.ac_mode[ck].get() == "fix":
                    v = x_to_cps(event.x)
                    high.set("%.1f" % v)
                    low.set("%.1f" % v)
                    redraw()
                    return
            except Exception:
                pass
            # 靠近哪个把手拖哪个：左=下限，右=上限
            # 把下限拖到上限位置=单值不波动(lo==hi)；把上限拖到下限位置=单值
            if abs(event.x - lo) <= abs(event.x - hi):
                v = x_to_cps(event.x)
                if v >= hi_v:
                    high.set("%.1f" % hi_v)
                    low.set("%.1f" % hi_v)
                else:
                    low.set("%.1f" % v)
            else:
                v = x_to_cps(event.x)
                if v <= lo_v:
                    high.set("%.1f" % lo_v)
                    low.set("%.1f" % lo_v)
                else:
                    high.set("%.1f" % v)
            redraw()

        def on_down(event):
            on_drag(event)

        cv.bind("<Button-1>", on_down)
        cv.bind("<B1-Motion>", on_drag)
        # 输入框改值也同步滑块
        def sync(*_a):
            redraw()
        low.trace_add("write", sync)
        high.trace_add("write", sync)
        redraw()
        return cv

    def _make_jitter_slider(self, parent, ck):
        # CPS 风格横线滑块（0-10）：拉到0即关闭，>0开启
        var = self.var_jitter_px[ck]
        w = 200
        cv = tk.Canvas(parent, width=w, height=36, bg=FIELD, highlightthickness=0)
        cv.pack(side="left", padx=(4, 6))
        x0, x1 = 14, w - 14
        y = 18

        def v_to_x(v):
            v = max(0.0, min(10.0, float(v)))
            return x0 + v / 10.0 * (x1 - x0)

        def x_to_v(x):
            v = (x - x0) / (x1 - x0) * 10.0
            return max(0, min(10, round(v)))

        def redraw():
            cv.delete("all")
            cv.create_line(x0, y, x1, y, fill="#c5cad3", width=6)
            px = v_to_x(var.get())
            cv.create_oval(px - 7, y - 7, px + 7, y + 7,
                           fill="#ffffff", outline="#7c6bff", width=2)

        def on_drag(e):
            var.set(str(x_to_v(e.x)))
            redraw()
            try:
                self._save_cfg()
            except Exception:
                pass

        def sync(*_a):
            redraw()

        var.trace_add("write", sync)
        cv.bind("<Button-1>", on_drag)
        cv.bind("<B1-Motion>", on_drag)
        redraw()
        return cv

    def _build_clicker_tab(self, frame):
        padx = 16
        tk.Label(frame, text="AC左右", font=("Microsoft YaHei", 16, "bold"),
                 bg=PANEL, fg=FG).pack(anchor="w", padx=padx, pady=(16, 2))
        tk.Label(frame, text="左键、右键各用一套 CPS（每秒点击次数）。开波动后同一轨道上会出现第二个把手，两把手之间即波动范围。用顶部对应启动键开关。",
                 font=("Microsoft YaHei", 16), bg=PANEL, fg=DIM, wraplength=640,
                 justify="left").pack(anchor="w", padx=padx)

        if not hasattr(self, "var_cps"):
            self.var_cps = {"left": tk.StringVar(value="20.0"), "right": tk.StringVar(value="18.0")}
            self.var_cps_min = {"left": tk.StringVar(value="11.0"), "right": tk.StringVar(value="10.0")}
            self.var_jitter_px = {"left": tk.StringVar(value="3"), "right": tk.StringVar(value="3")}
            self.cps_val_lbl = {}
            self.wave_on = {"left": tk.BooleanVar(value=False), "right": tk.BooleanVar(value=False)}
            self.ac_mode = {"left": tk.StringVar(value="fix"), "right": tk.StringVar(value="fix")}
            self.ac_trig = {"left": tk.StringVar(value="toggle"), "right": tk.StringVar(value="toggle")}
            self._hold_active = {"left": False, "right": False}
            self._hold_pending = {"left": False, "right": False}
            self.ac_jitter = {"left": tk.BooleanVar(value=False), "right": tk.BooleanVar(value=False)}
            self.ac_mine = {"left": tk.BooleanVar(value=False), "right": tk.BooleanVar(value=False)}
            self.ac_use = {"left": tk.BooleanVar(value=False), "right": tk.BooleanVar(value=False)}
            self.ac_move = {"left": tk.BooleanVar(value=False), "right": tk.BooleanVar(value=False)}
            self._mine_active = {"left": False, "right": False}
            self._use_active = {"left": False, "right": False}
            self.ac_mode_cb = {}
            self.ac_trig_cb = {}
            self._lcg_state = 12345
            self._ac_cache = {}
            self.ac_adv = {"left": tk.BooleanVar(value=False), "right": tk.BooleanVar(value=False)}
            self.var_cur_slot_manual = tk.StringVar(value="1")   # 手动当前槽位（左右共用，数字键/滚轮切槽后自动跟随）
            self.ac_adv_game = {"left": tk.BooleanVar(value=False), "right": tk.BooleanVar(value=False)}
            self.ac_adv_slot = {"left": [tk.BooleanVar(value=False) for _ in range(9)],
                                "right": [tk.BooleanVar(value=False) for _ in range(9)]}
            self.ac_adv_ok = {"left": False, "right": False}
            self._adv_widgets = {"left": [], "right": []}
            self._adv_box = {}
            self.ac_adv_on = {}
            self.ac_adv_game_on = {}
            self.ac_adv_calib_btn = {}
            self._cvslot = {}
            self._adv_entry = {}
            self._adv_root = {}
            self.jitter_val_lbl = {}
            self.ac_adv_region_lbl = {}
            self.ac_adv_slot_cbs = {}
            self.ac_adv_ok_btn = {}
            self.ac_adv_cur = {}
            self.ac_adv_diag = {}
            self.slot_region = ""
            self._cur_slot = 1
            self._wheel_last = 0
            self._screen_slot = 0
            self._screen_ts = 0.0
            self._adv_polling = False

        def cps_card(ck, cname, btn):
            card = card_panel(frame, padx=padx, py=(14, 8))
            tk.Label(card, text=cname, font=("Microsoft YaHei", 14, "bold"),
                     bg=FIELD, fg=FG).pack(anchor="w", padx=9, pady=(10, 2))
            # CPS 双滑块条：一条横线两个把手，右侧实时显示 下限~上限 CPS（自动判断：拉开即波动）
            r1 = tk.Frame(card, bg=FIELD)
            r1.pack(fill="x", padx=9, pady=(4, 2))
            tk.Label(r1, text="CPS", bg=FIELD, fg=FG, font=("Microsoft YaHei", 17),
                     width=6, anchor="w").pack(side="left", padx=(0, 8))
            self._make_cps_dual(r1, ck)
            self.cps_val_lbl[ck] = tk.Label(r1, text="", bg=FIELD, fg=ACCENT,
                                            font=("Microsoft YaHei", 16))
            self.cps_val_lbl[ck].pack(side="left", padx=(2, 0))
            def _upd_cps(*_a):
                try:
                    self.cps_val_lbl[ck].config(
                        text="%.1f ~ %.1f CPS" % (float(self.var_cps_min[ck].get()),
                                                  float(self.var_cps[ck].get())))
                except Exception:
                    pass
            self.var_cps[ck].trace_add("write", _upd_cps)
            self.var_cps_min[ck].trace_add("write", _upd_cps)
            _upd_cps()

            # 随机模式 + 触发方式 同一排
            rm = tk.Frame(card, bg=FIELD); rm.pack(fill="x", padx=9, pady=(4, 2))
            tk.Label(rm, text="随机模式", bg=FIELD, fg=FG, font=("Microsoft YaHei", 16)).pack(side="left")
            _st = ttk.Style(self.root)
            _st.configure("ACM.TCombobox", foreground="#222")
            self.ac_mode_cb[ck] = ttk.Combobox(rm, state="readonly", width=9,
                                               font=("Microsoft YaHei", 15), style="ACM.TCombobox",
                                               values=["固定CPS", "随机CPS", "波动CPS", "波动CPS2"])
            self.ac_mode_cb[ck].set({"fix": "固定CPS", "rand": "随机CPS", "wave": "波动CPS", "wave2": "波动CPS2"}
                                    .get(self.ac_mode[ck].get(), "波动CPS2"))
            self.ac_mode_cb[ck].pack(side="left", padx=(8, 0))
            self.ac_mode_cb[ck].bind("<<ComboboxSelected>>",
                                     lambda e, k=ck: (self.ac_mode[k].set(
                                         {"固定CPS": "fix", "随机CPS": "rand", "波动CPS": "wave", "波动CPS2": "wave2"}[
                                             self.ac_mode_cb[k].get()]), self._save_cfg()))
            self.ac_mode[ck].trace_add("write", lambda *a, k=ck: self.ac_mode_cb[k].set(
                {"fix": "固定CPS", "rand": "随机CPS", "wave": "波动CPS", "wave2": "波动CPS2"}
                .get(self.ac_mode[k].get(), "波动CPS2")))
            tk.Label(rm, text="触发方式", bg=FIELD, fg=FG, font=("Microsoft YaHei", 16)).pack(side="left", padx=(14, 0))
            self.ac_trig_cb[ck] = ttk.Combobox(rm, state="readonly", width=9, font=("Microsoft YaHei", 15),
                                               values=["一键开关", "长按模式"])
            self.ac_trig_cb[ck].set("长按模式" if self.ac_trig[ck].get() == "hold" else "一键开关")
            self.ac_trig_cb[ck].pack(side="left", padx=(8, 0))
            self.ac_trig_cb[ck].bind("<<ComboboxSelected>>",
                                     lambda e, k=ck: (self.ac_trig[k].set(
                                         "hold" if self.ac_trig_cb[k].get() == "长按模式" else "toggle"),
                                         self._save_cfg()))
            self.ac_trig[ck].trace_add("write", lambda *a, k=ck: self.ac_trig_cb[k].set(
                "长按模式" if self.ac_trig[k].get() == "hold" else "一键开关"))
            tk.Label(rm, text="一键：按一次开/再按关；长按：按住运行、松开即停",
                     bg=FIELD, fg=DIM, font=("Microsoft YaHei", 14)).pack(side="left", padx=(6, 0))

            # 鼠标抖动：默认开启，CPS风格横线滑块，拉到0即关闭
            rj = tk.Frame(card, bg=FIELD); rj.pack(fill="x", padx=9, pady=(4, 0))
            tk.Label(rj, text="鼠标抖动", bg=FIELD, fg=FG, font=("Microsoft YaHei", 16)).pack(side="left")
            self._make_tip(rj, "？", "默认开启：AC点击时自动轻微模拟鼠标抖动，更接近真人操作。滑块拉到0即关闭。")
            self._make_jitter_slider(rj, ck)
            self.jitter_val_lbl[ck] = tk.Label(rj, text="", bg=FIELD, fg=ACCENT, font=("Microsoft YaHei", 16))
            self.jitter_val_lbl[ck].pack(side="left", padx=(4, 0))
            def _upd_jv(*_a):
                try:
                    _v = int(float(self.var_jitter_px[ck].get()))
                    self.jitter_val_lbl[ck].config(text="关闭" if _v <= 0 else "%d px" % _v)
                except Exception:
                    pass
            self.var_jitter_px[ck].trace_add("write", _upd_jv)
            _upd_jv()

            # 挖掘 / 使用物品 / 移动触发
            r5 = tk.Frame(card, bg=FIELD); r5.pack(fill="x", padx=9, pady=(2, 0))
            tk.Checkbutton(r5, text="挖掘方块", variable=self.ac_mine[ck], command=self._save_cfg,
                           bg=FIELD, activebackground=FIELD, fg=FG, font=("Microsoft YaHei", 16)).pack(side="left")
            self._make_tip(r5, "？", "开启后，AC运行时手动长按真实鼠标左键→持续挖掘方块，松开自动恢复AC连击。")
            tk.Checkbutton(r5, text="使用物品", variable=self.ac_use[ck], command=self._save_cfg,
                           bg=FIELD, activebackground=FIELD, fg=FG, font=("Microsoft YaHei", 16)).pack(side="left", padx=(12, 0))
            self._make_tip(r5, "？", "开启后，AC运行时手动长按真实鼠标右键→长按使用物品（喝药水/金苹果），松开自动恢复AC。")
            tk.Checkbutton(r5, text="移动才AC", variable=self.ac_move[ck], command=self._save_cfg,
                           bg=FIELD, activebackground=FIELD, fg=FG, font=("Microsoft YaHei", 16)).pack(side="left", padx=(12, 0))
            self._make_tip(r5, "？", "开启后，按下W/A/S/D或空格键AC才挥刀，全部松开即停（低延迟）。")

            tk.Label(card, text="绑定按键：" + btn + "（在“主页”设置，左右分开）",
                     bg=FIELD, fg=DIM, font=("Microsoft YaHei", 16)).pack(anchor="w", padx=9, pady=(4, 10))

            # ---- 高级模式（左右独立）：未启动前设置区灰色 ----
            self._adv_entry[ck] = tk.Button(card, text="高级模式 ▸",
                                            command=lambda k=ck: self._toggle_adv_entry(k),
                                            font=("Microsoft YaHei", 15), bg=ACCENT, fg="white",
                                            activebackground=ACCENT, bd=0)
            self._adv_entry[ck].pack(anchor="w", padx=9, pady=(6, 2))
            self._adv_root[ck] = tk.Frame(card, bg=FIELD)
            _atop = tk.Frame(self._adv_root[ck], bg=FIELD); _atop.pack(fill="x", padx=9)
            self.ac_adv_on[ck] = tk.Checkbutton(_atop, text="启动高级模式（槽位筛选）",
                                                variable=self.ac_adv[ck],
                                                command=lambda k=ck: self._on_ac_adv_toggle(k),
                                                font=("Microsoft YaHei", 15), bg=FIELD, fg=FG,
                                                activebackground=FIELD, selectcolor=FIELD)
            self.ac_adv_on[ck].pack(side="left")
            self._make_tip(_atop, "？", "启动后：屏幕识别底部物品栏+滚轮监听确定当前手持槽位；只有打钩的槽位才触发本侧AC，识别不到自动滚轮兜底。")

            advbox = tk.Frame(self._adv_root[ck], bg=FIELD)
            self._adv_box[ck] = advbox

            def _adv_game_chg():
                self._sync_adv_cache()
                try:
                    self._save_cfg()
                except Exception:
                    pass
            self.ac_adv_game_on[ck] = tk.Checkbutton(_atop, text="仅限游戏内使用",
                                                     variable=self.ac_adv_game[ck], command=_adv_game_chg,
                                                     font=("Microsoft YaHei", 15), bg=FIELD, fg=FG,
                                                     activebackground=FIELD, selectcolor=FIELD)
            # game_on 不 pack：启动高级模式后才显示并默认勾选（_set_adv_state 控制）

            # 槽位大框：自绘9个大方框，点选切换（物品栏自动识别，无需手动校准）
            _rsl = tk.Frame(advbox, bg=FIELD)
            _rsl.pack(fill="x", pady=(4, 0))
            tk.Label(_rsl, text="允许触发槽位（1-9）：", font=("Microsoft YaHei", 15), bg=FIELD, fg=FG).pack(anchor="w")
            self._cvslot[ck] = tk.Canvas(advbox, width=9 * 42, height=52, bg=FIELD, highlightthickness=0)
            self._cvslot[ck].pack(anchor="w", pady=(2, 2))
            self.ac_adv_slot_cbs[ck] = {}
            _cpos = [(0, 0, 0, 0)] * 9
            def _draw_slots():
                _cv = self._cvslot[ck]
                _cv.delete("all")
                for _i in range(9):
                    _x = 2 + _i * 42
                    _cpos[_i] = (_x, 5, _x + 38, 45)
                    _on = self.ac_adv_slot[ck][_i].get()
                    if _on:
                        _fill = "#7c6bff"; _out = "#7c6bff"; _txt = "#ffffff"
                    else:
                        _fill = "#ffffff"; _out = "#7c6bff"; _txt = "#7c6bff"
                    _cv.create_rectangle(_x, 5, _x + 38, 45, fill=_fill, outline=_out, width=2)
                    _cv.create_text(_x + 19, 25, text=str(_i + 1), fill=_txt,
                                    font=("Microsoft YaHei", 18, "bold"))
            def _click_slot(e):
                for _i in range(9):
                    _x0, _y0, _x1, _y1 = _cpos[_i]
                    if _x0 <= e.x <= _x1 and _y0 <= e.y <= _y1:
                        self.ac_adv_slot[ck][_i].set(not self.ac_adv_slot[ck][_i].get())
                        self.ac_adv_ok[ck] = True   # 勾选即应用，无需再点确定
                        _draw_slots()
                        self._sync_adv_cache()
                        try:
                            self._save_cfg()
                        except Exception:
                            pass
                        break
            self._cvslot[ck].bind("<Button-1>", _click_slot)
            _draw_slots()

            _rok = tk.Frame(advbox, bg=FIELD)
            _rok.pack(anchor="w", pady=(2, 0))
            self.ac_adv_ok_btn[ck] = tk.Button(_rok, text="确定（应用勾选）",
                                               command=lambda k=ck: self._ac_adv_confirm(k),
                                               font=("Microsoft YaHei", 14), bg=ACCENT, fg="white",
                                               activebackground=ACCENT)
            self.ac_adv_ok_btn[ck].pack(side="left")
            _calbtn = tk.Button(_rok, text="框选物品栏", command=self._calibrate_slot,
                                font=("Microsoft YaHei", 14), bg="#2a2a2a", fg="#00ff9c",
                                activebackground="#2a2a2a")
            _calbtn.pack(side="left", padx=(10, 0))
            self.ac_adv_cur[ck] = tk.Label(_rok, text="当前槽位：-", font=("Microsoft YaHei", 14),
                                           bg=FIELD, fg="#00ff9c")
            self.ac_adv_cur[ck].pack(side="left", padx=8)
            self.ac_adv_diag[ck] = tk.Label(advbox, text="识别：等待…", font=("Microsoft YaHei", 12),
                                            bg=FIELD, fg="#00ff9c", anchor="w", justify="left")
            self.ac_adv_diag[ck].pack(fill="x", anchor="w", padx=2, pady=(2, 0))
            if ck == "left":
                _ms = tk.Frame(_rok, bg=FIELD)
                _ms.pack(side="left", padx=(12, 0))
                tk.Label(_ms, text="手动槽位：", bg=FIELD, fg=FG, font=("Microsoft YaHei", 14)).pack(side="left")
                _ms_cb = ttk.Combobox(_ms, values=[str(i) for i in range(1, 10)], width=3, state="readonly",
                                      font=("Microsoft YaHei", 14))
                _ms_cb.set(self.var_cur_slot_manual.get())
                _ms_cb.pack(side="left")
                def _set_manual(v):
                    try:
                        self.var_cur_slot_manual.set(_ms_cb.get())
                        self._cur_slot = int(_ms_cb.get())
                        self._sync_adv_cache()
                        self._save_cfg()
                    except Exception:
                        pass
                _ms_cb.bind("<<ComboboxSelected>>", lambda e: _set_manual(_ms_cb.get()))
            self._adv_widgets[ck].append(self.ac_adv_ok_btn[ck])
            self._set_adv_state(ck, "disabled")

        cps_card("left", "左键连点", "鼠标前侧键(默认)")
        cps_card("right", "右键连点", "鼠标后侧键(默认)")

        tk.Label(frame, text="CPS 即每秒点击次数，拖动两个把手：左=下限、右=上限；上下限相同时为单一CPS，拉开即自动波动。",
                 font=("Microsoft YaHei", 16), bg=PANEL, fg=DIM).pack(anchor="w", padx=padx, pady=(10, 16))

    def _build_spin_tab(self, frame):
        padx = 16
        tk.Label(frame, text="转圈", font=("Microsoft YaHei", 16, "bold"),
                 bg=PANEL, fg=FG).pack(anchor="w", padx=padx, pady=(16, 2))
        tk.Label(frame, text="启动后独立线程高频移动鼠标，让游戏视角瞬间高速水平旋转（可同时上下摇摆）；再按一次启动键停止。",
                 font=("Microsoft YaHei", 16), bg=PANEL, fg=DIM, wraplength=640,
                 justify="left").pack(anchor="w", padx=padx)

        # 方向卡片
        d_card = card_panel(frame, padx=padx, py=(16, 8))
        tk.Label(d_card, text="转动方向", font=("Microsoft YaHei", 14, "bold"),
                 bg=FIELD, fg=FG).pack(anchor="w", padx=9, pady=(10, 2))
        drow = tk.Frame(d_card, bg=FIELD)
        drow.pack(fill="x", padx=9, pady=(4, 12))
        self.spin_dir_btns = {}
        for dk, dn in (("left", "左转（视角向左）"), ("right", "右转（视角向右）")):
            btn, setter = self._make_pill_btn(drow, dn, lambda d=dk: self._set_spin_dir(d),
                                              w=150, h=32, r=16)
            btn.pack(side="left", padx=(0, 10))
            self.spin_dir_btns[dk] = setter
        self.spin_dir_btns["right"](True)   # 默认右转

        # 速度卡片
        s_card = card_panel(frame, padx=padx, py=(8, 8))
        tk.Label(s_card, text="转动速度", font=("Microsoft YaHei", 14, "bold"),
                 bg=FIELD, fg=FG).pack(anchor="w", padx=9, pady=(10, 2))
        srow = tk.Frame(s_card, bg=FIELD)
        srow.pack(fill="x", padx=9, pady=(4, 12))
        tk.Label(srow, text="每次移动(像素)", bg=FIELD, fg=FG,
                 font=("Microsoft YaHei", 17)).pack(side="left", padx=(0, 8))
        self.var_spin_speed = tk.StringVar(value="30")
        _s1, _s2 = rounded_spinbox(srow, width=8, textvariable=self.var_spin_speed,
                                   from_=1, to=500, increment=1)
        _s1.pack(side="left")
        tk.Label(srow, text="值越大转得越快（起步即高速，可调到100以上）",
                 bg=FIELD, fg=DIM, font=("Microsoft YaHei", 16)).pack(side="left", padx=(10, 0))

        # 上下摇摆卡片
        w_card = card_panel(frame, padx=padx, py=(8, 8))
        tk.Label(w_card, text="上下摇摆", font=("Microsoft YaHei", 14, "bold"),
                 bg=FIELD, fg=FG).pack(anchor="w", padx=9, pady=(10, 2))
        wrow = tk.Frame(w_card, bg=FIELD)
        wrow.pack(fill="x", padx=9, pady=(2, 2))
        tk.Label(wrow, text="开关：", bg=FIELD, fg=FG,
                 font=("Microsoft YaHei", 17)).pack(side="left", padx=(0, 8))
        self.swing_btns = {}
        for sk, sn in (("off", "关"), ("on", "开")):
            btn, setter = self._make_pill_btn(wrow, sn, lambda k=sk: self._set_spin_swing(k),
                                              w=70, h=30, r=15)
            btn.pack(side="left", padx=(0, 6))
            self.swing_btns[sk] = setter
        self.swing_btns["on"](True)         # 默认开启
        arow = tk.Frame(w_card, bg=FIELD)
        arow.pack(fill="x", padx=9, pady=(6, 12))
        tk.Label(arow, text="摇摆幅度(像素)", bg=FIELD, fg=FG,
                 font=("Microsoft YaHei", 17)).pack(side="left", padx=(0, 8))
        self.var_spin_amp = tk.StringVar(value="15")
        _a1, _a2 = rounded_spinbox(arow, width=8, textvariable=self.var_spin_amp,
                                   from_=1, to=120, increment=1)
        _a1.pack(side="left")
        tk.Label(arow, text="转圈同时视角上下摆动（幅度越大摆得越明显，建议 5~30，想大幅摇摆直接拉高）",
                 bg=FIELD, fg=DIM, font=("Microsoft YaHei", 16)).pack(side="left", padx=(10, 0))

        tk.Label(frame, text="运行方式：按一次顶部“转圈”启动键 → 视角瞬间开始高速旋转（开启摇摆时同时上下摆动）；再按一次 → 停止。游戏中可按 F9 紧急全停。",
                 font=("Microsoft YaHei", 16), bg=PANEL, fg=DIM).pack(anchor="w", padx=padx, pady=(12, 16))

    # ------------------------------------------------------ 自动搭路（半自动）
    def _build_bridge_tab(self, frame):
        padx = 18
        tk.Label(frame, text="自动搭路（测试中）", font=("Microsoft YaHei", 17, "bold"),
                 bg=PANEL, fg=FG).pack(anchor="w", padx=padx, pady=(18, 2))
        # 测试标注横幅
        warn = RoundedCard(frame, radius=8, fill=RED_BG, padx=9, pady=6,
                           bg=PANEL, outline=RED)
        warn.pack(fill="x", padx=padx, pady=(6, 2))
        tk.Label(warn.body, text="功能未完善，需要个人尝试调整参数 —— 半自动搭路（对准脚下、手持方块后按启动键）",
                 font=("Microsoft YaHei", 15, "bold"), bg=RED_BG, fg=RED).pack(anchor="w")
        tk.Label(frame,
                 text="半自动（纯键鼠模拟，适合网易布吉岛，不读内存）：先手动把鼠标准星对准脚前方要放方块的位置（软件锁定你的视角、不碰鼠标）；启动后软件只做 A/D 对称微调 + 右键放方块，前进/后退由你自己控制。",
                 font=("Microsoft YaHei", 17), bg=PANEL, fg=SUB, wraplength=640, justify="left"
                 ).pack(anchor="w", padx=padx)



        # 参数卡片：模式选择
        pc = card_panel(frame, padx=padx, py=(8, 4))
        tk.Label(pc, text="搭路模式", font=("Microsoft YaHei", 14, "bold"),
                 bg=FIELD, fg=FG).pack(anchor="w", padx=9, pady=(10, 2))
        pm = tk.Frame(pc, bg=FIELD)
        pm.pack(fill="x", padx=9, pady=(2, 8))
        tk.Label(pm, text="模式：", bg=FIELD, fg=FG, font=("Microsoft YaHei", 17)
                 ).pack(side="left", padx=(0, 6))
        self.bridge_mode = tk.StringVar(value="moon")
        tk.Radiobutton(pm, text="半自动月步(ASD微调)", variable=self.bridge_mode, value="moon",
                       command=self._on_bridge_mode_change,
                       bg=FIELD, fg=FG, activebackground=FIELD, activeforeground=FG,
                       selectcolor="#ffffff", font=("Microsoft YaHei", 17)).pack(side="left", padx=(0, 14))
        tk.Radiobutton(pm, text="自动蹲连(Shift+S+放方块)", variable=self.bridge_mode, value="squat",
                       command=self._on_bridge_mode_change,
                       bg=FIELD, fg=FG, activebackground=FIELD, activeforeground=FG,
                       selectcolor="#ffffff", font=("Microsoft YaHei", 17)).pack(side="left")
        pm2 = tk.Frame(pc, bg=FIELD)
        pm2.pack(fill="x", padx=9, pady=(0, 8))
        tk.Radiobutton(pm2, text="全自动(纯键鼠·不读屏·自动正前方搭路)", variable=self.bridge_mode, value="auto",
                       command=self._on_bridge_mode_change,
                       bg=FIELD, fg=FG, activebackground=FIELD, activeforeground=FG,
                       selectcolor="#ffffff", font=("Microsoft YaHei", 17)).pack(side="left")
        # 月步参数卡片
        self.moon_card = card_panel(frame, padx=padx, py=(4, 4))
        tk.Label(self.moon_card, text="半自动月步参数（A/D/S 各自 ms + 切换延迟）", font=("Microsoft YaHei", 15, "bold"),
                 bg=FIELD, fg=FG).pack(anchor="w", padx=9, pady=(8, 4))
        prow2 = tk.Frame(self.moon_card, bg=FIELD)
        prow2.pack(fill="x", padx=9, pady=(4, 4))
        tk.Label(prow2, text="右键连点间隔(ms)", bg=FIELD, fg=FG, font=("Microsoft YaHei", 17)
                 ).pack(side="left", padx=(0, 8))
        self.var_bridge_right = tk.StringVar(value="25")
        _b, _s = rounded_spinbox(prow2, width=7, from_=5, to=200, increment=5,
                                   textvariable=self.var_bridge_right)
        _b.pack(side="left")
        self.lbl_bridge_cps = tk.Label(prow2, text="≈ 40 CPS（独立高频线程，建议不超过40）",
                                       bg=FIELD, fg=RED, font=("Microsoft YaHei", 13, "bold"))
        self.lbl_bridge_cps.pack(side="left", padx=(10, 0))
        prow3 = tk.Frame(self.moon_card, bg=FIELD)
        prow3.pack(fill="x", padx=9, pady=(4, 4))
        tk.Label(prow3, text="左A(ms)：", bg=FIELD, fg=FG, font=("Microsoft YaHei", 17)
                 ).pack(side="left", padx=(0, 4))
        self.var_bridge_a_ms = tk.StringVar(value="30")
        _b, _s = rounded_spinbox(prow3, width=6, from_=0, to=500, increment=5,
                                   textvariable=self.var_bridge_a_ms)
        _b.pack(side="left", padx=(0, 12))
        tk.Label(prow3, text="右D(ms)：", bg=FIELD, fg=FG, font=("Microsoft YaHei", 17)
                 ).pack(side="left", padx=(0, 4))
        self.var_bridge_d_ms = tk.StringVar(value="30")
        _b, _s = rounded_spinbox(prow3, width=6, from_=0, to=500, increment=5,
                                   textvariable=self.var_bridge_d_ms)
        _b.pack(side="left", padx=(0, 12))
        tk.Label(prow3, text="后S(ms)：", bg=FIELD, fg=FG, font=("Microsoft YaHei", 17)
                 ).pack(side="left", padx=(0, 4))
        self.var_bridge_s_ms = tk.StringVar(value="45")
        _b, _s = rounded_spinbox(prow3, width=6, from_=0, to=500, increment=10,
                                   textvariable=self.var_bridge_s_ms)
        _b.pack(side="left", padx=(0, 12))
        prow3b = tk.Frame(self.moon_card, bg=FIELD)
        prow3b.pack(fill="x", padx=9, pady=(4, 10))
        tk.Label(prow3b, text="切换延迟(ms)：", bg=FIELD, fg=FG, font=("Microsoft YaHei", 17)
                 ).pack(side="left", padx=(0, 4))
        self.var_bridge_switch_ms = tk.StringVar(value="40")
        _b, _s = rounded_spinbox(prow3b, width=6, from_=0, to=500, increment=10,
                                   textvariable=self.var_bridge_switch_ms)
        _b.pack(side="left", padx=(0, 12))
        tk.Label(prow3b, text="ms（每个键按完后等多久再切下一个键，自己调节奏防偏）",
                 bg=FIELD, fg=DIM, font=("Microsoft YaHei", 16)).pack(side="left")

        # 蹲连参数卡片
        self.squat_card = card_panel(frame, padx=12, py=(4, 4))
        self.squat_card.pack_forget()
        tk.Label(self.squat_card, text="自动蹲连参数", font=("Microsoft YaHei", 15, "bold"),
                 bg=FIELD, fg=FG).pack(anchor="w", padx=9, pady=(8, 4))
        sq2 = tk.Frame(self.squat_card, bg=FIELD)
        sq2.pack(fill="x", padx=9, pady=(4, 4))
        tk.Label(sq2, text="Shift按住(ms)：", bg=FIELD, fg=FG, font=("Microsoft YaHei", 17)
                 ).pack(side="left", padx=(0, 4))
        self.var_squat_shift_ms = tk.StringVar(value="150")
        _b, _s = rounded_spinbox(sq2, width=6, from_=0, to=2000, increment=10,
                                   textvariable=self.var_squat_shift_ms)
        _b.pack(side="left", padx=(0, 12))
        tk.Label(sq2, text="切换延迟(ms)：", bg=FIELD, fg=FG, font=("Microsoft YaHei", 17)
                 ).pack(side="left", padx=(0, 4))
        self.var_squat_switch_ms = tk.StringVar(value="120")
        _b, _s = rounded_spinbox(sq2, width=6, from_=0, to=2000, increment=10,
                                   textvariable=self.var_squat_switch_ms)
        _b.pack(side="left", padx=(0, 12))
        tk.Label(self.squat_card,
                 text="S(后退)与右键(放方块)全程持续按住；Shift 每搭一格点按一次(按住Shift时长→松开→切换延迟→再按)。",
                 bg=FIELD, fg=DIM, font=("Microsoft YaHei", 16), wraplength=640, justify="left"
                 ).pack(anchor="w", padx=9, pady=(4, 10))

        # 全自动参数卡片（复用月步的 A/D/S + 右键间隔变量，选中才显示）
        self.auto_card = card_panel(frame, padx=padx, py=(4, 4))
        tk.Label(self.auto_card, text="全自动搭路参数（持续后退 + 右键按CPS点击放方块，一路铺开）",
                 font=("Microsoft YaHei", 15, "bold"), bg=FIELD, fg=FG).pack(anchor="w", padx=9, pady=(8, 4))
        tk.Label(self.auto_card,
                 text="无需手动对准：软件持续按住 S 后退、右键按你设定的 CPS 连续点击放方块（MC标准搭路），一路铺开最顺畅。搭路前先把准星对准正前方即可。",
                 bg=FIELD, fg=SUB, font=("Microsoft YaHei", 16), wraplength=520, justify="left"
                 ).pack(anchor="w", padx=9, pady=(2, 4))
        # A(左移) 时长
        ap2 = tk.Frame(self.auto_card, bg=FIELD); ap2.pack(fill="x", padx=9, pady=(6, 3))
        tk.Label(ap2, text="A(左移)时长ms：", bg=FIELD, fg=FG, font=("Microsoft YaHei", 17)
                 ).pack(side="left", padx=(0, 4))
        _b, _s = rounded_spinbox(ap2, width=6, from_=0, to=500, increment=10, textvariable=self.var_bridge_a_ms)
        _b.pack(side="left", padx=(0, 14))
        # D(右移) 时长
        tk.Label(ap2, text="D(右移)时长ms：", bg=FIELD, fg=FG, font=("Microsoft YaHei", 17)
                 ).pack(side="left", padx=(0, 4))
        _b, _s = rounded_spinbox(ap2, width=6, from_=0, to=500, increment=10, textvariable=self.var_bridge_d_ms)
        _b.pack(side="left")
        # 切换延迟
        ap2b = tk.Frame(self.auto_card, bg=FIELD); ap2b.pack(fill="x", padx=9, pady=(3, 4))
        tk.Label(ap2b, text="切换延迟(ms)：", bg=FIELD, fg=FG, font=("Microsoft YaHei", 17)
                 ).pack(side="left", padx=(0, 4))
        _b, _s = rounded_spinbox(ap2b, width=6, from_=0, to=500, increment=10, textvariable=self.var_bridge_switch_ms)
        _b.pack(side="left", padx=(0, 12))
        tk.Label(ap2b, text="ms（搭路帧间隔，越小越快；S持续后退+右键持续连放）",
                 bg=FIELD, fg=DIM, font=("Microsoft YaHei", 16)).pack(side="left")
        # 右键点击 CPS
        ap2c = tk.Frame(self.auto_card, bg=FIELD); ap2c.pack(fill="x", padx=9, pady=(3, 3))
        self.var_bridge_right_cps = tk.StringVar(value="40")
        tk.Label(ap2c, text="右键点击 CPS：", bg=FIELD, fg=FG, font=("Microsoft YaHei", 17)
                 ).pack(side="left", padx=(0, 4))
        _b, _s = rounded_spinbox(ap2c, width=6, from_=1, to=100, increment=1,
                                 textvariable=self.var_bridge_right_cps)
        _b.pack(side="left", padx=(0, 12))
        self.lbl_auto_right_cps = tk.Label(ap2c, text="≈ 40 次/秒", bg=FIELD, fg=DIM,
                                           font=("Microsoft YaHei", 16))
        self.lbl_auto_right_cps.pack(side="left")
        tk.Label(self.auto_card,
                 text="A/D 是每轮微移回中时长：往右歪就把 A 调大，往左歪就把 D 调大；设 0 则不微移（纯直线）。搭路前把准星对准正前方。",
                 bg=FIELD, fg=DIM, font=("Microsoft YaHei", 16), wraplength=520, justify="left"
                 ).pack(anchor="w", padx=9, pady=(2, 8))
        self.auto_card.pack_forget()

        # self.squat_card 默认不 pack，选蹲连才显示

        tk.Label(frame,
                 text="运行方式：在“主页”给 自动搭路 绑定启动键；按一次 → 自动搭路开始（对准脚下，手持方块）；再按一次 → 停止。游戏中可按 F9 紧急全停、F10 强制退出。",
                 font=("Microsoft YaHei", 16), bg=PANEL, fg=DIM, wraplength=640, justify="left"
                 ).pack(anchor="w", padx=padx, pady=(12, 16))

    def _on_bridge_mode_change(self):
        """切换搭路模式：月步/蹲连/全自动/屏幕监测 四卡互斥，选中哪个只显示哪个。"""
        mode = self.bridge_mode.get()
        for _c in (self.moon_card, self.squat_card, getattr(self, "auto_card", None)):
            if _c is not None:
                _c.pack_forget()
        if mode == "squat":
            self.squat_card.pack(fill="x", padx=12, pady=(4, 4))
        elif mode == "auto":
            self.auto_card.pack(fill="x", padx=12, pady=(4, 4))
        else:
            self.moon_card.pack(fill="x", padx=12, pady=(4, 4))

    def _set_spin_dir(self, d):
        self.spin_dir = d
        for dk, setter in self.spin_dir_btns.items():
            setter(dk == d)

    def _set_spin_swing(self, k):
        self.spin_swing = (k == "on")
        for sk, setter in self.swing_btns.items():
            setter(sk == k)

    def _build_poem_tab(self, frame):
        padx = 16
        tk.Label(frame, text="诗情画意", font=("Microsoft YaHei", 16, "bold"),
                 bg=PANEL, fg=FG).pack(anchor="w", padx=padx, pady=(16, 2))
        tk.Label(frame, text="六个模式二选一：①固定序列 = T、@、空格空格、6、4、回车；②随机诗句 = 随机一条（不重复）；③嘴臭模式 = 金句随机一条（不重复）；④自定义 = 自己填写内容（可随机或按顺序）；⑤齐静春 = 按顺序逐句（断点续传）；⑥大爱仙尊 = 按顺序逐句（断点续传）。均以 T、@、空格开头，回车结束。",
                 font=("Microsoft YaHei", 16), bg=PANEL, fg=DIM, wraplength=680, justify="left"
                 ).pack(anchor="w", padx=padx)

        # 模式卡片
        m_card = card_panel(frame, padx=padx, py=(12, 8))
        tk.Label(m_card, text="模式", font=("Microsoft YaHei", 14, "bold"),
                 bg=FIELD, fg=FG).pack(anchor="w", padx=9, pady=(10, 2))
        mrow = tk.Frame(m_card, bg=FIELD)
        mrow.pack(fill="x", padx=9, pady=(4, 12))
        self.poem_mode_btns = {}
        _modes = [(POEM_MODE_FIXED, "固定序列"),
                  (POEM_MODE_RANDOM, "随机诗句"),
                  (POEM_MODE_INSULT, "嘴臭模式"),
                  (POEM_MODE_CUSTOM, "自定义模式"),
                  (POEM_MODE_QJC, "齐静春"),
                  (POEM_MODE_DAX, "大爱仙尊")]
        for c in range(3):
            mrow.grid_columnconfigure(c, weight=1, uniform="mode")
        for i, (mk, mt) in enumerate(_modes):
            btn, setter = self._make_pill_btn(mrow, mt, lambda m=mk: self._set_poem_mode(m),
                                              w=200, h=34, r=17)
            btn.grid(row=i // 3, column=i % 3, padx=2, pady=2, sticky="nsew")
            self.poem_mode_btns[mk] = setter
        self.poem_mode_btns[POEM_MODE_FIXED](True)   # 默认固定序列

        # 自定义内容卡片（仅自定义模式显示）
        self.custom_card = card_panel(frame, padx=padx, py=(0, 8))
        tk.Label(self.custom_card, text="自定义内容（每行一句，留空则使用默认群宣文案）",
                 font=("Microsoft YaHei", 15, "bold"), bg=FIELD, fg=FG
                 ).pack(anchor="w", padx=9, pady=(8, 2))
        self.var_custom_text = tk.Text(self.custom_card, height=5, wrap="word",
                                       bg=FIELD, fg=FG, insertbackground=ACCENT,
                                       relief="flat", bd=0, highlightthickness=0,
                                       padx=2, pady=2,
                                       font=("Microsoft YaHei", 17))
        self.var_custom_text.pack(fill="x", padx=9, pady=(4, 12))
        _saved_custom = self._cfg.get("poem_custom")
        self.var_custom_text.insert("1.0", _saved_custom if _saved_custom else "\n".join(CUSTOM_FALLBACK))
        self.var_custom_seq = tk.BooleanVar(value=bool(self._cfg.get("poem_custom_seq", True)))   # True=随机抽取, False=按文本顺序
        self.chk_custom_seq = tk.Checkbutton(
            self.custom_card, text="随机抽取（取消勾选则按文本顺序逐句，断点续传）",
            variable=self.var_custom_seq, command=self._on_custom_seq_toggle,
            bg=FIELD, fg=FG, selectcolor="#ffffff", activebackground=FIELD,
            activeforeground=FG, font=("Microsoft YaHei", 17))
        self.chk_custom_seq.pack(anchor="w", padx=9, pady=(0, 10))
        self.custom_card.pack_forget()

        # 间隔卡片
        g_card = card_panel(frame, padx=padx, py=(16, 8))
        self.g_card = g_card
        tk.Label(g_card, text="每轮间隔", font=("Microsoft YaHei", 14, "bold"),
                 bg=FIELD, fg=FG).pack(anchor="w", padx=9, pady=(10, 2))
        grow = tk.Frame(g_card, bg=FIELD)
        grow.pack(fill="x", padx=9, pady=(4, 12))
        tk.Label(grow, text="一轮结束后等待", bg=FIELD, fg=FG,
                 font=("Microsoft YaHei", 17)).pack(side="left", padx=(0, 8))
        self.var_poem_gap = tk.StringVar(value="2.3")
        _b, _s = rounded_spinbox(grow, width=6, from_=0.1, to=300, increment=0.1,
                                   format="%.1f", textvariable=self.var_poem_gap)
        _b.pack(side="left")
        tk.Label(grow, text="秒再重复下一轮（默认 2.3 秒，可自行修改）",
                 bg=FIELD, fg=DIM, font=("Microsoft YaHei", 16)).pack(side="left", padx=(8, 0))

        tk.Label(frame, text="运行方式：按一次顶部“诗情画意”启动键开始循环；再按一次会在“本轮流程完整跑完后”停止，不中途打断；F9 立即强制停。",
                 font=("Microsoft YaHei", 16), bg=PANEL, fg=DIM).pack(anchor="w", padx=padx, pady=(12, 16))

    def _set_poem_mode(self, mode):
        self.poem_mode = mode
        for mk, setter in self.poem_mode_btns.items():
            setter(mk == mode)
        if mode == POEM_MODE_CUSTOM:
            self.custom_card.pack(fill="x", padx=12, pady=(0, 8), before=self.g_card)
        else:
            self.custom_card.pack_forget()
        names = {POEM_MODE_FIXED: "固定序列", POEM_MODE_RANDOM: "随机诗句",
                 POEM_MODE_INSULT: "嘴臭模式", POEM_MODE_CUSTOM: "自定义模式",
                 POEM_MODE_QJC: "齐静春", POEM_MODE_DAX: "大爱仙尊"}
        self.lbl_status.config(text="诗情画意已切换到「%s」模式。" % names.get(mode, mode))

    def _build_rod_tab(self, frame):
        padx = 18
        self.rod_unlocked = False

        # ---- 锁定面板：未输入正确密码前，鱼竿参数不可见也不可改 ----
        self.rod_lock = tk.Frame(frame, bg=PANEL)
        self.rod_lock.pack(fill="both", expand=True)
        tk.Label(self.rod_lock, text="鱼竿设置已锁定", font=("Microsoft YaHei", 14, "bold"),
                 bg=PANEL, fg=FG).pack(pady=(70, 6))
        tk.Label(self.rod_lock, text="输入密码后才能查看和修改鱼竿参数",
                 font=("Microsoft YaHei", 17), bg=PANEL, fg=DIM).pack()
        pwrow = tk.Frame(self.rod_lock, bg=PANEL)
        pwrow.pack(pady=(18, 4))
        self.rod_pw = tk.Entry(pwrow, width=12, show="*", bg="#ffffff", fg=FG,
                               insertbackground=FG, relief="flat", highlightthickness=1,
                               highlightbackground=BORDER, highlightcolor=ACCENT,
                               font=("Microsoft YaHei", 12), justify="center")
        self.rod_pw.pack(side="left", ipady=0)
        self.rod_pw.bind("<Return>", lambda e: self._unlock_rod())
        tk.Button(pwrow, text="解锁", command=self._unlock_rod,
                  bg=ACCENT, fg="white", activebackground=ACCENT2, activeforeground="white",
                  relief="flat", padx=11, pady=2, font=("Microsoft YaHei", 15, "bold"),
                  cursor="hand2").pack(side="left", padx=(8, 0))
        tk.Label(self.rod_lock, text="解锁后本窗口内可一直查看与修改",
                 font=("Microsoft YaHei", 16), bg=PANEL, fg=DIM).pack(pady=(6, 0))

        # ---- 鱼竿内容（解锁后显示）----
        content = tk.Frame(frame, bg=PANEL)
        self.rod_content = content
        tk.Label(content, text="鱼竿", font=("Microsoft YaHei", 16, "bold"),
                 bg=PANEL, fg=FG).pack(anchor="w", padx=14, pady=(16, 6))
        editor = card_panel(content, padx=12, py=(0, 12), radius=14, inner_padx=9, inner_pady=9)
        top = tk.Frame(editor, bg=PANEL)
        top.pack(fill="x", padx=0, pady=(2, 6))

        rset = tk.Frame(top, bg=PANEL)
        rset.pack(side="right")
        self.var_use_std = tk.BooleanVar(value=False)
        self.chk_std = tk.Checkbutton(rset, text="使用标准延迟", variable=self.var_use_std,
                                      command=self._on_std_toggle, bg=PANEL, fg=FG,
                                      selectcolor="#ffffff", activebackground=PANEL,
                                      activeforeground=FG, font=("Microsoft YaHei", 17))
        self.chk_std.pack(side="left")
        self.var_std_ms = tk.StringVar(value="50")
        _b, self.spin_std = rounded_spinbox(rset, width=5, from_=1, to=60000, increment=1,
                                              textvariable=self.var_std_ms)
        _b.pack(side="left", padx=(4, 2))
        self.spin_std.config(state="disabled")
        tk.Label(rset, text="毫秒", bg=PANEL, fg=DIM,
                 font=("Microsoft YaHei", 16)).pack(side="left", padx=(0, 4))

        # 第二行：宏颜色选择（避免顶部一行过宽被卡片裁剪）
        colorrow = tk.Frame(editor, bg=PANEL)
        colorrow.pack(fill="x", padx=2, pady=(4, 0))
        tk.Label(colorrow, text="宏颜色", bg=PANEL, fg=DIM,
                 font=("Microsoft YaHei", 16)).pack(side="left", padx=(0, 4))
        self.swatch = tk.Label(colorrow, text="  ", bg=COLOR_MAP["红"], font=("Microsoft YaHei", 16))
        self.swatch.pack(side="left", padx=(0, 4))
        self.var_color = tk.StringVar(value="红")
        cb_color = ttk.Combobox(colorrow, values=COLOR_CHOICES, width=4, state="readonly",
                                textvariable=self.var_color, font=("Microsoft YaHei", 17))
        cb_color.bind("<<ComboboxSelected>>", lambda e: self.swatch.config(bg=COLOR_MAP[self.var_color.get()]))
        cb_color.pack(side="left")

        sub = tk.Frame(editor, bg=PANEL)
        sub.pack(fill="x", padx=0)
        tk.Label(sub, text="每格：按一下该键，然后等待该格延迟。不勾选“标准延迟”时每格用各自延迟；勾选则全部用统一延迟。",
                 font=("Microsoft YaHei", 16), bg=PANEL, fg=DIM, wraplength=620,
                 justify="left").pack(anchor="w")

        self.macro_body = tk.Frame(editor, bg=PANEL)
        self.macro_body.pack(fill="x", padx=2, pady=(8, 4))
        for c in range(4):
            self.macro_body.grid_columnconfigure(c, weight=1, uniform="cell")
        self.action_rows = []

        ctl = tk.Frame(editor, bg=PANEL)
        ctl.pack(fill="x", padx=2, pady=(6, 4))
        tk.Button(ctl, text="＋ 添加动作", command=self._add_action_row,
                  bg=ACCENT, fg="white", activebackground=ACCENT2,
                  relief="flat", padx=6, pady=1, font=("Microsoft YaHei", 17),
                  cursor="hand2").pack(side="left")
        tk.Button(ctl, text="📋 粘贴导入", command=self._import_actions,
                  bg=BTN_BG, fg=FG, activebackground=BTN_HVR, relief="flat",
                  padx=5, pady=1, font=("Microsoft YaHei", 17)).pack(side="left", padx=(6, 0))
        tk.Button(ctl, text="▲ 上移", command=lambda: self._move_action(-1),
                  bg=BTN_BG, fg=FG, activebackground=BTN_HVR, relief="flat",
                  padx=5, pady=1, font=("Microsoft YaHei", 17)).pack(side="left", padx=(6, 0))
        tk.Button(ctl, text="▼ 下移", command=lambda: self._move_action(1),
                  bg=BTN_BG, fg=FG, activebackground=BTN_HVR, relief="flat",
                  padx=5, pady=1, font=("Microsoft YaHei", 17)).pack(side="left", padx=(6, 0))

        looprow = tk.Frame(editor, bg=PANEL)
        looprow.pack(fill="x", padx=2, pady=(6, 0))
        tk.Label(looprow, text="循环次数(0=无限)", bg=PANEL, fg=FG,
                 font=("Microsoft YaHei", 17)).pack(side="left", padx=(0, 6))
        self.var_loops = tk.StringVar(value="0")
        _b, _s = rounded_spinbox(looprow, width=7, from_=0, to=10000, textvariable=self.var_loops)
        _b.pack(side="left")

        tk.Label(editor, text="运行方式：按一次顶部“鱼竿”启动键开始；再按一次会在“本轮动作跑完后”停止（不中途打断）；F9 立即强制停。",
                 font=("Microsoft YaHei", 16), bg=PANEL, fg=DIM, wraplength=640,
                 justify="left").pack(anchor="w", padx=2, pady=(8, 6))

        # 默认动作序列（与罗技宏示例一致）
        for k, d in (("左键", 10), ("左键", 10), ("8", 1), ("右键", 150), ("1", 1)):
            self._add_action_row(key=k, delay=d)

    def _unlock_rod(self):
        pw = self.rod_pw.get().strip()
        if pw == "206916":
            self.rod_unlocked = True
            self.rod_lock.pack_forget()
            self.rod_content.pack(fill="both", expand=True)
            self.lbl_status.config(text="鱼竿设置已解锁，可查看与修改。")
            # 内容由隐藏切到显示时，grid 几何需重新结算，强制重排避免动作格错位
            self.root.after(30, self._repack_actions)
            self.root.after(160, self._repack_actions)
        else:
            self.lbl_status.config(text="密码错误，无法解锁鱼竿设置。")

    def _make_pill_btn(self, parent, text, command, w=96, h=34, r=17, canvas_bg=FIELD):
        """胶囊形按钮（上下两条横线 + 左右两个半圆弧），简约浅色风；返回 (canvas, 选中状态设置函数)。"""
        c = tk.Canvas(parent, width=w, height=h, bg=canvas_bg, highlightthickness=0,
                      cursor="hand2")
        state = {"active": False, "hover": False}

        def _render():
            c.delete("all")
            if state["active"]:
                fill, fg, ol = ACCENT, "white", ACCENT
            elif state["hover"]:
                fill, fg, ol = BTN_HVR, SUB, BORDER
            else:
                fill, fg, ol = BTN_BG, SUB, BORDER
            pts = [r, 1, w - r, 1, w - 1, 1, w - 1, r, w - 1, h - r, w - 1, h - 1,
                   w - r, h - 1, r, h - 1, 1, h - 1, 1, h - r, 1, r]
            c.create_polygon(pts, smooth=True, fill=fill, outline=ol, width=1)
            c.create_text(w / 2, h / 2, text=text, fill=fg,
                          font=("Microsoft YaHei", 14, "bold"))

        def _set_active(a):
            state["active"] = a
            _render()

        c.bind("<Button-1>", lambda e: command())
        c.bind("<Enter>", lambda e: (state.__setitem__("hover", True), _render()))
        c.bind("<Leave>", lambda e: (state.__setitem__("hover", False), _render()))
        _render()
        return c, _set_active

    def _make_round_btn(self, parent, symbol, w=38, h=32, r=15):
        """圆角矩形（胶囊）按钮：上下两条横线 + 左右圆弧括弧造型，简约浅色风。"""
        c = tk.Canvas(parent, width=w, height=h, bg=PANEL, highlightthickness=0,
                      cursor="hand2")

        def _draw(fill, outline):
            c.delete("all")
            pts = [r, 1, w - r, 1, w - 1, 1, w - 1, r, w - 1, h - r, w - 1, h - 1,
                   w - r, h - 1, r, h - 1, 1, h - 1, 1, h - r, 1, r]
            c.create_polygon(pts, smooth=True, fill=fill, outline=outline, width=1)
            c.create_text(w / 2, h / 2, text=symbol, fill=SUB,
                          font=("Microsoft YaHei", 17))

        _draw(BTN_BG, BORDER)
        c.bind("<Enter>", lambda e: _draw(BTN_HVR, BORDER))
        c.bind("<Leave>", lambda e: _draw(BTN_BG, BORDER))
        c.bind("<Button-1>", lambda e: self._toolbar(symbol))
        return c

    def _toolbar(self, sym):
        self.lbl_status.config(text="「%s」为装饰按钮（对照罗技界面），暂不执行功能。" % sym)

    def _on_std_toggle(self):
        use = self.var_use_std.get()
        self.spin_std.config(state="normal" if use else "disabled")
        for rec in self.action_rows:
            rec["spin"].config(state="disabled" if use else "normal")

    def _add_action_row(self, key="左键", delay=50):
        card = tk.Frame(self.macro_body, bg="#ffffff", highlightbackground=BORDER, highlightthickness=1)
        cb = ttk.Combobox(card, values=KEY_CHOICES, width=9, state="readonly",
                          font=("Microsoft YaHei", 17))
        cb.set(key)
        cb.pack(anchor="w", padx=3, pady=(6, 2))
        dr = tk.Frame(card, bg="#ffffff")
        dr.pack(anchor="w", padx=3, pady=(0, 6))
        dv = tk.StringVar(value=str(delay))
        _b, spin = rounded_spinbox(dr, width=6, from_=1, to=60000, increment=1, textvariable=dv)
        _b.pack(side="left")
        tk.Label(dr, text="毫秒", bg="#ffffff", fg=DIM,
                 font=("Microsoft YaHei", 16)).pack(side="left", padx=(2, 0))
        rec = {"key_var": cb, "delay_var": dv, "spin": spin, "frame": card}
        delb = tk.Button(card, text="✕", command=lambda r=rec: self._del_row(r),
                         bg=BTN_BG, fg=RED, activebackground=RED_BG, relief="flat",
                         font=("Microsoft YaHei", 16))
        delb.place(relx=1.0, rely=0.0, x=-4, y=2, anchor="ne")
        self.action_rows.append(rec)
        card.bind("<Button-1>", lambda e, r=rec: self._select_action(r))
        self._repack_actions()

    def _select_action(self, rec):
        self._selected_row = rec
        self._refresh_row_bg()

    def _refresh_row_bg(self):
        for rec in self.action_rows:
            bg = SEL_BG if (rec is getattr(self, "_selected_row", None)) else "#ffffff"
            rec["frame"].configure(bg=bg)

    def _selected(self):
        s = getattr(self, "_selected_row", None)
        return s if s in self.action_rows else None

    def _move_action(self, delta):
        idx = self._selected_index()
        if idx is None:
            self.lbl_status.config(text="请先点选一个动作格子。")
            return
        new = idx + delta
        if new < 0 or new >= len(self.action_rows):
            return
        self.action_rows[idx], self.action_rows[new] = self.action_rows[new], self.action_rows[idx]
        self._selected_row = self.action_rows[new]
        self._repack_actions()

    def _del_row(self, rec):
        if rec in self.action_rows:
            self.action_rows.remove(rec)
        rec["frame"].destroy()
        if self._selected_row is rec:
            self._selected_row = None
        self._repack_actions()

    def _selected_index(self):
        s = self._selected()
        if s is None:
            return None
        return self.action_rows.index(s)

    def _repack_actions(self):
        for rec in self.action_rows:
            rec["frame"].grid_forget()
        ncols = 4
        for i, rec in enumerate(self.action_rows):
            rec["frame"].grid(row=i // ncols, column=i % ncols, padx=1, pady=1, sticky="nsew")
        self._refresh_row_bg()

    def _import_actions(self):
        from tkinter import simpledialog
        import re
        txt = simpledialog.askstring(
            "粘贴导入序列",
            "粘贴序列，每项格式：键名 延迟毫秒，用分号 / 逗号 / 换行分隔。\n"
            "示例：左键 150; 左键 20; 左键 1; 右键 50\n"
            "键名可用：左键/右键/中键/前侧键(X1)/后侧键(X2)/Space/A/1/F5 等。",
            parent=self.root)
        if not txt:
            return
        items = re.split(r"[;\n,，]+", txt)
        added, bad = 0, 0
        for it in items:
            it = it.strip()
            if not it:
                continue
            parts = it.split()
            if len(parts) == 1:
                key, delay = parts[0], 50
            elif len(parts) >= 2:
                key = parts[0]
                try:
                    delay = int(parts[1])
                except ValueError:
                    delay = 50
            else:
                continue
            if delay < 1:
                delay = 1
            if resolve_action(key) is None:
                bad += 1
                continue
            self._add_action_row(key=key, delay=delay)
            added += 1
        if added:
            self.lbl_status.config(text="导入完成：新增 %d 个动作%s。" %
                                   (added, "，%d 个未识别已跳过" % bad if bad else ""))
        else:
            self.lbl_status.config(text="没有导入任何动作（请按“键名 延迟”格式填写，键名需在下拉可选项中）。")

    # ========================================================== 热键绑定
    def _begin_capture(self, tag):
        self.capture_for = tag
        # 消抖：进入捕获后 400ms 内的按键忽略（覆盖点击“点击绑定”按钮残留的左键）
        self._capture_start = time.time()
        for t in self.btn_hotkey:
            self.btn_hotkey[t].config(
                text=self._hotkey_text(t),
                state="disabled" if t == tag else "normal")
        self.lbl_status.config(text="请按下要绑定的键（鼠标左键/右键/中键/侧键 或 键盘任意键）… 按 Esc 取消")
        self.root.focus_force()

    def _assign_hotkey(self, repr_str):
        if self.capture_for is None:
            return
        # 消抖：捕获开始 400ms 内到达的按键视为按钮点击残留，忽略
        if time.time() - getattr(self, "_capture_start", 0.0) < 0.4:
            return
        tag = self.capture_for
        if tag == "aim":
            self.capture_for = None
            self.aim_hk = repr_str
            self._reset_hotkey_buttons()
            self.lbl_status.config(text="已绑定「%s」为瞄准触发键（按住跟随，松开停止）。"
                                        % hotkey_display(repr_str))
            self._save_cfg()
            try:
                self._refresh_status_panel()
                self.lbl_aim_hk.config(text=self._aim_hk_text(), fg=ACCENT)
            except Exception:
                pass
            return
        if repr_str == "k:ESC":
            self.capture_for = None
            self._reset_hotkey_buttons()
            self.lbl_status.config(text="已取消绑定。")
            return
        self.hotkeys[tag] = repr_str
        if tag.startswith("macro"):
            m = self._macro(self._macro_id_of(tag))
            if m:
                m["hotkey"] = repr_str
        if tag.startswith("script"):
            s = self._script(self._script_id_of(tag))
            if s:
                s["hotkey"] = repr_str
                self._refresh_script_hint(s)
        self.capture_for = None
        self._reset_hotkey_buttons()
        nm = self._func_title(tag)
        self.lbl_status.config(text="已绑定「%s」为「%s」的启动/停止键。" %
                               (hotkey_display(repr_str), nm))
        self._save_cfg()
        try:
            self._refresh_status_panel()
        except Exception:
            pass

    def _reset_hotkey_buttons(self):
        for t in self.btn_hotkey:
            self.btn_hotkey[t].config(text=self._hotkey_text(t), state="normal")

    def _reset_one(self, tag):
        self.capture_for = None
        self.hotkeys[tag] = None
        if tag.startswith("macro"):
            m = self._macro(self._macro_id_of(tag))
            if m:
                m["hotkey"] = None
        if tag.startswith("script"):
            s = self._script(self._script_id_of(tag))
            if s:
                s["hotkey"] = None
                self._refresh_script_hint(s)
        self._reset_hotkey_buttons()
        self.lbl_status.config(text="已重置「%s」的启动/停止键。" % self._func_title(tag))
        self._save_cfg()
        try:
            self._refresh_status_panel()
        except Exception:
            pass

    def _hotkey_text(self, tag):
        r = self.hotkeys.get(tag)
        return hotkey_display(r) if r else "点击绑定"

    # ========================================================== 监听回调
    def _on_mouse_press(self, name):
        # 信息页 CPS：连点未运行时统计真实手点；连点运行时改用模拟输出计数（避免重复）
        if name in ("left", "right") and not self.on_state.get(name, False):
            self.hand_click_count[name] += 1
        self._handle_hotkey("m:" + name)

    def _on_kb_press(self, repr_str):
        self._handle_hotkey(repr_str)

    def _handle_hotkey(self, rep):
        # 本函数由独立监听线程调用：停止/紧急停止/退出直接在此线程执行，
        # 不依赖界面线程消息泵——低配置电脑/游戏全屏导致界面卡顿时按键依然即时生效。
        if self._closing:
            # 关闭流程已触发：由监听线程结束进程（此路径经 F10 实测有效，
            # 主线程 tk 回调内的 os._exit/ExitProcess/sys.exit 均无法终止本进程）
            os._exit(0)
        if self.capture_for is not None:
            self.root.after(0, lambda: self._assign_hotkey(rep))
            return
        if time.time() < self._suppress.get(rep, 0.0):
            return
        if rep == EMERGENCY_QUIT:
            self._thread_quit()
            return
        if rep == EMERGENCY_STOP:
            stopped = self._thread_emergency_stop()
            self.root.after(0, lambda: self._ui_after_emergency(stopped))
            return
        if rep == EMERGENCY_LOCK:
            if not self._hks_disabled:
                # 先像 F9 一样立即停止所有运行中的功能，再全局锁定快捷键（游戏内打字防误触）
                self._thread_emergency_stop()
                self._hks_disabled = True
            else:
                self._hks_disabled = False
            self.root.after(0, lambda: self._ui_after_lock_toggle())
            return
        if self._hks_disabled:
            return  # F12 已禁用全部功能快捷键（打字防误触），再次按 F12 恢复
        if getattr(self, "aim_hk", None) == rep:
            # 瞄准键：按一下开始跟随，再按一下停止
            self._aim_toggle_on = not getattr(self, "_aim_toggle_on", False)
            self.root.after(0, lambda: self._aim_hk_toast())
            return
        for tag in ("left", "right"):
            if self.hotkeys.get(tag) == rep:
                trig = "toggle"
                try:
                    trig = self.ac_trig[tag].get()
                except Exception:
                    pass
                if trig == "hold":
                    # 长按模式：按下沿启动；由检测线程轮询热键是否松开，松开即停。
                    # 防重复调度：热键监听线程与界面调用都可能触发本分支（按下沿偶发
                    # 重复 / 双触发），用 _hold_pending + _hold_active 双标记保证只调度
                    # 一次 toggle、只启动一个 watch，避免 toggle 交替（1s 高cps / 1s 停）。
                    if not self.on_state[tag]:
                        if not self._hold_pending.get(tag, False):
                            self._hold_pending[tag] = True
                            self._hold_active[tag] = True
                            def _start_hold(t=tag):
                                self._hold_pending[t] = False
                                self._toggle(t)
                            self.root.after(0, _start_hold)
                            self._start_ac_hold_watch(tag, rep)
                        return
                    if not self._hold_active.get(tag, False):
                        self._hold_active[tag] = True
                        self._start_ac_hold_watch(tag, rep)
                    return
                if self.on_state[tag]:
                    self._thread_request_stop(tag)
                    self.root.after(0, lambda t=tag: self._ui_after_stop_request(t))
                else:
                    self.root.after(0, lambda t=tag: self._toggle(t))
                return
        for tag in ("rod", "spin", "poem", "bridge", "pearl", "egg", "fire", "firepearl", "eggfire"):
            if self.hotkeys.get(tag) == rep:
                if self.on_state[tag]:
                    self._thread_request_stop(tag)
                    self.root.after(0, lambda t=tag: self._ui_after_stop_request(t))
                else:
                    self.root.after(0, lambda t=tag: self._toggle(t))
                return
        for tag in self._macro_tags():
            if self.hotkeys.get(tag) == rep:
                m = self._macro(self._macro_id_of(tag))
                if m and m["running"]:
                    self._thread_request_stop(tag)
                    self.root.after(0, lambda t=tag: self._ui_after_stop_request(t))
                else:
                    self.root.after(0, lambda t=tag: self._toggle(t))
                return
        for tag in self._script_tags():
            if self.hotkeys.get(tag) == rep:
                s = self._script(self._script_id_of(tag))
                if s and s["running"]:
                    self._thread_request_stop(tag)
                    self.root.after(0, lambda t=tag: self._ui_after_stop_request(t))
                else:
                    self.root.after(0, lambda t=tag: self._toggle(t))
                return

    def _ui_after_lock_toggle(self):
        """F12 禁用/恢复热键后的界面提示。禁用时已像 F9 停止所有功能，需同步刷新界面状态标签。"""
        try:
            if self._hks_disabled:
                for tag in ("left", "right", "rod", "spin", "poem", "bridge",
                            "pearl", "egg", "fire", "firepearl", "eggfire"):
                    try: self._update_state_label(tag)
                    except Exception: pass
                try: self._refresh_macro_state_labels()
                except Exception: pass
                try: self._refresh_script_state_labels()
                except Exception: pass
                self.lbl_status.config(text="热键已禁用：已停止所有功能，快捷键全部锁定（再次按 F12 恢复）")
            else:
                self.lbl_status.config(text="热键已恢复：功能快捷键正常响应（按 F12 可随时禁用）")
        except Exception:
            pass
        try:
            self._refresh_status_panel()
        except Exception:
            pass

    # ---- 以下三个方法在独立监听线程中执行（只做线程安全的操作，不碰界面） ----
    def _thread_request_stop(self, tag):
        """监听线程内请求停止：连点/转圈立即停，鱼竿/诗情画意本轮跑完再停。"""
        if tag == "rod":
            if self.on_state["rod"] and not self.rod_stop_after_round:
                self.rod_stop_after_round = True
            return
        if tag == "poem":
            if self.on_state["poem"] and not self.poem_stop_after_round:
                self.poem_stop_after_round = True
            return
        if tag.startswith("macro"):
            mid = self._macro_id_of(tag)
            m = self._macro(mid)
            if m and m["running"]:
                m["running"] = False
                m["stop_after_round"] = False
            return
        if tag.startswith("script"):
            sid = self._script_id_of(tag)
            s = self._script(sid)
            if s and s["running"]:
                s["running"] = False
                s["stop"] = False
            return
        self.on_state[tag] = False

    def _thread_emergency_stop(self):
        """监听线程内 F9 紧急全停：立即停止全部功能并释放模拟键。"""
        stopped = []
        for tag in ("left", "right", "rod", "spin", "poem", "bridge", "pearl", "egg", "fire", "firepearl", "eggfire"):
            if self.on_state[tag]:
                self.on_state[tag] = False
                stopped.append(FUNCS[tag]["title"])
        for m in self.macros:
            if m["running"]:
                m["running"] = False
                m["stop_after_round"] = False
                stopped.append(m["name"])
        for s in self.scripts:
            if s["running"]:
                s["running"] = False
                s["stop"] = False
                stopped.append(s["name"])
        self.rod_stop_after_round = False
        self.poem_stop_after_round = False
        try:
            for b in ("left", "right", "middle", "x1", "x2"):
                mouse_native.mouse_release(b)
        except Exception:
            pass
        try:
            mouse_native.key_release(mouse_native.NAME_TO_VK["S"])
            mouse_native.key_release(mouse_native.NAME_TO_VK["A"])
            mouse_native.key_release(mouse_native.NAME_TO_VK["D"])
        except Exception:
            pass
        return stopped

    def _thread_quit(self):
        """监听线程内 F10 强制退出：释放所有模拟键后直接结束进程。"""
        for tag in self.on_state:
            self.on_state[tag] = False
        for m in self.macros:
            m["running"] = False
            m["stop_after_round"] = False
        for s in self.scripts:
            s["running"] = False
            s["stop"] = False
        self.rod_stop_after_round = False
        self.poem_stop_after_round = False
        try:
            for b in ("left", "right", "middle", "x1", "x2"):
                mouse_native.mouse_release(b)
        except Exception:
            pass
        try:
            for key_name, _ in getattr(self, "rod_actions", []):
                res = resolve_action(key_name)
                if res and res[0] == "key":
                    mouse_native.key_release(res[1])
        except Exception:
            pass
        try:
            mouse_native.key_release(mouse_native.VK_CONTROL_K)
        except Exception:
            pass
        try:
            mouse_native.key_release(mouse_native.NAME_TO_VK["S"])
            mouse_native.key_release(mouse_native.NAME_TO_VK["A"])
            mouse_native.key_release(mouse_native.NAME_TO_VK["D"])
        except Exception:
            pass
        # 顺手停掉瞄准识别线程（不 join，避免拖慢退出）
        try:
            import aim_detector
            aim_detector.stop()
        except Exception:
            pass
        # 通知监听线程结束进程（主线程 tk 回调内的终止调用在本环境均无效）
        mouse_native.EXIT_REQUESTED[0] = True

    # ---- 以下在界面线程执行（监听线程通过 after 调度来刷新 UI） ----
    def _ui_after_emergency(self, stopped):
        for tag in ("left", "right", "rod", "spin", "poem", "bridge"):
            self._update_state_label(tag)
        self._refresh_macro_state_labels()
        for m in getattr(self, "macros", []):
            self._refresh_macro_hint(m)
        self._refresh_script_state_labels()
        for s in getattr(self, "scripts", []):
            self._refresh_script_hint(s)
        if stopped:
            self.lbl_status.config(text="紧急停止（F9）：已停止 " + "、".join(stopped) + "。")
        else:
            self.lbl_status.config(text="紧急停止（F9）：当前没有运行中的功能。")

    def _ui_after_stop_request(self, tag):
        # 关闭提醒：所有“停止”路径统一在此弹右下角提示（关闭→红框）
        if self._fx_hk_enabled():
            self._toast(self._tag_display_name(tag) + " 关闭", "stop")
        if tag == "rod":
            self.lbl_status.config(text="鱼竿将在本轮动作执行完毕后停止…（如需立即停请按 F9）")
        elif tag == "poem":
            self.lbl_status.config(text="诗情画意将在本轮流程跑完后停止…（如需立即停请按 F9）")
        elif tag == "spin":
            self._update_state_label(tag)
            self.lbl_status.config(text="转圈已停止。")
        elif tag == "bridge":
            self._update_state_label(tag)
            self.lbl_status.config(text="自动搭路已停止。")
        elif tag.startswith("macro"):
            mid = self._macro_id_of(tag)
            m = self._macro(mid)
            self._refresh_macro_state_labels()
            if m:
                self._refresh_macro_hint(m)
                self.lbl_status.config(text="自定义宏「%s」已停止。" % m["name"])
        elif tag.startswith("script"):
            sid = self._script_id_of(tag)
            s = self._script(sid)
            self._refresh_script_state_labels()
            if s:
                self._refresh_script_hint(s)
                self.lbl_status.config(text="脚本「%s」已停止。" % s["name"])
        else:
            self._update_state_label(tag)
            self.lbl_status.config(text="连点「%s」已停止。" % FUNCS[tag]["title"])
        try:
            self._touch_status_panel(tag)
        except Exception:
            pass

    def _emergency_stop(self):
        """界面线程版紧急停止（保留给其他内部调用）。"""
        stopped = self._thread_emergency_stop()
        self._ui_after_emergency(stopped)

    # ========================================================== 启停
    def _toast(self, text, kind="start"):
        """右下角提示框：置顶透明小窗，边框是一圈彩色蛇形跑马灯（多种颜色同时流动绕边框转圈），
        3 秒后淡出；多个从右下角往上堆叠，各自 3 秒后依次消失并重排。游戏窗口化时浮在画面上方。"""
        if self._closing or not self.root:
            return
        try:
            # 同时最多保留 3 个提示框：超过先销毁最旧的，避免堆积错位
            while len(getattr(self, "_toasts", [])) >= 3:
                self._toast_done(getattr(self, "_toasts", [])[0])
            w = tk.Toplevel(self.root)
            w.overrideredirect(True)
            w.attributes("-topmost", True)
            w.attributes("-alpha", 0.96)
            bgc = "#202024"
            tmp = tk.Label(w, text=text, bg=bgc, fg="#ffffff",
                           font=("Microsoft YaHei", 26, "bold"), padx=40, pady=22)
            tmp.pack()
            w.update_idletasks()
            ww = w.winfo_reqwidth(); wh = w.winfo_reqheight()
            tmp.destroy()
            c = tk.Canvas(w, width=ww, height=wh, bg=bgc, highlightthickness=0, bd=0)
            c.pack()
            c.create_text(ww // 2, wh // 2, text=text, fill="#ffffff",
                          font=("Microsoft YaHei", 26, "bold"))
            # 一圈灯位（上边→右边→下边→左边，蛇形环绕）
            ls = 12
            lamps = []
            for x in range(0, ww, ls):
                if x + ls <= ww: lamps.append((x, 0))
            for y in range(ls, wh, ls):
                if y + ls <= wh: lamps.append((ww - ls, y))
            for x in range(ww - ls, -1, -ls):
                if x >= 0: lamps.append((x, wh - ls))
            for y in range(wh - ls, -1, -ls):
                if y >= 0: lamps.append((0, y))
            ids = [c.create_rectangle(x, y, x + ls, y + ls, fill="#2c2c31", outline="") for (x, y) in lamps]
            sw = self.root.winfo_screenwidth(); sh = self.root.winfo_screenheight()
            margin = 20
            idx = len(self._toasts)
            x = sw - margin - ww
            y = sh - margin - wh - idx * (wh + 10)
            if y < 0:
                y = 0
            w._slide_target = x
            w._slide_x = sw          # 从屏幕外平滑滑入到位（动画效果）
            w.geometry("+%d+%d" % (sw, y))
            self._toasts.append(w)
            self._toast_anim_run(w, c, ids, 0, kind)
            self.root.after(self._fx_dur_ms(), lambda: self._fade_toast(w))
        except Exception:
            pass

    def _toast_anim_run(self, w, c, ids, frame, kind):
        """提示框动画：显示瞬间从屏幕外平滑滑入到位 + 一圈彩色蛇形跑马灯持续流动。"""
        try:
            if not w.winfo_exists():
                return
            # 滑入动画：从屏幕外平滑移动到目标位置
            try:
                tgt = getattr(w, "_slide_target", None)
                if tgt is not None:
                    cur = getattr(w, "_slide_x", tgt)
                    if cur < tgt:
                        cur = min(tgt, cur + 90)
                        w._slide_x = cur
                        import re as _re
                        _g = w.geometry()
                        _m = _re.search(r"[+-]\d+([+-]\d+)", _g)
                        _yy = _m.group(1) if _m else "+0"
                        w.geometry("+%d%s" % (cur, _yy))
            except Exception:
                pass
            L = len(ids)
            if L == 0:
                return
            import colorsys
            dirn = 1 if kind == "start" else -1
            speed = 7.0
            for i in range(L):
                hue = (i * (360.0 / L) + dirn * frame * speed) % 360.0
                r, g, b = colorsys.hsv_to_rgb(hue / 360.0, 0.9, 1.0)
                col = "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255))
                try:
                    c.itemconfig(ids[i], fill=col)
                except Exception:
                    pass
            w.after(100, lambda: self._toast_anim_run(w, c, ids, frame + 1, kind))
        except Exception:
            pass

    def _fade_toast(self, w):
        try:
            if not w.winfo_exists():
                self._toast_done(w)
                return
            a = float(w.attributes("-alpha"))
            if a <= 0.08:
                self._toast_done(w)
                return
            w.attributes("-alpha", a - 0.22)
            self.root.after(70, lambda: self._fade_toast(w))
        except Exception:
            self._toast_done(w)

    def _toast_done(self, w):
        try:
            w.destroy()
        except Exception:
            pass
        if w in self._toasts:
            self._toasts.remove(w)
        self._relayout_toasts()

    def _relayout_toasts(self):
        try:
            sh = self.root.winfo_screenheight()
            margin = 20
            y = sh - margin
            for w in list(self._toasts):
                try:
                    wh = w.winfo_reqheight()
                    ww = w.winfo_reqwidth()
                    x = self.root.winfo_screenwidth() - margin - ww
                    y = y - wh - 10
                    if y < 0:
                        y = 0
                    w.geometry("+%d+%d" % (x, y))
                except Exception:
                    pass
        except Exception:
            pass

    def _tag_display_name(self, tag):
        """返回该快捷键当前在主页上显示的名字（用户改过名就显示改后的）。"""
        if tag.startswith("macro"):
            m = self._macro(self._macro_id_of(tag))
            return (m or {}).get("name", "自定义宏")
        if tag.startswith("script"):
            s = self._script(self._script_id_of(tag))
            return (s or {}).get("name", "脚本")
        return self._raw_disp.get(tag, FUNCS.get(tag, {}).get("title", tag))

    def _toggle(self, tag):
        _name = self._tag_display_name(tag)
        _hk = self._fx_hk_enabled()
        if tag.startswith("macro"):
            m = self._macro(self._macro_id_of(tag))
            if m and m["running"]:
                self._stop(tag)
                if _hk:
                    self._toast(_name + " 关闭", "stop")
            else:
                self._start(tag)
                if _hk:
                    self._toast(_name + " 启动", "start")
            return
        if tag.startswith("script"):
            s = self._script(self._script_id_of(tag))
            if s and s["running"]:
                self._stop(tag)
                if _hk:
                    self._toast(_name + " 关闭", "stop")
            else:
                self._start(tag)
                if _hk:
                    self._toast(_name + " 启动", "start")
            return
        if self.on_state[tag]:
            self._stop(tag)
            if _hk:
                self._toast(_name + " 关闭", "stop")
        else:
            self._start(tag)
            if _hk:
                self._toast(_name + " 启动", "start")

    def _start(self, tag):
        if tag.startswith("script"):
            self._start_script_by_id(self._script_id_of(tag))
        elif tag == "rod":
            self._start_rod()
        elif tag == "spin":
            self._start_spin()
        elif tag == "poem":
            self._start_poem()
        elif tag == "bridge":
            self._start_bridge()
        elif tag == "pearl":
            self._start_pearl()
        elif tag == "egg":
            self._start_egg()
        elif tag == "fire":
            self._start_fire()
        elif tag == "firepearl":
            self._start_firepearl()
        elif tag == "eggfire":
            self._start_eggfire()
        elif tag.startswith("macro"):
            self._start_macro_by_id(self._macro_id_of(tag))
        else:
            self._start_click(tag)

    def _stop(self, tag):
        if tag == "rod":
            # 鱼竿：不立即中断，请求“本轮动作序列跑完后再停”（与罗技宏一致）；F9 仍可立即强制停
            if self.on_state["rod"] and not self.rod_stop_after_round:
                self.rod_stop_after_round = True
                self.lbl_status.config(text="鱼竿将在本轮动作执行完毕后停止…（如需立即停请按 F9）")
            return
        if tag == "poem":
            # 诗情画意：本轮流程（含回车）完整跑完后再停；F9 可立即强制停
            if self.on_state["poem"] and not self.poem_stop_after_round:
                self.poem_stop_after_round = True
                self.lbl_status.config(text="诗情画意将在本轮流程跑完后停止…（如需立即停请按 F9）")
            return
        if tag.startswith("macro"):
            mid = self._macro_id_of(tag)
            m = self._macro(mid)
            if m and m["running"]:
                m["running"] = False
                m["stop_after_round"] = False
                self._refresh_macro_state_labels()
                self._refresh_macro_hint(m)
                try:
                    self._touch_status_panel(tag)
                except Exception:
                    pass
                self.lbl_status.config(text="自定义宏「%s」已停止。" % m["name"])
            return
        if tag.startswith("script"):
            sid = self._script_id_of(tag)
            s = self._script(sid)
            if s and s["running"]:
                s["running"] = False
                s["stop"] = False
                self._refresh_script_state_labels()
                self._refresh_script_hint(s)
                self.lbl_status.config(text="脚本「%s」已停止。" % s["name"])
            return
        self.on_state[tag] = False
        self._update_state_label(tag)
        try:
            self._touch_status_panel(tag)
        except Exception:
            pass
        if tag == "spin":
            self.lbl_status.config(text="转圈已停止。")
        elif tag == "bridge":
            try:
                mouse_native.key_release(mouse_native.NAME_TO_VK["S"])
                mouse_native.key_release(mouse_native.NAME_TO_VK["A"])
                mouse_native.key_release(mouse_native.NAME_TO_VK["D"])
                mouse_native.mouse_release("right")
            except Exception:
                pass
            self.lbl_status.config(text="自动搭路已停止。")
        elif tag == "pearl":
            self.lbl_status.config(text="末影珍珠已停止。")
        elif tag == "egg":
            self.lbl_status.config(text="搭路蛋已停止。")
        elif tag == "fire":
            self.lbl_status.config(text="烈焰弹已停止。")
        else:
            self.lbl_status.config(text="连点「%s」已停止。" % FUNCS[tag]["title"])

    def _lcg_next(self):
        self._lcg_state = (self._lcg_state * 1664525 + 1013904223) & 0xFFFFFFFF
        return self._lcg_state / 4294967296.0

    def _num(self, v, default=50.0):
        """安全转 float：自定义宏延迟等字段支持小数，非法文本回落默认值（修复 '0.1' 闪退）。"""
        try:
            return float(v)
        except Exception:
            try:
                return float(default)
            except Exception:
                return 50.0

    def _make_tip(self, parent, mark, text):
        """在父容器放一个“？”标签，鼠标悬停弹出悬浮说明（问号提示，不阻塞操作）。"""
        lbl = tk.Label(parent, text=mark, bg=FIELD, fg=ACCENT, font=("Microsoft YaHei", 15, "bold"),
                       cursor="question_arrow")
        lbl.pack(side="left", padx=(4, 0))
        tip = [None]

        def show(_e):
            if tip[0] is not None:
                return
            w = tk.Toplevel(self.root)
            w.overrideredirect(True)
            w.attributes("-topmost", True)
            la = tk.Label(w, text=text, bg="#ffffff", fg="#333", justify="left",
                          font=("Microsoft YaHei", 14), wraplength=380, padx=10, pady=8,
                          highlightbackground=BORDER, highlightthickness=1)
            la.pack()
            try:
                x = lbl.winfo_rootx()
                y = lbl.winfo_rooty() + lbl.winfo_height() + 2
                w.wm_geometry("+%d+%d" % (x, y))
            except Exception:
                pass
            tip[0] = w

        def hide(_e):
            if tip[0] is not None:
                try:
                    tip[0].destroy()
                except Exception:
                    pass
                tip[0] = None

        lbl.bind("<Enter>", show)
        lbl.bind("<Leave>", hide)
        return lbl

    def _start_ac_hold_watch(self, tag, rep):
        """长按触发AC：独立线程轮询热键是否松开，松开即停止AC（threading 优先，原生兜底）。"""
        try:
            mouse_native._create_native_thread(lambda: self._ac_hold_watch(tag, rep))
        except Exception:
            import threading
            def _runner():
                try:
                    self._ac_hold_watch(tag, rep)
                except Exception:
                    self._log_thread_err()
            threading.Thread(target=_runner, daemon=True).start()

    def _ac_hold_watch(self, tag, rep):
        vk = 0
        if rep.startswith("k:"):
            vk = mouse_native.NAME_TO_VK.get(rep[2:], 0)
        if rep.startswith("m:"):
            vk = {"left": 0x01, "right": 0x02, "middle": 0x04, "x1": 0x05, "x2": 0x06}.get(rep[2:], 0)
        time.sleep(0.02)
        lost = 0
        # 等待 AC 启动（热键处理里 toggle 是 after(0) 异步执行的，on_state 可能稍后才为 True），
        # 期间不退出；on_state 为 True 后开始检测松开。
        while not self._closing:
            if not self.on_state.get(tag, False):
                time.sleep(0.02)
                continue
            try:
                down = mouse_native._key_down(vk)
            except Exception:
                down = False
            if down:
                lost = 0
            else:
                lost += 1
                if lost >= 3:   # 连续3轮(约60ms)确认松开，过滤按住期间的偶发抖动
                    self._hold_active[tag] = False
                    self._hold_pending[tag] = False
                    self._thread_request_stop(tag)
                    self.root.after(0, lambda t=tag: self._ui_after_stop_request(t))
                    return
            time.sleep(0.02)

    def _log_thread_err(self):
        """threading 兜底线程异常写日志（原生线程异常已由 mouse_native._wrapper 记录）。"""
        try:
            import os, traceback
            p = os.path.join(os.environ.get("TEMP", "."), "tzr_native_err.log")
            with io.open(p, "a", encoding="utf-8") as f:
                f.write("[threading] " + traceback.format_exc() + chr(10))
        except Exception:
            pass

    def _release_ac_hold(self, tag):
        """安全释放AC长按（挖掘/使用物品残留），避免卡键。"""
        if self._mine_active.get(tag):
            try:
                mouse_native.mouse_release("left")
            except Exception:
                pass
            self._mine_active[tag] = False
        if self._use_active.get(tag):
            try:
                mouse_native.mouse_release("right")
            except Exception:
                pass
            self._use_active[tag] = False

    def _pick_click_interval(self, tag):
        # 只读主线程启动时缓存的参数，绝不访问 tkinter 变量（原生线程里 Tcl 非线程安全会崩）
        cache = self._ac_cache.get(tag) or {}
        hi = cache.get("hi", 20.0)
        lo = cache.get("lo", 11.0)
        # 自动波动判断：下限接近上限=单一CPS；拉开=自动波动
        if lo >= hi - 0.01 or cache.get("mode") == "fix":
            # 单值=固定CPS（不波动，固定模式强制）：间隔取整并加±1ms模拟真人，使实际CPS贴近设定值
            return max(1, int(round(1000 / hi)) + random.randint(-1, 1))
        mode = cache.get("mode", "wave2")
        if mode == "rand":        # 随机CPS：每次独立均匀随机
            cps = lo + (hi - lo) * random.random()
        elif mode == "wave":      # 波动CPS：线性（保留原逻辑）
            cps = lo + (hi - lo) * self._lcg_next()
        else:                      # 波动CPS2：偏中心三角分布 + 偶尔爆发到上限
            if random.random() < 0.12:
                cps = hi
            else:
                cps = random.triangular(lo, hi, (lo + hi) / 2)
        # 波动：间隔取整并按波动范围变化，抖动压到±1ms，避免实际CPS明显偏离设置范围
        return max(1, int(round(1000 / cps)) + random.randint(-1, 1))

    def _start_click(self, tag):
        self.on_state[tag] = False
        time.sleep(0.03)
        self.click_count[tag] = 0
        self.on_state[tag] = True
        self._update_state_label(tag)
        try:
            self._touch_status_panel(tag)
        except Exception:
            pass
        try:
            cps = float(self.var_cps[tag].get())
        except Exception:
            cps = 12.0
        if self.wave_on[tag].get():
            self.lbl_status.config(text="「%s」连点运行中，CPS 波动 %.1f~%.1f（精确线程）。再按一次启动键或按 F9 停止。" %
                                   (FUNCS[tag]["title"], float(self.var_cps_min[tag].get()), cps))
        else:
            self.lbl_status.config(text="「%s」连点运行中，CPS %.1f（精确线程）。再按一次启动键或按 F9 停止。" %
                                   (FUNCS[tag]["title"], cps))
        # 主线程缓存 AC 参数，供点击线程只读（线程内禁止碰 tkinter 变量）
        cache = self._ac_cache.setdefault(tag, {})
        try:
            cache["hi"] = max(0.5, float(self.var_cps[tag].get()))
        except Exception:
            cache["hi"] = 20.0
        try:
            cache["lo"] = max(0.5, min(float(self.var_cps_min[tag].get()), cache["hi"]))
        except Exception:
            cache["lo"] = 11.0
        try:
            cache["mode"] = self.ac_mode[tag].get()
        except Exception:
            cache["mode"] = "wave2"
        try:
            cache["wave"] = bool(self.wave_on[tag].get())
        except Exception:
            cache["wave"] = False
        try:
            cache["mine"] = bool(self.ac_mine[tag].get())
        except Exception:
            cache["mine"] = False
        try:
            cache["use"] = bool(self.ac_use[tag].get())
        except Exception:
            cache["use"] = False
        try:
            cache["move"] = bool(self.ac_move[tag].get())
        except Exception:
            cache["move"] = False
        try:
            cache["jitter"] = bool(self.ac_jitter[tag].get())
        except Exception:
            cache["jitter"] = False
        try:
            cache["jitter_px"] = int(float(self.var_jitter_px[tag].get()))
        except Exception:
            cache["jitter_px"] = 3
        try:
            mouse_native._create_native_thread(lambda: self._click_worker(tag))
        except Exception:
            # 原生失败才退 threading 兜底（v42 验证：原生在打包环境可用，threading 受限）
            import threading
            def _runner():
                try:
                    self._click_worker(tag)
                except Exception:
                    self._log_thread_err()
            threading.Thread(target=_runner, daemon=True).start()

    def _click_worker(self, tag):
        # 绝对时刻 + 轻量等待：给每次点击定一个绝对时间点，睡到差一小段再忙等咬准。
        # 这样实际CPS贴近设定值，且波动会真实地在上限/下限之间变化。
        btn = FUNCS[tag]["button"]
        _mvk = {"A": 0x41, "S": 0x53, "D": 0x44, "W": 0x57, "SPACE": 0x20}
        # 左键攻击用瞬时点击（最快CPS）；右键放置/使用保持按住20ms（1.21基岩版右键需长按才识别）
        _ac_hold = 0 if tag == "left" else getattr(self, "_ac_hold_ms", 20)
        cache = self._ac_cache.get(tag) or {}
        mine_on = bool(cache.get("mine", False))
        use_on = bool(cache.get("use", False))
        move_on = bool(cache.get("move", False))
        jitter_px = int(float(cache.get("jitter_px", 3)))
        jitter_on = jitter_px > 0
        next_t = time.perf_counter() + self._pick_click_interval(tag) / 1000.0
        while self.on_state.get(tag, False) and not self._closing:
            # 挖掘方块：玩家手动长按真实左键 → 暂停AC连点，由玩家物理按住挖方块；松开自动恢复AC
            # 挖掘方块：手动长按真实左键 → 持续按住左键挖方块，松开恢复AC
            if mine_on:
                if mouse_native._key_down(0x01):
                    if not self._mine_active.get(tag):
                        mouse_native.mouse_press("left")
                        self._mine_active[tag] = True
                    time.sleep(0.006)
                    continue
                if self._mine_active.get(tag):
                    mouse_native.mouse_release("left")
                    self._mine_active[tag] = False
            # 使用物品：手动长按真实右键 → 持续按住右键（喝药水/金苹果），松开恢复AC
            if use_on:
                if mouse_native._key_down(0x02):
                    if not self._use_active.get(tag):
                        mouse_native.mouse_press("right")
                        self._use_active[tag] = True
                    time.sleep(0.006)
                    continue
                if self._use_active.get(tag):
                    mouse_native.mouse_release("right")
                    self._use_active[tag] = False
            # 移动触发AC：无 WASD 按下则不点击，等待（低延迟）
            if move_on:
                _moving = any(mouse_native._key_down(v) for v in _mvk.values())
                if not _moving:
                    time.sleep(0.005)
                    continue
            if not self._slot_allowed(tag):
                time.sleep(0.008)
                continue
            self._sim_click(btn, _ac_hold)
            if jitter_on:
                try:
                    _jp = int(float(cache.get("jitter_px", 3)))
                    if _jp > 0:
                        mouse_native.mouse_move(random.randint(-_jp, _jp), random.randint(-_jp, _jp))
                except Exception:
                    pass
            self.click_count[tag] += 1
            n = self.click_count[tag]
            if n % 5 == 0:
                try:
                    self.root.after(0, lambda nn=n: self.lbl_status.config(
                        text="「%s」连点运行中（已点击 %d 次）… 再按启动键或 F9 停止。" % (FUNCS[tag]["title"], nn)))
                except Exception:
                    pass
            itv = self._pick_click_interval(tag) / 1000.0
            next_t += itv
            now = time.perf_counter()
            if next_t < now:
                next_t = now + itv
                continue
            # 键盘(空格/移动)等输入不阻塞本线程：间隔用轻量 sleep，仅最后一小段忙等咬准
            target = next_t - 0.001
            while time.perf_counter() < target:
                if not self.on_state.get(tag, False) or self._closing:
                    self._release_ac_hold(tag)
                    return
                time.sleep(0.0005)
            while time.perf_counter() < next_t:
                if not self.on_state.get(tag, False) or self._closing:
                    self._release_ac_hold(tag)
                    return
        self._release_ac_hold(tag)
        try:
            self.root.after(0, lambda: self.lbl_status.config(text="连点「%s」已停止。" % FUNCS[tag]["title"]))
        except Exception:
            pass

    # ===================== 高级模式（槽位筛选） =====================
    def _refresh_scrollregion(self, y_frac=None):
        # 内容增删后重算滚动范围（切页/展开收起时都需要），可选指定纵向位置
        try:
            self.root.update_idletasks()
            self._round_all_inputs()
            bb = self.content.bbox("all")
            vis = self.content.winfo_height()
            reg_h = max((bb[3] if bb else 0) + 24, vis)
            self.content.configure(scrollregion=(0, 0, bb[2] if bb else 0, reg_h))
            if y_frac is not None:
                try:
                    y = max(0.0, min(1.0, float(y_frac)))
                    self.content.yview_moveto(y)
                except Exception:
                    pass
        except Exception:
            pass

    def _after_adv_reflow(self):
        # 圆角卡的 body 是 create_window 项：增减子控件后需手动重排，
        # 否则 body 高度不跟随内容，展开/收起的高级模式内容会不可见或被裁掉。
        try:
            # 先让 pack 生效，保证 body 请求高度已包含新内容
            self.root.update_idletasks()
            for _ck in self._adv_root:
                _body = self._adv_root[_ck].master
                _rcard = _body.master if _body else None
                if _rcard is not None and hasattr(_rcard, "_relayout"):
                    _rcard._relayout()
            self.root.update_idletasks()
            self._refresh_scrollregion()
        except Exception:
            try:
                self._refresh_scrollregion()
            except Exception:
                pass

    def _toggle_adv_entry(self, ck):
        # 入口按钮：点开/收起整块高级模式区域（默认收起不占空间）
        root = self._adv_root.get(ck)
        btn = self._adv_entry.get(ck)
        if not root or not btn:
            return
        try:
            if root.winfo_manager():
                root.pack_forget()
                btn.config(text="高级模式 ▸")
                self._after_adv_reflow()
            else:
                root.pack(fill="x")
                btn.config(text="高级模式 ▾")
                self._after_adv_reflow()
                # 滚到按钮附近，确保展开内容立即可见
                try:
                    by = btn.winfo_rooty() - self.root.winfo_rooty()
                    tot = self.content.bbox("all")
                    tot = tot[3] if tot else self.content.winfo_height()
                    frac = max(0.0, min(1.0, by / max(tot, 1)))
                    self.content.yview_moveto(frac)
                except Exception:
                    pass
        except Exception:
            pass

    def _slot_region_text(self):
        if getattr(self, "slot_region", ""):
            return "物品栏区域：%s" % self.slot_region
        return "未校准（需先框选底部9格物品栏）"

    def _on_ac_adv_toggle(self, ck):
        on = bool(self.ac_adv[ck].get())
        if on:
            self._start_adv()
            try:
                self.ac_adv_game[ck].set(True)  # 启动后默认仅限游戏内使用
            except Exception:
                pass
            # 勾启动即应用筛选（无需再点确定）；槽位全未勾选时默认全勾（排除式：取消某格才不触发）
            try:
                self.ac_adv_ok[ck] = True
                if not any(v.get() for v in self.ac_adv_slot[ck]):
                    for v in self.ac_adv_slot[ck]:
                        v.set(True)
            except Exception:
                pass
            self._set_adv_state(ck, "normal")
            try:
                self._toast("高级模式已启用：默认全部槽位可用，取消勾选的槽位则不触发AC")
            except Exception:
                pass
        else:
            self._set_adv_state(ck, "disabled")
            # 关闭高级模式：清空该侧槽位勾选与已应用标记，避免残留旧绑定触发AC
            self.ac_adv_ok[ck] = False
            for _v in self.ac_adv_slot[ck]:
                _v.set(False)
            if not self.ac_adv["left"].get() and not self.ac_adv["right"].get():
                self._stop_adv()
        self._sync_adv_cache()
        try:
            self._save_cfg()
        except Exception:
            pass

    def _set_adv_state(self, ck, state):
        # normal=显示"仅限游戏内使用"+设置区, 其他=隐藏（简约：未启动不展示）
        go = self.ac_adv_game_on.get(ck)
        if go:
            try:
                if state == "normal":
                    go.pack(side="left", padx=(14, 0))
                else:
                    go.pack_forget()
            except Exception:
                pass
        box = self._adv_box.get(ck)
        if not box:
            return
        try:
            if state == "normal":
                box.pack(fill="x", padx=9, pady=(4, 0))
            else:
                box.pack_forget()
        except Exception:
            pass

    def _ac_adv_confirm(self, ck):
        self.ac_adv_ok[ck] = True
        self._sync_adv_cache()
        try:
            self._save_cfg()
        except Exception:
            pass
        try:
            self._toast("高级模式 已应用勾选（%s）" % ("左键" if ck == "left" else "右键"))
        except Exception:
            pass
        try:
            self._refresh_status_panel()
        except Exception:
            pass

    def _slot_allowed(self, tag):
        # 原生线程安全：只读 _ac_cache 缓存，绝不访问 tkinter 变量
        cache = self._ac_cache.get(tag) or {}
        try:
            if not cache.get("adv_on") or not cache.get("adv_ok"):
                return True
        except Exception:
            return True
        # 仅限游戏内：非MC前台则不筛选
        try:
            if cache.get("adv_game"):
                if not self._is_mc_foreground():
                    return True
        except Exception:
            pass
        slot = int(getattr(self, "_cur_slot", 1))
        if slot < 1 or slot > 9:
            return True
        try:
            slots = cache.get("adv_slots", [False] * 9)
            if not any(slots):
                return False   # 未勾选任何槽位：本侧AC不触发（勾选才触发）
            return bool(slots[slot - 1])
        except Exception:
            return True

    def _sync_adv_cache(self):
        # 主线程调用：把高级模式开关/勾选/确定/仅限游戏内 同步进 _ac_cache，供原生点击线程只读
        for _tag in ("left", "right"):
            _c = self._ac_cache.setdefault(_tag, {})
            try:
                _c["adv_on"] = bool(self.ac_adv[_tag].get())
            except Exception:
                _c["adv_on"] = False
            try:
                _c["adv_ok"] = bool(self.ac_adv_ok.get(_tag, False))
            except Exception:
                _c["adv_ok"] = False
            try:
                _c["adv_game"] = bool(self.ac_adv_game[_tag].get())
            except Exception:
                _c["adv_game"] = False
            try:
                _c["adv_slots"] = [bool(self.ac_adv_slot[_tag][_i].get()) for _i in range(9)]
            except Exception:
                _c["adv_slots"] = [False] * 9

    def _is_mc_foreground(self):
        # 判定前台是否游戏窗口：仅当窗口标题含 布吉岛/minecraft/mc。
        # 去掉 javaw/java 进程兜底——启动器/其他 Java 窗口也是 javaw，桌面时会被误判成游戏内，导致桌面滚轮污染槽位。
        # 用户游戏窗口标题为"javaw.exe 布吉岛"（含"布吉岛"），可准确命中；桌面/浏览器等前台标题不含这些词则判为非游戏。
        try:
            import ctypes
            hwnd = ctypes.windll.user32.GetForegroundWindow()
            if not hwnd:
                return True
            buf = ctypes.create_unicode_buffer(512)
            ctypes.windll.user32.GetWindowTextW(hwnd, buf, 512)
            title = (buf.value or "").lower()
            if "布吉岛" in title or "minecraft" in title or "mc" in title:
                return True
        except Exception:
            pass
        return False

    def _start_adv(self):
        if getattr(self, "_adv_polling", False):
            return
        self._adv_polling = True
        if not hasattr(self, "_slot_state"):
            self._slot_state = {"slot": 0, "ts": 0.0}
        try:
            import slot_detect
            slot_detect.start(self._adv_get_cfg, self._slot_state)
        except Exception:
            pass
        self.root.after(50, self._adv_poll)

    def _adv_get_cfg(self):
        # 仅当本次会话手动框选过才用保存的区域（相对窗口坐标）；否则让 slot_detect 自动定位。
        # 旧版本存的绝对屏幕坐标在此自动忽略，避免与窗口客户区相对坐标错位。
        if getattr(self, "_slot_manual", False):
            return {"slot_region": getattr(self, "slot_region", "")}
        return {"slot_region": ""}

    def _stop_adv(self):
        self._adv_polling = False
        try:
            import slot_detect
            slot_detect.stop()
        except Exception:
            pass

    def _adv_poll(self):
        if not getattr(self, "_adv_polling", False):
            return
        try:
            d, total = mouse_native.wheel_ticks_since(getattr(self, "_wheel_last", 0))
            self._wheel_last = total
            # 槽位跟踪只用 数字键(权威) + 滚轮——用户真实切槽操作，可靠、无屏幕识别误判。
            # 数字键 1-9 或小键盘 0x60-0x69 都监听；滚轮一格切一格 1..9 环绕。
            digit = 0
            try:
                for _d in range(1, 10):
                    if mouse_native._key_down(0x30 + _d) or mouse_native._key_down(0x60 + _d):
                        digit = _d
                        break
            except Exception:
                pass
            used_screen = False
            if digit:
                self._cur_slot = digit
            elif self._is_mc_foreground():
                # 屏幕识别优先于滚轮（用户要求：数字键 > 屏幕识别 > 滚轮）
                try:
                    st = getattr(self, "_slot_state", {})
                    slot = int(st.get("slot", 0))
                    ts = float(st.get("ts", 0.0))
                    if (time.time() - ts) < 0.7 and slot >= 1:
                        if slot == getattr(self, "_screen_slot", 0):
                            self._cur_slot = slot
                            used_screen = True
                        else:
                            self._screen_slot = slot
                except Exception:
                    pass
                # 滚轮仅兜底：屏幕识别未确认时才用滚轮
                if d != 0 and not used_screen:
                    self._cur_slot = ((int(getattr(self, "_cur_slot", 1)) - 1 - d) % 9) + 1
            # 同步高级模式状态到缓存（原生点击线程只读）
            self._sync_adv_cache()
            # 刷新左右状态显示（两行：槽位状态 + 识别详情）
            for ck in ("left", "right"):
                lbl = self.ac_adv_cur.get(ck)
                if lbl:
                    try:
                        _wh = mouse_native._wheel_handle
                        _werr = mouse_native._wheel_install_err
                        _hks = ("钩子OK" if _wh else "钩子失败(err=%d)" % _werr)
                        lbl.config(text="槽位%s 滚轮%d %s" % (
                            getattr(self, "_cur_slot", 1),
                            getattr(self, "_wheel_last", 0), _hks))
                    except Exception:
                        pass
                diag = self.ac_adv_diag.get(ck)
                if diag:
                    try:
                        _st = getattr(self, "_slot_state", {})
                        _hw = int(_st.get("hwnd", 0))
                        _loc = str(_st.get("loc", ""))
                        _rc = int(_st.get("slot", 0))
                        _rs = float(_st.get("score", 0))
                        _img = str(_st.get("img", ""))
                        _cap = str(_st.get("cap", ""))
                        if not _hw:
                            _dd = "未找到游戏窗口(请保持游戏窗口可见/在前台)"
                        elif not _loc:
                            _dd = "窗口已找到/区域定位中"
                        else:
                            _dd = "识别槽位=%d 分=%.1f 画面=%s(%s) 区域[%s]" % (_rc, _rs, _img, _cap, _loc)
                            if _rc == 0:
                                _dd += " →画面未见热栏(请进战斗场景/检查F1隐藏HUD)"
                        diag.config(text="识别：" + _dd)
                    except Exception:
                        pass
        except Exception:
            pass
        self.root.after(50, self._adv_poll)

    def _auto_locate_slot_region(self):
        # 自动识别：检测前台MC窗口，估算底部物品栏区域（GUI默认缩放假设；识别不到高亮时滚轮兜底）
        if getattr(self, "slot_region", ""):
            return
        try:
            import ctypes
            hwnd = ctypes.windll.user32.GetForegroundWindow()
            buf = ctypes.create_unicode_buffer(256)
            ctypes.windll.user32.GetWindowTextW(hwnd, buf, 256)
            title = (buf.value or "").lower()
            if "布吉岛" not in title and "minecraft" not in title and "mc" not in title:
                return
            r = ctypes.wintypes.RECT()
            ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(r))
            w = r.right - r.left; h = r.bottom - r.top
            if w < 200 or h < 200:
                return
            slot_w = int(w * 0.60)
            slot_h = max(24, int(h * 0.09))
            x = r.left + (w - slot_w) // 2
            y = r.bottom - slot_h - int(h * 0.03)
            self.slot_region = "%d,%d,%d,%d" % (x, y, slot_w, slot_h)
        except Exception:
            pass

    def _toggle_topmost(self):
        try:
            self.root.attributes("-topmost", bool(self.var_topmost.get()))
            self._save_cfg()
        except Exception:
            pass

    def _calibrate_slot(self):
        try:
            import slot_detect
            import numpy as np
            from PIL import Image, ImageTk
            _hwnd = slot_detect.find_mc_hwnd()
            if not _hwnd:
                self._toast("未找到游戏窗口，请先打开游戏再框选物品栏")
                return
            shot, _cap = slot_detect.capture_client(_hwnd)
            if shot is None:
                self._toast("未抓取到游戏画面（抓取方式：%s），请保持游戏窗口可见再框选" % _cap)
                return
            h, w = shot.shape[:2]
            rgb = shot[:, :, ::-1].copy()
            img = Image.fromarray(rgb)
            scale = min(1.0, 1100.0 / w)
            disp_w, disp_h = int(w * scale), int(h * scale)
            img2 = img.resize((disp_w, disp_h))
            top = tk.Toplevel(self.root)
            top.title("框选底部物品栏区域（对准9格物品栏，从第一格拖到第九格）")
            top.configure(bg="#222")
            canvas = tk.Canvas(top, width=disp_w, height=disp_h, bg="#222", cursor="crosshair")
            canvas.pack()
            photo = ImageTk.PhotoImage(img2)
            canvas.photo = photo
            canvas.create_image(0, 0, anchor="nw", image=photo)
            rect = [None]
            start = [0, 0]
            def _down(e):
                start[0], start[1] = e.x, e.y
                if rect[0]:
                    canvas.delete(rect[0])
                rect[0] = canvas.create_rectangle(e.x, e.y, e.x, e.y, outline="#00ff9c", width=2)
            def _move(e):
                if rect[0]:
                    canvas.coords(rect[0], start[0], start[1], e.x, e.y)
            def _up(e):
                x0, y0 = start
                x1, y1 = e.x, e.y
                if abs(x1 - x0) < 10 or abs(y1 - y0) < 10:
                    top.destroy()
                    return
                rx0 = int(min(x0, x1) / scale); ry0 = int(min(y0, y1) / scale)
                rw = int(abs(x1 - x0) / scale); rh = int(abs(y1 - y0) / scale)
                self.slot_region = "%d,%d,%d,%d" % (rx0, ry0, rw, rh)
                self._slot_manual = True
                for ck in self.ac_adv_region_lbl:
                    try:
                        self.ac_adv_region_lbl[ck].config(text=self._slot_region_text(), fg="#00ff9c")
                    except Exception:
                        pass
                top.destroy()
                try:
                    self._save_cfg()
                except Exception:
                    pass
            canvas.bind("<ButtonPress-1>", _down)
            canvas.bind("<B1-Motion>", _move)
            canvas.bind("<ButtonRelease-1>", _up)
        except Exception as _e:
            try:
                self._toast("框选出错：%s" % _e)
            except Exception:
                pass

    def _sim_click(self, button_name, hold_ms=0):
        # 只屏蔽“被模拟的这个键”自身，防止连点自触发；不影响其他停止键（如侧键）
        self._suppress["m:" + button_name] = time.time() + 0.05
        if button_name == "left":
            self._last_sim_left = time.time()
        if hold_ms and hold_ms > 0:
            # 1.21 基岩版：瞬时 press+release 会被客户端吞掉，需按下保持一小段再抬起才被识别。
            # 模拟鼠大侠那种“按住足够时长”的点击方式；间隔已带随机抖动，避免固定点击被识别拦截。
            mouse_native.mouse_press(button_name)
            time.sleep(hold_ms / 1000.0)
            mouse_native.mouse_release(button_name)
        else:
            mouse_native.mouse_click(button_name)

    # ---------------------------------------------------------- 转圈
    def _start_spin(self):
        try:
            speed = int(self.var_spin_speed.get())
        except ValueError:
            speed = 60
        speed = max(1, min(500, speed))
        try:
            amp = int(self.var_spin_amp.get())
        except ValueError:
            amp = 10
        amp = max(1, min(120, amp))
        self.spin_speed = speed
        self.spin_swing_amp = amp
        self._spin_phase = 0.0
        # 先停掉可能残留的旧线程，再启动新线程
        self.on_state["spin"] = False
        time.sleep(0.03)
        self.on_state["spin"] = True
        self._update_state_label("spin")
        dname = "右转" if self.spin_dir == "right" else "左转"
        sw = " + 上下摇摆" if self.spin_swing else ""
        self.lbl_status.config(text="转圈运行中（%s，速度 %d%s，独立线程高速）。再按启动键或 F9 停止。" % (dname, speed, sw))
        try:
            mouse_native._create_native_thread(self._spin_worker)
        except Exception:
            self.root.after(2, self._spin_tick)

    def _spin_worker(self):
        """原生线程高频转圈：每 2ms 移动一次，起步即高速。"""
        dx = self.spin_speed if self.spin_dir == "right" else -self.spin_speed
        step = 0.002
        nxt = time.perf_counter() + step
        while not self._closing and self.on_state.get("spin", False):
            if self.spin_swing:
                self._spin_phase += 0.03
                dy = int(round(self.spin_swing_amp * math.sin(self._spin_phase)))
            else:
                dy = 0
            mouse_native.mouse_move(dx, dy)
            nxt += step
            wait = nxt - time.perf_counter()
            if wait > 0:
                time.sleep(wait if wait >= 0.006 else 0.0005)

    def _spin_tick(self):
        """兜底：原生线程不可用时退回主线程定时器。"""
        if self._closing or not self.on_state.get("spin", False):
            return
        dx = self.spin_speed if self.spin_dir == "right" else -self.spin_speed
        if self.spin_swing:
            self._spin_phase += 0.12
            dy = int(round(self.spin_swing_amp * math.sin(self._spin_phase)))
        else:
            dy = 0
        mouse_native.mouse_move(dx, dy)
        self.root.after(2, self._spin_tick)

    # ------------------------------------------------------ 自动搭路（半自动）
    def _bridge_center(self):
        """搭路落点：半自动=屏幕中心/固定坐标；全自动=中心+视角下压(对准脚下防掉落)。"""
        if self.bridge_auto_center:
            w, h = mouse_native.screen_size()
            x, y = w // 2, h // 2
        else:
            try:
                x = int(float(self.var_bridge_x.get()))
            except Exception:
                x = 960
            try:
                y = int(float(self.var_bridge_y.get()))
            except Exception:
                y = 540
        if getattr(self, "bridge_mode", "semi") == "auto":
            _, sh = mouse_native.screen_size()
            y = min(int(y + sh * 0.08), max(10, sh - 10))
        return max(0, x), max(0, y)

    def _start_bridge(self):
        gap = 45   # 固定微调间隔(ms)
        try:
            rms = int(self.var_bridge_right.get())
        except ValueError:
            rms = 25
        rms = max(5, min(200, rms))
        self.bridge_gap_ms = gap
        self.bridge_right_ms = rms
        try:
            self.bridge_a_ms = max(0, min(500, int(self.var_bridge_a_ms.get())))
        except Exception:
            self.bridge_a_ms = 35
        try:
            self.bridge_d_ms = max(0, min(500, int(self.var_bridge_d_ms.get())))
        except Exception:
            self.bridge_d_ms = 35
        try:
            self.bridge_s_ms = max(0, min(500, int(self.var_bridge_s_ms.get())))
        except Exception:
            self.bridge_s_ms = 60
        try:
            self.bridge_switch_ms = max(0, min(500, int(self.var_bridge_switch_ms.get())))
        except Exception:
            self.bridge_switch_ms = 60
        try:
            self.squat_s_ms = max(0, min(5000, int(self.var_squat_s_ms.get())))
        except Exception:
            self.squat_s_ms = 600
        try:
            self.squat_shift_ms = max(0, min(2000, int(self.var_squat_shift_ms.get())))
        except Exception:
            self.squat_shift_ms = 60
        try:
            self.squat_switch_ms = max(0, min(2000, int(self.var_squat_switch_ms.get())))
        except Exception:
            self.squat_switch_ms = 100
        self.bridge_mode_val = self.bridge_mode.get() if hasattr(self, "bridge_mode") else "moon"
        self._bridge_toggle = False
        # 先停掉可能残留的旧线程，再启动新线程
        self.on_state["bridge"] = False
        time.sleep(0.03)
        self.on_state["bridge"] = True
        self._update_state_label("bridge")
        cps = int(round(1000.0 / max(1, rms)))
        if self.bridge_mode_val == "squat":
            try:
                self.squat_shift_ms = max(0, min(2000, int(self.var_squat_shift_ms.get())))
            except Exception:
                self.squat_shift_ms = 150
            try:
                self.squat_switch_ms = max(0, min(2000, int(self.var_squat_switch_ms.get())))
            except Exception:
                self.squat_switch_ms = 120
            self.lbl_status.config(text="自动蹲连运行中（Shift按住%dms / 切换%dms，S与右键持续）。再按启动键或 F9 停止。"
                                   % (self.squat_shift_ms, self.squat_switch_ms))
            try:
                mouse_native._create_native_thread(self._bridge_squat_worker)
            except Exception:
                self.root.after(2, self._bridge_squat_tick)
        elif self.bridge_mode_val == "auto":
            try:
                self.bridge_right_cps = max(1, min(100, int(self.var_bridge_right_cps.get())))
            except Exception:
                self.bridge_right_cps = 40
            self.bridge_right_ms = max(8, int(round(1000.0 / self.bridge_right_cps)))
            self.bridge_right_hold_ms = max(4, min(self.bridge_right_ms - 1, 15))
            try:
                self.lbl_auto_right_cps.config(text="≈ %d 次/秒" % self.bridge_right_cps)
            except Exception:
                pass
            self.lbl_status.config(text="全自动搭路运行中（持续后退 + 右键%d CPS 点击放方块，A/D回中）。再按启动键或 F9 停止。"
                                   % self.bridge_right_cps)
            try:
                mouse_native._create_native_thread(self._bridge_auto_worker)
                mouse_native._create_native_thread(self._bridge_right_worker)
            except Exception:
                self.root.after(2, self._bridge_auto_tick)
                self.root.after(2, self._bridge_right_tick)
        else:
            self.lbl_status.config(text="自动搭路运行中（半自动，左A%d/右D%d/后S%d/切换%d ms，右键%d CPS）。再按启动键或 F9 停止。"
                                   % (self.bridge_a_ms, self.bridge_d_ms, self.bridge_s_ms, self.bridge_switch_ms, cps))
            try:
                mouse_native._create_native_thread(self._bridge_worker)
                mouse_native._create_native_thread(self._bridge_right_worker)
            except Exception:
                self.root.after(2, self._bridge_tick)
                self.root.after(2, self._bridge_right_tick)

    def _bridge_squat_worker(self):
        """自动蹲连线程：按 Shift 进潜行 → 停(shift_ms) → 按住 S 后退并高频右键放方块(s_ms)
        → 抬 S → 停(switch_ms) → 按 Shift 出潜行 → 停(shift_ms) → 循环。纯键鼠模拟。"""
        vk_shift = 0xA0   # Left Shift（网易版 MC 潜行默认是左 Shift，比通用 0x10 更可靠）
        vk_s = mouse_native.NAME_TO_VK["S"]
        sh_sec = self.squat_shift_ms / 1000.0   # Shift 每次按住时长(搭这一格)
        sw_sec = self.squat_switch_ms / 1000.0  # 两次潜行之间切换延迟(走一格)
        try:
            mouse_native.key_press(vk_s)          # S 全程持续按住(后退)
            mouse_native.mouse_press("right")     # 右键全程持续按住(放方块)
            while not self._closing and self.on_state.get("bridge", False):
                mouse_native.key_press(vk_shift)  # 点按一次潜行
                time.sleep(sh_sec)
                mouse_native.key_release(vk_shift)
                time.sleep(sw_sec)
        finally:
            mouse_native.key_release(vk_s)
            mouse_native.key_release(vk_shift)
            mouse_native.mouse_release("right")

    def _bridge_squat_tick(self):
        """兜底：原生线程不可用时，蹲连退回主线程定时器。"""
        if self._closing or not self.on_state.get("bridge", False):
            return
        vk_shift = 0xA0
        vk_s = mouse_native.NAME_TO_VK["S"]
        mouse_native.key_press(vk_s)         # S 持续
        mouse_native.mouse_press("right")    # 右键持续
        mouse_native.key_press(vk_shift)     # 点按潜行
        mouse_native.key_release(vk_shift)
        self.root.after(self.squat_switch_ms, self._bridge_squat_tick)

    def _bridge_worker(self):
        """自动搭路（半自动·回中版）线程：左A→右D 紧挨对称抵消（回到正前方基准，防越走越偏）
        + 后 S 单独后退 + 右键放方块（独立高频线程）。锁定玩家对准的视角，不碰鼠标。"""
        vk_a = mouse_native.NAME_TO_VK["A"]
        vk_d = mouse_native.NAME_TO_VK["D"]
        vk_s = mouse_native.NAME_TO_VK["S"]
        sw = self.bridge_switch_ms / 1000.0   # 键组间切换延迟
        try:
            while not self._closing and self.on_state.get("bridge", False):
                # 左微调 → 右微调紧挨执行（对称抵消 → 回到正前方），只留极短间隙，不累积偏量
                if self.bridge_a_ms > 0:
                    mouse_native.key_press(vk_a)
                    time.sleep(self.bridge_a_ms / 1000.0)
                    mouse_native.key_release(vk_a)
                    time.sleep(0.004)
                if self.bridge_d_ms > 0:
                    mouse_native.key_press(vk_d)
                    time.sleep(self.bridge_d_ms / 1000.0)
                    mouse_native.key_release(vk_d)
                time.sleep(sw)
                if self.bridge_s_ms > 0:
                    mouse_native.key_press(vk_s)
                    time.sleep(self.bridge_s_ms / 1000.0)
                    mouse_native.key_release(vk_s)
                    time.sleep(sw)
                if self.bridge_a_ms == 0 and self.bridge_d_ms == 0 and self.bridge_s_ms == 0:
                    time.sleep(sw)
        finally:
            mouse_native.key_release(vk_a)
            mouse_native.key_release(vk_d)
            mouse_native.key_release(vk_s)
            mouse_native.mouse_release("right")

    def _bridge_right_worker(self):
        """独立高频右键线程：持续快速点按右键放方块（默认 40 CPS），不依赖 A/D 微调节奏。"""
        while not self._closing and self.on_state.get("bridge", False):
            mouse_native.mouse_press("right")
            time.sleep(self.bridge_right_hold_ms / 1000.0)
            mouse_native.mouse_release("right")
            rest = max(0.001, (self.bridge_right_ms - self.bridge_right_hold_ms) / 1000.0)
            time.sleep(rest)

    def _bridge_right_tick(self):
        """兜底：原生线程不可用时，右键退回主线程定时器高频点按。"""
        if self._closing or not self.on_state.get("bridge", False):
            return
        mouse_native.mouse_click("right")
        self.root.after(self.bridge_right_ms, self._bridge_right_tick)

    def _bridge_tick(self):
        """兜底：原生线程不可用时退回主线程定时器（仅 S+AD 微调；右键走 _bridge_right_tick）。"""
        if self._closing or not self.on_state.get("bridge", False):
            return
        vk_a = mouse_native.NAME_TO_VK["A"]
        vk_d = mouse_native.NAME_TO_VK["D"]
        vk_s = mouse_native.NAME_TO_VK["S"]
        if self.bridge_a_ms > 0:
            mouse_native.key_press(vk_a); mouse_native.key_release(vk_a)
        if self.bridge_d_ms > 0:
            mouse_native.key_press(vk_d); mouse_native.key_release(vk_d)
        if self.bridge_s_ms > 0:
            mouse_native.key_press(vk_s); mouse_native.key_release(vk_s)
        self.root.after(self.bridge_switch_ms, self._bridge_tick)

    # ------------------------------------------------------ 通用功能（PVP连击 + 末影珍珠）
    def _build_fx_tab(self, frame):
        padx = 16
        tk.Label(frame, text="光效设置", font=("Microsoft YaHei", 16, "bold"),
                 bg=PANEL, fg=FG).pack(anchor="w", padx=padx, pady=(16, 2))
        tk.Label(frame,
                 text="管理各类彩色流动提示光效：①快捷键启动/关闭提示；②读取游戏日志，击杀（K头）、摧毁床（拆床）、最终击杀时自动弹同款彩色流动光效，任何游戏模式下都有效。",
                 font=("Microsoft YaHei", 16), bg=PANEL, fg=DIM, wraplength=520, justify="left"
                 ).pack(anchor="w", padx=padx)

        # 区块1：快捷键提示弹窗总开关
        c1 = card_panel(frame, padx=padx, py=(8, 8))
        tk.Label(c1, text="快捷键提示弹窗", font=("Microsoft YaHei", 15, "bold"),
                 bg=FIELD, fg=FG).pack(anchor="w", padx=9, pady=(8, 4))
        self.var_fx_hk_on = tk.StringVar(value="1")
        tk.Checkbutton(c1, text="启用快捷键启动/关闭提示光效（右下角彩色流动边框）",
                       variable=self.var_fx_hk_on, onvalue="1", offvalue="0",
                       bg=FIELD, fg=FG, activebackground=FIELD, activeforeground=FG,
                       selectcolor="#ffffff", font=("Microsoft YaHei", 17)).pack(anchor="w", padx=9, pady=(4, 4))
        tk.Label(c1,
                 text="关闭后：按快捷键不再弹出启动/关闭光效（下方日志事件光效不受此开关影响）。",
                 bg=FIELD, fg=DIM, font=("Microsoft YaHei", 16), wraplength=520, justify="left"
                 ).pack(anchor="w", padx=9, pady=(2, 8))

        # 区块2：日志文件读取
        c2 = card_panel(frame, padx=padx, py=(8, 8))
        tk.Label(c2, text="游戏日志（读取 MC 日志识别事件）", font=("Microsoft YaHei", 15, "bold"),
                 bg=FIELD, fg=FG).pack(anchor="w", padx=9, pady=(8, 4))
        row2 = tk.Frame(c2, bg=FIELD); row2.pack(fill="x", padx=9, pady=(4, 4))
        self.var_fx_log_path = tk.StringVar(value="")
        _e = tk.Entry(row2, textvariable=self.var_fx_log_path, font=("Microsoft YaHei", 16),
                      bg="#ffffff", fg=FG, relief="solid", bd=1)
        _e.pack(side="left", fill="x", expand=True, padx=(0, 8))
        tk.Button(row2, text="自动检索", command=self._fx_auto_find_log_ui,
                  bg=ACCENT, fg="#ffffff", activebackground="#3d59d8", activeforeground="#ffffff",
                  font=("Microsoft YaHei", 14, "bold"), relief="flat", bd=0, padx=10, pady=4).pack(side="left", padx=(0, 6))
        tk.Button(row2, text="浏览…", command=self._fx_browse_log,
                  bg="#e8e8ec", fg=FG, activebackground="#dcdce0", activeforeground=FG,
                  font=("Microsoft YaHei", 14, "bold"), relief="flat", bd=0, padx=10, pady=4).pack(side="left")
        tk.Label(c2,
                 text="提示：优先点“自动检索”（自动查找网易/原版 MC 的 logs\\latest.log），找不到就点“浏览”手动选择。",
                 bg=FIELD, fg=DIM, font=("Microsoft YaHei", 14), wraplength=520, justify="left"
                 ).pack(anchor="w", padx=9, pady=(2, 4))
        self.var_fx_log_on = tk.StringVar(value="1")
        tk.Checkbutton(c2, text="日志事件监听（开启后后台实时检测日志新增内容）",
                       variable=self.var_fx_log_on, onvalue="1", offvalue="0",
                       command=lambda: (self._fx_toggle_log(), self._save_cfg()),
                       bg=FIELD, fg=FG, activebackground=FIELD, activeforeground=FG,
                       selectcolor="#ffffff", font=("Microsoft YaHei", 17)).pack(anchor="w", padx=9, pady=(6, 8))

        # 区块3：事件光效开关 + 关键词
        c3 = card_panel(frame, padx=padx, py=(8, 8))
        tk.Label(c3, text="事件光效（任何模式下触发均有效）", font=("Microsoft YaHei", 15, "bold"),
                 bg=FIELD, fg=FG).pack(anchor="w", padx=9, pady=(8, 4))
        row3 = tk.Frame(c3, bg=FIELD); row3.pack(fill="x", padx=9, pady=(4, 2))
        self.var_fx_kill = tk.StringVar(value="1")
        tk.Checkbutton(row3, text="击杀（K头）", variable=self.var_fx_kill, onvalue="1", offvalue="0",
                       command=self._save_cfg,
                       bg=FIELD, fg=FG, activebackground=FIELD, activeforeground=FG,
                       selectcolor="#ffffff", font=("Microsoft YaHei", 17)).pack(side="left", padx=(0, 14))
        self.var_fx_bed = tk.StringVar(value="1")
        tk.Checkbutton(row3, text="摧毁床（拆床）", variable=self.var_fx_bed, onvalue="1", offvalue="0",
                       command=self._save_cfg,
                       bg=FIELD, fg=FG, activebackground=FIELD, activeforeground=FG,
                       selectcolor="#ffffff", font=("Microsoft YaHei", 17)).pack(side="left", padx=(0, 14))
        self.var_fx_final = tk.StringVar(value="1")
        tk.Checkbutton(row3, text="最终击杀", variable=self.var_fx_final, onvalue="1", offvalue="0",
                       command=self._save_cfg,
                       bg=FIELD, fg=FG, activebackground=FIELD, activeforeground=FG,
                       selectcolor="#ffffff", font=("Microsoft YaHei", 17)).pack(side="left")
        row3b = tk.Frame(c3, bg=FIELD); row3b.pack(fill="x", padx=9, pady=(4, 2))
        self.var_fx_win = tk.StringVar(value="1")
        tk.Checkbutton(row3b, text="胜利（勾选即自动截屏识别，无需日志）",
                       variable=self.var_fx_win, onvalue="1", offvalue="0",
                       command=lambda: (self._fx_toggle_win_screen(), self._save_cfg()),
                       bg=FIELD, fg=FG, activebackground=FIELD, activeforeground=FG,
                       selectcolor="#ffffff", font=("Microsoft YaHei", 17)).pack(side="left", padx=(0, 18))
        self.var_fx_win_screen = tk.StringVar(value="0")
        tk.Checkbutton(row3b, text="胜利·屏幕检测（截屏识别屏幕出现“胜利”大字，单独开关，无需日志）",
                       variable=self.var_fx_win_screen, onvalue="1", offvalue="0",
                       command=lambda: (self._fx_toggle_win_screen(), self._save_cfg()),
                       bg=FIELD, fg=FG, activebackground=FIELD, activeforeground=FG,
                       selectcolor="#ffffff", font=("Microsoft YaHei", 17)).pack(side="left")
        tk.Label(c3, text="触发关键词（逗号分隔，可自己改，匹配日志里出现的文字）",
                 bg=FIELD, fg=DIM, font=("Microsoft YaHei", 15)).pack(anchor="w", padx=9, pady=(8, 2))
        for _lab, _varn, _dflt in (
                ("击杀：", "var_fx_kill_kw", "击杀,kill,slain,death,被击杀,击杀了"),
                ("拆床：", "var_fx_bed_kw", "床,bed,destroyed,摧毁,拆"),
                ("最终：", "var_fx_final_kw", "最终击杀,决赛击杀,final,比赛结束"),
                ("胜利：", "var_fx_win_kw", "victory,win,won,胜利,你赢,你赢了,赢得了,获胜,game over,win the game,you won")):
            _kw = tk.Frame(c3, bg=FIELD); _kw.pack(fill="x", padx=9, pady=(2, 2))
            tk.Label(_kw, text=_lab, bg=FIELD, fg=FG, font=("Microsoft YaHei", 16)).pack(side="left", padx=(0, 4))
            setattr(self, _varn, tk.StringVar(value=_dflt))
            tk.Entry(_kw, textvariable=getattr(self, _varn), font=("Microsoft YaHei", 16),
                     bg="#ffffff", fg=FG, relief="solid", bd=1).pack(side="left", fill="x", expand=True)
            def _save_kw(var):
                var.trace_add("write", lambda *a: (self._save_cfg() if hasattr(self, "_save_cfg") else None))
            _save_kw(getattr(self, _varn))

        # 区块4：弹窗时长
        c4 = card_panel(frame, padx=padx, py=(8, 8))
        tk.Label(c4, text="弹窗时长", font=("Microsoft YaHei", 15, "bold"),
                 bg=FIELD, fg=FG).pack(anchor="w", padx=9, pady=(8, 4))
        row4 = tk.Frame(c4, bg=FIELD); row4.pack(fill="x", padx=9, pady=(4, 4))
        tk.Label(row4, text="显示时长(秒)：", bg=FIELD, fg=FG, font=("Microsoft YaHei", 17)
                 ).pack(side="left", padx=(0, 4))
        self.var_fx_dur = tk.StringVar(value="3")
        _b, _s = rounded_spinbox(row4, width=5, from_=1, to=10, increment=1, textvariable=self.var_fx_dur)
        _b.pack(side="left", padx=(0, 12))
        self.var_fx_dur.trace_add("write", lambda *a: self._save_cfg())
        tk.Label(row4, text="秒（光效显示后自动淡出；多个提示会向上堆叠依次消失）",
                 bg=FIELD, fg=DIM, font=("Microsoft YaHei", 16)).pack(side="left")

        # 预览击杀/胜利特效（验证特效链路是否正常显示）
        prev = tk.Frame(c4, bg=FIELD); prev.pack(fill="x", padx=9, pady=(8, 6))
        tk.Button(prev, text="预览击杀/胜利特效", command=self._fx_preview_fx,
                  bg=ACCENT, fg="#ffffff", activebackground="#2b46b8", activeforeground="#ffffff",
                  relief="flat", bd=0, font=("Microsoft YaHei", 16, "bold"),
                  cursor="hand2", padx=14, pady=6).pack(side="left", padx=(0, 10))
        tk.Label(prev, text="点击依次弹出“击杀成功”“胜利！”光效，验证特效是否正常显示。",
                 bg=FIELD, fg=DIM, font=("Microsoft YaHei", 16)).pack(side="left")

        # 右上角状态面板颜色
        cs = card_panel(frame, padx=9, py=(6, 4))
        tk.Label(cs, text="右上角状态面板颜色", font=("Microsoft YaHei", 15, "bold"),
                 bg=FIELD, fg=FG).pack(anchor="w", padx=9, pady=(8, 2))
        rs = tk.Frame(cs, bg=FIELD); rs.pack(fill="x", padx=9, pady=(4, 2))
        self.var_fx_status_style = tk.StringVar(value="彩色")
        for _txt, _val in (("彩色", "彩色"), ("灰白", "灰白"), ("蓝紫", "蓝紫"), ("青蓝", "青蓝"),
                           ("橙红", "橙红"), ("绿青", "绿青"), ("固定色", "固定色")):
            tk.Radiobutton(rs, text=_txt, value=_val, variable=self.var_fx_status_style,
                           bg=FIELD, fg=FG, selectcolor="#ffffff", activebackground=FIELD,
                           font=("Microsoft YaHei", 16),
                           command=lambda: self._refresh_status_panel()
                           ).pack(side="left", padx=(0, 14))
        # 右上角状态字号
        rz = tk.Frame(cs, bg=FIELD); rz.pack(fill="x", padx=9, pady=(6, 2))
        tk.Label(rz, text="右上角状态字号：", bg=FIELD, fg=FG, font=("Microsoft YaHei", 16)
                 ).pack(side="left", padx=(0, 4))
        self.var_fx_status_size = tk.StringVar(value="36")
        _sc = tk.Scale(rz, from_=20, to=60, orient="horizontal", showvalue=True,
                       variable=self.var_fx_status_size, resolution=1,
                       bg=FIELD, fg=FG, highlightthickness=0, troughcolor="#ffffff",
                       activebackground=ACCENT, bd=0, font=("Microsoft YaHei", 14),
                       command=lambda _v: self._refresh_status_panel())
        _sc.pack(side="left", padx=(0, 10))
        tk.Label(rz, text="默认36（标题=所选，内容=所选-3，最小18）",
                 bg=FIELD, fg=DIM, font=("Microsoft YaHei", 15)).pack(side="left")
        rs2 = tk.Frame(cs, bg=FIELD); rs2.pack(fill="x", padx=9, pady=(2, 8))
        tk.Label(rs2, text="固定色(#RRGGBB)：", bg=FIELD, fg=FG, font=("Microsoft YaHei", 16)
                 ).pack(side="left", padx=(0, 4))
        self.var_fx_status_color = tk.StringVar(value="#00ff88")
        tk.Entry(rs2, width=10, textvariable=self.var_fx_status_color,
                 font=("Microsoft YaHei", 15), relief="solid", bd=1, justify="center",
                 bg="#ffffff", fg=FG).pack(side="left", padx=(0, 10))
        tk.Label(rs2, text="选择“固定色”后生效（如 #ff3b3b 红 / #00bfff 青 / #ffd700 金）",
                 bg=FIELD, fg=DIM, font=("Microsoft YaHei", 15)).pack(side="left")

    def _fx_preview_fx(self):
        """预览击杀/胜利特效：全屏彩色边框特效，立即弹出两个验证显示。"""
        try:
            self._fx_fullscreen_border("击杀成功")
        except Exception:
            pass
        try:
            self.root.after(500, lambda: self._fx_fullscreen_border("胜利！"))
        except Exception:
            pass
        try:
            self.lbl_status.config(text="已预览特效：击杀成功 + 胜利！")
        except Exception:
            pass

    def _fx_particle_pos(self, sw, sh, th, k, npart):
        """粒子沿屏幕四周周长均匀分布的位置（含四角连续）。"""
        perim = 2.0 * (sw + sh)
        t = (k + 0.5) / float(npart) * perim
        hw = th / 2.0
        if t < sw:
            return (t, hw)
        t -= sw
        if t < sh:
            return (sw - hw, t)
        t -= sh
        if t < sw:
            return (sw - t, sh - hw)
        t -= sw
        return (hw, sh - t)

    def _fx_fullscreen_border(self, text, dur_ms=None):
        """全屏科技炫酷特效：对称等分四周边框 + 冷光底光 + 彩色流动亮灯 + 粒子闪烁。
        四边严格对称、四角闭合；窗口化游戏时浮在画面上方，中央透明不挡操作。"""
        try:
            sw = self.root.winfo_screenwidth(); sh = self.root.winfo_screenheight()
            MAGIC = "#010101"
            w = tk.Toplevel(self.root)
            w.overrideredirect(True)
            w.attributes("-topmost", True)
            w.attributes("-transparentcolor", MAGIC)
            # 注意：不能同时设 -alpha。transparentcolor 与 alpha 组合会破坏分层窗口重绘，
            # 导致彩色灯动画不流动、边框某些区域（角/左侧）不显示——提示框正是没有设 alpha 才正常流动。
            w.geometry("%dx%d+0+0" % (sw, sh))
            w.configure(bg=MAGIC)
            c = tk.Canvas(w, width=sw, height=sh, bg=MAGIC, highlightthickness=0, bd=0)
            c.pack()
            import math
            th = 12; gap = 3
            def side(edge_len, is_horiz, x0, y0, reverse):
                n = int(math.ceil(edge_len / 96.0))
                seg = edge_len / float(n)
                idx = list(range(n - 1, -1, -1)) if reverse else list(range(n))
                out = []
                for i in idx:
                    s = i * seg; e = (i + 1) * seg
                    e2 = e - gap if (e - gap) > s else e
                    if is_horiz:
                        out.append((x0 + s, y0, x0 + e2, y0 + th))
                    else:
                        out.append((x0, y0 + s, x0 + th, y0 + e2))
                return out
            # 四边等分、顶底/左右镜像对称、四角由两边灯共同覆盖闭合；顺序绕圈连续便于蛇形流动
            lamps = side(sw, True, 0, 0, False)            # 顶：左→右
            lamps += side(sh, False, sw - th, 0, False)    # 右：上→下
            lamps += side(sw, True, 0, sh - th, True)      # 底：右→左
            lamps += side(sh, False, 0, 0, True)           # 左：下→上
            ids = [c.create_rectangle(x0, y0, x1, y1, fill="#2c2c31", outline="")
                   for (x0, y0, x1, y1) in lamps]
            w._fx_ids = ids
            self._fx_fullscreen_anim(w, c, 0)
            d = dur_ms or self._fx_dur_ms()
            self.root.after(d, lambda: self._fade_fullscreen(w))
        except Exception:
            pass

    def _fx_fullscreen_anim(self, w, c, frame):
        """全屏特效动画：与提示框完全一致的彩色蛇形流动（饱和0.9/亮度1.0/85ms一帧）。"""
        try:
            if not w.winfo_exists():
                return
            import colorsys
            ids = getattr(w, "_fx_ids", [])
            L = len(ids)
            if L == 0:
                return
            speed = 7.0
            for i in range(L):
                hue = (i * (360.0 / L) + frame * speed) % 360.0
                r, g, b = colorsys.hsv_to_rgb(hue / 360.0, 0.9, 1.0)
                col = "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255))
                try:
                    c.itemconfig(ids[i], fill=col)
                except Exception:
                    pass
            w.after(85, lambda: self._fx_fullscreen_anim(w, c, frame + 1))
        except Exception:
            pass

    def _fade_fullscreen(self, w, steps=0):
        """全屏边框淡出并销毁；最多12步强制销毁，避免透明色下 alpha 不生效导致残留/卡顿。"""
        try:
            if not w.winfo_exists():
                return
            if steps >= 12:
                try: w.destroy()
                except Exception: pass
                return
            a = float(w.attributes("-alpha"))
            if a <= 0.05:
                try: w.destroy()
                except Exception: pass
                return
            w.attributes("-alpha", max(0.0, a - 0.15))
            self.root.after(60, lambda: self._fade_fullscreen(w, steps + 1))
        except Exception:
            try: w.destroy()
            except Exception: pass

    def _fx_hk_enabled(self):
        v = getattr(self, "var_fx_hk_on", None)
        if v is None:
            return True
        return v.get() == "1"

    def _fx_dur_ms(self):
        v = getattr(self, "var_fx_dur", None)
        if v is None:
            return 3000
        try:
            return max(500, min(15000, int(float(v.get()) * 1000)))
        except Exception:
            return 3000

    def _fx_auto_start(self):
        """软件启动后自动启动已勾选的光效通道（胜利屏检 + 日志监听）。"""
        if self._closing:
            return
        try:
            if ((getattr(self, "var_fx_win", None) is not None and self.var_fx_win.get() == "1")
                    or (getattr(self, "var_fx_win_screen", None) is not None and self.var_fx_win_screen.get() == "1")):
                self._fx_toggle_win_screen()
            if getattr(self, "var_fx_log_on", None) is not None and self.var_fx_log_on.get() == "1":
                self._fx_toggle_log()
        except Exception:
            pass

    def _fx_toggle_log(self):
        if self.var_fx_log_on.get() == "1":
            self._fx_watch_stop = False
            try:
                mouse_native._create_native_thread(self._fx_log_worker)
            except Exception:
                self._fx_watch_stop = True
                self.var_fx_log_on.set("0")
                self.lbl_status.config(text="日志监听启动失败。")
        else:
            self._fx_watch_stop = True

    def _fx_log_worker(self):
        """日志监听线程：勾选后保持勾上（点得动）。没选日志时提示去选并等待，选好后自动开始监听；
        日志文件被删/不可读时也提示并等待，绝不把勾弹回。"""
        while not self._closing and not self._fx_watch_stop:
            path = self.var_fx_log_path.get().strip()
            if not path:
                cands = self._fx_auto_find_log()
                if cands:
                    path = cands[0]
                    try:
                        self.root.after(0, lambda p=path: self.var_fx_log_path.set(p))
                    except Exception:
                        pass
            if not path:
                try:
                    self.root.after(0, lambda: self.lbl_status.config(
                        text="日志监听：请先在光效设置里选 latest.log（自动检索或浏览）。勾选已保持，选好后自动生效。"))
                except Exception:
                    pass
                time.sleep(2.0)
                continue
            if not os.path.isfile(path):
                try:
                    self.root.after(0, lambda: self.lbl_status.config(
                        text="日志监听：日志文件不存在，请重新选择（自动检索或浏览）。"))
                except Exception:
                    pass
                time.sleep(2.0)
                continue
            # 自动检测日志编码（网易MC中文日志常为GBK，用utf-8会丢中文，匹配不到击杀/胜利等关键词）
            try:
                _enc = "utf-8"
                with io.open(path, "rb") as _rf:
                    _head = _rf.read(4096)
                try:
                    _head.decode("utf-8")
                except UnicodeDecodeError:
                    _enc = "gbk"
            except Exception:
                _enc = "gbk"
            try:
                f = io.open(path, "r", encoding=_enc, errors="ignore")
            except Exception:
                try:
                    f = io.open(path, "r", encoding="gbk", errors="ignore")
                except Exception:
                    try:
                        self.root.after(0, lambda: self.lbl_status.config(
                            text="日志监听：无法读取日志文件，请重新选择。"))
                    except Exception:
                        pass
                    time.sleep(2.0)
                    continue
            try:
                f.seek(0, 2)   # 只读新增内容
                last_ev = 0.0
                while not self._closing and not self._fx_watch_stop:
                    line = f.readline()
                    if line:
                        last_ev = self._fx_match_line(line, last_ev)
                    else:
                        f.seek(0, 2)   # 日志被重写(游戏重启)时回到新文件尾
                        time.sleep(0.3)
            finally:
                try:
                    f.close()
                except Exception:
                    pass
            if self._fx_watch_stop:
                return
            time.sleep(0.5)

    def _fx_match_line(self, line, last_ev):
        try:
            now = time.time()
            low = line.lower()

            def ev_hit(swvar, kws, text):
                if swvar is None or swvar.get() != "1":
                    return False
                for k in kws:
                    if k and k.lower() in low:
                        if now - last_ev > 1.5:   # 节流：同一瞬间重复行只弹一次
                            self._fx_fullscreen_border(text)
                        return True
                return False

            kk = self._fx_kws(self.var_fx_kill_kw.get(), "击杀,kill,slain,death,被击杀,击杀了")
            bk = self._fx_kws(self.var_fx_bed_kw.get(), "床,bed,destroyed,摧毁,拆")
            fk = self._fx_kws(self.var_fx_final_kw.get(), "最终击杀,决赛击杀,final,比赛结束")
            wk = self._fx_kws(getattr(self, "var_fx_win_kw", None).get() if hasattr(self, "var_fx_win_kw") else "",
                              "victory,win,won,胜利,你赢,你赢了,赢得了,获胜,game over,win the game,you won")
            if ev_hit(self.var_fx_final, fk, "最终击杀！"):
                return now
            if ev_hit(self.var_fx_kill, kk, "击杀成功"):
                return now
            if ev_hit(self.var_fx_bed, bk, "床已摧毁"):
                return now
            if ev_hit(getattr(self, "var_fx_win", None), wk, "胜利！"):
                return now
            return last_ev
        except Exception:
            return last_ev

    def _fx_toggle_win_screen(self):
        """胜利·屏幕检测开关：勾选后独立启动截屏+OCR 线程（不依赖日志监听），识别到“胜利”就弹光效。"""
        if getattr(self, "_fx_screen_started", False):
            return
        if self.var_fx_win.get() == "1" or (getattr(self, "var_fx_win_screen", None) is not None
                                             and self.var_fx_win_screen.get() == "1"):
            self._fx_screen_started = True
            self._fx_screen_stop = False
            try:
                mouse_native._create_native_thread(self._fx_screen_worker)
            except Exception:
                import threading as _th
                self._fx_screen_started = True
                self._fx_screen_stop = False
                _th.Thread(target=self._fx_screen_worker, daemon=True).start()
        else:
            self._fx_screen_stop = True

    def _fx_screen_worker(self):
        """胜利屏幕检测独立线程：每约 1.5s 截屏+OCR，识别到“胜利/victory/win”就弹光效。"""
        last_ev = 0.0
        while not self._closing and not self._fx_screen_stop:
            try:
                if self._fx_screen_win_check():
                    now = time.time()
                    if now - last_ev > 2.0:
                        self._fx_fullscreen_border("胜利！")
                        last_ev = now
            except Exception:
                pass
            time.sleep(2.5)

    def _fx_kws(self, raw, dflt):
        s = (raw or "").strip() or dflt
        return [x.strip() for x in s.split(",") if x.strip()]

    def _fx_screen_win_check(self):
        """屏幕检测胜利（OCR·Windows 自带引擎）：截取屏幕中央区域，识别是否出现“胜利/victory/win/you won”等字样。
        用系统自带 OCR，无需额外安装；截图 + OCR 交给 PowerShell 完成，识别到关键字样即判定胜利。"""
        try:
            import PIL.ImageGrab as IG, subprocess, tempfile
            try:
                _w, _h = mouse_native.screen_size()
            except Exception:
                _w, _h = 1920, 1080
            _cx, _cy = _w // 2, _h // 2
            _bw, _bh = min(_w, 1100), min(_h, 600)
            _x0 = max(0, _cx - _bw // 2); _y0 = max(0, _cy - _bh // 3)
            _img = os.path.join(tempfile.gettempdir(), "_tzr_ocr.png")
            IG.grab(bbox=(_x0, _y0, _x0 + _bw, _y0 + _bh)).convert("RGB").save(_img)
            _ps = os.path.join(tempfile.gettempdir(), "_tzr_ocr.ps1")
            if not os.path.isfile(_ps):
                io.open(_ps, "w", encoding="utf-8-sig").write(self._FX_OCR_PS)
            _r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", _ps, _img],
                                capture_output=True, text=True, timeout=20,
                                creationflags=0x08000000)  # CREATE_NO_WINDOW：隐藏PowerShell窗口，不闪屏
            # Windows OCR 常在每个字/词间加空格（如“胜 利”“you win”），先去掉所有空格再匹配
            _txt = ((_r.stdout or "").replace(" ", "")).lower()
            for _k in ("胜利", "victory", "youwin", "youwon", "winthegame", "wonthegame", "victory!"):
                if _k in _txt:
                    return True
            return False
        except Exception:
            return False

    @property
    def _FX_OCR_PS(self):
        """Windows 自带 OCR 引擎的 PowerShell 脚本（WinRT），读一张图片返回识别文本。"""
        return ("param([string]$img)\n"
                "Add-Type -AssemblyName System.Runtime.WindowsRuntime\n"
                "$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]\n"
                "$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Foundation, ContentType=WindowsRuntime]\n"
                "$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType=WindowsRuntime]\n"
                "$null = [Windows.Globalization.Language, Windows.Globalization, ContentType=WindowsRuntime]\n"
                "$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {\n"
                "    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'\n"
                "})[0]\n"
                "Function Await($WinRtTask, $ResultType) {\n"
                "    $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)\n"
                "    $netTask = $asTask.Invoke($null, @($WinRtTask))\n"
                "    $netTask.Wait(-1) | Out-Null\n"
                "    $netTask.Result\n"
                "}\n"
                "try {\n"
                "    $file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($img)) ([Windows.Storage.StorageFile])\n"
                "    $stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])\n"
                "    $decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])\n"
                "    $bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])\n"
                "    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()\n"
                "    $result = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])\n"
                "    $result.Text\n"
                "} catch { Write-Output '' }\n")

    def _fx_auto_find_log_ui(self):
        cands = self._fx_auto_find_log()
        if not cands:
            self.var_fx_log_path.set("")
            self.lbl_status.config(text="未找到日志文件，请点“浏览”手动选择 logs\\latest.log")
        elif len(cands) == 1:
            self.var_fx_log_path.set(cands[0])
            self.lbl_status.config(text="已找到日志：%s" % cands[0])
        else:
            self._fx_pick_log(cands)

    def _fx_auto_find_log(self):
        """扫描常见位置（原版/网易/PCL/所有盘符）里的 logs/latest.log，返回候选列表（按修改时间新到旧）。
        网易、PCL、多版本混装会扫出多个，交给用户自己选，绝不静默选错。"""
        found = []
        roots = [os.path.expandvars(r"%APPDATA%\.minecraft\logs"),
                 os.path.expandvars(r"%APPDATA%\Netease"),
                 os.path.expandvars(r"%USERPROFILE%\AppData\Roaming\.minecraft\logs")]
        drives = []
        for d in "CDEFGH":
            p = d + ":\\"
            if os.path.exists(p):
                drives.append(p)
        for r in roots + drives:
            if not os.path.isdir(r):
                continue
            for dp, dn, fn in os.walk(r):
                if dp.count(os.sep) - r.count(os.sep) > 4:
                    dn[:] = []
                    continue
                if "latest.log" in fn:
                    p = os.path.join(dp, "latest.log")
                    if p not in found:
                        found.append(p)
        if not found:
            return []
        found.sort(key=lambda p: os.path.getmtime(p) if os.path.isfile(p) else 0, reverse=True)
        return found

    def _fx_auto_find_first(self):
        cands = self._fx_auto_find_log()
        return cands[0] if cands else ""

    def _fx_pick_log(self, cands):
        """找到多个日志时弹窗让用户选（网易/PCL/多版本混装时避免选错）。"""
        win = tk.Toplevel(self.root)
        win.title("选择日志文件")
        win.attributes("-topmost", True)
        win.configure(bg=BG)
        tk.Label(win, text="找到多个日志文件，请选择你现在玩布吉岛用的那个版本：",
                 bg=BG, fg=FG, font=("Microsoft YaHei", 15, "bold")).pack(padx=20, pady=(14, 8))
        tk.Label(win, text="（每个版本一个 logs\\latest.log；PCL 和网易的别选混了，选错可回来重新点“自动检索”切换）",
                 bg=BG, fg=DIM, font=("Microsoft YaHei", 12)).pack(padx=20)
        _cnt = 0
        for p in cands[:8]:
            _cnt += 1
            try:
                _mt = time.strftime("%m-%d %H:%M", time.localtime(os.path.getmtime(p)))
            except Exception:
                _mt = ""
            tk.Button(win, text="%s  [%s]" % (p, _mt),
                      font=("Microsoft YaHei", 12), bg="#ffffff", fg=FG,
                      activebackground="#e8e8ec", activeforeground=FG,
                      anchor="w", justify="left", relief="solid", bd=1,
                      command=lambda pp=p: self._fx_pick_done(pp, win)
                      ).pack(fill="x", padx=20, pady=3)
        tk.Button(win, text="都不是，取消（用“浏览”手动选）",
                  font=("Microsoft YaHei", 13), bg="#e8e8ec", fg=FG, relief="flat", bd=0,
                  command=win.destroy).pack(pady=(10, 14))
        _w = min(760, max(460, self.root.winfo_screenwidth() // 2))
        _h = min(560, 120 + _cnt * 44)
        win.geometry("%dx%d+%d+%d" % (_w, _h,
                                       (self.root.winfo_screenwidth() - _w) // 2,
                                       (self.root.winfo_screenheight() - _h) // 3))

    def _fx_pick_done(self, p, win):
        self.var_fx_log_path.set(p)
        self.lbl_status.config(text="已选择日志：%s" % p)
        try:
            win.destroy()
        except Exception:
            pass

    def _fx_browse_log(self):
        from tkinter import filedialog
        p = filedialog.askopenfilename(title="选择 MC 日志文件 latest.log",
                                       filetypes=[("日志文件", "*.log"), ("所有文件", "*.*")])
        if p:
            self.var_fx_log_path.set(p)
            self.lbl_status.config(text="已选择日志：%s" % p)

    def _build_general_tab(self, frame):
        padx = 16
        tk.Label(frame, text="通用功能", font=("Microsoft YaHei", 16, "bold"),
                 bg=PANEL, fg=FG).pack(anchor="w", padx=padx, pady=(16, 2))
        tk.Label(frame, text="末影珍珠 / 搭路蛋 / 烈焰弹 / 烈焰弹+珍珠，各自绑定独立启动键（在“主页”绑定），按一次启动、再按一次停止。",
                 font=("Microsoft YaHei", 16), bg=PANEL, fg=DIM, wraplength=520, justify="left"
                 ).pack(anchor="w", padx=padx)

        # ---- 末影珍珠卡片 ----
        # 投掷类统一说明
        tk.Label(frame, text="下面三个投掷类（末影珍珠 / 搭路蛋 / 烈焰弹）玩法一样：先在游戏快捷栏把道具放到你设定的数字格（只能2-9，第1格留给主手），按启动键后软件自动先按那个数字键选中 → 右键发射一颗 → 再按回1格（回到主手）。投完自动停、可再按再投。",
                 font=("Microsoft YaHei", 16), bg=PANEL, fg=DIM, wraplength=520, justify="left"
                 ).pack(anchor="w", padx=padx, pady=(4, 2))
        def _throw_card(title, var_attr, default, key_attr):
            cc = card_panel(frame, padx=padx, py=(8, 4))
            tk.Label(cc, text=title, font=("Microsoft YaHei", 15, "bold"),
                     bg=FIELD, fg=FG).pack(anchor="w", padx=9, pady=(10, 2))
            pw = tk.Frame(cc, bg=FIELD); pw.pack(fill="x", padx=9, pady=(4, 4))
            tk.Label(pw, text="快捷栏数字键(2-9)：", bg=FIELD, fg=FG, font=("Microsoft YaHei", 17)
                     ).pack(side="left", padx=(0, 4))
            setattr(self, var_attr, tk.StringVar(value=default))
            _b, _s = rounded_spinbox(pw, width=5, from_=2, to=9, increment=1,
                                     textvariable=getattr(self, var_attr))
            _b.pack(side="left", padx=(0, 10))
            tk.Label(cc, text="按启动键：自动按设定数字键选中 → 右键发射 → 回到1格。",
                     bg=FIELD, fg=DIM, font=("Microsoft YaHei", 16), wraplength=520, justify="left"
                     ).pack(anchor="w", padx=9, pady=(4, 10))
            return cc
        _throw_card("末影珍珠（一键投掷）", "var_pearl_key", "3", "pearl_key")
        _throw_card("搭路蛋（一键投掷）", "var_egg_key", "4", "egg_key")
        _throw_card("烈焰弹（一键投掷）", "var_fire_key", "5", "fire_key")

        # ---- 烈焰弹+珍珠连招卡片 ----
        cc = card_panel(frame, padx=padx, py=(8, 4))
        tk.Label(cc, text="烈焰弹+珍珠（炸飞连招）", font=("Microsoft YaHei", 15, "bold"),
                 bg=FIELD, fg=FG).pack(anchor="w", padx=9, pady=(10, 2))
        r1 = tk.Frame(cc, bg=FIELD); r1.pack(fill="x", padx=9, pady=(4, 2))
        tk.Label(r1, text="烈焰弹格(2-9)：", bg=FIELD, fg=FG, font=("Microsoft YaHei", 17)
                 ).pack(side="left", padx=(0, 4))
        self.var_firepearl_fire_key = tk.StringVar(value="2")
        _b, _s = rounded_spinbox(r1, width=5, from_=2, to=9, increment=1, textvariable=self.var_firepearl_fire_key)
        _b.pack(side="left", padx=(0, 10))
        tk.Label(r1, text="末影珍珠格(2-9)：", bg=FIELD, fg=FG, font=("Microsoft YaHei", 17)
                 ).pack(side="left", padx=(8, 4))
        self.var_firepearl_pearl_key = tk.StringVar(value="3")
        _b2, _s2 = rounded_spinbox(r1, width=5, from_=2, to=9, increment=1, textvariable=self.var_firepearl_pearl_key)
        _b2.pack(side="left", padx=(0, 10))
        r2 = tk.Frame(cc, bg=FIELD); r2.pack(fill="x", padx=9, pady=(4, 2))
        tk.Label(r2, text="炸飞延迟(ms)：", bg=FIELD, fg=FG, font=("Microsoft YaHei", 17)
                 ).pack(side="left", padx=(0, 4))
        self.var_firepearl_gap = tk.StringVar(value="120")
        _b3, _s3 = rounded_spinbox(r2, width=6, from_=0, to=3000, increment=20, textvariable=self.var_firepearl_gap)
        _b3.pack(side="left", padx=(0, 10))
        tk.Label(r2, text="ms（烈焰弹把自己炸飞后，等这么久再扔珍珠离开；按键→右键速度与上面投掷一致）",
                 bg=FIELD, fg=DIM, font=("Microsoft YaHei", 16), wraplength=520, justify="left").pack(side="left")
        tk.Label(cc, text="原理：按烈焰弹数字键 → 右键发射把自己炸飞 → 等“炸飞延迟”让你飞起来 → 按珍珠数字键 → 右键发射珍珠瞬移离开 → 回到1格。按启动键执行一次。",
                 bg=FIELD, fg=DIM, font=("Microsoft YaHei", 16), wraplength=520, justify="left"
                 ).pack(anchor="w", padx=9, pady=(6, 10))

        # ---- 搭桥蛋+烈焰弹连招卡片（快速）----
        ce = card_panel(frame, padx=padx, py=(8, 4))
        tk.Label(ce, text="搭桥蛋+烈焰弹（快速连招）", font=("Microsoft YaHei", 15, "bold"),
                 bg=FIELD, fg=FG).pack(anchor="w", padx=9, pady=(10, 2))
        re1 = tk.Frame(ce, bg=FIELD); re1.pack(fill="x", padx=9, pady=(4, 2))
        tk.Label(re1, text="搭桥蛋格(2-9)：", bg=FIELD, fg=FG, font=("Microsoft YaHei", 17)
                 ).pack(side="left", padx=(0, 4))
        self.var_eggfire_egg_key = tk.StringVar(value="7")
        _be, _se = rounded_spinbox(re1, width=5, from_=2, to=9, increment=1, textvariable=self.var_eggfire_egg_key)
        _be.pack(side="left", padx=(0, 10))
        tk.Label(re1, text="烈焰弹格(2-9)：", bg=FIELD, fg=FG, font=("Microsoft YaHei", 17)
                 ).pack(side="left", padx=(8, 4))
        self.var_eggfire_fire_key = tk.StringVar(value="6")
        _be2, _se2 = rounded_spinbox(re1, width=5, from_=2, to=9, increment=1, textvariable=self.var_eggfire_fire_key)
        _be2.pack(side="left", padx=(0, 10))
        re2 = tk.Frame(ce, bg=FIELD); re2.pack(fill="x", padx=9, pady=(4, 2))
        tk.Label(re2, text="衔接延迟(ms)：", bg=FIELD, fg=FG, font=("Microsoft YaHei", 17)
                 ).pack(side="left", padx=(0, 4))
        self.var_eggfire_gap = tk.StringVar(value="60")
        _be3, _se3 = rounded_spinbox(re2, width=6, from_=0, to=2000, increment=10, textvariable=self.var_eggfire_gap)
        _be3.pack(side="left", padx=(0, 10))
        tk.Label(re2, text="ms（搭桥蛋放桥后，等这么久再切烈焰弹发射；默认很低、要更快就调小）",
                 bg=FIELD, fg=DIM, font=("Microsoft YaHei", 16), wraplength=520, justify="left").pack(side="left")
        tk.Label(ce, text="原理：按搭桥蛋数字键 → 右键放桥 → 极短衔接延迟 → 按烈焰弹数字键 → 右键发射 → 回到1格。按启动键执行一次。",
                 bg=FIELD, fg=DIM, font=("Microsoft YaHei", 16), wraplength=520, justify="left"
                 ).pack(anchor="w", padx=9, pady=(6, 10))

        # 所有数字输入：数字校验 + 即时保存（Bug1/Bug2）
        def _guard_gen(var):
            def _on(*_a):
                v = var.get()
                if v and not (v.count(".") <= 1 and v.replace(".", "").replace("-", "").isdigit()):
                    var.set("".join(ch for ch in v if ch.isdigit() or ch == ".")[:6])
                try:
                    self._save_cfg()
                except Exception:
                    pass
            var.trace_add("write", _on)
        for _va in ("var_pearl_key", "var_egg_key", "var_fire_key",
                    "var_firepearl_fire_key", "var_firepearl_pearl_key", "var_firepearl_gap",
                    "var_eggfire_egg_key", "var_eggfire_fire_key", "var_eggfire_gap"):
            if hasattr(self, _va):
                _guard_gen(getattr(self, _va))

        tk.Label(frame, text="运行方式：在“主页”给 PVP连击 / 末影珍珠 绑定启动键；PVP 按一次开始监听（再按停），珍珠按一次投一颗。游戏中可按 F9 紧急全停、F10 强制退出。",
                 font=("Microsoft YaHei", 16), bg=PANEL, fg=DIM, wraplength=520, justify="left"
                 ).pack(anchor="w", padx=padx, pady=(12, 16))

    def _start_pvp(self):
        try:
            tap = max(10, min(400, int(self.var_pvp_tap_ms.get())))
        except Exception:
            tap = 120
        self.pvp_tap_ms = tap
        self.pvp_mode = self.var_pvp_mode.get()
        self.on_state["pvp"] = True
        self._update_state_label("pvp")
        self.lbl_status.config(text="PVP连击运行中（%s，松键%dms）。你每点一下左键，自动%s；再按启动键或 F9 停止。"
                               % ("W-tap" if self.pvp_mode == "w" else "S-tap", tap,
                                  "松W一下" if self.pvp_mode == "w" else "退S一下"))
        try:
            if _P_MouseListener is not None:
                self._pvp_listener = _P_MouseListener(on_click=self._pvp_on_click)
                self._pvp_listener.start()
                return
            mouse_native._create_native_thread(self._pvp_worker)
        except Exception:
            self.root.after(2, self._pvp_tick)

    def _pvp_on_click(self, x, y, button, pressed):
        """pynput 全局鼠标监听回调：每次物理左键按下就触发一次 W-tap/S-tap。
        左键连点模拟出来的左键(最近80ms内)会被忽略，避免与左键连点互扰导致画面划不动。"""
        if self._closing or not self.on_state.get("pvp", False):
            return
        if button == _P_MouseButton.left and pressed:
            if time.time() - getattr(self, "_last_sim_left", 0.0) < 0.08:
                return
            try:
                self._pvp_tap_once()
            except Exception:
                pass

    def _pvp_tap_once(self):
        vk_w = mouse_native.NAME_TO_VK["W"]
        vk_s = mouse_native.NAME_TO_VK["S"]
        if self.pvp_mode == "s":
            mouse_native.key_press(vk_s)
            time.sleep(self.pvp_tap_ms / 1000.0)
            mouse_native.key_release(vk_s)
        else:
            mouse_native.key_release(vk_w)
            time.sleep(self.pvp_tap_ms / 1000.0)
            mouse_native.key_press(vk_w)

    def _pvp_worker(self):
        """PVP连击线程：每次按下左键立即触发一次 W-tap/S-tap；按住左键连点期间按固定间隔持续触发
        （配合 MC 长按连点，做到“每一下攻击退/松一下”）；松开左键后重置，下次按下立即触发。"""
        vk_w = mouse_native.NAME_TO_VK["W"]
        vk_s = mouse_native.NAME_TO_VK["S"]
        tap = self.pvp_tap_ms / 1000.0
        use_s = (self.pvp_mode == "s")
        interval = max(self.pvp_tap_ms, 150) / 1000.0   # 连点间隔：松键时长不足150ms时用150ms
        last_t = 0.0
        prev_down = False
        try:
            while not self._closing and self.on_state.get("pvp", False):
                down = bool(mouse_native._key_down(0x01))
                now = time.time()
                if down and (not prev_down or (now - last_t) >= interval):
                    if use_s:
                        mouse_native.key_press(vk_s)
                        time.sleep(tap)
                        mouse_native.key_release(vk_s)
                    else:
                        mouse_native.key_release(vk_w)
                        time.sleep(tap)
                        mouse_native.key_press(vk_w)
                    last_t = time.time()
                prev_down = down
                time.sleep(0.002)
        finally:
            pass

    def _pvp_tick(self):
        """PVP连击兜底：原生线程不可用时退回主线程定时器（周期触发）。"""
        if self._closing or not self.on_state.get("pvp", False):
            return
        vk_w = mouse_native.NAME_TO_VK["W"]
        vk_s = mouse_native.NAME_TO_VK["S"]
        down = bool(mouse_native._key_down(0x01))
        last = getattr(self, "_pvp_last_t", 0.0)
        prev = getattr(self, "_pvp_prev_down", False)
        now = time.time()
        interval = max(self.pvp_tap_ms, 150) / 1000.0
        if down and (not prev or (now - last) >= interval):
            if self.pvp_mode == "s":
                mouse_native.key_press(vk_s)
                self.root.after(self.pvp_tap_ms, lambda: mouse_native.key_release(vk_s))
            else:
                mouse_native.key_release(vk_w)
                self.root.after(self.pvp_tap_ms, lambda: mouse_native.key_press(vk_w))
            self._pvp_last_t = now
        self._pvp_prev_down = down
        self.root.after(4, self._pvp_tick)

    def _start_pearl(self):
        try:
            k = max(2, min(9, int(self.var_pearl_key.get())))
        except Exception:
            k = 3
        self.pearl_key = k
        self.on_state["pearl"] = True
        self._update_state_label("pearl")
        self.lbl_status.config(text="末影珍珠一键投掷中（按%d选中→右键发射→回1）…" % k)
        try:
            mouse_native._create_native_thread(self._pearl_worker)
        except Exception:
            self.root.after(2, self._pearl_tick)

    def _throw_sequence(self, digit):
        """通用投掷序列：先确保右键松开 → 按设定数字键选中道具(加长保持) → 右键发射 → 回到1格(主手)。
        加长按键保持与回程间隔，确保道具必扔出、不被吞键。"""
        vk = 0x30 + digit           # '1'=0x31 ... '9'=0x39
        vk_ret = 0x31               # 回到 1 格
        try:
            mouse_native.mouse_release("right")   # 避免右键被按住导致点击被吞
            mouse_native.key_press(vk)
            time.sleep(0.06)                      # 确保快捷栏切换选中
            mouse_native.key_release(vk)
            time.sleep(0.04)
            mouse_native.mouse_press("right")
            time.sleep(0.05)
            mouse_native.mouse_release("right")
            time.sleep(0.04)
            mouse_native.key_press(vk_ret)
            time.sleep(0.04)
            mouse_native.key_release(vk_ret)
        finally:
            mouse_native.mouse_release("right")
            mouse_native.key_release(vk)
            mouse_native.key_release(vk_ret)

    def _pearl_worker(self):
        """末影珍珠线程：按数字键选中珍珠 → 右键发射 → 回到1 → 自动停。"""
        self._throw_sequence(self.pearl_key)
        self.on_state["pearl"] = False
        try:
            self.root.after(0, lambda: (self._update_state_label("pearl"),
                                        self.lbl_status.config(text="末影珍珠已投掷并回到1，可再按启动键投下一颗。")))
        except Exception:
            pass

    def _pearl_tick(self):
        """末影珍珠兜底：原生线程不可用时退回主线程定时器。"""
        if self._closing or not self.on_state.get("pearl", False):
            return
        self._throw_sequence(self.pearl_key)
        self.on_state["pearl"] = False
        self.root.after(0, lambda: (self._update_state_label("pearl"),
                                    self.lbl_status.config(text="末影珍珠已投掷并回到1，可再按启动键投下一颗。")))

    def _start_egg(self):
        try:
            k = max(2, min(9, int(self.var_egg_key.get())))
        except Exception:
            k = 4
        self.egg_key = k
        self.on_state["egg"] = True
        self._update_state_label("egg")
        self.lbl_status.config(text="搭路蛋一键投掷中（按%d选中→右键发射→回1）…" % k)
        try:
            mouse_native._create_native_thread(self._egg_worker)
        except Exception:
            self.root.after(2, self._egg_tick)

    def _egg_worker(self):
        self._throw_sequence(self.egg_key)
        self.on_state["egg"] = False
        try:
            self.root.after(0, lambda: (self._update_state_label("egg"),
                                        self.lbl_status.config(text="搭路蛋已投掷并回到1，可再按启动键投下一颗。")))
        except Exception:
            pass

    def _egg_tick(self):
        if self._closing or not self.on_state.get("egg", False):
            return
        self._throw_sequence(self.egg_key)
        self.on_state["egg"] = False
        self.root.after(0, lambda: (self._update_state_label("egg"),
                                    self.lbl_status.config(text="搭路蛋已投掷并回到1，可再按启动键投下一颗。")))

    def _start_fire(self):
        try:
            k = max(2, min(9, int(self.var_fire_key.get())))
        except Exception:
            k = 5
        self.fire_key = k
        self.on_state["fire"] = True
        self._update_state_label("fire")
        self.lbl_status.config(text="烈焰弹一键投掷中（按%d选中→右键发射→回1）…" % k)
        try:
            mouse_native._create_native_thread(self._fire_worker)
        except Exception:
            self.root.after(2, self._fire_tick)

    def _fire_worker(self):
        self._throw_sequence(self.fire_key)
        self.on_state["fire"] = False
        try:
            self.root.after(0, lambda: (self._update_state_label("fire"),
                                        self.lbl_status.config(text="烈焰弹已投掷并回到1，可再按启动键投下一颗。")))
        except Exception:
            pass

    def _fire_tick(self):
        if self._closing or not self.on_state.get("fire", False):
            return
        self._throw_sequence(self.fire_key)
        self.on_state["fire"] = False
        self.root.after(0, lambda: (self._update_state_label("fire"),
                                    self.lbl_status.config(text="烈焰弹已投掷并回到1，可再按启动键投下一颗。")))

    def _start_firepearl(self):
        try:
            fk = max(2, min(9, int(self.var_firepearl_fire_key.get())))
        except Exception:
            fk = 2
        try:
            pk = max(2, min(9, int(self.var_firepearl_pearl_key.get())))
        except Exception:
            pk = 3
        try:
            gap = max(0, min(3000, int(self.var_firepearl_gap.get())))
        except Exception:
            gap = 120
        self.firepearl_fire_key = fk; self.firepearl_pearl_key = pk; self.firepearl_gap = gap
        self.on_state["firepearl"] = True
        self._update_state_label("firepearl")
        self.lbl_status.config(text="烈焰弹+珍珠连招执行中（烈焰弹%d→炸飞→延迟%dms→珍珠%d→发射→回1）…" % (fk, gap, pk))
        try:
            mouse_native._create_native_thread(self._firepearl_worker)
        except Exception:
            self.root.after(2, self._firepearl_tick)

    def _firepearl_sequence(self, fire_k, pearl_k, gap_ms):
        """烈焰弹+珍珠连招：按烈焰弹键→右键发射(把自己炸飞) → 等待 gap → 按珍珠键→右键发射(离开) → 回1。
        按键→右键速度与通用一键投掷一致。"""
        vk_f = 0x30 + fire_k
        vk_p = 0x30 + pearl_k
        vk_ret = 0x31
        try:
            mouse_native.mouse_release("right")
            mouse_native.key_press(vk_f); time.sleep(0.06)
            mouse_native.key_release(vk_f); time.sleep(0.04)
            mouse_native.mouse_press("right"); time.sleep(0.05)
            mouse_native.mouse_release("right")
            time.sleep(max(0, gap_ms) / 1000.0)
            mouse_native.key_press(vk_p); time.sleep(0.06)
            mouse_native.key_release(vk_p); time.sleep(0.04)
            mouse_native.mouse_press("right"); time.sleep(0.05)
            mouse_native.mouse_release("right")
            time.sleep(0.04)
            mouse_native.key_press(vk_ret); time.sleep(0.04)
            mouse_native.key_release(vk_ret)
        finally:
            mouse_native.mouse_release("right")
            mouse_native.key_release(vk_f)
            mouse_native.key_release(vk_p)
            mouse_native.key_release(vk_ret)

    def _firepearl_worker(self):
        self._firepearl_sequence(self.firepearl_fire_key, self.firepearl_pearl_key, self.firepearl_gap)
        self.on_state["firepearl"] = False
        try:
            self.root.after(0, lambda: (self._update_state_label("firepearl"),
                                        self.lbl_status.config(text="烈焰弹+珍珠连招完成（已炸飞并离开，回到1），可再按启动键再来一次。")))
        except Exception:
            pass

    def _firepearl_tick(self):
        if self._closing or not self.on_state.get("firepearl", False):
            return
        self._firepearl_sequence(self.firepearl_fire_key, self.firepearl_pearl_key, self.firepearl_gap)
        self.on_state["firepearl"] = False
        self.root.after(0, lambda: (self._update_state_label("firepearl"),
                                    self.lbl_status.config(text="烈焰弹+珍珠连招完成（已炸飞并离开，回到1），可再按启动键再来一次。")))

    def _start_eggfire(self):
        try:
            ek = max(2, min(9, int(self.var_eggfire_egg_key.get())))
        except Exception:
            ek = 7
        try:
            fk = max(2, min(9, int(self.var_eggfire_fire_key.get())))
        except Exception:
            fk = 6
        try:
            gap = max(0, min(2000, int(self.var_eggfire_gap.get())))
        except Exception:
            gap = 60
        self.eggfire_egg_key = ek; self.eggfire_fire_key = fk; self.eggfire_gap = gap
        self.on_state["eggfire"] = True
        self._update_state_label("eggfire")
        self.lbl_status.config(text="搭桥蛋+烈焰弹连招执行中（搭桥蛋%d→放桥→延迟%dms→烈焰弹%d→发射→回1）…" % (ek, gap, fk))
        try:
            mouse_native._create_native_thread(self._eggfire_worker)
        except Exception:
            self.root.after(2, self._eggfire_tick)

    def _eggfire_sequence(self, egg_k, fire_k, gap_ms):
        """搭桥蛋+烈焰弹连招：按搭桥蛋键→右键放桥 → 极短衔接延迟 → 按烈焰弹键→右键发射 → 回1。"""
        vk_e = 0x30 + egg_k
        vk_f = 0x30 + fire_k
        vk_ret = 0x31
        try:
            mouse_native.mouse_release("right")
            mouse_native.key_press(vk_e); time.sleep(0.06)
            mouse_native.key_release(vk_e); time.sleep(0.03)
            mouse_native.mouse_press("right"); time.sleep(0.04)
            mouse_native.mouse_release("right")
            time.sleep(max(0, gap_ms) / 1000.0)
            mouse_native.key_press(vk_f); time.sleep(0.06)
            mouse_native.key_release(vk_f); time.sleep(0.03)
            mouse_native.mouse_press("right"); time.sleep(0.04)
            mouse_native.mouse_release("right")
            time.sleep(0.03)
            mouse_native.key_press(vk_ret); time.sleep(0.03)
            mouse_native.key_release(vk_ret)
        finally:
            mouse_native.mouse_release("right")
            mouse_native.key_release(vk_e)
            mouse_native.key_release(vk_f)
            mouse_native.key_release(vk_ret)

    def _eggfire_worker(self):
        self._eggfire_sequence(self.eggfire_egg_key, self.eggfire_fire_key, self.eggfire_gap)
        self.on_state["eggfire"] = False
        try:
            self.root.after(0, lambda: (self._update_state_label("eggfire"),
                                        self.lbl_status.config(text="搭桥蛋+烈焰弹连招完成（放桥并发射，回到1），可再按启动键再来一次。")))
        except Exception:
            pass

    def _eggfire_tick(self):
        if self._closing or not self.on_state.get("eggfire", False):
            return
        self._eggfire_sequence(self.eggfire_egg_key, self.eggfire_fire_key, self.eggfire_gap)
        self.on_state["eggfire"] = False
        self.root.after(0, lambda: (self._update_state_label("eggfire"),
                                    self.lbl_status.config(text="搭桥蛋+烈焰弹连招完成（放桥并发射，回到1），可再按启动键再来一次。")))

    def _bridge_auto_worker(self):
        """全自动搭路（可调版）：持续按住 S 后退 + 持续按住右键连续放方块（一路铺开不掉虚空），
        每轮按用户设置的 A/D 时长做左右回中（纠正往一侧歪/偏移；时长越大纠正越强；设0关闭回中）。
        A/D/S/切换 参数都在“自动搭路”页面由你自己调。"""
        vk_a = mouse_native.NAME_TO_VK["A"]
        vk_d = mouse_native.NAME_TO_VK["D"]
        vk_s = mouse_native.NAME_TO_VK["S"]
        sw = max(0.02, self.bridge_switch_ms / 1000.0)
        am = max(0, min(self.bridge_a_ms, 200))
        dm = max(0, min(self.bridge_d_ms, 200))
        try:
            mouse_native.key_press(vk_s)
            while not self._closing and self.on_state.get("bridge", False):
                if am > 0:
                    mouse_native.key_press(vk_a)
                    time.sleep(am / 1000.0)
                    mouse_native.key_release(vk_a)
                if dm > 0:
                    mouse_native.key_press(vk_d)
                    time.sleep(dm / 1000.0)
                    mouse_native.key_release(vk_d)
                time.sleep(sw)
        finally:
            mouse_native.key_release(vk_a)
            mouse_native.key_release(vk_d)
            mouse_native.key_release(vk_s)

    def _bridge_auto_tick(self):
        """全自动搭路兜底：原生线程不可用时退回主线程定时器（持续S + 每tick点一次右键）。"""
        if self._closing or not self.on_state.get("bridge", False):
            return
        vk_s = mouse_native.NAME_TO_VK["S"]
        mouse_native.key_press(vk_s)
        mouse_native.mouse_click("right")
        self.root.after(max(20, self.bridge_switch_ms), self._bridge_auto_tick)


    # ------------------------------------------------------ 诗情画意
    def _start_poem(self):
        try:
            gap_sec = float(self.var_poem_gap.get())
        except ValueError:
            gap_sec = 2.3
        gap_sec = max(0.1, min(300.0, gap_sec))
        self.poem_gap_ms = int(round(gap_sec * 1000))
        self.poem_stop_after_round = False
        # 每次启动按当前自定义内容重建随机池（用户修改后立即生效）
        self._custom_pool = []
        self.on_state["poem"] = True
        self._update_state_label("poem")
        if self.poem_mode == POEM_MODE_FIXED:
            desc = "固定序列：T @ 空格空格 64 回车"
        elif self.poem_mode == POEM_MODE_RANDOM:
            desc = "随机诗句：T @ 空格 + 诗句 + 回车（剩余 %d 句不重复）" % max(0, len(self._poem_pool))
        elif self.poem_mode == POEM_MODE_INSULT:
            desc = "嘴臭模式：T @ 空格 + 金句 + 回车（剩余 %d 句不重复）" % max(0, len(self._insult_pool))
        elif self.poem_mode == POEM_MODE_QJC:
            desc = "齐静春：T @ 空格 + 按顺序逐句 + 回车（断点续传，已到第 %d 句）" % (self._qjc_pos() + 1)
        elif self.poem_mode == POEM_MODE_DAX:
            desc = "大爱仙尊：T @ 空格 + 按顺序逐句 + 回车（断点续传，已到第 %d 句）" % (self._dax_pos() + 1)
        elif self.poem_mode == POEM_MODE_CUSTOM:
            desc = ("自定义模式：T @ 空格 + 自定义内容%s + 回车" %
                    ("随机" if getattr(self, "var_custom_seq", None) is None or self.var_custom_seq.get()
                     else "按顺序（断点续传）"))
        else:
            desc = "固定序列：T @ 空格 + 自定义内容随机 + 回车"
        self.lbl_status.config(text="诗情画意运行中（%s）：每轮间隔 %.1f 秒循环。再按启动键本轮跑完后停，F9 立即停。"
                               % (desc, gap_sec))
        self.root.after(1, lambda: self._poem_tick(0))

    def _poem_tick(self, idx):
        if self._closing or not self.on_state.get("poem", False):
            return
        if self.poem_mode == POEM_MODE_FIXED:
            seq = POEM_SEQ
        elif self.poem_mode == POEM_MODE_RANDOM:
            seq = POEM_SEQ_RANDOM
        elif self.poem_mode == POEM_MODE_INSULT:
            seq = POEM_SEQ_INSULT
        elif self.poem_mode == POEM_MODE_QJC:
            seq = POEM_SEQ_QJC
        elif self.poem_mode == POEM_MODE_DAX:
            seq = POEM_SEQ_DAX
        else:
            seq = POEM_SEQ_CUSTOM
        if idx >= len(seq):
            # 本轮已完整跑完：若请求停止则在此停，否则等待间隔后进入下一轮
            if self.poem_stop_after_round:
                self._poem_finished("诗情画意已在本轮流程跑完后停止。")
                return

            def next_round():
                # 间隔等待期间若已请求停止/关闭，则不再开启新一轮
                if self._closing or not self.on_state.get("poem", False):
                    return
                if self.poem_stop_after_round:
                    self._poem_finished("诗情画意已停止（本轮跑完后停止）。")
                    return
                self._poem_tick(0)

            self.root.after(self.poem_gap_ms, next_round)
            return
        item = seq[idx]
        if item == "%%POEM%%":
            line = self._pick_poem()
        elif item == "%%INSULT%%":
            line = self._pick_insult()
        elif item == "%%CUSTOM%%":
            line = self._pick_custom()
        elif item == "%%QJC%%":
            line = self._pick_qjc()
        elif item == "%%DAX%%":
            line = self._pick_dax()
        else:
            line = None
        if line is not None:
            # 中文内容直接以 Unicode 逐字注入（不依赖剪贴板/粘贴，游戏聊天框普遍能识别）
            mouse_native.type_unicode(line)
            self.root.after(POEM_KEY_GAP + 150, lambda: self._poem_tick(idx + 1))
            return
        self._press(item)
        self.root.after(POEM_KEY_GAP, lambda: self._poem_tick(idx + 1))

    def _pick_poem(self):
        """随机取一句未用过的诗句（不重复）；抽完自动重置。"""
        if not self._poem_pool:
            self._poem_pool = list(range(len(POEMS)))
            random.shuffle(self._poem_pool)
        return POEMS[self._poem_pool.pop()]

    def _pick_insult(self):
        """随机取一句未用过的嘴臭金句（不重复）；抽完自动重置。"""
        if not self._insult_pool:
            self._insult_pool = list(range(len(INSULTS)))
            random.shuffle(self._insult_pool)
        return INSULTS[self._insult_pool.pop()]

    def _pick_custom(self):
        """从自定义内容取一句：勾选“随机”则随机不重复；取消勾选则按文本顺序逐句（断点续传）。"""
        pool = self._custom_lines()
        if not pool:
            pool = list(CUSTOM_FALLBACK)
        use_random = getattr(self, "var_custom_seq", None) is None or self.var_custom_seq.get()
        if use_random:
            if not self._custom_pool:
                self._custom_pool = list(pool)
                random.shuffle(self._custom_pool)
            return self._custom_pool.pop()
        if not hasattr(self, "custom_pos"):
            self.custom_pos = 0
        if self.custom_pos >= len(pool):
            self.custom_pos = 0
        line = pool[self.custom_pos]
        self.custom_pos += 1
        return line

    def _qjc_pos(self):
        return getattr(self, "qjc_pos", 0)

    def _dax_pos(self):
        return getattr(self, "dax_pos", 0)

    def _pick_qjc(self):
        """按顺序取齐静春语句（断点续传：暂停后重启从原位置继续）。"""
        if not QJC:
            return "齐静春语句暂缺。"
        if not hasattr(self, "qjc_pos"):
            self.qjc_pos = 0
        if self.qjc_pos >= len(QJC):
            self.qjc_pos = 0
        line = QJC[self.qjc_pos]
        self.qjc_pos += 1
        return line

    def _pick_dax(self):
        """按顺序取大爱仙尊语句（断点续传：暂停后重启从原位置继续）。"""
        if not DAX:
            return "大爱仙尊语句暂缺。"
        if not hasattr(self, "dax_pos"):
            self.dax_pos = 0
        if self.dax_pos >= len(DAX):
            self.dax_pos = 0
        line = DAX[self.dax_pos]
        self.dax_pos += 1
        return line

    def _on_custom_seq_toggle(self):
        use_random = self.var_custom_seq.get()
        self._custom_pool = []   # 切换时清空旧随机池
        self.custom_pos = 0      # 顺序位置重置为开头
        self.lbl_status.config(text="自定义模式：%s。" % ("随机抽取（不重复）" if use_random else "按文本顺序逐句（断点续传）"))

    def _custom_lines(self):
        """读取自定义文本框内容，按行分隔；空内容返回默认文案。"""
        try:
            txt = self.var_custom_text.get("1.0", "end")
        except Exception:
            txt = ""
        lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
        return lines or list(CUSTOM_FALLBACK)

    def _press_ctrl_v(self):
        """（已停用，改走 Unicode 注入）模拟 Ctrl+V 粘贴。"""
        mouse_native.key_press(mouse_native.VK_CONTROL_K)
        time.sleep(0.015)
        mouse_native.key_click(0x56)   # V
        time.sleep(0.015)
        mouse_native.key_release(mouse_native.VK_CONTROL_K)

    def _poem_finished(self, msg="诗情画意已停止。"):
        self.on_state["poem"] = False
        self.poem_stop_after_round = False
        self._update_state_label("poem")
        self.lbl_status.config(text=msg)

    # ========================================================== 自定义宏（macro）
    def _rename_item(self, tag):
        if tag.startswith("macro"):
            m = self._macro(self._macro_id_of(tag))
            if m:
                self._rename_macro_dialog(m)
        elif tag.startswith("script"):
            s = self._script(self._script_id_of(tag))
            if s:
                self._rename_script_dialog(s)
        else:
            self._rename_fixed_dialog(tag)

    def _rename_fixed_dialog(self, tag):
        cur = self._raw_disp.get(tag, FUNCS[tag]["title"])
        dlg = tk.Toplevel(self.root)
        dlg.title("重命名")
        dlg.configure(bg=BG)
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.update_idletasks()
        tk.Label(dlg, text="重命名", font=("Microsoft YaHei", 17, "bold"),
                 bg=BG, fg=FG).pack(anchor="w", padx=18, pady=(18, 2))
        tk.Label(dlg, text="只改主页显示名，不影响功能（限10字）",
                 font=("Microsoft YaHei", 17), bg=BG, fg=SUB).pack(anchor="w", padx=18)
        entry = tk.Entry(dlg, bg="#f5f6fa", fg=FG, insertbackground=FG, relief="flat",
                         highlightthickness=1, highlightbackground="#d6d8e0", highlightcolor=ACCENT,
                         font=("Microsoft YaHei", 20), justify="center")
        entry.pack(fill="x", padx=18, pady=(16, 4))
        entry.insert(0, cur); entry.select_range(0, "end"); entry.icursor("end"); entry.focus_set()
        brow = tk.Frame(dlg, bg=BG); brow.pack(anchor="e", padx=18, pady=(12, 18))
        def _cancel():
            dlg.destroy()
        def _ok():
            new = entry.get().strip()
            if not new:
                return
            self._raw_disp[tag] = new
            self._name_labels[tag].config(text=new[:10])
            self.lbl_status.config(text="已把「%s」显示名改为「%s」。" % (FUNCS[tag]["title"], new))
            self._save_cfg()
            try:
                self._refresh_status_panel()
            except Exception:
                pass
            dlg.destroy()
        tk.Button(brow, text="取消", command=_cancel, bg=BTN_BG, fg=SUB, activebackground=BTN_HVR,
                  activeforeground=FG, relief="flat", padx=12, pady=2, font=("Microsoft YaHei", 17),
                  cursor="hand2").pack(side="left", padx=(0, 10))
        tk.Button(brow, text="确定", command=_ok, bg=ACCENT, fg="white", activebackground=ACCENT2,
                  activeforeground="white", relief="flat", padx=15, pady=2, font=("Microsoft YaHei", 15, "bold"),
                  cursor="hand2").pack(side="left")
        dlg.bind("<Return>", lambda e: _ok())
        dlg.bind("<Escape>", lambda e: _cancel())
        dlg.update_idletasks()
        wd = max(360, dlg.winfo_reqwidth())
        ht = max(210, dlg.winfo_reqheight())
        x = self.root.winfo_rootx() + (self.root.winfo_width() - wd) // 2
        y = self.root.winfo_rooty() + max(40, (self.root.winfo_height() - ht) // 2 - 80)
        dlg.geometry("%dx%d+%d+%d" % (wd, ht, x, y))
        dlg.focus_force()
        self.root.wait_window(dlg)

    def _rename_macro(self, mid):
        m = self._macro(mid)
        if not m:
            return
        self._rename_macro_dialog(m)

    def _rename_macro_dialog(self, m):
        dlg = tk.Toplevel(self.root)
        dlg.title("自定义宏命名")
        dlg.configure(bg=BG)
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.update_idletasks()
        tk.Label(dlg, text="自定义宏命名", font=("Microsoft YaHei", 17, "bold"),
                 bg=BG, fg=FG).pack(anchor="w", padx=18, pady=(18, 2))
        tk.Label(dlg, text="名字会同步到主页绑定区与宏页标题（限10字）",
                 font=("Microsoft YaHei", 17), bg=BG, fg=SUB).pack(anchor="w", padx=18)
        entry = tk.Entry(dlg, bg="#f5f6fa", fg=FG, insertbackground=FG, relief="flat",
                         highlightthickness=1, highlightbackground="#d6d8e0", highlightcolor=ACCENT,
                         font=("Microsoft YaHei", 20), justify="center")
        entry.pack(fill="x", padx=18, pady=(16, 4))
        entry.insert(0, m["name"]); entry.select_range(0, "end"); entry.icursor("end"); entry.focus_set()
        brow = tk.Frame(dlg, bg=BG); brow.pack(anchor="e", padx=18, pady=(12, 18))
        def _cancel():
            dlg.destroy()
        def _ok():
            new = entry.get().strip()
            if not new:
                return
            m["name"] = new
            if m.get("name_lbl") is not None:
                m["name_lbl"].config(text=new[:10])
            if m.get("card_title") is not None:
                m["card_title"].config(text=new)
            self._refresh_macro_state_labels()
            if m.get("hint_lbl") is not None:
                self._refresh_macro_hint(m)
            self.lbl_status.config(text="已把宏改名为「%s」。默认快捷键仍不变。" % new)
            self._save_cfg()
            try:
                self._refresh_status_panel()
            except Exception:
                pass
            dlg.destroy()
        tk.Button(brow, text="取消", command=_cancel, bg=BTN_BG, fg=SUB, activebackground=BTN_HVR,
                  activeforeground=FG, relief="flat", padx=12, pady=2, font=("Microsoft YaHei", 17),
                  cursor="hand2").pack(side="left", padx=(0, 10))
        tk.Button(brow, text="确定", command=_ok, bg=ACCENT, fg="white", activebackground=ACCENT2,
                  activeforeground="white", relief="flat", padx=15, pady=2, font=("Microsoft YaHei", 15, "bold"),
                  cursor="hand2").pack(side="left")
        dlg.bind("<Return>", lambda e: _ok())
        dlg.bind("<Escape>", lambda e: _cancel())
        dlg.update_idletasks()
        wd = max(360, dlg.winfo_reqwidth())
        ht = max(210, dlg.winfo_reqheight())
        x = self.root.winfo_rootx() + (self.root.winfo_width() - wd) // 2
        y = self.root.winfo_rooty() + max(40, (self.root.winfo_height() - ht) // 2 - 80)
        dlg.geometry("%dx%d+%d+%d" % (wd, ht, x, y))
        dlg.focus_force()
        self.root.wait_window(dlg)

    def _rename_script_dialog(self, s):
        dlg = tk.Toplevel(self.root)
        dlg.title("脚本命名")
        dlg.configure(bg=BG)
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.update_idletasks()
        tk.Label(dlg, text="脚本命名", font=("Microsoft YaHei", 17, "bold"),
                 bg=BG, fg=FG).pack(anchor="w", padx=18, pady=(18, 2))
        tk.Label(dlg, text="名字会同步到主页绑定区与脚本页标题（限10字）",
                 font=("Microsoft YaHei", 17), bg=BG, fg=SUB).pack(anchor="w", padx=18)
        entry = tk.Entry(dlg, bg="#f5f6fa", fg=FG, insertbackground=FG, relief="flat",
                         highlightthickness=1, highlightbackground="#d6d8e0", highlightcolor=ACCENT,
                         font=("Microsoft YaHei", 20), justify="center")
        entry.pack(fill="x", padx=18, pady=(16, 4))
        entry.insert(0, s["name"]); entry.select_range(0, "end"); entry.icursor("end"); entry.focus_set()
        brow = tk.Frame(dlg, bg=BG); brow.pack(anchor="e", padx=18, pady=(12, 18))
        def _cancel():
            dlg.destroy()
        def _ok():
            new = entry.get().strip()
            if not new:
                return
            s["name"] = new
            if s.get("name_lbl") is not None:
                s["name_lbl"].config(text=new[:10])
            if s.get("card_title") is not None:
                s["card_title"].config(text=new)
            self._refresh_script_state_labels()
            if s.get("hint_lbl") is not None:
                self._refresh_script_hint(s)
            self.lbl_status.config(text="已把脚本改名为「%s」。默认快捷键仍不变。" % new)
            self._save_cfg()
            try:
                self._refresh_status_panel()
            except Exception:
                pass
            dlg.destroy()
        tk.Button(brow, text="取消", command=_cancel, bg=BTN_BG, fg=SUB, activebackground=BTN_HVR,
                  activeforeground=FG, relief="flat", padx=12, pady=2, font=("Microsoft YaHei", 17),
                  cursor="hand2").pack(side="left", padx=(0, 10))
        tk.Button(brow, text="确定", command=_ok, bg=ACCENT, fg="white", activebackground=ACCENT2,
                  activeforeground="white", relief="flat", padx=15, pady=2, font=("Microsoft YaHei", 15, "bold"),
                  cursor="hand2").pack(side="left")
        dlg.bind("<Return>", lambda e: _ok())
        dlg.bind("<Escape>", lambda e: _cancel())
        dlg.update_idletasks()
        wd = max(360, dlg.winfo_reqwidth())
        ht = max(210, dlg.winfo_reqheight())
        x = self.root.winfo_rootx() + (self.root.winfo_width() - wd) // 2
        y = self.root.winfo_rooty() + max(40, (self.root.winfo_height() - ht) // 2 - 80)
        dlg.geometry("%dx%d+%d+%d" % (wd, ht, x, y))
        dlg.focus_force()
        self.root.wait_window(dlg)

    def _build_macro_tab(self, frame):
        padx = 16
        tk.Label(frame, text="自定义宏（多宏）", font=("Microsoft YaHei", 16, "bold"),
                 bg=PANEL, fg=FG).pack(anchor="w", padx=padx, pady=(16, 2))
        tk.Label(frame,
                 text="可添加多个宏，每个宏是独立的“按键 + 延迟”序列（类似鼠标宏）。在下方给每个宏配置动作，再到主页给对应宏绑定启动键；按一次开始循环，再按一次本轮跑完停，F9 立即强制停。支持鼠标左/右/中/侧键与键盘任意键；可勾选“使用标准延迟”。",
                 font=("Microsoft YaHei", 16), bg=PANEL, fg=DIM, wraplength=680, justify="left"
                 ).pack(anchor="w", padx=padx)
        self.macro_inner = tk.Frame(frame, bg=PANEL)
        self.macro_inner.pack(fill="both", expand=True, padx=padx, pady=(8, 4))
        cfg_macros = self._cfg.get("macros", []) if isinstance(self._cfg, dict) else []
        if cfg_macros:
            for cd in cfg_macros[:8]:
                self._add_macro(mid=int(cd.get("id", 0)),
                                name=cd.get("name") or ("自定义宏%d" % int(cd.get("id", 0))),
                                rows=cd.get("rows"), loops=str(cd.get("loops", "0")),
                                use_std=bool(cd.get("use_std", False)), std_ms=str(cd.get("std_ms", "50")),
                                hotkey=cd.get("hotkey"))
        else:
            for i in range(1, 5):
                self._add_macro(mid=i, name="自定义宏%d" % i, rows=None, loops="0", use_std=False, std_ms="50")
        tk.Button(frame, text="＋ 添加宏", command=self._add_macro_ui,
                  bg=ACCENT, fg="white", activebackground=ACCENT2, relief="flat",
                  padx=11, pady=2, font=("Microsoft YaHei", 15, "bold"), cursor="hand2"
                  ).pack(anchor="w", padx=padx, pady=(6, 16))
        self._repack_macro_scroll()

    def _repack_macro_scroll(self):
        for m in self.macros:
            sc = m.get("body_sc")
            if sc is not None and sc is not m.get("body"):
                try:
                    sc.update_idletasks()
                    sc.configure(scrollregion=sc.bbox("all"))
                except Exception:
                    pass
        if hasattr(self, "content"):
            self.content.update_idletasks()
            self.content.configure(scrollregion=self.content.bbox("all"))

    # ========================================================== 脚本自定义（录制/回放）
    # 脚本步骤 t：key=按键+等待 / move=鼠标相对移动 / click=鼠标点击 / hold=按住ms
    def _build_script_tab(self, frame):
        padx = 16
        tk.Label(frame, text="脚本自定义（录制/回放）", font=("Microsoft YaHei", 16, "bold"),
                 bg=PANEL, fg=FG).pack(anchor="w", padx=padx, pady=(16, 2))
        tk.Label(frame,
                 text="像录屏一样录下你的键鼠操作，再一键回放：从鼠标滑动轨迹到点击位置都能原样复刻。可添加多个脚本，每个脚本可“录制生成”或“手动添加动作”。录完后到主页给对应脚本绑定启动键，按一次回放，再按一次停止，F9 立即强制停。支持鼠标左右/中/侧键、键盘任意键与鼠标相对移动。",
                 font=("Microsoft YaHei", 16), bg=PANEL, fg=DIM, wraplength=680, justify="left"
                 ).pack(anchor="w", padx=padx)
        self.script_inner = tk.Frame(frame, bg=PANEL)
        self.script_inner.pack(fill="both", expand=True, padx=padx, pady=(8, 4))
        cfg_scripts = self._cfg.get("scripts", []) if isinstance(self._cfg, dict) else []
        if cfg_scripts:
            for cd in cfg_scripts[:8]:
                self._add_script(mid=int(cd.get("id", 0)),
                                 name=cd.get("name") or ("脚本%d" % int(cd.get("id", 0))),
                                 steps=cd.get("steps"), loops=str(cd.get("loops", "1")),
                                 hotkey=cd.get("hotkey"))
        else:
            for i in range(1, 3):
                self._add_script(mid=i, name="脚本%d" % i, steps=None, loops="1")
        tk.Button(frame, text="＋ 添加脚本", command=self._add_script_ui,
                  bg=ACCENT, fg="white", activebackground=ACCENT2, relief="flat",
                  padx=11, pady=2, font=("Microsoft YaHei", 15, "bold"), cursor="hand2"
                  ).pack(anchor="w", padx=padx, pady=(6, 16))
        self._repack_script_scroll()

    def _repack_script_scroll(self):
        for s in self.scripts:
            sc = s.get("body_sc")
            if sc is not None and sc is not s.get("body"):
                try:
                    sc.update_idletasks()
                    sc.configure(scrollregion=sc.bbox("all"))
                except Exception:
                    pass
        if hasattr(self, "content"):
            self.content.update_idletasks()
            self.content.configure(scrollregion=self.content.bbox("all"))

    def _next_script_id(self):
        ids = [s["id"] for s in self.scripts]
        return (max(ids) + 1) if ids else 1

    def _add_script(self, mid=None, name=None, steps=None, loops="1", hotkey=None):
        if mid is None:
            mid = self._next_script_id()
        if name is None:
            name = "脚本%d" % mid
        s = {"id": mid, "name": name, "hotkey": hotkey,
             "running": False, "stop": False, "steps": [], "loops": 1,
             "rows_widgets": [], "selected_row": None,
             "name_lbl": None, "card_title": None, "hint_lbl": None, "home_row": None,
             "rec_btn": None}
        card = card_panel(self.script_inner, padx=0, py=(0, 10))
        s["frame"] = card
        hrow = tk.Frame(card, bg=FIELD); hrow.pack(fill="x", padx=9, pady=(8, 0))
        s["card_title"] = tk.Label(hrow, text=name, font=("Microsoft YaHei", 15, "bold"), bg=FIELD, fg=FG)
        s["card_title"].pack(side="left")
        tk.Button(hrow, text="改名", command=lambda ss=s: self._rename_script_dialog(ss),
                  bg=BTN_BG, fg=SUB, activebackground=BTN_HVR, activeforeground=FG, relief="flat",
                  padx=6, pady=1, font=("Microsoft YaHei", 17), cursor="hand2").pack(side="left", padx=(12, 0))
        tk.Button(hrow, text="删除脚本", command=lambda ss=s: self._confirm_delete_script(ss["id"]),
                  bg=BTN_BG, fg=RED, activebackground=RED_BG, activeforeground=RED, relief="flat",
                  padx=6, pady=1, font=("Microsoft YaHei", 17), cursor="hand2").pack(side="left", padx=(8, 0))
        # 录制控制条
        rec = tk.Frame(card, bg=FIELD); rec.pack(fill="x", padx=9, pady=(6, 0))
        tk.Label(rec, text="录制：", bg=FIELD, fg=FG, font=("Microsoft YaHei", 17)).pack(side="left")
        s["rec_btn"] = tk.Button(rec, text="● 开始录制", command=lambda ss=s: self._rec_toggle(ss),
                                 bg=RED, fg="white", activebackground="#b71c1c", activeforeground="white",
                                 relief="flat", padx=6, pady=1, font=("Microsoft YaHei", 15, "bold"),
                                 cursor="hand2")
        s["rec_btn"].pack(side="left", padx=(6, 0))
        s["rec_hint"] = tk.Label(rec, text="点开始后在游戏里操作，再点一次结束并生成脚本动作",
                                 bg=FIELD, fg=DIM, font=("Microsoft YaHei", 16)).pack(side="left", padx=(10, 0))
        ctl = tk.Frame(card, bg=FIELD); ctl.pack(fill="x", padx=9, pady=(6, 0))
        tk.Button(ctl, text="＋动作", command=lambda ss=s: self._add_script_row(ss), bg=ACCENT, fg="white",
                  activebackground=ACCENT2, relief="flat", padx=5, pady=0, font=("Microsoft YaHei", 17)).pack(side="left")
        tk.Button(ctl, text="▲", command=lambda ss=s: self._move_script_row(ss, -1), bg=BTN_BG, fg=FG,
                  activebackground=BTN_HVR, relief="flat", padx=3, pady=0, font=("Microsoft YaHei", 17)).pack(side="left", padx=(4, 0))
        tk.Button(ctl, text="▼", command=lambda ss=s: self._move_script_row(ss, 1), bg=BTN_BG, fg=FG,
                  activebackground=BTN_HVR, relief="flat", padx=3, pady=0, font=("Microsoft YaHei", 17)).pack(side="left", padx=(4, 0))
        tk.Button(ctl, text="清空", command=lambda ss=s: self._clear_script_rows(ss), bg=BTN_BG, fg=RED,
                  activebackground=RED_BG, activeforeground=RED, relief="flat", padx=6, pady=0,
                  font=("Microsoft YaHei", 17)).pack(side="left", padx=(8, 0))
        tk.Label(ctl, text="循环(0=无限)", bg=FIELD, fg=FG, font=("Microsoft YaHei", 17)).pack(side="left", padx=(16, 6))
        s["var_loops"] = tk.StringVar(value=loops)
        _b, _s = rounded_spinbox(ctl, width=6, from_=0, to=10000, textvariable=s["var_loops"])
        _b.pack(side="left")
        body_wrap = tk.Frame(card, bg=FIELD); body_wrap.pack(fill="x", padx=9, pady=(4, 4))
        sc = tk.Canvas(body_wrap, bg=FIELD, highlightthickness=0, bd=0, height=260)
        sb = tk.Scrollbar(body_wrap, orient="vertical", command=sc.yview,
                          width=10, bg="#c9c9cf", activebackground="#a6a6ad", relief="flat",
                          troughcolor="#f2f2f4", highlightthickness=0, bd=0)
        sc.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        body = tk.Frame(sc, bg=FIELD)
        _win = sc.create_window((0, 0), window=body, anchor="nw")
        def _sc_cfg(e, c=sc, w=_win):
            c.itemconfig(w, width=e.width)
        sc.bind("<Configure>", _sc_cfg)
        for c in range(3):
            body.grid_columnconfigure(c, weight=1, uniform="scell")
        sc.configure(yscrollcommand=sb.set)
        s["body"] = body
        s["body_sc"] = sc
        s["body_sb"] = sb
        s["body_win"] = _win
        s["hint_lbl"] = tk.Label(card, text="主页绑定键：未绑定　|　状态：●停", bg=FIELD, fg=DIM, font=("Microsoft YaHei", 16))
        s["hint_lbl"].pack(anchor="w", padx=9, pady=(0, 10))
        self.scripts.append(s)
        if not steps:
            steps = [{"t": "key", "key": "左键", "delay": 10},
                     {"t": "key", "key": "右键", "delay": 50}]
        for st in steps:
            self._add_script_row_from(s, st)
        self._add_home_script_row(s)
        self._refresh_script_hint(s)
        return s

    def _confirm_delete_script(self, sid):
        s = self._script(sid)
        if not s:
            return
        if not tk.messagebox.askyesno("删除脚本",
                                      "确定删除「%s」？主页对应的绑定行也会一起移除。" % s["name"],
                                      parent=self.root):
            return
        self._delete_script(sid)

    def _delete_script(self, sid):
        s = self._script(sid)
        if not s:
            return
        s["running"] = False
        s["stop"] = False
        tag = "script%d" % sid
        if tag in self.home_order:
            self.home_order.remove(tag)
        line = self._home_lines.pop(tag, None)
        if line is not None:
            line.destroy()
        for d in (self.lbl_state, self.btn_hotkey, self.btn_reset, self.btn_rename, self._name_labels):
            d.pop(tag, None)
        self.hotkeys.pop(tag, None)
        if s.get("frame") is not None:
            _box = getattr(s["frame"], "card_box", None)
            if _box is not None:
                _box.destroy()
            else:
                s["frame"].destroy()
        self.scripts.remove(s)
        self._repack_home()
        self._repack_script_scroll()
        self.lbl_status.config(text="已删除脚本「%s」。" % s["name"])
        self._save_cfg()

    def _add_script_ui(self):
        s = self._add_script()
        self.lbl_status.config(text="已添加「%s」，主页绑定区已新增对应绑定行。" % s["name"])
        self._save_cfg()
        self._repack_script_scroll()

    # ---- 步骤（动作）增删 ----
    def _add_script_row(self, s, key="左键", delay=10):
        st = {"t": "key", "key": key, "delay": int(delay)}
        self._add_script_row_from(s, st)

    def _add_script_row_from(self, s, st):
        card = tk.Frame(s["body"], bg="#ffffff", highlightbackground=BORDER, highlightthickness=1)
        t = st.get("t", "key")
        if t == "key":
            cb = ttk.Combobox(card, values=KEY_CHOICES, width=8, state="readonly", font=("Microsoft YaHei", 17))
            cb.set(st.get("key", "左键")); cb.pack(anchor="w", padx=3, pady=(6, 2))
            dr = tk.Frame(card, bg="#ffffff"); dr.pack(anchor="w", padx=3, pady=(0, 6))
            dv = tk.StringVar(value=str(st.get("delay", 10)))
            _b, spin = rounded_spinbox(dr, width=6, from_=1, to=60000, increment=1, textvariable=dv)
            _b.pack(side="left")
            tk.Label(dr, text="毫秒", bg="#ffffff", fg=DIM, font=("Microsoft YaHei", 16)).pack(side="left", padx=(2, 0))
            rec = {"t": "key", "key_var": cb, "delay_var": dv, "spin": spin, "frame": card}
        elif t == "move":
            lb = tk.Frame(card, bg="#ffffff"); lb.pack(anchor="w", padx=3, pady=(6, 0))
            tk.Label(lb, text="移动", bg="#ffffff", fg=ACCENT, font=("Microsoft YaHei", 15, "bold")).pack(side="left")
            dr = tk.Frame(card, bg="#ffffff"); dr.pack(anchor="w", padx=3, pady=(2, 6))
            dxv = tk.StringVar(value=str(st.get("dx", 0))); dyv = tk.StringVar(value=str(st.get("dy", 0)))
            tk.Label(dr, text="X", bg="#ffffff", fg=DIM, font=("Microsoft YaHei", 16)).pack(side="left")
            _b, spinx = rounded_spinbox(dr, width=4, from_=-2000, to=2000, increment=1, textvariable=dxv)
            _b.pack(side="left", padx=(2, 6))
            tk.Label(dr, text="Y", bg="#ffffff", fg=DIM, font=("Microsoft YaHei", 16)).pack(side="left")
            _b, spiny = rounded_spinbox(dr, width=4, from_=-2000, to=2000, increment=1, textvariable=dyv)
            _b.pack(side="left", padx=(2, 6))
            tk.Label(dr, text="间隔", bg="#ffffff", fg=ACCENT, font=("Microsoft YaHei", 16)).pack(side="left", padx=(10, 0))
            dv = tk.StringVar(value=str(st.get("delay", 5)))
            _b, spind = rounded_spinbox(dr, width=6, from_=1, to=60000, increment=1, textvariable=dv)
            _b.pack(side="left", padx=(2, 6))
            tk.Label(dr, text="毫秒", bg="#ffffff", fg=DIM, font=("Microsoft YaHei", 16)).pack(side="left")
            rec = {"t": "move", "dx_var": dxv, "dy_var": dyv, "delay_var": dv, "spinx": spinx, "spiny": spiny, "spind": spind, "frame": card}
        elif t == "hold":
            cb = ttk.Combobox(card, values=KEY_CHOICES, width=8, state="readonly", font=("Microsoft YaHei", 17))
            cb.set(st.get("key", "左键")); cb.pack(anchor="w", padx=3, pady=(6, 2))
            dr = tk.Frame(card, bg="#ffffff"); dr.pack(anchor="w", padx=3, pady=(0, 6))
            tk.Label(dr, text="按住", bg="#ffffff", fg=ACCENT, font=("Microsoft YaHei", 16)).pack(side="left")
            hv = tk.StringVar(value=str(st.get("ms", 100)))
            _b, spin = rounded_spinbox(dr, width=6, from_=1, to=60000, increment=1, textvariable=hv)
            _b.pack(side="left")
            tk.Label(dr, text="毫秒", bg="#ffffff", fg=DIM, font=("Microsoft YaHei", 16)).pack(side="left", padx=(2, 0))
            tk.Label(dr, text="间隔", bg="#ffffff", fg=ACCENT, font=("Microsoft YaHei", 16)).pack(side="left", padx=(10, 0))
            dv = tk.StringVar(value=str(st.get("delay", 30)))
            _b, spin2 = rounded_spinbox(dr, width=6, from_=1, to=60000, increment=1, textvariable=dv)
            _b.pack(side="left")
            tk.Label(dr, text="毫秒", bg="#ffffff", fg=DIM, font=("Microsoft YaHei", 16)).pack(side="left", padx=(2, 0))
            rec = {"t": "hold", "key_var": cb, "ms_var": hv, "delay_var": dv, "spin": spin, "frame": card}
        else:  # click
            cb = ttk.Combobox(card, values=KEY_CHOICES, width=8, state="readonly", font=("Microsoft YaHei", 17))
            cb.set(st.get("key", "左键")); cb.pack(anchor="w", padx=3, pady=(6, 2))
            dr = tk.Frame(card, bg="#ffffff"); dr.pack(anchor="w", padx=3, pady=(0, 6))
            dv = tk.StringVar(value=str(st.get("delay", 10)))
            _b, spin = rounded_spinbox(dr, width=6, from_=1, to=60000, increment=1, textvariable=dv)
            _b.pack(side="left")
            tk.Label(dr, text="毫秒", bg="#ffffff", fg=DIM, font=("Microsoft YaHei", 16)).pack(side="left", padx=(2, 0))
            rec = {"t": "click", "key_var": cb, "delay_var": dv, "spin": spin, "frame": card}
        delb = tk.Button(card, text="✕", command=lambda r=rec: self._del_script_row(s, r),
                         bg=BTN_BG, fg=RED, activebackground=RED_BG, relief="flat", font=("Microsoft YaHei", 16))
        delb.place(relx=1.0, rely=0.0, x=-4, y=2, anchor="ne")
        s["rows_widgets"].append(rec)
        card.bind("<Button-1>", lambda e, r=rec: self._select_script_row(s, r))
        # 脚本动作数据即时保存：改 delay/位移/按住时长或换按键立即写入配置
        try:
            for _vk in ("delay_var", "ms_var", "dx_var", "dy_var"):
                if _vk in rec and hasattr(rec[_vk], "trace_add"):
                    rec[_vk].trace_add("write", lambda *a: self._save_cfg())
            if "key_var" in rec:
                rec["key_var"].bind("<<ComboboxSelected>>", lambda e: self._save_cfg())
        except Exception:
            pass
        self._repack_script(s)

    def _select_script_row(self, s, rec):
        s["selected_row"] = rec
        self._refresh_script_bg(s)

    def _refresh_script_bg(self, s):
        for rec in s.get("rows_widgets", []):
            rec["frame"].configure(bg=SEL_BG if (rec is s.get("selected_row")) else "#ffffff")

    def _move_script_row(self, s, delta):
        rows = s.get("rows_widgets", [])
        sel = s.get("selected_row")
        if sel not in rows:
            self.lbl_status.config(text="请先点选一个动作格。")
            return
        idx = rows.index(sel); new = idx + delta
        if new < 0 or new >= len(rows):
            return
        rows[idx], rows[new] = rows[new], rows[idx]
        s["selected_row"] = rows[new]
        self._repack_script(s)

    def _del_script_row(self, s, rec):
        if rec in s["rows_widgets"]:
            s["rows_widgets"].remove(rec)
        rec["frame"].destroy()
        if s.get("selected_row") is rec:
            s["selected_row"] = None
        self._repack_script(s)

    def _clear_script_rows(self, s):
        for rec in list(s.get("rows_widgets", [])):
            rec["frame"].destroy()
        s["rows_widgets"] = []
        s["selected_row"] = None
        self._repack_script(s)
        self.lbl_status.config(text="已清空「%s」的所有动作。" % s["name"])
        self._save_cfg()

    def _repack_script(self, s):
        rows = s.get("rows_widgets", [])
        for rec in rows:
            rec["frame"].grid_forget()
        for i, rec in enumerate(rows):
            rec["frame"].grid(row=i // 3, column=i % 3, padx=1, pady=1, sticky="nsew")
        self._refresh_script_bg(s)
        try:
            _bind_scroll_recursive(s["body"], self.content)
        except Exception:
            pass
        self._repack_script_scroll()

    # ---- 录制 ----
    def _rec_toggle(self, s):
        if self._recording:
            self._rec_stop(s)
        else:
            self._rec_start(s)

    def _rec_start(self, s):
        if getattr(self, "_rec_target", None):
            self._rec_stop(self._rec_target)
        self._rec_target = s
        self._recording = True
        self._rec_steps = []
        self._rec_start_t = time.time()
        try:
            self._rec_last_pos = mouse_native.get_cursor_pos()
        except Exception:
            self._rec_last_pos = (0, 0)
        self._rec_last_ms = 0
        self._rec_last_action_ms = 0
        self._rec_cur_dx = 0
        self._rec_cur_dy = 0
        self._rec_cur_t0 = 0.0
        self._rec_down = {"left": False, "right": False, "middle": False, "x1": False, "x2": False}
        self._rec_press_t = {}
        self._rec_press_hit = {}
        self._rec_kb_prev = {}
        if s.get("rec_btn"):
            s["rec_btn"].config(text="■ 停止录制", bg=ACCENT2, activebackground="#2b46b8")
        self.lbl_status.config(text="正在录制「%s」…在游戏里操作，再点一次“停止录制”结束。" % s["name"])
        self._pump_rec()

    def _rec_poll_once(self, s):
        # 采样鼠标绝对位置 → 累计相对位移
        try:
            x, y = mouse_native.get_cursor_pos()
        except Exception:
            x, y = self._rec_last_pos
        dx = x - self._rec_last_pos[0]
        dy = y - self._rec_last_pos[1]
        self._rec_last_pos = (x, y)
        now = time.time()
        ms = int((now - self._rec_start_t) * 1000)
        # 累计移动，超过阈值或超时则固化一条 move
        self._rec_cur_dx += dx
        self._rec_cur_dy += dy
        if self._rec_cur_t0 == 0.0:
            self._rec_cur_t0 = now
        if (abs(self._rec_cur_dx) + abs(self._rec_cur_dy)) >= 4 or (now - self._rec_cur_t0) >= 12:
            if abs(self._rec_cur_dx) + abs(self._rec_cur_dy) >= 2:
                self._emit_rec({"t": "move", "dx": self._rec_cur_dx, "dy": self._rec_cur_dy}, ms)
            self._rec_cur_dx = 0
            self._rec_cur_dy = 0
            self._rec_cur_t0 = now
        # 检测鼠标按键与键盘按下/抬起 → 生成 click / hold / key
        self._rec_probe_buttons(s, ms)
        self._rec_last_ms = ms

    def _rec_probe_buttons(self, s, ms):
        for name in ("left", "right", "middle", "x1", "x2"):
            down = mouse_native._key_down(getattr(mouse_native, "VK_" + name.upper(), 0))
            prev = self._rec_down.get(name, False)
            if down and not prev:
                # 按下：记录 press 时刻
                self._rec_down[name] = down
                self._rec_press_t[name] = ms
                self._rec_press_hit[name] = True
            elif not down and prev:
                hold_ms = ms - self._rec_press_t.get(name, ms)
                if hold_ms < 120:
                    self._emit_rec({"t": "click", "key": self._btn_to_key(name)}, ms)
                else:
                    self._emit_rec({"t": "hold", "key": self._btn_to_key(name), "ms": hold_ms}, ms)
                self._rec_down[name] = False
                self._rec_press_hit[name] = False
        # 键盘：按下记录时刻，抬起生成 click/hold（还原按住走/蹲/拖动）
        for vk in range(0x08, 0xFF):
            down = mouse_native._key_down(vk)
            prev = self._rec_kb_prev.get(vk, False)
            if down and not prev:
                r = mouse_native.vk_to_repr(vk)
                if r and r not in ("k:ESC", "k:F9", "k:F10"):
                    self._rec_kb_prev[vk] = True
                    self._rec_kb_press_t[vk] = ms
                else:
                    self._rec_kb_prev[vk] = False
            elif not down and prev:
                r = mouse_native.vk_to_repr(vk)
                if r and r not in ("k:ESC", "k:F9", "k:F10"):
                    press_t = self._rec_kb_press_t.pop(vk, ms)
                    hold_ms = ms - press_t
                    key = self._repr_to_key(r)
                    if hold_ms < 120:
                        self._emit_rec({"t": "click", "key": key}, ms)
                    else:
                        self._emit_rec({"t": "hold", "key": key, "ms": hold_ms}, ms)
                self._rec_kb_prev[vk] = False
            elif down and prev:
                r = mouse_native.vk_to_repr(vk)
                if r and r not in ("k:ESC", "k:F9", "k:F10"):
                    self._rec_kb_press_t[vk] = self._rec_kb_press_t.get(vk, ms)
            else:
                self._rec_kb_prev[vk] = False

    def _repr_to_key(self, r):
        r = (r or "")[2:] if (r or "").startswith("k:") else (r or "")
        return r

    def _emit_rec(self, st, ms):
        """记录一步动作，并在其中带上与上一个动作的时间间隔 delay(ms)。
        回放时按这个间隔执行，使录制更精准。"""
        delay = max(0, int(ms) - self._rec_last_action_ms)
        st["delay"] = delay
        self._rec_steps.append(st)
        self._rec_last_action_ms = int(ms)

    def _btn_to_key(self, btn):
        for k, v in _MOUSE_NAMES.items():
            if v == btn:
                return k
        return "左键"

    def _rec_stop(self, s):
        self._recording = False
        if s.get("rec_btn"):
            s["rec_btn"].config(text="● 开始录制", bg=RED, activebackground="#b71c1c")
        now_ms = int((time.time() - self._rec_start_t) * 1000)
        # 冲刷残留相对移动
        if abs(self._rec_cur_dx) + abs(self._rec_cur_dy) >= 2:
            self._emit_rec({"t": "move", "dx": self._rec_cur_dx, "dy": self._rec_cur_dy}, now_ms)
        # 冲刷仍按住的键盘为 hold
        for vk, held in list(self._rec_kb_prev.items()):
            if not held:
                continue
            r = mouse_native.vk_to_repr(vk)
            if not (r and r not in ("k:ESC", "k:F9", "k:F10")):
                continue
            press_t = self._rec_kb_press_t.pop(vk, now_ms)
            hold_ms = now_ms - press_t
            key = self._repr_to_key(r)
            if hold_ms >= 15:
                self._emit_rec({"t": "hold", "key": key, "ms": hold_ms}, now_ms)
            self._rec_kb_prev[vk] = False
        # 冲刷仍按住的鼠标为 hold
        for name in ("left", "right", "middle", "x1", "x2"):
            if self._rec_down.get(name, False):
                hold_ms = now_ms - self._rec_press_t.get(name, now_ms)
                if hold_ms >= 15:
                    self._emit_rec({"t": "hold", "key": self._btn_to_key(name), "ms": hold_ms}, now_ms)
                self._rec_down[name] = False
        # 清理默认占位步骤，再填入录制的步骤
        for rec in list(s["rows_widgets"]):
            self._del_script_row(s, rec)
        steps = list(self._rec_steps)
        if not steps:
            steps = [{"t": "key", "key": "左键", "delay": 10}]
        for st in steps:
            self._add_script_row_from(s, st)
        self._rec_steps = []
        self._rec_target = None
        self.lbl_status.config(text="已生成「%s」：共 %d 个动作。可到主页绑定启动键后回放。" % (s["name"], len(steps)))
        self._save_cfg()

    def _pump_rec(self):
        if not self._recording:
            return
        try:
            s = self._rec_target
            if s is not None:
                self._rec_poll_once(s)
        except Exception:
            pass
        self.root.after(6, self._pump_rec)

    # ---- 回放 ----
    def _collect_script_steps(self, s):
        if s is None:
            return None, "没有该脚本。"
        steps = []
        for rec in s.get("rows_widgets", []):
            t = rec["t"]
            if t == "key":
                key = rec["key_var"].get()
                if resolve_action(key) is None:
                    return None, "「%s」存在无法识别的键：「%s」。" % (s["name"], key)
                try:
                    delay = int(rec["delay_var"].get())
                except ValueError:
                    delay = 10
                steps.append({"t": "key", "key": key, "delay": max(1, delay)})
            elif t == "click":
                key = rec["key_var"].get()
                if resolve_action(key) is None:
                    return None, "「%s」存在无法识别的键：「%s」。" % (s["name"], key)
                try:
                    delay = int(rec["delay_var"].get())
                except ValueError:
                    delay = 10
                steps.append({"t": "click", "key": key, "delay": max(1, delay)})
            elif t == "hold":
                key = rec["key_var"].get()
                if resolve_action(key) is None:
                    return None, "「%s」存在无法识别的键：「%s」。" % (s["name"], key)
                try:
                    ms = int(rec["ms_var"].get())
                except ValueError:
                    ms = 100
                try:
                    delay = int(rec["delay_var"].get())
                except (ValueError, KeyError):
                    delay = 30
                steps.append({"t": "hold", "key": key, "ms": max(1, ms), "delay": max(1, delay)})
            elif t == "move":
                try:
                    dx = int(rec["dx_var"].get()); dy = int(rec["dy_var"].get())
                except ValueError:
                    dx = dy = 0
                try:
                    delay = int(rec["delay_var"].get())
                except (ValueError, KeyError):
                    delay = 5
                steps.append({"t": "move", "dx": dx, "dy": dy, "delay": max(1, delay)})
        if not steps:
            return None, "「%s」的动作序列为空，请先添加动作或录制。" % s["name"]
        return steps, None

    def _start_script_by_id(self, sid):
        s = self._script(sid)
        if not s:
            return
        steps, err = self._collect_script_steps(s)
        if err:
            self.lbl_status.config(text=err)
            return
        try:
            loops = int(s["var_loops"].get())
        except ValueError:
            loops = 1
        s["steps"] = steps
        s["loops"] = loops
        s["stop"] = False
        s["running"] = True
        self._refresh_script_state_labels()
        self._refresh_script_hint(s)
        self.lbl_status.config(text="「%s」回放中：%d 个动作，循环 %s。再按启动键或 F9 停止。" %
                               (s["name"], len(steps), "无限" if loops == 0 else "%d 次" % loops))
        self.root.after(1, lambda: self._script_tick_by_id(sid, 0, 0))

    def _script_tick_by_id(self, sid, done, idx):
        s = self._script(sid)
        if self._closing or not s or not s.get("running"):
            return
        steps = s.get("steps")
        if not steps:
            return
        st = steps[idx]
        t = st["t"]
        if t == "key":
            self._press(st["key"])
            wait = st.get("delay", 10)
        elif t == "click":
            self._press(st["key"])
            wait = st.get("delay", 10)
        elif t == "hold":
            res = resolve_action(st["key"])
            if res and res[0] == "mouse":
                mouse_native.mouse_press(res[1])
                self.root.after(st.get("ms", 100), lambda: mouse_native.mouse_release(res[1]))
            elif res and res[0] == "key":
                mouse_native.key_press(res[1])
                self.root.after(st.get("ms", 100), lambda: mouse_native.key_release(res[1]))
            elif res and res[0] == "char":
                mouse_native.key_type_char(res[1])
            wait = max(5, st.get("delay", 30))
        elif t == "move":
            mouse_native.mouse_move(st.get("dx", 0), st.get("dy", 0))
            wait = max(2, st.get("delay", 5))
        else:
            wait = 1
        idx += 1
        round_done = idx >= len(steps)
        if round_done:
            idx = 0
            done += 1
        if s.get("stop") and round_done:
            self._script_finished_by_id(sid, "「%s」已在本轮回放完毕后停止。" % s["name"])
            return
        if s.get("loops") and done >= s["loops"]:
            self._script_finished_by_id(sid)
            return
        self.root.after(wait, lambda: self._script_tick_by_id(sid, done, idx))

    def _script_finished_by_id(self, sid, msg="脚本回放结束。"):
        s = self._script(sid)
        if s:
            s["running"] = False
            s["stop"] = False
            self._refresh_script_state_labels()
            self._refresh_script_hint(s)
            self.lbl_status.config(text=msg)

    # ---- 脚本数据工具 ----
    def _script_tags(self):
        return ["script%d" % s["id"] for s in self.scripts]

    def _script_id_of(self, tag):
        try:
            return int(tag[6:])
        except Exception:
            return -1

    def _script(self, sid):
        for s in self.scripts:
            if s["id"] == sid:
                return s
        return None

    def _refresh_script_state_labels(self):
        for s in self.scripts:
            tag = "script%d" % s["id"]
            if tag in self.lbl_state:
                self.lbl_state[tag].config(
                    text="●运行中" if s["running"] else "●停",
                    fg=GREEN if s["running"] else DIM,
                    font=("Microsoft YaHei", 15, "bold"))

    def _refresh_script_hint(self, s):
        if s.get("hint_lbl") is not None:
            h = s.get("hotkey")
            s["hint_lbl"].config(text="主页绑定键：%s　|　状态：%s" %
                                 (hotkey_display(h) if h else "未绑定",
                                  "●运行中" if s["running"] else "●停"))

    def _next_macro_id(self):
        ids = [m["id"] for m in self.macros]
        return (max(ids) + 1) if ids else 1

    def _add_macro(self, mid=None, name=None, rows=None, loops="0", use_std=False, std_ms="50", hotkey=None):
        if mid is None:
            mid = self._next_macro_id()
        if name is None:
            name = "自定义宏%d" % mid
        m = {"id": mid, "name": name, "hotkey": hotkey,
             "running": False, "stop_after_round": False, "actions": [], "loops": 0,
             "rows_widgets": [], "selected_row": None,
             "name_lbl": None, "card_title": None, "hint_lbl": None, "home_row": None}
        card = card_panel(self.macro_inner, padx=0, py=(0, 10))
        m["frame"] = card
        hrow = tk.Frame(card, bg=FIELD); hrow.pack(fill="x", padx=9, pady=(8, 0))
        m["card_title"] = tk.Label(hrow, text=name, font=("Microsoft YaHei", 15, "bold"), bg=FIELD, fg=FG)
        m["card_title"].pack(side="left")
        tk.Button(hrow, text="改名", command=lambda mm=m: self._rename_macro(mm["id"]),
                  bg=BTN_BG, fg=SUB, activebackground=BTN_HVR, activeforeground=FG, relief="flat",
                  padx=6, pady=1, font=("Microsoft YaHei", 17), cursor="hand2").pack(side="left", padx=(12, 0))
        tk.Button(hrow, text="删除宏", command=lambda mm=m: self._confirm_delete_macro(mm["id"]),
                  bg=BTN_BG, fg=RED, activebackground=RED_BG, activeforeground=RED, relief="flat",
                  padx=6, pady=1, font=("Microsoft YaHei", 17), cursor="hand2").pack(side="left", padx=(8, 0))
        ctl = tk.Frame(card, bg=FIELD); ctl.pack(fill="x", padx=9, pady=(6, 0))
        tk.Button(ctl, text="＋动作", command=lambda mm=m: self._add_macro_row(mm), bg=ACCENT, fg="white",
                  activebackground=ACCENT2, relief="flat", padx=5, pady=0, font=("Microsoft YaHei", 17)).pack(side="left")
        tk.Button(ctl, text="▲", command=lambda mm=m: self._move_macro(mm, -1), bg=BTN_BG, fg=FG,
                  activebackground=BTN_HVR, relief="flat", padx=3, pady=0, font=("Microsoft YaHei", 17)).pack(side="left", padx=(4, 0))
        tk.Button(ctl, text="▼", command=lambda mm=m: self._move_macro(mm, 1), bg=BTN_BG, fg=FG,
                  activebackground=BTN_HVR, relief="flat", padx=3, pady=0, font=("Microsoft YaHei", 17)).pack(side="left", padx=(4, 0))
        tk.Button(ctl, text="清空", command=lambda mm=m: self._clear_macro_rows(mm), bg=BTN_BG, fg=RED,
                  activebackground=RED_BG, activeforeground=RED, relief="flat", padx=6, pady=0,
                  font=("Microsoft YaHei", 17)).pack(side="left", padx=(8, 0))
        tk.Label(ctl, text="循环(0=无限)", bg=FIELD, fg=FG, font=("Microsoft YaHei", 17)).pack(side="left", padx=(16, 6))
        m["var_loops"] = tk.StringVar(value=loops)
        _b, _s = rounded_spinbox(ctl, width=6, from_=0, to=10000, textvariable=m["var_loops"])
        _b.pack(side="left")
        m["var_loops"].trace_add("write", lambda *a: self._save_cfg())
        m["var_use_std"] = tk.BooleanVar(value=use_std)
        m["var_std_ms"] = tk.StringVar(value=std_ms)
        m["var_std_ms"].trace_add("write", lambda *a: self._save_cfg())
        std_row = tk.Frame(card, bg=FIELD); std_row.pack(fill="x", padx=9, pady=(6, 0))
        tk.Checkbutton(std_row, text="标准延迟", variable=m["var_use_std"], command=lambda mm=m: self._on_macro_std_toggle(mm),
                       bg=FIELD, fg=FG, selectcolor="#ffffff", activebackground=FIELD, activeforeground=FG,
                       font=("Microsoft YaHei", 17)).pack(side="left")
        _b, m["spin_std"] = rounded_spinbox(std_row, width=5, from_=1, to=60000, textvariable=m["var_std_ms"])
        _b.pack(side="left", padx=(6, 2))
        if use_std:
            m["spin_std"].config(state="disabled")
        tk.Label(std_row, text="毫秒", bg=FIELD, fg=DIM, font=("Microsoft YaHei", 16)).pack(side="left")
        body_wrap = tk.Frame(card, bg=FIELD); body_wrap.pack(fill="x", padx=9, pady=(4, 4))
        sc = tk.Canvas(body_wrap, bg=FIELD, highlightthickness=0, bd=0, height=260)
        sb = tk.Scrollbar(body_wrap, orient="vertical", command=sc.yview,
                          width=10, bg="#c9c9cf", activebackground="#a6a6ad", relief="flat",
                          troughcolor="#f2f2f4", highlightthickness=0, bd=0)
        sc.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        body = tk.Frame(sc, bg=FIELD)
        _win = sc.create_window((0, 0), window=body, anchor="nw")
        def _sc_cfg(e, c=sc, w=_win):
            c.itemconfig(w, width=e.width)
        sc.bind("<Configure>", _sc_cfg)
        for c in range(4):
            body.grid_columnconfigure(c, weight=1, uniform="cell")
        sc.configure(yscrollcommand=sb.set)
        m["body"] = body
        m["body_sc"] = sc
        m["body_sb"] = sb
        m["body_win"] = _win
        m["hint_lbl"] = tk.Label(card, text="主页绑定键：未绑定　|　状态：●停", bg=FIELD, fg=DIM, font=("Microsoft YaHei", 16))
        m["hint_lbl"].pack(anchor="w", padx=9, pady=(0, 10))
        self.macros.append(m)
        if not rows:
            rows = [{"key": "左键", "delay": 10}, {"key": "左键", "delay": 10}, {"key": "右键", "delay": 150}]
        for r in rows:
            self._add_macro_row(m, key=r.get("key", "左键"), delay=self._num(r.get("delay", 50)))
        self._add_home_macro_row(m)
        self._refresh_macro_hint(m)
        return m

    def _confirm_delete_macro(self, mid):
        m = self._macro(mid)
        if not m:
            return
        if not tk.messagebox.askyesno("删除宏",
                                      "确定删除「%s」？主页对应的绑定行也会一起移除。" % m["name"],
                                      parent=self.root):
            return
        self._delete_macro(mid)

    def _delete_macro(self, mid):
        m = self._macro(mid)
        if not m:
            return
        m["running"] = False
        m["stop_after_round"] = False
        tag = "macro%d" % mid
        if tag in self.home_order:
            self.home_order.remove(tag)
        line = self._home_lines.pop(tag, None)
        if line is not None:
            line.destroy()
        for d in (self.lbl_state, self.btn_hotkey, self.btn_reset, self.btn_rename, self._name_labels):
            d.pop(tag, None)
        self.hotkeys.pop(tag, None)
        if m.get("frame") is not None:
            _box = getattr(m["frame"], "card_box", None)
            if _box is not None:
                _box.destroy()
            else:
                m["frame"].destroy()
        self.macros.remove(m)
        self._repack_home()
        self._repack_macro_scroll()
        self.lbl_status.config(text="已删除宏「%s」。" % m["name"])
        self._save_cfg()

    def _add_macro_ui(self):
        m = self._add_macro()
        self.lbl_status.config(text="已添加「%s」，主页绑定区已新增对应绑定行。" % m["name"])
        self._save_cfg()
        self._repack_macro_scroll()

    def _add_macro_row(self, m, key="左键", delay=50):
        card = tk.Frame(m["body"], bg="#ffffff", highlightbackground=BORDER, highlightthickness=1)
        cb = ttk.Combobox(card, values=KEY_CHOICES, width=9, state="readonly", font=("Microsoft YaHei", 17))
        cb.set(key); cb.pack(anchor="w", padx=3, pady=(6, 2))
        dr = tk.Frame(card, bg="#ffffff"); dr.pack(anchor="w", padx=3, pady=(0, 6))
        dv = tk.StringVar(value=str(delay))
        _b, spin = rounded_spinbox(dr, width=6, from_=1, to=60000, increment=1, textvariable=dv)
        _b.pack(side="left")
        tk.Label(dr, text="毫秒", bg="#ffffff", fg=DIM, font=("Microsoft YaHei", 16)).pack(side="left", padx=(2, 0))
        rec = {"key_var": cb, "delay_var": dv, "spin": spin, "frame": card}
        delb = tk.Button(card, text="✕", command=lambda r=rec: self._del_macro_row(m, r),
                         bg=BTN_BG, fg=RED, activebackground=RED_BG, relief="flat", font=("Microsoft YaHei", 16))
        delb.place(relx=1.0, rely=0.0, x=-4, y=2, anchor="ne")
        m["rows_widgets"].append(rec)
        card.bind("<Button-1>", lambda e, r=rec: self._select_macro(m, r))
        # 宏动作数据即时保存：改 delay / 换按键立即写入配置
        try:
            rec["delay_var"].trace_add("write", lambda *a: self._save_cfg())
            rec["key_var"].bind("<<ComboboxSelected>>", lambda e: self._save_cfg())
        except Exception:
            pass
        self._repack_macro(m)

    def _select_macro(self, m, rec):
        m["selected_row"] = rec
        self._refresh_macro_bg(m)

    def _refresh_macro_bg(self, m):
        for rec in m.get("rows_widgets", []):
            rec["frame"].configure(bg=SEL_BG if (rec is m.get("selected_row")) else "#ffffff")

    def _move_macro(self, m, delta):
        rows = m.get("rows_widgets", [])
        s = m.get("selected_row")
        if s not in rows:
            self.lbl_status.config(text="请先点选一个动作格子。")
            return
        idx = rows.index(s); new = idx + delta
        if new < 0 or new >= len(rows):
            return
        rows[idx], rows[new] = rows[new], rows[idx]
        m["selected_row"] = rows[new]
        self._repack_macro(m)

    def _del_macro_row(self, m, rec):
        if rec in m["rows_widgets"]:
            m["rows_widgets"].remove(rec)
        rec["frame"].destroy()
        if m.get("selected_row") is rec:
            m["selected_row"] = None
        self._repack_macro(m)

    def _clear_macro_rows(self, m):
        for rec in list(m.get("rows_widgets", [])):
            rec["frame"].destroy()
        m["rows_widgets"] = []
        m["selected_row"] = None
        self._repack_macro(m)
        self.lbl_status.config(text="已清空「%s」的所有动作。" % m["name"])
        self._save_cfg()

    def _repack_macro(self, m):
        rows = m.get("rows_widgets", [])
        for rec in rows:
            rec["frame"].grid_forget()
        for i, rec in enumerate(rows):
            rec["frame"].grid(row=i // 4, column=i % 4, padx=1, pady=1, sticky="nsew")
        self._refresh_macro_bg(m)
        try:
            _bind_scroll_recursive(m["body"], self.content)
        except Exception:
            pass
        self._repack_macro_scroll()

    def _on_macro_std_toggle(self, m):
        use = m["var_use_std"].get()
        m["spin_std"].config(state="normal" if use else "disabled")
        for rec in m.get("rows_widgets", []):
            rec["spin"].config(state="disabled" if use else "normal")
        self._save_cfg()

    # ========================================================== 多宏 + 持久化（macro）    # ========================================================== 多宏 + 持久化（macro）
    def _load_cfg(self):
        try:
            import json
            with open(self._cfg_path(), encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            try:
                return json.loads(DEFAULT_CFG_JSON)
            except Exception:
                return {}

    def _cfg_path(self):
        d = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "TzrData")
        try:
            os.makedirs(d, exist_ok=True)
        except Exception:
            pass
        return os.path.join(d, "settings.json")

    def _macro_tags(self):
        return ["macro%d" % m["id"] for m in self.macros]

    def _macro_id_of(self, tag):
        try:
            return int(tag[5:])
        except Exception:
            return -1

    def _macro(self, mid):
        for m in self.macros:
            if m["id"] == mid:
                return m
        return None

    def _func_title(self, tag):
        if tag.startswith("macro"):
            m = self._macro(self._macro_id_of(tag))
            return m["name"] if m else "自定义宏"
        if tag.startswith("script"):
            s = self._script(self._script_id_of(tag))
            return s["name"] if s else "脚本"
        return FUNCS[tag]["title"]

    def _apply_cfg_after_build(self):
        cfg = self._cfg if isinstance(self._cfg, dict) else {}
        def g(k, d):
            v = cfg.get(k, d)
            return v if v is not None else d
        try:
            if hasattr(self, "var_cps"):
                self.var_cps["left"].set(str(g("cps_left", 12.0)))
                self.var_cps["right"].set(str(g("cps_right", 11.0)))
                self.var_cps_min["left"].set(str(g("cpsmin_left", 9.0)))
                self.var_cps_min["right"].set(str(g("cpsmin_right", 8.0)))
                self.var_jitter_px["left"].set(str(g("jitterpx_left", 3)))
                self.var_jitter_px["right"].set(str(g("jitterpx_right", 3)))
                self.wave_on["left"].set(bool(g("waveon_left", False)))
                self.wave_on["right"].set(bool(g("waveon_right", False)))
                if hasattr(self, "ac_mode"):
                    self.ac_mode["left"].set(g("acmode_left", "fix"))
                    self.ac_mode["right"].set(g("acmode_right", "fix"))
                    self.ac_trig["left"].set(g("actrig_left", "toggle"))
                    self.ac_trig["right"].set(g("actrig_right", "toggle"))
                    # AC 增强开关从配置加载（默认关），用户开启后即时保存、重启保留。
                    self.ac_jitter["left"].set(bool(g("acjitter_left", False)))
                    self.ac_jitter["right"].set(bool(g("acjitter_right", False)))
                    self.ac_mine["left"].set(bool(g("acmine_left", False)))
                    self.ac_mine["right"].set(bool(g("acmine_right", False)))
                    # AC高级模式每次启动重置：不读取上次状态，默认关闭、槽位全不勾选。
                    self.ac_adv["left"].set(False)
                    self.ac_adv["right"].set(False)
                    self.ac_adv_game["left"].set(True)
                    self.ac_adv_game["right"].set(True)
                    self.ac_adv_ok["left"] = False
                    self.ac_adv_ok["right"] = False
                    for _i in range(9):
                        self.ac_adv_slot["left"][_i].set(False)
                        self.ac_adv_slot["right"][_i].set(False)
                    self.slot_region = g("slot_region", "")
                    self._slot_manual = (g("slot_manual", "0") == "1")
                    if hasattr(self, "var_topmost"):
                        _tm_ = (g("topmost", "1") == "1")
                        self.var_topmost.set(_tm_)
                        try:
                            self.root.attributes("-topmost", _tm_)
                        except Exception:
                            pass
                    # 高级模式勾选恢复后：启动槽位轮询并同步缓存，否则勾选状态在但未实际运行（需重新点才生效）
                    try:
                        if self.ac_adv["left"].get() or self.ac_adv["right"].get():
                            self._start_adv()
                        self._sync_adv_cache()
                    except Exception:
                        pass
                    for _ck in self.ac_adv:
                        self._set_adv_state(_ck, "normal" if self.ac_adv[_ck].get() else "disabled")
                    for _ck in self.ac_adv_region_lbl:
                        try:
                            self.ac_adv_region_lbl[_ck].config(text=self._slot_region_text())
                        except Exception:
                            pass
                    self.ac_use["left"].set(bool(g("acuse_left", False)))
                    self.ac_use["right"].set(bool(g("acuse_right", False)))
                    self.ac_move["left"].set(bool(g("acmove_left", False)))
                    self.ac_move["right"].set(bool(g("acmove_right", False)))
                    if hasattr(self, "var_cur_slot_manual"):
                        _msv = g("ac_slot_manual", "1")
                        try:
                            self.var_cur_slot_manual.set(str(_msv))
                            self._cur_slot = int(_msv)
                        except Exception:
                            pass
            self.var_spin_speed.set(str(g("spin_speed", 30)))
            self.var_spin_amp.set(str(g("spin_amp", 15)))
            _bm = g("bridge_mode", "moon")
            if _bm == "screen":
                _bm = "moon"      # 屏幕监测已移除，残留模式规范回半自动
            self.bridge_mode.set(_bm)
            self.var_bridge_right.set(str(g("bridge_right", 25)))
            self.var_bridge_a_ms.set(str(g("bridge_a", 35)))
            self.var_bridge_d_ms.set(str(g("bridge_d", 35)))
            self.var_bridge_s_ms.set(str(g("bridge_s", 60)))
            self.var_bridge_switch_ms.set(str(g("bridge_switch", 60)))
            if hasattr(self, "var_bridge_right_cps"):
                self.var_bridge_right_cps.set(str(g("bridge_right_cps", 40)))
            self.var_squat_shift_ms.set(str(g("squat_shift", 150)))
            self.var_squat_switch_ms.set(str(g("squat_switch", 120)))
            self.var_poem_gap.set(str(g("poem_gap", 2.3)))
            pm = g("poem_mode", None)
            if pm and hasattr(self, "poem_mode_btns"):
                self._set_poem_mode(pm)
            if g("poem_custom", None) is not None and hasattr(self, "var_custom_text"):
                self.var_custom_text.delete("1.0", "end")
                self.var_custom_text.insert("1.0", g("poem_custom", ""))
            if hasattr(self, "var_custom_seq"):
                self.var_custom_seq.set(bool(g("poem_custom_seq", True)))
            self.var_std_ms.set(str(g("rod_std_ms", 50)))
            self.var_loops.set(str(g("rod_loops", 0)))
            self.var_color.set(g("rod_color", "红"))
            if hasattr(self, "var_pearl_key"):
                self.var_pearl_key.set(str(g("pearl_key", 3)))
            if hasattr(self, "var_egg_key"):
                self.var_egg_key.set(str(g("egg_key", 4)))
            if hasattr(self, "var_fire_key"):
                self.var_fire_key.set(str(g("fire_key", 5)))
            if hasattr(self, "var_firepearl_fire_key"):
                self.var_firepearl_fire_key.set(str(g("firepearl_fire_key", 2)))
            if hasattr(self, "var_firepearl_pearl_key"):
                self.var_firepearl_pearl_key.set(str(g("firepearl_pearl_key", 3)))
            if hasattr(self, "var_firepearl_gap"):
                self.var_firepearl_gap.set(str(g("firepearl_gap", 120)))
            if hasattr(self, "var_eggfire_egg_key"):
                self.var_eggfire_egg_key.set(str(g("eggfire_egg_key", 7)))
            if hasattr(self, "var_eggfire_fire_key"):
                self.var_eggfire_fire_key.set(str(g("eggfire_fire_key", 6)))
            if hasattr(self, "var_eggfire_gap"):
                self.var_eggfire_gap.set(str(g("eggfire_gap", 60)))
            if hasattr(self, "var_fx_status_style"):
                self.var_fx_status_style.set(str(g("fx_status_style", "彩色")))
            if hasattr(self, "var_fx_status_color"):
                self.var_fx_status_color.set(str(g("fx_status_color", "#00ff88")))
            if hasattr(self, "var_fx_status_size"):
                self.var_fx_status_size.set(str(g("fx_status_size", "36")))
            if hasattr(self, "var_fx_hk_on"):
                self.var_fx_hk_on.set(g("fx_hk_on", "1"))
            if hasattr(self, "var_fx_log_on"):
                self.var_fx_log_on.set(g("fx_log_on", "0"))
            if hasattr(self, "var_fx_kill"):
                self.var_fx_kill.set(g("fx_kill", "1"))
            if hasattr(self, "var_fx_bed"):
                self.var_fx_bed.set(g("fx_bed", "1"))
            if hasattr(self, "var_fx_final"):
                self.var_fx_final.set(g("fx_final", "1"))
            if hasattr(self, "var_fx_log_path"):
                self.var_fx_log_path.set(g("fx_log_path", ""))
            if hasattr(self, "var_fx_kill_kw"):
                self.var_fx_kill_kw.set(g("fx_kill_kw", "击杀,kill,slain,death,被击杀,击杀了"))
            if hasattr(self, "var_fx_bed_kw"):
                self.var_fx_bed_kw.set(g("fx_bed_kw", "床,bed,destroyed,摧毁,拆"))
            if hasattr(self, "var_fx_final_kw"):
                self.var_fx_final_kw.set(g("fx_final_kw", "最终击杀,决赛击杀,final,比赛结束"))
            if hasattr(self, "var_fx_win"):
                self.var_fx_win.set(g("fx_win", "1"))
            if hasattr(self, "var_fx_win_screen"):
                # 用户要求光效默认全部自动开启；老配置里的 0 也强制为 1（可手动关）
                self.var_fx_win_screen.set("1" if g("fx_win_screen", "1") == "1" else "1")
            if hasattr(self, "var_fx_win_kw"):
                self.var_fx_win_kw.set(g("fx_win_kw", "victory,win,won,胜利,你赢,你赢了,赢得了,获胜,game over,win the game,you won"))
            if hasattr(self, "var_fx_dur"):
                self.var_fx_dur.set(g("fx_dur", "3"))
            # ===== 规范旧配置残留（防止旧值覆盖新默认导致功能异常）=====
            # 珍珠/搭路蛋/烈焰弹数字键限 2-9
            for _va in ("var_pearl_key", "var_egg_key", "var_fire_key"):
                if hasattr(self, _va):
                    try:
                        _vv = int(getattr(self, _va).get())
                        if _vv < 2 or _vv > 9:
                            getattr(self, _va).set(str(3))
                    except Exception:
                        pass
            if hasattr(self, "bridge_mode") and hasattr(self, "auto_card"):
                self._on_bridge_mode_change()
            # ===== 恢复热键绑定（主页功能 + 自定义宏/脚本），并刷新按钮与右上角 =====
            if hasattr(self, "hotkeys"):
                for _tag in ("left", "right", "rod", "spin", "poem", "bridge", "pvp",
                             "pearl", "egg", "fire", "firepearl", "eggfire"):
                    _h = g("hk_" + _tag, None)
                    if _h:
                        self.hotkeys[_tag] = _h
                for _m in self.macros:
                    if _m.get("hotkey"):
                        self.hotkeys["macro%d" % _m["id"]] = _m["hotkey"]
                for _s in self.scripts:
                    if _s.get("hotkey"):
                        self.hotkeys["script%d" % _s["id"]] = _s["hotkey"]
            try:
                self._reset_hotkey_buttons()
            except Exception:
                pass
            try:
                self._refresh_status_panel()
            except Exception:
                pass
            # ===== 瞄准辅助（PVP页）恢复 =====
            if hasattr(self, "var_aim_on"):
                self.var_aim_on.set(True if g("aim_on", False) else False)
                self.var_aim_color.set(g("aim_color", "红"))
                self.var_aim_gain.set(str(g("aim_gain", 3)))
                self.var_aim_mode.set(g("aim_mode", "模板匹配"))
                self.var_aim_cap.set(str(g("aim_cap", 12)))
                self.var_aim_dead.set(str(g("aim_dead", 8)))
                self.var_aim_slow.set(str(g("aim_slow", 120)))
                self.var_aim_h_only.set(True if g("aim_h_only", False) else False)
                self.aim_hk = g("aim_hk", None)
                if self.var_aim_on.get():
                    try:
                        self._set_aim_param_state("normal")
                    except Exception:
                        pass
                    self.root.after(600, self._aim_start)
                else:
                    try:
                        self._set_aim_param_state("disabled")
                    except Exception:
                        pass
            if hasattr(self, "var_fx_log_on") and self.var_fx_log_on.get() == "1":
                self._fx_toggle_log()
        except Exception:
            pass
        # 鱼竿动作格子（按持久化重建）
        ra = cfg.get("rod_actions")
        if isinstance(ra, list) and ra and hasattr(self, "action_rows"):
            try:
                for rec in list(self.action_rows):
                    self._del_row(rec)
                for it in ra:
                    self._add_action_row(key=it.get("key", "左键"), delay=int(it.get("delay", 50)))
                try:
                    self.root.after(60, self._repack_actions)
                except Exception:
                    pass
            except Exception:
                pass
        # 绑定键
        for tag in ("left", "right", "rod", "spin", "poem", "bridge", "pearl"):
            h = cfg.get("hk_" + tag)
            if h:
                self.hotkeys[tag] = h
        for m in self.macros:
            h = cfg.get("hk_macro%d" % m["id"])
            if h:
                m["hotkey"] = h
                self.hotkeys["macro%d" % m["id"]] = h
            self._refresh_macro_hint(m)
        for s in self.scripts:
            h = cfg.get("hk_script%d" % s["id"])
            if h:
                s["hotkey"] = h
                self.hotkeys["script%d" % s["id"]] = h
            self._refresh_script_hint(s)
        if hasattr(self, "btn_hotkey"):
            self._reset_hotkey_buttons()
        self._refresh_macro_state_labels()
        self._refresh_script_state_labels()

    def _save_cfg(self):
        import json
        cfg = {}
        def put(k, v):
            try:
                cfg[k] = v
            except Exception:
                pass
        try:
            if hasattr(self, "var_cps"):
                put("cps_left", self.var_cps["left"].get())
                put("cps_right", self.var_cps["right"].get())
                put("cpsmin_left", self.var_cps_min["left"].get())
                put("cpsmin_right", self.var_cps_min["right"].get())
                put("jitterpx_left", self.var_jitter_px["left"].get())
                put("jitterpx_right", self.var_jitter_px["right"].get())
                put("waveon_left", bool(self.wave_on["left"].get()))
                put("waveon_right", bool(self.wave_on["right"].get()))
                put("acmode_left", self.ac_mode["left"].get())
                put("acmode_right", self.ac_mode["right"].get())
                put("actrig_left", self.ac_trig["left"].get())
                put("actrig_right", self.ac_trig["right"].get())
                put("acjitter_left", bool(self.ac_jitter["left"].get()))
                put("acjitter_right", bool(self.ac_jitter["right"].get()))
                put("acmine_left", bool(self.ac_mine["left"].get()))
                put("acmine_right", bool(self.ac_mine["right"].get()))
                # AC高级模式不保存：开关+槽位勾选每次启动重置，不写入配置文件
                put("slot_region", getattr(self, "slot_region", ""))
                put("slot_manual", "1" if getattr(self, "_slot_manual", False) else "0")
                put("topmost", "1" if getattr(self, "var_topmost", tk.BooleanVar(value=True)).get() else "0")
                put("acuse_left", bool(self.ac_use["left"].get()))
                put("acuse_right", bool(self.ac_use["right"].get()))
                put("acmove_left", bool(self.ac_move["left"].get()))
                put("acmove_right", bool(self.ac_move["right"].get()))
                put("ac_slot_manual", str(getattr(self, "var_cur_slot_manual", tk.StringVar(value="1")).get()))
            put("spin_speed", self.var_spin_speed.get())
            put("spin_amp", self.var_spin_amp.get())
            put("bridge_mode", self.bridge_mode.get())
            put("bridge_right", self.var_bridge_right.get())
            put("bridge_a", self.var_bridge_a_ms.get())
            put("bridge_d", self.var_bridge_d_ms.get())
            put("bridge_s", self.var_bridge_s_ms.get())
            put("bridge_switch", self.var_bridge_switch_ms.get())
            if hasattr(self, "var_bridge_right_cps"):
                put("bridge_right_cps", self.var_bridge_right_cps.get())
            put("squat_shift", self.var_squat_shift_ms.get())
            put("squat_switch", self.var_squat_switch_ms.get())
            put("poem_gap", self.var_poem_gap.get())
            put("poem_mode", getattr(self, "poem_mode", "fixed"))
            if hasattr(self, "var_custom_text"):
                put("poem_custom", self.var_custom_text.get("1.0", "end").rstrip("\n"))
            if hasattr(self, "var_custom_seq"):
                put("poem_custom_seq", bool(self.var_custom_seq.get()))
            put("rod_std_ms", self.var_std_ms.get())
            put("rod_loops", self.var_loops.get())
            put("rod_color", self.var_color.get())
            put("rod_actions", [{"key": r["key_var"].get(), "delay": r["delay_var"].get()}
                                for r in getattr(self, "action_rows", [])])
        except Exception:
            pass
        for tag in ("left", "right", "rod", "spin", "poem", "bridge", "pearl",
                    "pvp", "egg", "fire", "firepearl", "eggfire"):
            if tag in getattr(self, "_raw_disp", {}):
                put("display_" + tag, self._raw_disp[tag])
        for tag in ("left", "right", "rod", "spin", "poem", "bridge", "pearl",
                    "pvp", "egg", "fire", "firepearl", "eggfire"):
            put("hk_" + tag, self.hotkeys.get(tag))
        if hasattr(self, "var_pearl_key"):
            put("pearl_key", self.var_pearl_key.get())
        if hasattr(self, "var_egg_key"):
            put("egg_key", self.var_egg_key.get())
        if hasattr(self, "var_fire_key"):
            put("fire_key", self.var_fire_key.get())
        if hasattr(self, "var_firepearl_fire_key"):
            put("firepearl_fire_key", self.var_firepearl_fire_key.get())
        if hasattr(self, "var_firepearl_pearl_key"):
            put("firepearl_pearl_key", self.var_firepearl_pearl_key.get())
        if hasattr(self, "var_firepearl_gap"):
            put("firepearl_gap", self.var_firepearl_gap.get())
        if hasattr(self, "var_eggfire_egg_key"):
            put("eggfire_egg_key", self.var_eggfire_egg_key.get())
        if hasattr(self, "var_eggfire_fire_key"):
            put("eggfire_fire_key", self.var_eggfire_fire_key.get())
        if hasattr(self, "var_eggfire_gap"):
            put("eggfire_gap", self.var_eggfire_gap.get())
        if hasattr(self, "var_fx_status_style"):
            put("fx_status_style", self.var_fx_status_style.get())
        if hasattr(self, "var_fx_status_color"):
            put("fx_status_color", self.var_fx_status_color.get())
        if hasattr(self, "var_fx_status_size"):
            put("fx_status_size", self.var_fx_status_size.get())
        if hasattr(self, "var_fx_hk_on"):
            put("fx_hk_on", self.var_fx_hk_on.get())
            put("fx_log_on", self.var_fx_log_on.get())
            put("fx_kill", self.var_fx_kill.get())
            put("fx_bed", self.var_fx_bed.get())
            put("fx_final", self.var_fx_final.get())
            put("fx_log_path", self.var_fx_log_path.get())
            put("fx_kill_kw", self.var_fx_kill_kw.get())
            put("fx_bed_kw", self.var_fx_bed_kw.get())
            put("fx_final_kw", self.var_fx_final_kw.get())
            if hasattr(self, "var_fx_win"):
                put("fx_win", self.var_fx_win.get())
            if hasattr(self, "var_fx_win_screen"):
                put("fx_win_screen", self.var_fx_win_screen.get())
            if hasattr(self, "var_fx_win_kw"):
                put("fx_win_kw", self.var_fx_win_kw.get())
            put("fx_dur", self.var_fx_dur.get())
        macros_data = []
        for m in self.macros:
            rows = []
            for r in m.get("rows_widgets", []):
                rows.append({"key": r["key_var"].get(), "delay": r["delay_var"].get()})
            macros_data.append({
                "id": m["id"], "name": m["name"],
                "rows": rows,
                "loops": m["var_loops"].get(),
                "use_std": bool(m["var_use_std"].get()),
                "std_ms": m["var_std_ms"].get(),
                "hotkey": m.get("hotkey")})
        put("macros", macros_data)
        scripts_data = []
        for s in self.scripts:
            steps = []
            for r in s.get("rows_widgets", []):
                if r["t"] == "key":
                    steps.append({"t": "key", "key": r["key_var"].get(), "delay": r["delay_var"].get()})
                elif r["t"] == "click":
                    steps.append({"t": "click", "key": r["key_var"].get(), "delay": r["delay_var"].get()})
                elif r["t"] == "hold":
                    steps.append({"t": "hold", "key": r["key_var"].get(), "ms": r["ms_var"].get()})
                elif r["t"] == "move":
                    steps.append({"t": "move", "dx": r["dx_var"].get(), "dy": r["dy_var"].get()})
            scripts_data.append({
                "id": s["id"], "name": s["name"],
                "steps": steps,
                "loops": s["var_loops"].get(),
                "hotkey": s.get("hotkey")})
        put("scripts", scripts_data)
        for s in self.scripts:
            put("hk_script%d" % s["id"], self.hotkeys.get("script%d" % s["id"]))
        if hasattr(self, "var_aim_on"):
            put("aim_on", bool(self.var_aim_on.get()))
            put("aim_color", self.var_aim_color.get())
            put("aim_gain", self.var_aim_gain.get())
            put("aim_mode", self.var_aim_mode.get())
            put("aim_cap", self.var_aim_cap.get())
            put("aim_dead", self.var_aim_dead.get())
            put("aim_slow", self.var_aim_slow.get())
            put("aim_h_only", bool(self.var_aim_h_only.get()))
            put("aim_hk", getattr(self, "aim_hk", None))
        try:
            with open(self._cfg_path(), "w", encoding="utf-8") as f:
                json.dump(cfg, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _refresh_macro_state_labels(self):
        for m in self.macros:
            tag = "macro%d" % m["id"]
            if tag in self.lbl_state:
                self.lbl_state[tag].config(
                    text="●运行中" if m["running"] else "●停",
                    fg=GREEN if m["running"] else DIM,
                    font=("Microsoft YaHei", 15, "bold"))

    def _refresh_macro_hint(self, m):
        if m.get("hint_lbl") is not None:
            h = m.get("hotkey")
            m["hint_lbl"].config(text="主页绑定键：%s　|　状态：%s" %
                                 (hotkey_display(h) if h else "未绑定",
                                  "●运行中" if m["running"] else "●停"))

    def _collect_macro_actions(self, m):
        if m is None:
            return None, "没有自定义宏。"
        actions = []
        use_std = m["var_use_std"].get()
        std_ms = 0
        if use_std:
            try:
                std_ms = int(m["var_std_ms"].get())
            except ValueError:
                std_ms = 50
            if std_ms < 1:
                std_ms = 1
        for rec in m.get("rows_widgets", []):
            key = rec["key_var"].get()
            if use_std:
                delay = std_ms
            else:
                try:
                    delay = float(rec["delay_var"].get())
                except Exception:
                    delay = 50.0
                if delay < 1:
                    delay = 1
            if resolve_action(key) is None:
                return None, "「%s」里存在无法识别的键：「%s」，请重新选择。" % (m["name"], key)
            actions.append((key, delay))
        if not actions:
            return None, "「%s」的动作序列为空，请先添加动作。" % m["name"]
        return actions, None

    def _start_macro_by_id(self, mid):
        m = self._macro(mid)
        if not m:
            return
        actions, err = self._collect_macro_actions(m)
        if err:
            self.lbl_status.config(text=err)
            return
        try:
            loops = int(m["var_loops"].get())
        except ValueError:
            loops = 0
        m["actions"] = actions
        m["loops"] = loops
        m["stop_after_round"] = False
        m["running"] = True
        self._refresh_macro_state_labels()
        self._refresh_macro_hint(m)
        try:
            self._touch_status_panel("macro%d" % mid)
        except Exception:
            pass
        self.lbl_status.config(text="「%s」运行中：%d 个动作，循环 %s。再按启动键或 F9 停止。" %
                               (m["name"], len(actions), "无限" if loops == 0 else "%d 次" % loops))
        self.root.after(1, lambda: self._macro_tick_by_id(mid, 0, 0))

    def _macro_tick_by_id(self, mid, done, idx):
        m = self._macro(mid)
        if self._closing or not m or not m.get("running"):
            return
        actions = m.get("actions")
        if not actions:
            return
        key, delay = actions[idx]
        self._press(key)
        idx += 1
        round_done = idx >= len(actions)
        if round_done:
            idx = 0
            done += 1
        if m.get("stop_after_round") and round_done:
            self._macro_finished_by_id(mid, "「%s」已在本轮动作执行完毕后停止。" % m["name"])
            return
        if m.get("loops") and done >= m["loops"]:
            self._macro_finished_by_id(mid)
            return
        self.root.after(int(max(1, delay)), lambda: self._macro_tick_by_id(mid, done, idx))

    def _macro_finished_by_id(self, mid, msg="自定义宏执行结束。"):
        m = self._macro(mid)
        if m:
            m["running"] = False
            m["stop_after_round"] = False
            self._refresh_macro_state_labels()
            self._refresh_macro_hint(m)
            try:
                self._touch_status_panel("macro%d" % mid)
            except Exception:
                pass
            self.lbl_status.config(text=msg)

    def _collect_actions(self):
        actions = []
        use_std = self.var_use_std.get()
        std_ms = 0
        if use_std:
            try:
                std_ms = int(self.var_std_ms.get())
            except ValueError:
                std_ms = 50
            if std_ms < 1:
                std_ms = 1
        for rec in self.action_rows:
            key = rec["key_var"].get()
            if use_std:
                delay = std_ms
            else:
                try:
                    delay = int(rec["delay_var"].get())
                except ValueError:
                    delay = 50
                if delay < 1:
                    delay = 1
            if resolve_action(key) is None:
                return None, ("鱼竿里存在无法识别的键：「%s」，请重新选择。" % key)
            actions.append((key, delay))
        if not actions:
            return None, "鱼竿序列为空，请先添加动作。"
        return actions, None

    def _start_rod(self):
        actions, err = self._collect_actions()
        if err:
            self.lbl_status.config(text=err)
            return
        try:
            loops = int(self.var_loops.get())
        except ValueError:
            loops = 0
        self.rod_actions = actions
        self.rod_loops = loops
        self.rod_stop_after_round = False
        self.on_state["rod"] = True
        self._update_state_label("rod")
        self.lbl_status.config(text="鱼竿运行中：%d 个动作，循环 %s。再按启动键或 F9 停止。" %
                               (len(actions), "无限" if loops == 0 else "%d 次" % loops))
        # 独立线程执行（不占用主界面循环，切到左键AC/宏能立即响应，无延迟）
        try:
            mouse_native._create_native_thread(self._rod_worker)
        except Exception:
            self.root.after(1, lambda: self._rod_tick(0, 0))

    def _rod_worker(self):
        """鱼竿独立线程：循环执行动作序列，跑完本轮再停；不占用主界面，AC/宏切换无延迟。"""
        done = 0
        while not self._closing and self.on_state.get("rod", False):
            for key, delay in self.rod_actions:
                if self._closing or not self.on_state.get("rod", False):
                    return
                self._press(key)
                try:
                    _d = int(delay)
                except Exception:
                    _d = 50
                time.sleep(max(1, _d) / 1000.0)
            done += 1
            if self.rod_stop_after_round:
                self._rod_finished("鱼竿已在本轮动作执行完毕后停止。")
                return
            if self.rod_loops and done >= self.rod_loops:
                self._rod_finished()
                return

    def _rod_tick(self, done, idx):
        if self._closing or not self.on_state.get("rod", False):
            return
        actions = self.rod_actions
        if not actions:
            return
        key, delay = actions[idx]
        self._press(key)
        idx += 1
        round_done = idx >= len(actions)
        if round_done:
            idx = 0
            done += 1
        # 已请求停止：把当前这一遍序列跑完即停，不再进入下一轮
        if self.rod_stop_after_round and round_done:
            self._rod_finished("鱼竿已在本轮动作执行完毕后停止。")
            return
        if self.rod_loops and done >= self.rod_loops:
            self._rod_finished()
            return
        self.root.after(delay, lambda: self._rod_tick(done, idx))

    def _rod_finished(self, msg="鱼竿执行结束。"):
        self.on_state["rod"] = False
        self.rod_stop_after_round = False
        self._update_state_label("rod")
        self.lbl_status.config(text=msg)

    def _press(self, key_name):
        res = resolve_action(key_name)
        if res is None:
            return
        kind, target = res
        if kind == "mouse":
            self._suppress["m:" + target] = time.time() + 0.05
            mouse_native.mouse_click(target)
        elif kind == "char":
            mouse_native.key_type_char(target)
        else:
            rep = mouse_native.vk_to_repr(target)
            if rep:
                self._suppress[rep] = time.time() + 0.05
            mouse_native.key_click(target)

    def _update_state_label(self, tag):
        if tag.startswith("macro"):
            m = self._macro(self._macro_id_of(tag))
            running = m["running"] if m else False
        else:
            running = self.on_state[tag]
        self.lbl_state[tag].config(
            text="●运行中" if running else "●停",
            fg=GREEN if running else DIM)
        try:
            self._touch_status_panel(tag)
        except Exception:
            pass

    # ---- 右上角状态悬浮面板（游戏内右上角，显示已绑定快捷键的功能名+启动/关闭，颜色在光效设置页选择） ----
    def _build_status_panel(self):
        if self._closing:
            return
        try:
            self._status_win = tk.Toplevel(self.root)
            self._status_win.overrideredirect(True)
            self._status_win.attributes("-topmost", True)
            self._status_win.configure(bg=STATUS_BG)
            self._status_holder = tk.Frame(self._status_win, bg=STATUS_BG)
            self._status_holder.pack(padx=8, pady=8)
            try:
                self._status_win.deiconify()
            except Exception:
                pass
            self._refresh_status_panel()
            # 先完成布局渲染，再开启透明背景，避免内容被透明化导致启动时看不见
            try:
                self._status_win.update_idletasks()
                self._status_win.update()
                self._status_win.attributes("-transparentcolor", STATUS_BG)
                self._status_win.update_idletasks()
                self._status_win.lift()
            except Exception:
                pass
            # 布局完成后延迟重新定位到屏幕右上角
            self.root.after(150, self._fix_status_pos)
            self.root.after(600, self._fix_status_pos)
            # 兜底：延迟强制重绘一次，确保初次透明化后内容仍然可见
            self.root.after(300, self._force_redraw_status)
            self.root.after(1200, self._ensure_status_visible)
        except Exception:
            pass

    def _force_redraw_status(self):
        try:
            w = getattr(self, "_status_win", None)
            if w is None or not w.winfo_exists():
                return
            try:
                w.update()
                w.lift()
            except Exception:
                pass
        except Exception:
            pass

    def _ensure_status_visible(self):
        """启动兜底：若状态面板没有任何功能行（初次透明化/渲染失败），重建一次。"""
        try:
            w = getattr(self, "_status_win", None)
            if w is None or not w.winfo_exists():
                return
            holder = getattr(self, "_status_holder", None)
            if holder is None:
                return
            has_row = len(getattr(self, "_status_lbls", {})) > 0
            if not has_row:
                self._refresh_status_panel()
            try:
                w.update()
                w.lift()
            except Exception:
                pass
        except Exception:
            pass

    def _fix_status_pos(self):
        """把状态面板钉在屏幕右上角（布局完成后重算宽度再定位）。"""
        try:
            w = getattr(self, "_status_win", None)
            if w is None or not w.winfo_exists():
                return
            w.update_idletasks()
            ww = max(w.winfo_reqwidth(), 10)
            sw = self.root.winfo_screenwidth() or 1366
            x = max(0, sw - ww - 12)
            w.geometry("+%d+90" % x)
        except Exception:
            pass

    def _func_running(self, tag):
        if tag in self.on_state:
            return bool(self.on_state[tag])
        if tag.startswith("macro"):
            m = self._macro(self._macro_id_of(tag))
            return bool(m and m["running"])
        if tag.startswith("script"):
            s = self._script(self._script_id_of(tag))
            return bool(s and s["running"])
        return False

    def _refresh_status_panel(self):
        try:
            holder = self._status_holder
            for w in holder.winfo_children():
                w.destroy()
            self._status_labels = []
            self._status_lbls = {}
            style = "彩色"
            fcolor = None
            try:
                style = self.var_fx_status_style.get()
            except Exception:
                pass
            if style == "固定色":
                try:
                    fcolor = self.var_fx_status_color.get()
                except Exception:
                    fcolor = "#00ff88"
            elif style == "灰白":
                fcolor = "#8a8a8a"
            else:
                fcolor = None  # 彩色/蓝紫/青蓝/橙红/绿青 走流动动画
            _sz = 36
            try:
                _sz = max(20, min(60, int(float(self.var_fx_status_size.get()))))
            except Exception:
                pass
            _sz_row = max(18, _sz - 3)
            tk.Label(holder, text="功能状态", font=("Microsoft YaHei", _sz, "bold"),
                     bg=STATUS_BG, fg="#ffd700").pack(anchor="e", padx=2, pady=(0, 2))
            shown = 0
            _seen_tags = set()
            for tag in self.home_order + self._macro_tags() + self._script_tags():
                if tag in _seen_tags:
                    continue
                _seen_tags.add(tag)
                if not self.hotkeys.get(tag):
                    continue
                name = self._tag_display_name(tag)
                st = self._func_running(tag)
                row = tk.Frame(holder, bg=STATUS_BG); row.pack(anchor="e")
                lbl = tk.Label(row, text="%s %s" % (name, "启动" if st else "关闭"),
                               font=("Microsoft YaHei", _sz_row), bg=STATUS_BG,
                               fg=(fcolor or "#00ff9c") if st else (fcolor or "#c8c8c8"))
                lbl.pack(side="left", padx=2)
                self._status_labels.append(lbl)
                self._status_lbls[tag] = lbl
                shown += 1
            if getattr(self, "var_aim_on", None) is not None:
                if self.var_aim_on.get():
                    aim_st = bool(getattr(self, "_aim_toggle_on", False))
                    row = tk.Frame(holder, bg=STATUS_BG)
                    row.pack(anchor="e")
                    lbl = tk.Label(row, text="瞄准辅助 %s" % ("启动" if aim_st else "关闭"),
                                   font=("Microsoft YaHei", _sz_row), bg=STATUS_BG,
                                   fg=(fcolor or "#00ff9c") if aim_st else (fcolor or "#c8c8c8"))
                    lbl.pack(side="left", padx=2)
                    self._status_labels.append(lbl)
                    self._status_lbls["aim"] = lbl
                    shown += 1
            if shown == 0:
                tk.Label(holder, text="（未绑定快捷键）", font=("Microsoft YaHei", _sz_row),
                         bg=STATUS_BG, fg="#c8c8c8").pack(anchor="e", padx=2)
            self._fix_status_pos()
            if style not in ("灰白", "固定色") and not getattr(self, "_status_anim_on", False):
                self._status_anim_on = True
                self.root.after(250, lambda: self._status_panel_anim(0))
        except Exception:
            pass

    def _touch_status_panel(self, tag):
        """增量更新右上角状态面板单行（只改文字/颜色，不重建，避免开关瞬间卡顿闪黑）。"""
        try:
            lbl = getattr(self, "_status_lbls", {}).get(tag)
            if lbl is None:
                return
            name = self._tag_display_name(tag)
            st = self._func_running(tag)
            fcolor = None
            try:
                if self.var_fx_status_style.get() == "固定色":
                    fcolor = self.var_fx_status_color.get()
                elif self.var_fx_status_style.get() == "灰白":
                    fcolor = "#8a8a8a"
            except Exception:
                pass
            lbl.config(text="%s %s" % (name, "启动" if st else "关闭"),
                       fg=(fcolor or "#00ff9c") if st else (fcolor or "#c8c8c8"))
        except Exception:
            pass

    def _status_panel_anim(self, frame):
        try:
            labels = getattr(self, "_status_labels", None)
            style = "彩色"
            try:
                style = self.var_fx_status_style.get()
            except Exception:
                pass
            if not labels or style in ("灰白", "固定色"):
                self._status_anim_on = False
                return
            _rng = {"彩色": (0.0, 1.0), "蓝紫": (0.60, 0.80), "青蓝": (0.45, 0.62),
                    "橙红": (0.93, 1.06), "绿青": (0.28, 0.55)}.get(style, (0.0, 1.0))
            lo, hi = _rng
            span = hi - lo
            import colorsys
            L = len(labels)
            for i, lbl in enumerate(labels):
                hue = (lo + ((i * (span / max(L, 1)) + frame * 5.0) % span) * 360.0) % 360.0
                r, g, b = colorsys.hsv_to_rgb(hue / 360.0, 0.85, 1.0)
                # 混合 40% 白色：所有颜色保持亮丽，不出现黑影般的暗色
                r = r + (1.0 - r) * 0.4
                g = g + (1.0 - g) * 0.4
                b = b + (1.0 - b) * 0.4
                try:
                    lbl.config(fg="#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255)))
                except Exception:
                    pass
            self.root.after(250, lambda: self._status_panel_anim(frame + 1))
        except Exception:
            self._status_anim_on = False

    # ------------------------------------------------------ 关闭流程
    def _on_close(self):
        self._closing = True
        self._fx_screen_stop = True
        for k in self.on_state:
            self.on_state[k] = False
        for m in self.macros:
            m["running"] = False
            m["stop_after_round"] = False
        self._save_cfg()
        # 不再调用监听器 stop()：其内部等待可能阻塞退出路径，进程直接结束即释放资源
        try:
            for b in ("left", "right", "middle", "x1", "x2"):
                mouse_native.mouse_release(b)
        except Exception:
            pass
        try:
            for key_name, _ in getattr(self, "rod_actions", []):
                res = resolve_action(key_name)
                if res and res[0] == "key":
                    mouse_native.key_release(res[1])
        except Exception:
            pass
        # 注意：此处不再调用 root.destroy()/update_idletasks()——
        # 原生监听线程会跨线程调用 root.after，主线程做 tk 销毁操作可能与其争锁卡死；
        # 已先释放全部模拟键，直接结束进程即可（窗口随进程消失）。
        # 通知监听线程结束进程（主线程 tk 回调内的终止调用在本环境均无效）
        mouse_native.EXIT_REQUESTED[0] = True

# ---------------------------------------------------------------- 自检
def selftest():
    assert resolve_action("左键") == ("mouse", "left")
    assert resolve_action("右键") == ("mouse", "right")
    assert resolve_action("中键") == ("mouse", "middle")
    assert resolve_action("前侧键(X1)") == ("mouse", "x1")
    assert resolve_action("后侧键(X2)") == ("mouse", "x2")
    assert resolve_action("Space") == ("key", 0x20)
    assert resolve_action("Enter") == ("key", 0x0D)
    assert resolve_action("/") == ("key", 0xBF)
    assert resolve_action("T") == ("key", 0x54)
    assert resolve_action("@") == ("char", "@")
    assert resolve_action("A") == ("key", 0x41)
    assert resolve_action("7") == ("key", 0x37)
    assert resolve_action("F5") == ("key", 0x74)
    assert resolve_action("不存在") is None
    assert mouse_native.vk_to_repr(0x41) == "k:A"
    assert mouse_native.vk_to_repr(0x37) == "k:7"
    assert mouse_native.vk_to_repr(0x70) == "k:F1"
    assert mouse_native.vk_to_repr(0x20) == "k:SPACE"
    assert mouse_native.vk_to_repr(0x0D) == "k:ENTER"
    assert hotkey_display("m:left") == "左键"
    assert hotkey_display("m:x2") == "后侧键(X2)"
    assert hotkey_display("k:SPACE") == "空格"
    assert hotkey_display("k:F9") == "F9"
    assert FUNCS["left"]["button"] == "left"
    assert FUNCS["rod"]["button"] is None
    assert FUNCS["spin"]["button"] is None
    assert FUNCS["poem"]["button"] is None
    assert POEM_SEQ == ["T", "@", "Space", "Space", "6", "4", "Enter"]
    assert POEM_SEQ_RANDOM == ["T", "@", "Space", "%%POEM%%", "Enter"]
    assert POEM_SEQ_INSULT == ["T", "@", "Space", "%%INSULT%%", "Enter"]
    assert POEM_SEQ_CUSTOM == ["T", "@", "Space", "%%CUSTOM%%", "Enter"]
    assert POEMS and all(len(x) > 0 for x in POEMS), "诗句池不能为空"
    assert INSULTS and all(len(x) > 0 for x in INSULTS), "金句池不能为空"
    assert len(CUSTOM_FALLBACK) == 2, "自定义默认文案应为两行"
    assert POEM_MODE_INSULT == "insult" and POEM_MODE_CUSTOM == "custom"
    assert mouse_native.set_clipboard_text is not None
    assert mouse_native.mouse_click is not None
    assert mouse_native.key_click is not None
    assert mouse_native.key_type_char is not None
    assert mouse_native.mouse_move is not None
    assert mouse_native.mouse_set_pos is not None
    assert mouse_native.screen_size is not None
    assert len(FUNCS) >= 6, "功能注册表不应少于六个功能"
    assert "bridge" in FUNCS, "自动搭路必须在 FUNCS 中注册"
    assert aim_detector.parse_color("#ff8800") == (255, 136, 0)
    assert aim_detector.parse_color("坏值") == (255, 0, 0)
    print("自检通过：键解析(含/) / VK映射 / 热键显示 / 七功能 / 六模式 / 原生输入模块 / 瞄准识别模块 全部正确。")
    return True


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        # 系统 DPI 感知：让 tkinter 用真实物理像素绘制，避免 Windows 在高分屏上放大
        # 导致窗口“看起来还是那么大”。声明必须在创建 Tk() 之前调用。
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            pass
        _root = tk.Tk()
        _app = App(_root)
        _app.root.deiconify()
        _app.root.lift()
        _root.mainloop()
