# 05 插图制作

## 1. 三类图，三条路

| 类型 | 场景 | 工具 | 交付 |
|---|---|---|---|
| 示意/架构图 | 自己的分类框架、系统构成、控制流程 | Pillow（`scripts/fig_primitives.py`） | 1800px 宽 PNG |
| 引文图 | 借用他人构型图、机理图 | 从 PDF 抽位图（`scripts/extract_pdf_images.py`） | ≥150dpi PNG |
| 数据图 | 性能对比、趋势、误差曲线 | matplotlib | 300dpi PNG |

一篇 6000 字报告建议 3–5 张图：1 张自己的框架图 + 2–3 张引文图 + 0–1 张数据图。

## 2. 示意/架构图

```python
import sys; sys.path.insert(0, r"<skill>\scripts")
from fig_primitives import Canvas

c = Canvas(1800, 900)
c.box((240, 120, 1330, 300), fill=c.FILL)
c.text((785, 170), "底盘一体化控制", size=40, bold=True, anchor="mm")
c.text((785, 240), "决策 — 协调 — 执行 三层架构", size=28, color=c.SUB, anchor="mm")
c.arrow_down(785, 300, 380)
c.badge(300, 150, "①")
c.save("fig1_architecture.png")
```

规范：

- 画布宽度 1800px（Word 里 15cm 宽时约 300dpi）；
- 字号只有两档：标题 36–40、正文 26–30，标注 22；
- 线宽 3，圆角 14，边框深灰 `(62,64,68)`，填充浅灰 `(246,247,249)`；
- 强调色只用一种（如砖红 `(168,52,42)`），用在序号徽标或关键路径上；
- 中文用 `C:\Windows\Fonts\simhei.ttf`，避免方块字。

## 3. 引文图

```powershell
python scripts/extract_pdf_images.py "04_智能悬架\P30_Yuan_2023_CDC半主动悬架TS模糊控制器.pdf" `
    --out figs/cand --min-width 400 --pages 1-8
```

挑选原则：

- 优先选**整幅机理图/构型图**，不选截图式曲线；
- 宽 ≥400px、且高度不过分长（避免整页扫描）；
- 裁掉页眉、图号、英文图注后再插入，中文图注自己写；
- 图注必须写"（引自文献[n]）"，这不是客气，是学术规范。

## 4. 数据图（matplotlib）

```python
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.sans-serif"] = ["SimHei"]
plt.rcParams["axes.unicode_minus"] = False     # 负号不显示成方块
plt.rcParams["figure.dpi"] = 300
plt.rcParams["savefig.bbox"] = "tight"

fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.plot(x, y, lw=2, color="#A8342A", label="本文方法")
ax.set_xlabel("时间 / s"); ax.set_ylabel("横摆角速度 / (rad·s⁻¹)")
ax.grid(alpha=0.3); ax.legend(frameon=False)
fig.savefig("fig_perf.png", dpi=300)
```

- 一个图只讲一件事，不要塞 4 条曲线 3 个坐标轴；
- 图例不加边框，网格透明度 0.3；
- 坐标轴物理量写"符号 / 单位"。

## 5. 插入 Word 的尺寸

| 版面 | 图宽 |
|---|---|
| A4 单栏，页边距 2.5cm | 12–15 cm |
| 双栏 | 7.5 cm |

渲染器按 `width_cm` 设置，**不要**插入后再用鼠标拉伸（会改变有效 dpi）。

## 6. 图注规范

```
图1　线控底盘的一体化架构与三类问题
图2　集成式电液制动执行器构型（引自文献[9]）
表1　三类执行器的能力对比
```

- 图注在图**下方**，表注在表**上方**；
- 编号与正文首次提及顺序一致（渲染器自动处理）；
- 图注末尾不加句号。
