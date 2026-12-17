# -*- coding: utf-8 -*-
"""主窗口 · 水墨版「纸墨 · 竹影」（DPI 感知，高缩放屏原生锐利渲染）。

架构：全屏舞台 Canvas 分层合成，控件 place() 绝对定位（与烘焙资产像素对齐）：
  1. 图层A assets/ui-bg-base[@2x].png   静态山水（宣纸/四重远山/雾/月/远中竹/风痕）
  2. BambooLayer                        近景竹矢量动画（叶摆/阵风/飘叶/呼吸）
  3. 图层B assets/ui-panels[@2x].png    半透明宣纸面板 + Header + 全部静态文字（RGBA）
  4. 动态 canvas 文字                    看板标题/副题/进度（透明底）
  5. place() 控件                       输入框/下拉/按钮/滑杆/日志/步骤看板

DPI 策略：进程以 Per-Monitor 感知启动（main.py），本模块读取系统缩放系数：
  - scale ≤ 1.05：直接用 1x 资产，窗口 1250x760；
  - scale > 1.05：用 2x 高清母版按整数比 (zoom/subsample) 重采样到目标宽度，
    窗口尺寸 = 重采样后资产实际尺寸，全部布局坐标 × 实际系数，
    字体用负值像素字号 × 系数 —— 文字与矢量图元按物理分辨率渲染，无位图拉伸模糊。
截图模式传 force_scale=1.0，回到确定性 1250x760。
"""

import os
import tkinter as tk
from tkinter import ttk, messagebox

from core.converter import (SUPPORTED_BASES, BASE_NAMES, ConversionError,
                            convert_with_steps)
from ui import theme as T
from ui.bamboo import BambooLayer
from ui.playback import Playback
from ui.step_canvas import StepCanvas

BASE_LABELS = ["{} ({})".format(b, BASE_NAMES[b]) for b in SUPPORTED_BASES]
MODE_NAMES = {"same": "同制直示", "divide": "除基取余",
              "expand": "按权展开", "both": "两阶段 · 先展开后取余"}
GHOST_BG = "#F1F0E8"      # 幽灵按钮底（近似面板混合色）
GHOST_ACT = "#E4E3D8"


def _asset_path(rel):
    """资产绝对路径（与运行时工作目录无关）。"""
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(root_dir, rel.replace("/", os.sep))


