# -*- coding: utf-8 -*-
"""Pillow 图元：画论文里的示意/架构图。中文字体固定用黑体，避免方块字。

用法（写在自己的绘图脚本里）:
    import sys; sys.path.insert(0, r"<skill>\\scripts")
    from fig_primitives import Canvas

    c = Canvas(1800, 900)
    c.box((240, 120, 1330, 300))
    c.text((785, 175), "底盘一体化控制", size=40, bold=True)
    c.text((785, 245), "决策—协调—执行", size=28, color=c.SUB)
    c.arrow_down(785, 300, 380)
    c.badge(300, 150, "1")
    c.save("fig1_architecture.png")

直接运行本文件会生成一张示例图 demo_arch.png。
"""
import os

from PIL import Image, ImageDraw, ImageFont

FONT_PATH = r"C:\Windows\Fonts\simhei.ttf"

LINE = (62, 64, 68)
TEXT = (32, 34, 38)
SUB = (100, 104, 110)
FILL = (246, 247, 249)
WHITE = (255, 255, 255)
ACCENT = (168, 52, 42)


class Canvas:
    def __init__(self, w, h, bg=WHITE):
        self.w, self.h = w, h
        self.im = Image.new("RGB", (w, h), bg)
        self.d = ImageDraw.Draw(self.im)
        self.LINE, self.TEXT, self.SUB = LINE, TEXT, SUB
        self.FILL, self.WHITE, self.ACCENT = FILL, WHITE, ACCENT

    # --- 文字 ---
    def text(self, xy, s, size=34, fill=None, anchor="mm", bold=False, color=None):
        fill = fill or color
        font = ImageFont.truetype(FONT_PATH, size, index=0)
        kw = dict(font=font, fill=fill or self.TEXT, anchor=anchor)
        if bold:
            kw["stroke_width"] = 1
            kw["stroke_fill"] = kw["fill"]
        self.d.text(xy, s, **kw)

    # --- 容器 ---
    def box(self, xy, r=14, fill=None, outline=None, width=3):
        self.d.rounded_rectangle(xy, radius=r, fill=fill or self.FILL,
                                 outline=outline or self.LINE, width=width)

    def rect(self, xy, fill=None, outline=None, width=3):
        self.d.rectangle(xy, fill=fill, outline=outline or self.LINE, width=width)

    # --- 箭头 ---
    def arrow_down(self, x, y0, y1, color=None, width=3, head=14):
        color = color or self.LINE
        self.d.line([(x, y0), (x, y1 - head)], fill=color, width=width)
        self.d.polygon([(x, y1), (x - head * 0.72, y1 - head), (x + head * 0.72, y1 - head)], fill=color)

    def arrow_right(self, x0, x1, y, color=None, width=3, head=14):
        color = color or self.LINE
        self.d.line([(x0, y), (x1 - head, y)], fill=color, width=width)
        self.d.polygon([(x1, y), (x1 - head, y - head * 0.72), (x1 - head, y + head * 0.72)], fill=color)

    def link(self, p0, p1, color=None, width=3):
        self.d.line([p0, p1], fill=color or self.LINE, width=width)

    # --- 序号徽标 ---
    def badge(self, x, y, s="1", r=19, color=None):
        color = color or self.ACCENT
        self.d.ellipse((x - r, y - r, x + r, y + r), fill=color)
        self.text((x, y - 1), s, 26, (255, 255, 255))

    def save(self, path, dpi=300):
        self.im.save(path, dpi=(dpi, dpi))
        print("saved", path, self.im.size)


def demo():
    c = Canvas(1800, 900)
    c.box((240, 90, 1560, 210))
    c.text((900, 150), "智能线控底盘一体化控制", size=42, bold=True)

    boxes = [("线控制动", 300, "轮缸压力"), ("线控转向", 900, "前轮转角/力矩"), ("智能悬架", 1500, "阻尼/刚度")]
    for name, cx, sub in boxes:
        c.box((cx - 220, 320, cx + 220, 480))
        c.text((cx, 375), name, size=34, bold=True)
        c.text((cx, 430), sub, size=26, color=c.SUB)

    c.arrow_right(520, 680, 400)
    c.arrow_right(1120, 1280, 400)
    c.arrow_down(900, 480, 560)

    c.box((560, 560, 1240, 700), fill=c.WHITE)
    c.text((900, 610), "底盘域控制器：协调与容错", size=32, bold=True)
    c.text((900, 665), "目标分配 · 冲突消解 · 失效重构", size=26, color=c.SUB)

    c.badge(260, 340, "1")
    c.badge(860, 340, "2")
    c.badge(1460, 340, "3")

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo_arch.png")
    c.save(out)


if __name__ == "__main__":
    demo()
