# -*- coding: utf-8 -*-
"""竹影动画层：近景竹（矢量绘制）+ 竹叶摇曳 + 步进阵风 + 前景飘叶。

层级：贴在主舞台 Canvas 上，位于静态山水底图（图层A）之上、
半透明面板（图层B）之下；飘叶单独 tag_raise 到面板之上。

性能策略：
- 竹叶为 4 点多边形，每帧仅 itemcoords 更新顶点（约 14fps），不删除重建；
- 窗口失焦自动暂停（<FocusOut>/<FocusIn>）；
- ENABLE_BAMBOO = False 一键降级为静态近景竹（课堂投影保流畅）。

波形全部为纯函数（leaf_sway / gust_amp / drift_pos），可脱离 GUI 单测。
"""

import math
import random
import time

ENABLE_BAMBOO = True
TICK_MS = 70                 # ~14 fps
BAMBOO = "#263226"           # 近景竹墨绿（与 theme.BAMBOO 一致）
GUST_SPEED = 1050.0          # 阵风前沿速度 px/s
GUST_WIDTH = 140.0           # 阵风波包宽度 px
GUST_LIFE = 1.9              # 阵风存活秒数
BREATH_LIFE = 1.8            # 结果"呼吸"秒数


# ---------------- 纯函数（可单测） ----------------
def leaf_sway(t, phase, gust=0.0, amp_scale=1.0, base_amp=0.10):
    """竹叶瞬时摆角（弧度）：基础正弦微摆 + 阵风包络放大 + 呼吸倍率。"""
    return (base_amp * amp_scale + gust * 0.45) * math.sin(t * 1.7 + phase)


def gust_amp(x, gust_x, width=GUST_WIDTH):
    """阵风高斯波包：波前经过 x 处摆幅最大(=1)，随距离衰减；无阵风返回 0。"""
    if gust_x is None:
        return 0.0
    return math.exp(-((x - gust_x) / width) ** 2)


def drift_pos(t, seed, w=1250, h=760):
    """前景飘叶位置：横向匀速掠过 + 纵向正弦起伏，出界循环；返回 (x, y, 姿态角)。"""
    rnd = random.Random(seed)
    speed = rnd.uniform(26, 52)
    y0 = rnd.uniform(60, h - 90)
    amp = rnd.uniform(14, 34)
    freq = rnd.uniform(0.5, 1.1)
    phase = rnd.uniform(0, 6.28)
    x = (rnd.uniform(0, w) + speed * t) % (w + 160) - 80
    y = y0 + amp * math.sin(freq * t + phase)
    rot = 0.9 + 0.5 * math.sin(freq * 0.8 * t + phase)
    return x, y, rot


def leaf_points(px, py, theta, length, width, curl=0.0):
    """竹叶 4 点多边形顶点（扁平列表，供 create_polygon/itemcoords）。"""
    dx, dy = math.cos(theta), math.sin(theta)
    nx, ny = -dy, dx
    tip = (px + length * dx + curl * nx * 0.55, py + length * dy + curl * ny * 0.55)
    m1 = (px + length * 0.42 * dx + width * nx, py + length * 0.42 * dy + width * ny)
    m2 = (px + length * 0.42 * dx - width * nx, py + length * 0.42 * dy - width * ny)
    return [px, py, m1[0], m1[1], tip[0], tip[1], m2[0], m2[1]]


