# -*- coding: utf-8 -*-
"""Canvas 步骤看板 · 水墨版：除基取余"除法阶梯"与按权展开权值行。

水墨三态：
- 未执行：淡墨文字 + 浅描边余数圆
- 已完成：玄墨文字 + 灰墨描边圆 + 发丝线分隔
- 当前　：淡绿底 + 黛绿左竖条 + 加粗 + 黛绿实心圆 chip

性能策略（沿用 AI_Prompts_Log 交互三验证过的经验）：
图元绘制时记录 id，切换步骤仅 itemconfig 局部更新；全量重绘只在
<Configure> 防抖后发生；步骤多时自动滚动保证当前行可见。
"""

import tkinter as tk

from core.converter import DIGITS
from ui import theme as T

ROW_H = 50            # 行高
ROW_GAP = 8           # 行距
PAD_L = 22            # 左右留白
SECTION_H = 40        # 分节标题高
RESULT_H = 98         # 结果卡高
CHIP_R = 15           # 余数圆半径


class StepCanvas(tk.Canvas):
    """步骤演示看板。MainWindow 创建，Playback 驱动 set_progress。"""

    # 三态样式（单一事实源在 theme，这里只引用）
    ST_PENDING = dict(text=T.INK_LT, band="", bar="", chip_out=T.INK_LT,
                      chip_fill=T.WASH, chip_txt=T.INK_LT)
    ST_DONE    = dict(text=T.INK, band="", bar="", chip_out=T.INK_MID,
                      chip_fill=T.WASH, chip_txt=T.INK)
    ST_CURRENT = dict(text=T.INK, band=T.GRN_LT, bar=T.GRN, chip_out=T.GRN,
                      chip_fill=T.GRN, chip_txt=T.ON_ACC)

    def __init__(self, master, font, font_bold, font_small, font_big, family="KaiTi"):
        super().__init__(master, bg=T.WASH, highlightthickness=0, bd=0)
        self._f, self._fb, self._fs, self._fbig = font, font_bold, font_small, font_big
        self._fam = family
        self.plan = None
        self._rows = []            # [(seq, band, bar, text, chip, ctext, hair, y)]
        self._result_ids = []
        self._content_h = 0
        self._cur_seq = -1
        self._resize_job = None
        self.bind("<Configure>", self._on_resize)
        self.bind("<Enter>", lambda e: self.bind_all("<MouseWheel>", self._on_wheel))
        self.bind("<Leave>", lambda e: self.unbind_all("<MouseWheel>"))

    # ---------------- 对外接口 ----------------
    def set_plan(self, plan):
        self.plan = plan
        self._cur_seq = -1
        self._redraw()

    def set_progress(self, seq):
        """按播放序号更新三态（局部刷新）。seq=-1 全部未执行；seq>=行数 显示结果卡。"""
        if not self.plan:
            return
        self._cur_seq = seq
        for row in self._rows:
            rseq = row[0]
            if rseq < seq:
                self._paint(row, self.ST_DONE)
            elif rseq == seq:
                self._paint(row, self.ST_CURRENT)
                self._ensure_visible(row[7])
            else:
                self._paint(row, self.ST_PENDING)
        show_result = seq >= len(self._rows)
        for item in self._result_ids:
            self.itemconfigure(item, state="normal" if show_result else "hidden")
        if show_result and self._rows:
            self.yview_moveto(1.0)

    def show_hint(self):
        self.delete("all")
        self.plan = None
        self._rows, self._result_ids = [], []
        w = max(self.winfo_width(), 480)
        h = max(self.winfo_height(), 320)
        self.create_text(w // 2, h // 2, justify="center", fill=T.INK_LT, font=self._f,
                         text="在左侧「控制中心」输入数字并选择源 / 目标进位制，\n"
                              "点击「载入 / 重置」后开始分步演示。\n\n"
                              "示例：25（十进制）→ 二进制；FF（十六进制）→ 二进制")

    # ---------------- 内部实现 ----------------
    def _on_wheel(self, event):
        self.yview_scroll(int(-event.delta / 120), "units")

    def _on_resize(self, _evt):
        if self._resize_job:
            self.after_cancel(self._resize_job)
        self._resize_job = self.after(90, self._redraw)

    def _redraw(self):
        if not self.plan:
            self.show_hint()
            return
        self.delete("all")
        self._rows, self._result_ids = [], []
        p = self.plan
        w = max(self.winfo_width(), 480)
        seq, y = 0, 14
        if p["mode"] in ("expand", "both"):
            title = "阶段一 · 按权展开：{} 进制 → 十进制".format(p["from_base"]) if p["mode"] == "both" \
                else "按权展开：{} 进制 → 十进制".format(p["from_base"])
            y = self._section_title(y, title)
            for ch, power, _weight, product, total, _desc in p["expand_steps"]:
                self._draw_row(seq, y, w, "{} × {}^{} = {}".format(ch, p["from_base"], power, product),
                               str(total))
                seq += 1
                y += ROW_H + ROW_GAP
        if p["mode"] in ("divide", "both"):
            if p["mode"] == "both":
                y += 8
            title = "阶段二 · 除基取余：十进制 → {} 进制".format(p["to_base"]) if p["mode"] == "both" \
                else "除基取余：十进制 → {} 进制".format(p["to_base"])
            y = self._section_title(y, title)
            for a, q, r, _desc in p["divide_steps"]:
                self._draw_row(seq, y, w, "{} ÷ {} = {} …… 余 {}".format(a, p["to_base"], q, r),
                               DIGITS[r])
                seq += 1
                y += ROW_H + ROW_GAP
        if p["mode"] == "same":
            y = self._section_title(y, "源进位制与目标进位制相同")
        self.create_text(PAD_L + 2, y + 8, anchor="nw", font=self._fs, fill=T.INK_MID,
                         text="▲ 余数自下而上读取，连缀成结果")
        y += 34
        self._draw_result(y, w)
        self._content_h = y + RESULT_H + 24
        self.configure(scrollregion=(0, 0, w, self._content_h))
        self.set_progress(self._cur_seq)

    def _section_title(self, y, text):
        self.create_rectangle(PAD_L, y + 8, PAD_L + 7, y + 15, fill=T.GRN, outline="")
        self.create_text(PAD_L + 15, y + 5, anchor="nw", text=text, font=self._fb, fill=T.INK)
        return y + SECTION_H

    def _draw_row(self, seq, y, w, main_text, chip_text):
        x0 = PAD_L
        x1 = w - PAD_L - 56
        cx = x1 + 30
        st = self.ST_PENDING
        band = self.create_rectangle(x0 - 8, y, x1 + 8, y + ROW_H, fill="", outline="")
        bar = self.create_rectangle(x0 - 8, y + 8, x0 - 4, y + ROW_H - 8, fill="", outline="", state="hidden")
        text = self.create_text(x0 + 12, y + ROW_H // 2, anchor="w", text=main_text,
                                font=self._f, fill=st["text"])
        chip = self.create_oval(cx - CHIP_R, y + ROW_H // 2 - CHIP_R,
                                cx + CHIP_R, y + ROW_H // 2 + CHIP_R,
                                fill=st["chip_fill"], outline=st["chip_out"], width=1)
        ctext = self.create_text(cx, y + ROW_H // 2, text=chip_text, font=self._fs,
                                 fill=st["chip_txt"])
        hair = self.create_line(x0, y + ROW_H + ROW_GAP // 2, x1, y + ROW_H + ROW_GAP // 2,
                                fill="#E3E4DA", width=1)
        self._rows.append((seq, band, bar, text, chip, ctext, hair, y))

    def _paint(self, row, st):
        _seq, band, bar, text, chip, ctext, _hair, _y = row
        self.itemconfigure(band, fill=st["band"] or "", outline="")
        if st["bar"]:
            self.itemconfigure(bar, fill=st["bar"], state="normal")
        else:
            self.itemconfigure(bar, state="hidden")
        self.itemconfigure(text, fill=st["text"],
                           font=self._fb if st is self.ST_CURRENT else self._f)
        self.itemconfigure(chip, fill=st["chip_fill"], outline=st["chip_out"],
                           width=2 if st is self.ST_CURRENT else 1)
        self.itemconfigure(ctext, fill=st["chip_txt"],
                           font=self._fb if st is self.ST_CURRENT else self._fs)

    def _draw_result(self, y, w):
        """结果卡：宣纸白底细墨框 + 黛绿顶线 + 大字 + 「验」朱…黛印。初始隐藏。"""
        p = self.plan
        x0, x1 = PAD_L - 8, w - PAD_L
        card = self.create_rectangle(x0, y, x1, y + RESULT_H, fill=T.FIELD,
                                     outline=T.INK_MID, width=1, state="hidden")
        top = self.create_line(x0 + 10, y + 3, x1 - 10, y + 3, fill=T.GRN, width=1, state="hidden")
        big = self.create_text((x0 + x1) / 2, y + 34, text=p["result_text"],
                               font=self._fbig, fill=T.INK, state="hidden")
        seal = self.create_rectangle(x1 - 118, y + 58, x1 - 88, y + 88, fill=T.GRN,
                                     outline="", state="hidden")
        seal_ch = self.create_text(x1 - 103, y + 72, text="验", font=(self._fam, 15),
                                   fill=T.ON_ACC, state="hidden")
        ok = p["verify"]
        note = self.create_text(x0 + 16, y + 73, anchor="w",
                                text="反向换算一致 · 分毫不差" if ok else "反向换算不一致（请反馈此 Bug）",
                                font=self._fs, fill=T.GRN_D if ok else T.ERR, state="hidden")
        self._result_ids = [card, top, big, seal, seal_ch, note]

    def _ensure_visible(self, y):
        h = max(self.winfo_height(), 1)
        if self._content_h <= h:
            return
        top = max(0.0, (y - h * 0.55) / self._content_h)
        self.yview_moveto(min(1.0, top))
