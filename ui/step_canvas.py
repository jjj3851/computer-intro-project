# -*- coding: utf-8 -*-
"""Canvas 步骤看板 · 水墨版：除基取余"除法阶梯"与按权展开权值行。

水墨三态：
- 未执行：淡墨文字 + 浅描边余数圆
- 已完成：玄墨文字 + 灰墨描边圆 + 发丝线分隔
- 当前　：淡绿底 + 黛绿左竖条 + 加粗 + 黛绿实心圆 chip

DPI：几何常量按设计坐标 × scale 换算，高缩放屏下矢量级锐利。
性能：图元 id 记录 + itemconfig 局部刷新；全量重绘仅在 <Configure> 防抖后。
"""

import tkinter as tk

from core.converter import DIGITS
from ui import theme as T


class StepCanvas(tk.Canvas):
    """步骤演示看板。MainWindow 创建，Playback 驱动 set_progress。"""

    ST_PENDING = dict(text=T.INK_LT, band="", bar="", chip_out=T.INK_LT,
                      chip_fill=T.WASH, chip_txt=T.INK_LT)
    ST_DONE    = dict(text=T.INK, band="", bar="", chip_out=T.INK_MID,
                      chip_fill=T.WASH, chip_txt=T.INK)
    ST_CURRENT = dict(text=T.INK, band=T.GRN_LT, bar=T.GRN, chip_out=T.GRN,
                      chip_fill=T.GRN, chip_txt=T.ON_ACC)

    def __init__(self, master, font, font_bold, font_small, font_big,
                 family="KaiTi", scale=1.0):
        super().__init__(master, bg=T.WASH, highlightthickness=0, bd=0)
        self._f, self._fb, self._fs, self._fbig = font, font_bold, font_small, font_big
        self._fam = family
        self.s = float(scale)
        # 设计常量 × scale
        self.ROW_H = self._sx(50)
        self.ROW_GAP = self._sx(8)
        self.PAD_L = self._sx(22)
        self.SECTION_H = self._sx(40)
        self.RESULT_H = self._sx(98)
        self.CHIP_R = self._sx(15)
        self.plan = None
        self._rows = []            # [(seq, band, bar, text, chip, ctext, hair, y)]
        self._result_ids = []
        self._content_h = 0
        self._cur_seq = -1
        self._resize_job = None
        self.bind("<Configure>", self._on_resize)
        self.bind("<Enter>", lambda e: self.bind_all("<MouseWheel>", self._on_wheel))
        self.bind("<Leave>", lambda e: self.unbind_all("<MouseWheel>"))

    def _sx(self, v):
        return int(round(v * self.s))

    # ---------------- 对外接口 ----------------
    def set_plan(self, plan):
        self.plan = plan
        self._cur_seq = -1
        self._redraw()

    def set_progress(self, seq):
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
        w = max(self.winfo_width(), self._sx(480))
        h = max(self.winfo_height(), self._sx(320))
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
        w = max(self.winfo_width(), self._sx(480))
        seq, y = 0, self._sx(14)
        if p["mode"] in ("expand", "both"):
            title = "阶段一 · 按权展开：{} 进制 → 十进制".format(p["from_base"]) if p["mode"] == "both" \
                else "按权展开：{} 进制 → 十进制".format(p["from_base"])
            y = self._section_title(y, title)
            for ch, power, _weight, product, total, _desc in p["expand_steps"]:
                self._draw_row(seq, y, w, "{} × {}^{} = {}".format(ch, p["from_base"], power, product),
                               str(total))
                seq += 1
                y += self.ROW_H + self.ROW_GAP
        if p["mode"] in ("divide", "both"):
            if p["mode"] == "both":
                y += self._sx(8)
            title = "阶段二 · 除基取余：十进制 → {} 进制".format(p["to_base"]) if p["mode"] == "both" \
                else "除基取余：十进制 → {} 进制".format(p["to_base"])
            y = self._section_title(y, title)
            for a, q, r, _desc in p["divide_steps"]:
                self._draw_row(seq, y, w, "{} ÷ {} = {} …… 余 {}".format(a, p["to_base"], q, r),
                               DIGITS[r])
                seq += 1
                y += self.ROW_H + self.ROW_GAP
        if p["mode"] == "same":
            y = self._section_title(y, "源进位制与目标进位制相同")
        self.create_text(self.PAD_L + 2, y + self._sx(8), anchor="nw", font=self._fs,
                         fill=T.INK_MID, text="▲ 余数自下而上读取，连缀成结果")
        y += self._sx(34)
        self._draw_result(y, w)
        self._content_h = y + self.RESULT_H + self._sx(24)
        self.configure(scrollregion=(0, 0, w, self._content_h))
        self.set_progress(self._cur_seq)

    def _section_title(self, y, text):
        dot = self._sx(7)
        self.create_rectangle(self.PAD_L, y + self._sx(8), self.PAD_L + dot, y + self._sx(15),
                              fill=T.GRN, outline="")
        self.create_text(self.PAD_L + self._sx(15), y + self._sx(5), anchor="nw",
                         text=text, font=self._fb, fill=T.INK)
        return y + self.SECTION_H

    def _draw_row(self, seq, y, w, main_text, chip_text):
        x0 = self.PAD_L
        x1 = w - self.PAD_L - self._sx(56)
        cx = x1 + self._sx(30)
        st = self.ST_PENDING
        band = self.create_rectangle(x0 - self._sx(8), y, x1 + self._sx(8), y + self.ROW_H,
                                     fill="", outline="")
        bar = self.create_rectangle(x0 - self._sx(8), y + self._sx(8), x0 - self._sx(4),
                                    y + self.ROW_H - self._sx(8), fill="", outline="", state="hidden")
        text = self.create_text(x0 + self._sx(12), y + self.ROW_H // 2, anchor="w",
                                text=main_text, font=self._f, fill=st["text"])
        chip = self.create_oval(cx - self.CHIP_R, y + self.ROW_H // 2 - self.CHIP_R,
                                cx + self.CHIP_R, y + self.ROW_H // 2 + self.CHIP_R,
                                fill=st["chip_fill"], outline=st["chip_out"], width=1)
        ctext = self.create_text(cx, y + self.ROW_H // 2, text=chip_text,
                                 font=self._fs, fill=st["chip_txt"])
        hy = y + self.ROW_H + self.ROW_GAP // 2
        hair = self.create_line(x0, hy, x1, hy, fill="#E3E4DA", width=1)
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
        p = self.plan
        x0, x1 = self.PAD_L - self._sx(8), w - self.PAD_L
        card = self.create_rectangle(x0, y, x1, y + self.RESULT_H, fill=T.FIELD,
                                     outline=T.INK_MID, width=1, state="hidden")
        top = self.create_line(x0 + self._sx(10), y + 3, x1 - self._sx(10), y + 3,
                               fill=T.GRN, width=1, state="hidden")
        big = self.create_text((x0 + x1) / 2, y + self._sx(34), text=p["result_text"],
                               font=self._fbig, fill=T.INK, state="hidden")
        seal_sz = self._sx(30)
        seal = self.create_rectangle(x1 - self._sx(118), y + self._sx(58),
                                     x1 - self._sx(118) + seal_sz, y + self._sx(58) + seal_sz,
                                     fill=T.GRN, outline="", state="hidden")
        seal_ch = self.create_text(x1 - self._sx(103), y + self._sx(72), text="验",
                                   font=(self._fam, -max(9, self._sx(15))),
                                   fill=T.ON_ACC, state="hidden")
        ok = p["verify"]
        note = self.create_text(x0 + self._sx(16), y + self._sx(73), anchor="w",
                                text="反向换算一致 · 分毫不差" if ok else "反向换算不一致（请反馈此 Bug）",
                                font=self._fs, fill=T.GRN_D if ok else T.ERR, state="hidden")
        self._result_ids = [card, top, big, seal, seal_ch, note]

    def _ensure_visible(self, y):
        h = max(self.winfo_height(), 1)
        if self._content_h <= h:
            return
        top = max(0.0, (y - h * 0.55) / self._content_h)
        self.yview_moveto(min(1.0, top))