# ---------------- 动画层 ----------------
class BambooLayer:
    """在主舞台 Canvas 上绘制并驱动近景竹。

    近景竹几何与效果图 v4 一致：左缘两竿 + 右缘一竿 + 左上横枝，
    竿体静态、叶簇摆动、5 片飘叶循环掠过。
    """

    # (竿基x, 竿宽, 叶簇规模)
    STALKS = ((-12, 12, 11), (52, 9, 9), (1240, 12, 11))
    DRIFT_SEEDS = (101, 202, 303, 404, 505)

    def __init__(self, canvas, width=1250, height=760, focus_widget=None):
        self.cv = canvas
        self.w, self.h = width, height
        self.enabled = ENABLE_BAMBOO
        self._t0 = time.monotonic()
        self._job = None
        self.running = False
        self._gust_t0 = None
        self._breath_t0 = None
        self._leaves = []      # (item_id, ax, ay, base_theta, L, width, phase)
        self._drift = []       # (item_id, seed)
        self._build()
        # 焦点绑到应用级（根窗口）：只有整个程序失焦才暂停，点输入框不打断动画
        fw = focus_widget or canvas
        fw.bind("<FocusOut>", lambda e: self.pause())
        fw.bind("<FocusIn>", lambda e: self.resume())

    # ---------- 构建 ----------
    def _stalk_points(self, bx, ytop, ybot, sway=12):
        segs = 7
        pts = []
        for i in range(segs + 1):
            t = i / segs
            pts.append((bx + math.sin(t * 2.2 + bx) * sway * t + sway * 0.8 * t * t,
                        ytop + (ybot - ytop) * t))
        return pts

    def _add_cluster(self, px, py, n, wind, lmin, lmax, rnd):
        for k in range(n):
            spread = (k - (n - 1) / 2) * 0.34 + rnd.uniform(-0.12, 0.12)
            theta = wind + spread + rnd.uniform(-0.1, 0.1)
            L = rnd.uniform(lmin, lmax)
            wd = rnd.uniform(2.4, 4.2)
            phase = rnd.uniform(0, 6.28)
            iid = self.cv.create_polygon(*leaf_points(px, py, theta, L, wd),
                                         fill=BAMBOO, outline="", tags=("bamboo_leaf",))
            self._leaves.append((iid, px, py, theta, L, wd, phase))

    def _build(self):
        rnd = random.Random(4242)
        wind = 0.78
        # 三竿近景竹（竿体+竹节静态，节上枝挂叶簇）
        for bx, width, leaf_n in self.STALKS:
            pts = self._stalk_points(bx, -40, self.h + 40)
            for i in range(len(pts) - 1):
                self.cv.create_line(*pts[i], *pts[i + 1], fill=BAMBOO,
                                    width=max(2, int(width * (1 - i * 0.05))), tags=("bamboo_static",))
                nx, ny = pts[i + 1]
                self.cv.create_line(nx - width * 0.7, ny, nx + width * 0.7, ny,
                                    fill=BAMBOO, width=2, tags=("bamboo_static",))
                if i % 2 == 0 and i > 0:
                    side = 1 if (i + int(abs(bx))) % 2 == 0 else -1
                    ex, ey = nx + side * 30, ny - 12
                    self.cv.create_line(nx, ny, ex, ey, fill=BAMBOO, width=1, tags=("bamboo_static",))
                    self._add_cluster(ex, ey, max(3, leaf_n // 3), wind + (0.2 if side > 0 else 0.45),
                                      15, 40, rnd)
            self._add_cluster(pts[1][0], pts[1][1], leaf_n, wind, 16, 46, rnd)
            self._add_cluster(pts[0][0] + 4, pts[0][1] + 14, max(4, leaf_n // 2), wind + 0.15, 14, 36, rnd)
        # 左上横枝
        self.cv.create_line(0, 26, 150, 66, fill=BAMBOO, width=3, tags=("bamboo_static",))
        self.cv.create_line(150, 66, 238, 52, fill=BAMBOO, width=2, tags=("bamboo_static",))
        self._add_cluster(238, 52, 7, wind, 16, 46, rnd)
        # 前景飘叶（面板之上）
        for seed in self.DRIFT_SEEDS:
            x, y, rot = drift_pos(0, seed, self.w, self.h)
            iid = self.cv.create_polygon(*leaf_points(x, y, rot + 0.8, 26, 3.2, 6),
                                         fill=BAMBOO, outline="", tags=("drift_leaf",))
            self._drift.append((iid, seed))

    def raise_drift_above(self, item_id):
        """把飘叶提到面板图层之上（主窗口创建面板图像后调用）。"""
        for iid, _ in self._drift:
            self.cv.tag_raise(iid, item_id)

    # ---------- 交互事件 ----------
    def trigger_gust(self):
        """单步/播放推进一步时：一道阵风自左向右扫过竹林。"""
        if self.enabled:
            self._gust_t0 = time.monotonic()

    def trigger_breath(self):
        """结果出现时：整帘竹叶一次深呼吸式缓摆。"""
        if self.enabled:
            self._breath_t0 = time.monotonic()

    # ---------- 循环 ----------
    def start(self):
        if not self.enabled:
            return
        self.running = True
        self._tick()

    def pause(self):
        self.running = False
        if self._job is not None:
            try:
                self.cv.after_cancel(self._job)
            except Exception:
                pass
            self._job = None

    def resume(self):
        if self.enabled and not self.running:
            self.running = True
            self._tick()

    def _tick(self):
        if not self.running:
            return
        now = time.monotonic()
        t = now - self._t0
        gust_x = None
        if self._gust_t0 is not None:
            gt = now - self._gust_t0
            if gt > GUST_LIFE:
                self._gust_t0 = None
            else:
                gust_x = -150 + GUST_SPEED * gt
        amp_scale = 1.0
        if self._breath_t0 is not None:
            bt = now - self._breath_t0
            if bt > BREATH_LIFE:
                self._breath_t0 = None
            else:
                amp_scale = 1.0 + 1.4 * math.exp(-((bt - 0.55) ** 2) / 0.22)
        # 摇曳的竹叶
        for iid, ax, ay, base_theta, L, wd, phase in self._leaves:
            g = gust_amp(ax, gust_x)
            sway = leaf_sway(t, phase, g, amp_scale)
            theta = base_theta + sway * 0.7
            curl = 5.0 + sway * 16.0
            self.cv.itemconfigure(iid, state="normal")
            self.cv.coords(iid, *leaf_points(ax, ay, theta, L, wd, curl))
        # 飘叶
        for iid, seed in self._drift:
            x, y, rot = drift_pos(t, seed, self.w, self.h)
            self.cv.coords(iid, *leaf_points(x, y, rot + 0.8, 26, 3.2, 6))
        self._job = self.cv.after(TICK_MS, self._tick)
