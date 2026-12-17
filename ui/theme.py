# -*- coding: utf-8 -*-
"""水墨主题设计 tokens —— 「纸墨 · 竹影」黑白绿三色体系的单一事实源。

色彩纪律：玄墨（黑）+ 宣纸（白）+ 黛绿（唯一强调色）。
绿色只出现在需要引导视线的地方：进度、当前步骤、主按钮、印章。
所有布局坐标与 assets/ui-panels.png 的烘焙坐标逐像素一致
（重新烘焙资产：python tools/make_assets.py）。
"""

# ---------------- 色彩 ----------------
PAPER   = "#F4F2EA"   # 宣纸底
CARD    = "#FAF9F3"   # 面板宣纸白
WASH    = "#F7F7F1"   # 看板/日志浅底
FIELD   = "#FFFFFA"   # 输入框底
INK     = "#1E211E"   # 玄墨（主文字/近竹）
INK_MID = "#586058"   # 灰墨（次级文字）
INK_LT  = "#989E94"   # 淡墨（弱化文字/发丝线）
GRN     = "#3E5F4A"   # 黛绿（唯一强调色）
GRN_D   = "#2E4A38"   # 深黛（强调文字/hover）
GRN_LT  = "#E8EEE4"   # 淡绿（当前步骤底）
ERR     = "#A63A2E"   # 错误（赭红，仅日志文字用）
ON_ACC  = "#F8FAF4"   # 强调色上的文字
BAMBOO  = "#263226"   # 近景竹矢量色

# ---------------- 字体 ----------------
FONT_CANDIDATES = ("KaiTi", "楷体", "STKaiti", "华文楷体", "Microsoft YaHei")

def pick_family(root):
    """在系统字体中挑选楷体（找不到则退回雅黑）。"""
    try:
        import tkinter.font as tkfont
        have = set(tkfont.families(root))
        for name in FONT_CANDIDATES:
            if name in have:
                return name
    except Exception:
        pass
    return FONT_CANDIDATES[-1]

def kai(family, size):
    return (family, size)

# ---------------- 间距体系（8 的倍数派生） ----------------
SPACING = (4, 8, 12, 16, 24, 32)

# ---------------- 窗口 ----------------
WIN_W, WIN_H = 1250, 760


def detect_scale():
    """屏幕缩放系数（96dpi=1.0，144dpi=1.5）。需在 DPI 感知开启后调用才准确。"""
    import sys
    if sys.platform != "win32":
        return 1.0
    try:
        import ctypes
        return max(1.0, min(MAX_SCALE, ctypes.windll.user32.GetDpiForSystem() / BASE_DPI))
    except Exception:
        return 1.0


def resample_ratio(scale):
    """2x 母版 → 目标宽度的整数重采样比。

    返回 (zoom 分子 n, subsample 分母 d, 实际缩放系数)。
    tk.PhotoImage 只支持整数 zoom/subsample，故用连分数逼近，
    实际系数以重采样结果宽度为准，布局坐标全部随实际系数换算，保证像素对齐。
    """
    from fractions import Fraction
    target = int(round(WIN_W * scale))
    frac = Fraction(target, WIN_W * 2).limit_denominator(24)
    n, d = frac.numerator, frac.denominator
    w = (WIN_W * 2 // d) * n
    return n, d, w / WIN_W
ASSET_BG        = "assets/ui-bg-base.png"      # 图层A：静态山水（1x）
ASSET_PANELS    = "assets/ui-panels.png"       # 图层B：面板与静态文字（1x，RGBA）
ASSET_BG_2X     = "assets/ui-bg-base@2x.png"   # 图层A 高清母版（2x，高缩放屏重采样用）
ASSET_PANELS_2X = "assets/ui-panels@2x.png"    # 图层B 高清母版（2x）

# ---------------- DPI ----------------
BASE_DPI = 96.0          # 设计基准 DPI（资产按 96dpi 的 1250x760 设计）
MAX_SCALE = 2.4          # 缩放系数上限保护

# ---------------- 控件布局（与烘焙资产像素对齐） ----------------
LAYOUT = {
    "entry":      (38, 182, 314, 34),     # x, y, w, h
    "combo_from": (36, 250, 155, 32),
    "combo_to":   (201, 250, 155, 32),
    "btn_load":   (36, 300, 320, 40),
    "btn_step":   (36, 352, 155, 34),
    "btn_play":   (201, 352, 155, 34),
    "scale":      (36, 402, 320, 42),
    "log":        (40, 500, 312, 222),
    "board":      (404, 158, 812, 548),   # StepCanvas 区域
    "board_title":   (430, 126),          # 动态看板标题（canvas 文字）
    "board_sub":     (1210, 131),         # 动态副题（右对齐）
    "progress":      (36, 452),           # 动态进度（canvas 文字）
}
