# -*- coding: utf-8 -*-
"""主窗口 · 水墨版「纸墨 · 竹影」。

架构：全屏舞台 Canvas 分层合成，控件 place() 绝对定位（与烘焙资产像素对齐）：
  1. 图层A assets/ui-bg-base.png   静态山水（宣纸/四重远山/雾/月/远中竹/风痕）
  2. BambooLayer                   近景竹矢量动画（叶摆/阵风/飘叶/呼吸）
  3. 图层B assets/ui-panels.png    半透明宣纸面板 + Header + 全部静态文字（RGBA）
  4. 动态 canvas 文字               看板标题/副题/进度（透明底）
  5. place() 控件                  输入框/下拉/按钮/滑杆/日志/步骤看板

窗口固定 1250x760（与烘焙资产 1:1）；DPI 缩放由系统位图拉伸整体处理，
截图模式下 main.py 会强制 tk scaling=96/72 保证像素对齐。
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
    def __init__(self, root=None, force_scaling=None):
        self.root = root or tk.Tk()
        self.root.title("进位制转换步骤演示器 — 水墨 · 竹影")
        self.root.configure(bg=T.PAPER)
        self.root.resizable(False, False)
        if force_scaling:
            self.root.tk.call("tk", "scaling", force_scaling)
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        self.root.geometry("{}x{}+{}+{}".format(
            T.WIN_W, T.WIN_H, max(0, (sw - T.WIN_W) // 2), max(0, (sh - T.WIN_H) // 2)))

        self.family = T.pick_family(self.root)
        self.plan = None

        # ---- 舞台分层 ----
        self.stage = tk.Canvas(self.root, width=T.WIN_W, height=T.WIN_H,
                               bg=T.PAPER, highlightthickness=0, bd=0)
        self.stage.pack(fill="both", expand=True)
        self._bg = tk.PhotoImage(file=_asset_path(T.ASSET_BG))
        self.stage.create_image(0, 0, image=self._bg, anchor="nw")
        self.bamboo = BambooLayer(self.stage, T.WIN_W, T.WIN_H, focus_widget=self.root)
        self._panels = tk.PhotoImage(file=_asset_path(T.ASSET_PANELS))
        panels_item = self.stage.create_image(0, 0, image=self._panels, anchor="nw")
        self.bamboo.raise_drift_above(panels_item)     # 飘叶掠过面板之上

        self._setup_styles()
        self._build_widgets()
        self._wire()

    # ---------------- 构建 ----------------
    def _f(self, size):
        return T.kai(self.family, size)

    def _setup_styles(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Ink.TCombobox", fieldbackground=T.FIELD, background=T.CARD,
                        arrowcolor=T.INK_MID, bordercolor=T.INK_LT, lightcolor=T.FIELD,
                        darkcolor=T.FIELD, foreground=T.INK, padding=3, font=self._f(12))
        style.map("Ink.TCombobox",
                  fieldbackground=[("readonly", T.FIELD)],
                  foreground=[("readonly", T.INK)],
                  arrowcolor=[("active", T.GRN), ("pressed", T.GRN)])
        style.configure("Vertical.TScrollbar", background=T.INK_LT, troughcolor=T.WASH,
                        bordercolor=T.WASH, arrowcolor=T.INK_MID)

    def _ghost_button(self, box, text, command, state="normal"):
        x, y, w, h = box
        btn = tk.Button(self.stage, text=text, font=self._f(12), bg=GHOST_BG, fg=T.INK,
                        activebackground=GHOST_ACT, activeforeground=T.INK,
                        relief="flat", bd=0, highlightthickness=1,
                        highlightbackground=T.INK_MID, highlightcolor=T.INK_MID,
                        cursor="hand2", state=state, command=command,
                        disabledforeground=T.INK_LT)
        btn.place(x=x, y=y, width=w, height=h)
        return btn

    def _build_widgets(self):
        L = T.LAYOUT
        s = self.stage
        # 输入框（烘焙框内嵌）
        x, y, w, h = L["entry"]
        self.var_num = tk.StringVar(value="25")
        self.ent_num = tk.Entry(s, textvariable=self.var_num, font=self._f(18),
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
        x, y, w, h = L["combo_from"]; self.cb_from.place(x=x, y=y, width=w, height=h)
        x, y, w, h = L["combo_to"];   self.cb_to.place(x=x, y=y, width=w, height=h)
        # 主按钮（黛绿）
        x, y, w, h = L["btn_load"]
        self.btn_load = tk.Button(s, text="载 入 / 重 置", font=self._f(14), bg=T.GRN,
                                  fg=T.ON_ACC, activebackground=T.GRN_D,
                                  activeforeground=T.ON_ACC, relief="flat", bd=0,
                                  cursor="hand2", command=self.on_load)
        self.btn_load.place(x=x, y=y, width=w, height=h)
        # 幽灵次按钮
        self.btn_step = self._ghost_button(L["btn_step"], "单步 ▶❙", self.on_step, "disabled")
        self.btn_play = self._ghost_button(L["btn_play"], "自动播放 ▶", self.on_play_toggle, "disabled")
        # 速度滑杆
        x, y, w, h = L["scale"]
        self.var_delay = tk.IntVar(value=800)
        self.scale = tk.Scale(s, from_=2000, to=100, orient="horizontal",
                              variable=self.var_delay, showvalue=True, bg=GHOST_BG,
                              troughcolor="#DFE0D4", highlightthickness=0, bd=0,
                              font=self._f(9), fg=T.INK_MID, activebackground=T.GRN,
                              sliderrelief="flat", command=self._on_speed)
        self.scale.place(x=x, y=y, width=w, height=h)
        # 日志（烘焙卡片内嵌）
        x, y, w, h = L["log"]
        self.txt_log = tk.Text(s, state="disabled", bg="#F5F6EE", fg=T.INK, relief="flat",
                               bd=0, font=self._f(10), insertbackground=T.INK,
                               highlightthickness=0, padx=8, pady=6, wrap="word")
        self.txt_log.place(x=x, y=y, width=w, height=h)
        for tag, color in (("info", T.INK_LT), ("step", T.INK), ("result", T.GRN_D),
                           ("error", T.ERR), ("load", T.GRN)):
            self.txt_log.tag_configure(tag, foreground=color)
        # 步骤看板
        x, y, w, h = L["board"]
        inner = tk.Frame(s, bg=T.WASH)
        self.canvas = StepCanvas(inner, self._f(13), self._f(14), self._f(10),
                                 self._f(24), self.family)
        vsb = ttk.Scrollbar(inner, orient="vertical", command=self.canvas.yview,
                            style="Vertical.TScrollbar")
        self.canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        inner.place(x=x, y=y, width=w, height=h)
        # 动态 canvas 文字（透明底，无 Label 补丁感）
        tx, ty = L["board_title"]
        self.item_board_title = s.create_text(tx, ty, anchor="nw", text="",
                                              font=self._f(15), fill=T.INK)
        tx, ty = L["board_sub"]
        self.item_board_sub = s.create_text(tx, ty, anchor="ne", text="",
                                            font=self._f(11), fill=T.INK_LT)
        tx, ty = L["progress"]
        self.item_progress = s.create_text(tx, ty, anchor="nw", text="进度：未载入",
                                           font=self._f(12), fill=T.INK_MID)

    def _wire(self):
        self.playback = Playback(self.canvas, self.root, self.log,
                                 self._on_progress, self._on_finish)
        self.ent_num.bind("<Return>", lambda _e: self.on_load())
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.canvas.show_hint()
        self.log("程序就绪。输入数字并选择进制后点击「载入 / 重置」。", "info")
        self.log("提示：输入框内按回车可快速载入；示例 25(10)→(2)、FF(16)→(2)。", "info")
        self.bamboo.start()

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
        """载入 / 重置：解析输入 → 生成转换计划 → 复位播放状态。"""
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