class MainWindow:
    def __init__(self, root=None, force_scale=None):
        self.root = root or tk.Tk()
        self.root.title("进位制转换步骤演示器 — 水墨 · 竹影")
        self.root.configure(bg=T.PAPER)
        self.root.resizable(False, False)

        # ---- 缩放系数与资产选择 ----
        self.scale = float(force_scale) if force_scale else T.detect_scale()
        if self.scale > 1.05:
            n, d, self.scale = T.resample_ratio(self.scale)
            bg_rel, panels_rel = T.ASSET_BG_2X, T.ASSET_PANELS_2X
        else:
            n, d = 1, 1
            self.scale = 1.0
            bg_rel, panels_rel = T.ASSET_BG, T.ASSET_PANELS
        # tk scaling = 物理像素/点（ttk 内部与对话框用）
        self.root.tk.call("tk", "scaling", self.scale * T.BASE_DPI / 72.0)

        # ---- 舞台与分层资产 ----
        self._bg_raw = tk.PhotoImage(file=_asset_path(bg_rel))
        self._bg = self._resample(self._bg_raw, n, d)
        self._panels_raw = tk.PhotoImage(file=_asset_path(panels_rel))
        self._panels = self._resample(self._panels_raw, n, d)
        self.win_w, self.win_h = self._bg.width(), self._bg.height()   # 资产实际尺寸即窗口尺寸
        self.scale = self.win_w / float(T.WIN_W)                        # 以资产为准的实际系数

        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        self.root.geometry("{}x{}+{}+{}".format(
            self.win_w, self.win_h,
            max(0, (sw - self.win_w) // 2), max(0, (sh - self.win_h) // 2)))

        self.family = T.pick_family(self.root)
        self.plan = None

        self.stage = tk.Canvas(self.root, width=self.win_w, height=self.win_h,
                               bg=T.PAPER, highlightthickness=0, bd=0)
        self.stage.pack(fill="both", expand=True)
        self.stage.create_image(0, 0, image=self._bg, anchor="nw")
        self.bamboo = BambooLayer(self.stage, scale=self.scale, focus_widget=self.root)
        panels_item = self.stage.create_image(0, 0, image=self._panels, anchor="nw")
        self.bamboo.raise_drift_above(panels_item)     # 飘叶掠过面板之上

        self._setup_styles()
        self._build_widgets()
        self._wire()
        self.bamboo.start()

    # ---------------- 基础工具 ----------------
    @staticmethod
    def _resample(img, n, d):
        """tk.PhotoImage 整数比重采样：先 subsample 缩小再 zoom 放大（内存友好）。"""
        if d != 1:
            img = img.subsample(d, d)
        if n != 1:
            img = img.zoom(n, n)
        return img

    def _sx(self, v):
        return int(round(v * self.scale))

    def _f(self, px):
        """设计像素字号 → 当前缩放的 Tk 像素字体（负值=像素，渲染锐利）。"""
        return (self.family, -max(9, self._sx(px)))

    def _box(self, key):
        x, y, w, h = T.LAYOUT[key]
        return self._sx(x), self._sx(y), self._sx(w), self._sx(h)

    # ---------------- 构建 ----------------
    def _setup_styles(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Ink.TCombobox", fieldbackground=T.FIELD, background=T.CARD,
                        arrowcolor=T.INK_MID, bordercolor=T.INK_LT, lightcolor=T.FIELD,
                        darkcolor=T.FIELD, foreground=T.INK,
                        padding=max(1, self._sx(3)), font=self._f(13))
        style.map("Ink.TCombobox",
                  fieldbackground=[("readonly", T.FIELD)],
                  foreground=[("readonly", T.INK)],
                  arrowcolor=[("active", T.GRN), ("pressed", T.GRN)])
        style.configure("Vertical.TScrollbar", background=T.INK_LT, troughcolor=T.WASH,
                        bordercolor=T.WASH, arrowcolor=T.INK_MID)

    def _ghost_button(self, key, text, command, state="normal"):
        x, y, w, h = self._box(key)
        btn = tk.Button(self.stage, text=text, font=self._f(13), bg=GHOST_BG, fg=T.INK,
                        activebackground=GHOST_ACT, activeforeground=T.INK,
                        relief="flat", bd=0, highlightthickness=1,
                        highlightbackground=T.INK_MID, highlightcolor=T.INK_MID,
                        cursor="hand2", state=state, command=command,
                        disabledforeground=T.INK_LT)
        btn.place(x=x, y=y, width=w, height=h)
        return btn

    def _build_widgets(self):
        s = self.stage
        # 输入框
        x, y, w, h = self._box("entry")
        self.var_num = tk.StringVar(value="25")
        self.ent_num = tk.Entry(s, textvariable=self.var_num, font=self._f(19),
                                relief="flat", bd=0, bg=T.FIELD, fg=T.INK,
                                insertbackground=T.INK, highlightthickness=1,
                                highlightbackground=T.FIELD, highlightcolor=T.GRN)
        self.ent_num.place(x=x, y=y, width=w, height=h)
        # 进制下拉
        self.var_from = tk.StringVar(value=BASE_LABELS[2])
        self.var_to = tk.StringVar(value=BASE_LABELS[0])
        self.cb_from = ttk.Combobox(s, textvariable=self.var_from, values=BASE_LABELS,
                                    state="readonly", style="Ink.TCombobox")
        self.cb_to = ttk.Combobox(s, textvariable=self.var_to, values=BASE_LABELS,
                                  state="readonly", style="Ink.TCombobox")
        x, y, w, h = self._box("combo_from"); self.cb_from.place(x=x, y=y, width=w, height=h)
        x, y, w, h = self._box("combo_to");   self.cb_to.place(x=x, y=y, width=w, height=h)
        # 主按钮
        x, y, w, h = self._box("btn_load")
        self.btn_load = tk.Button(s, text="载 入 / 重 置", font=self._f(15), bg=T.GRN,
                                  fg=T.ON_ACC, activebackground=T.GRN_D,
                                  activeforeground=T.ON_ACC, relief="flat", bd=0,
                                  cursor="hand2", command=self.on_load)
        self.btn_load.place(x=x, y=y, width=w, height=h)
        # 幽灵次按钮
        self.btn_step = self._ghost_button("btn_step", "单步 ▶❙", self.on_step, "disabled")
        self.btn_play = self._ghost_button("btn_play", "自动播放 ▶", self.on_play_toggle, "disabled")
        # 速度滑杆
        x, y, w, h = self._box("scale")
        self.var_delay = tk.IntVar(value=800)
        self.scale_w = tk.Scale(s, from_=2000, to=100, orient="horizontal",
                                variable=self.var_delay, showvalue=True, bg=GHOST_BG,
                                troughcolor="#DFE0D4", highlightthickness=0, bd=0,
                                font=self._f(9), fg=T.INK_MID, activebackground=T.GRN,
                                sliderrelief="flat", length=w,
                                command=self._on_speed)
        self.scale_w.place(x=x, y=y, width=w, height=h)
        # 日志
        x, y, w, h = self._box("log")
        self.txt_log = tk.Text(s, state="disabled", bg="#F5F6EE", fg=T.INK, relief="flat",
                               bd=0, font=self._f(11), insertbackground=T.INK,
                               highlightthickness=0, padx=self._sx(8), pady=self._sx(6),
                               wrap="word", spacing1=self._sx(2), spacing3=self._sx(4))
        self.txt_log.place(x=x, y=y, width=w, height=h)
        for tag, color in (("info", T.INK_LT), ("step", T.INK), ("result", T.GRN_D),
                           ("error", T.ERR), ("load", T.GRN)):
            self.txt_log.tag_configure(tag, foreground=color)
        # 步骤看板
        x, y, w, h = self._box("board")
        inner = tk.Frame(s, bg=T.WASH)
        self.canvas = StepCanvas(inner, self._f(14), self._f(15), self._f(11),
                                 self._f(30), self.family, scale=self.scale)
        vsb = ttk.Scrollbar(inner, orient="vertical", command=self.canvas.yview,
                            style="Vertical.TScrollbar")
        self.canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        inner.place(x=x, y=y, width=w, height=h)
        # 动态 canvas 文字
        tx, ty = T.LAYOUT["board_title"]
        self.item_board_title = s.create_text(self._sx(tx), self._sx(ty), anchor="nw",
                                              text="", font=self._f(15), fill=T.INK)
        tx, ty = T.LAYOUT["board_sub"]
        self.item_board_sub = s.create_text(self._sx(tx), self._sx(ty), anchor="ne",
                                            text="", font=self._f(12), fill=T.INK_LT)
        tx, ty = T.LAYOUT["progress"]
        self.item_progress = s.create_text(self._sx(tx), self._sx(ty), anchor="nw",
                                           text="进度：未载入", font=self._f(12), fill=T.INK_MID)

    def _wire(self):
        self.playback = Playback(self.canvas, self.root, self.log,
                                 self._on_progress, self._on_finish)
        self.ent_num.bind("<Return>", lambda _e: self.on_load())
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.canvas.show_hint()
        self.log("程序就绪。输入数字并选择进制后点击「载入 / 重置」。", "info")
        self.log("提示：输入框内按回车可快速载入；示例 25(10)→(2)、FF(16)→(2)。", "info")

    # ---------------- 事件处理 ----------------
    def log(self, text, tag="step"):
        self.txt_log.configure(state="normal")
        self.txt_log.insert("end", text + "\n", tag)
        self.txt_log.see("end")
        self.txt_log.configure(state="disabled")

    def _on_speed(self, value):
        self.playback.set_delay(value)

    def _on_progress(self, cursor, total):
        if cursor < 0:
            txt, col = "进度：共 {} 步，未开始".format(total), T.INK_MID
        elif cursor >= total - 1:
            txt, col = "进度：已完成（共 {} 步）".format(total), T.GRN_D
        else:
            txt, col = "进度：第 {} / {} 步".format(cursor + 1, total), T.GRN
        self.stage.itemconfigure(self.item_progress, text=txt, fill=col)
        if cursor >= 0:
            if cursor >= total - 1:
                self.bamboo.trigger_breath()      # 结果出现：竹叶深呼吸
            else:
                self.bamboo.trigger_gust()        # 每推进一步：一阵风扫过

    def _on_finish(self):
        self.btn_play.config(text="重新播放 ▶")

    def on_load(self):
        self.playback.stop()
        self.btn_play.config(text="自动播放 ▶")
        fb = SUPPORTED_BASES[BASE_LABELS.index(self.var_from.get())]
        tb = SUPPORTED_BASES[BASE_LABELS.index(self.var_to.get())]
        try:
            plan = convert_with_steps(self.var_num.get(), fb, tb)
        except ConversionError as exc:
            messagebox.showerror("输入有误", str(exc))
            self.log("[错误] {}".format(exc), "error")
            return
        self.plan = plan
        self.stage.itemconfigure(
            self.item_board_title,
            text="{} · {} → {}".format(MODE_NAMES[plan["mode"]],
                                       BASE_NAMES[fb], BASE_NAMES[tb]))
        self.stage.itemconfigure(
            self.item_board_sub,
            text="{}({}) → ({})".format(plan["input_text"], fb, tb))
        self.canvas.set_plan(plan)
        self.playback.load(plan)
        self.btn_step.config(state="normal")
        self.btn_play.config(state="normal")
        self.log("[载入] {}（{} 进制）→ {} 进制｜方法：{}｜共 {} 步".format(
            plan["input_text"], fb, tb, MODE_NAMES[plan["mode"]],
            len(self.playback.frames)), "load")

    def on_step(self):
        self.playback.pause()
        self.btn_play.config(text="继续播放 ▶" if not self.playback.finished else "重新播放 ▶")
        self.playback.step()

    def on_play_toggle(self):
        if self.playback.playing:
            self.playback.pause()
            self.btn_play.config(text="继续播放 ▶")
            return
        if self.playback.finished:
            self.on_load()
        self.playback.play()
        if self.playback.playing:
            self.btn_play.config(text="暂停 ⏸")

    def _on_close(self):
        self.playback.stop()
        self.bamboo.pause()
        self.root.destroy()

    def run(self):
        self.root.mainloop()
