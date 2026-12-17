# -*- coding: utf-8 -*-
"""进位制转换步骤演示器 · 程序入口（水墨 · 竹影版，DPI 感知）。

正常运行：
    python main.py
    启动即启用 Per-Monitor DPI 感知：窗口按屏幕物理分辨率原生渲染，
    高缩放屏（125%/150%/175%）下文字与水墨背景清晰锐利，
    彻底避免 Windows 对非感知程序的位图拉伸模糊。

截图模式（自动装载示例、推进到指定状态、抓取窗口保存为 PNG，用于 README）：
    python main.py --screenshot main --out docs/screenshots
    python main.py --screenshot step --out docs/screenshots
    python main.py --screenshot done --out docs/screenshots
    截图模式强制 scale=1（1250x760），保证像素校验坐标稳定。

截图模式的可靠性设计（Windows）：
- 窗口置顶（-topmost）并强制前台，避免被浏览器等窗口遮挡；
- 用 DwmGetWindowAttribute(扩展边框) 取窗口真实矩形（含标题栏、不含阴影）；
- 抓取后按水墨配色程序化校验（宣纸亮底+墨色标题 / 淡绿当前行 / 黛绿验印），
  不达标自动重试，最多 4 次。
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # 保证从任意目录可运行

_PAPER_LUM_MIN = 165        # 宣纸底亮度下限
_INK_LUM_MAX = 130          # 墨色标题亮度上限
_GRN_LT = (232, 238, 228)   # 当前行淡绿底
_GRN = (62, 95, 74)         # 黛绿


# ---------------- Windows DPI / 截图辅助 ----------------
def enable_dpi_awareness():
    """启用 Per-Monitor DPI 感知（必须在创建 Tk 窗口之前调用，所有模式通用）。"""
    if sys.platform != "win32":
        return
    import ctypes
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)      # PROCESS_PER_MONITOR_DPI_AWARE
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def detect_scale():
    """返回屏幕缩放系数（96dpi=1.0，144dpi=1.5）。DPI 感知开启后才准确。"""
    if sys.platform != "win32":
        return 1.0
    try:
        import ctypes
        return max(1.0, ctypes.windll.user32.GetDpiForSystem() / 96.0)
    except Exception:
        return 1.0


def _win_window_rect(root):
    """返回窗口可见边界的屏幕矩形 (left, top, right, bottom)，物理像素。"""
    import ctypes
    from ctypes import wintypes
    hwnd = ctypes.windll.user32.GetParent(root.winfo_id())  # 由客户区 HWND 取顶层窗口
    rect = wintypes.RECT()
    DWMWA_EXTENDED_FRAME_BOUNDS = 9
    res = ctypes.windll.dwmapi.DwmGetWindowAttribute(
        wintypes.HWND(hwnd), wintypes.DWORD(DWMWA_EXTENDED_FRAME_BOUNDS),
        ctypes.byref(rect), ctypes.sizeof(rect))
    if res != 0:                                            # DWM 失败则退回 GetWindowRect
        ctypes.windll.user32.GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(rect))
    return rect.left, rect.top, rect.right, rect.bottom


def _verify_capture(img, scenario, design_h=760):
    """按水墨配色程序化校验截图内容，返回 (整体通过, 顶栏通过)。

    截取图含窗口标题栏，内容区 = 底部 design_h 行，按内容偏移换算探测坐标。
    """
    px = img.convert("RGB")
    w, h = px.size
    p = px.load()
    off = max(0, h - design_h)          # 内容区顶部偏移（标题栏高度）
    design_w = w - (w % 8 if False else 0)
    cx = 0

    def lum(q):
        return (q[0] + q[1] + q[2]) / 3

    def near(x, y, t, tol=28):
        q = p[x, y]
        return abs(q[0] - t[0]) <= tol and abs(q[1] - t[1]) <= tol and abs(q[2] - t[2]) <= tol

    # 顶栏：宣纸亮底 + 墨色标题字
    bright = sum(1 for x in range(0, w, 6) for y in range(off + 4, off + 92, 4)
                 if lum(p[x, y]) > _PAPER_LUM_MIN)
    total = max(1, (w // 6) * (88 // 4))
    dark = sum(1 for x in range(24, min(w, 280), 2) for y in range(off + 16, off + 56, 2)
               if lum(p[x, y]) < _INK_LUM_MAX)
    header_ok = (bright / total > 0.72) and dark > 30
    if scenario == "main":
        return header_ok, header_ok
    if scenario == "step":
        cur = sum(1 for x in range(int(w * 0.34), int(w * 0.96), 4)
                  for y in range(off + 170, off + 640, 4) if near(x, y, _GRN_LT, 24))
        return header_ok and cur > 220, header_ok
    seal = sum(1 for x in range(int(w * 0.34), w, 3) for y in range(off + 540, off + 745, 3)
               if near(x, y, _GRN, 45))
    return header_ok and seal > 50, header_ok


def run_screenshot(app, scenario, outdir):
    """截图模式：默认示例 25（十进制）→ 二进制，推进到指定状态后抓取窗口。"""
    app.on_load()
    if scenario == "step":                      # 演示中：前进一步并高亮
        app.playback.step()
    elif scenario == "done":                    # 播放到结果卡出现
        while not app.playback.step():
            pass
    root = app.root
    root.deiconify()
    root.attributes("-topmost", True)           # 置顶，避免被浏览器等窗口遮挡
    root.lift()
    root.focus_force()
    root.update_idletasks()
    root.update()

    state = {"tries": 0, "saved": None}

    def attempt():
        state["tries"] += 1
        from PIL import ImageGrab               # 仅截图模式需要 Pillow
        box = _win_window_rect(root)
        img = ImageGrab.grab(box)
        design_h = int(round(760 * app.scale))
        ok, header_ok = _verify_capture(img, scenario, design_h)
        if ok or state["tries"] >= 4:
            os.makedirs(outdir, exist_ok=True)
            path = os.path.abspath(os.path.join(outdir, scenario + ".png"))
            img.save(path)
            print("saved: {} | verified={} header={} tries={} box={}".format(
                path, ok, header_ok, state["tries"], box))
            state["saved"] = (path, ok)
            root.after(200, root.destroy)
        else:
            root.lift()                          # 再抢一次前台重试
            root.focus_force()
            root.after(800, attempt)

    root.after(1500, attempt)                    # 等字体、布局与竹影动画稳定
    root.mainloop()
    if not state["saved"]:
        raise SystemExit("screenshot failed: " + scenario)
    if not state["saved"][1]:
        raise SystemExit("screenshot verify failed after retries: " + scenario)


def main():
    parser = argparse.ArgumentParser(description="进位制转换步骤演示器（水墨 · 竹影）")
    parser.add_argument("--screenshot", choices=["main", "step", "done"],
                        help="截图模式：装载示例并抓取窗口后自动退出")
    parser.add_argument("--out", default=os.path.join("docs", "screenshots"),
                        help="截图输出目录（默认 docs/screenshots）")
    args = parser.parse_args()

    enable_dpi_awareness()                       # 必须在创建窗口前（所有模式）
    from ui.main_window import MainWindow
    app = MainWindow(force_scale=1.0 if args.screenshot else None)
    if args.screenshot:
        run_screenshot(app, args.screenshot, args.out)
    else:
        app.run()


if __name__ == "__main__":
    main()
