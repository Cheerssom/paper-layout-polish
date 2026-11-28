# paper-layout-polish

[English](./README.md) | 中文

**核心理念：把不均匀空白从文章里彻底“消除”。**

判断一篇学术论文排版是否美观，最直观的方法是把 PDF 缩放到 **50%**，只看整页的版面轮廓：真正耐看的顶会与期刊论文，每一栏文字和图表都会拼合成边缘锋利、深浅一致的矩形色块；空白只存在于规整的栏间中缝、页边距以及恰到好处的段落过渡处。

`paper-layout-polish` 是一个开源 Agent Skill（支持 **Antigravity**、**Claude Code**、**Codex** 等兼容 `SKILL.md` 的助手），并附带零第三方强依赖的 Python 体检脚本 `scripts/audit_paper.py`，可对 `.tex` 源码、编译 `.log` 与编译后的 `.pdf` 进行自动化审计与 50% 缩放宏观视图巡检。

---

## 六大类不均匀空白问题与前后对比

### 1. 寡行、孤行与短尾行
段末行宽目标 **70%–80%+**（底线 **50%**），消除 1–2 个词的段落“小尾巴”及栏首/页首单行孤行；缩短靠去冗余，加长靠补充文中已有依据的技术细节，严禁注水套话。

![消除段末短尾寡行](./assets/01_runt_tail.jpg)
*左：段末只剩 `steps.`、`loss.` 等小尾巴；右：精简措辞将尾巴收回上一行。*

![消除栏首单行孤行](./assets/02_column_widow.jpg)
*左：下一栏顶端只剩上一段的孤零零一行；右：调整断行后在栏顶保留至少两行。*

---

### 2. 结果图视觉对齐
图例不得遮挡曲线；多子图并排时对齐边框高度、坐标轴基线与刻度视觉区间（sweet spot），宽度贴齐版心。

![结果图对齐与图例避让](./assets/03_result_plots.jpg)
*左：并排子图高度不一且图例遮挡曲线；右：对齐子图边框与刻度，将图例移至空白处。*

---

### 3. 流程图与架构图
构图占 70%、配色与美化占 30%；模块卡片与 Method 章节一一对应，整体填满长条矩形轮廓，各粒度内部留白均匀。

![流程图矩形构图与模块化分隔](./assets/04_flowchart_layout.jpg)
*左：组件呈 L 形排布留出大块死白；右：模块化卡片并排填满矩形轮廓，留白均匀。*

---

### 4. 章节、列表与正文写法
7–8 行短段不用 `\subsubsection`（改用 `\paragraph` 或 `\noindent\textbf`）；通过 `enumitem`（`\setlist`）全局收紧列表间距；Method 正文避免使用破坏断词的 `\texttt{Func()}` 代码式表述。

![用段首加粗替代短段落上的三级标题](./assets/05_sections_paragraph.jpg)
*左：短段使用 `\subsubsection` 留下大块空白；右：改为段首加粗标签，版面紧凑规整。*

![收紧列表间距并避免代码式 texttt 撑大词距](./assets/06_lists_texttt.jpg)
*左：`\texttt` 无法断词导致词间大空格，且列表默认间距过大；右：改用普通文字/数学符号并收紧列表。*

---

### 5. 表格全局一致与版心对齐
全文字号统一（略小于正文）、左右边缘对齐版心；过宽表格用 `\cmidrule` 拆分分组表头，过窄表格调整列内边距或表头描述。

![统一表格字号与 cmidrule 分组表头](./assets/07_tables_alignment.jpg)
*左：表 1 字号过小、表 2 过窄且两侧留白明显；右：分组表头 + 统一字号并对齐版心边缘。*

![图表宽度贴齐版心边缘](./assets/08_figure_margin.jpg)
*左：窄图插在段落中间导致两侧留出大块空白；右：置于章节上方并与图注整体贴齐版心。*

---

### 6. 数学公式防挤编号
以 `.log` 溢出（`detected at line` / `in alignment at lines`）与 PDF 编号掉行检查为准；用 `\begin{align}` 在 `+`、`=` 等算子处对齐换行，不拦腰拆开完整数学项。

![用 align 在算子处分行防止公式编号被挤落](./assets/09_equation_align.jpg)
*左：公式越出版心把编号挤到下一行；右：在加号前用 `\begin{align}` 分行，公式与编号均落在版心内。*

---

## 两条硬约束（不可妥协）

1. **内容保真**：调整措辞以改善换行时，**严禁**改动任何实验数字、单位、结论强度、公式含义以及 `\cite`、`\ref` 引用；用于拉长行宽的补充细节必须已在论文其他位置写明或直接受其支撑，严禁编造新条件、数字或结论。
2. **期刊模板合规**：**严禁**使用负 `\vspace`、缩小正文基础字号、篡改模板页边距或行距；只允许调整措辞、浮动体位置、图表尺寸及表格内部排版。

---

## 安装为全局 Skill

### Antigravity
```bash
git clone https://github.com/Cheerssom/paper-layout-polish.git ~/.gemini/config/skills/paper-layout-polish
```

### Claude Code
```bash
git clone https://github.com/Cheerssom/paper-layout-polish.git ~/.claude/skills/paper-layout-polish
```

### Codex
```bash
git clone https://github.com/Cheerssom/paper-layout-polish.git ~/.codex/skills/paper-layout-polish
```

### 项目本地 Skill
克隆到项目根目录下的 `.agents/skills/paper-layout-polish`（或 `.claude/skills/paper-layout-polish`）即可。安装后直接对助手说“用 `paper-layout-polish` 检查并精修这篇论文的排版”。

---

## 脚本独立用法（`scripts/audit_paper.py`）

`.tex` 与 `.log` 检查仅依赖 **Python 标准库**；PDF 50% 渲染与正文版面检查可选安装 `PyMuPDF`（`pip install pymupdf`）、`Pillow` 或 `pdftoppm`（缺失时自动降级提示，不会崩溃）。

```bash
python scripts/audit_paper.py \
  --tex <tex目录或文件> \
  --log <main.log> \
  --pdf <main.pdf> \
  --columns auto \
  --runt-threshold 0.50 \
  --out layout_preview
```

### 主要检测能力
- **跨文件 TeX 扫描（`--tex`）**：先扫描整个源码目录的全局 `\setlist` 配置再检查各子文件，避免多文件论文误报列表未压缩；同时检查 `\subsubsection` 与长 `\texttt{...}`。
- **全格式编译日志解析（`--log`）**：同时识别 `in paragraph at lines`（正文）、`detected at line`（公式）与 `in alignment at lines`（表格/`align`）的 `Overfull`/`Underfull \hbox` 警告。
- **PDF 降噪版面检查（`--pdf`）**：
  - 生成 50% 缩放多页总览拼图 `contact_sheet.png`；
  - 提取全篇正文字体/字号指纹，并通过 `find_tables()`、`get_image_info()`、聚类后的 `get_drawings()` 与数字/单位兜底规则自动屏蔽图表区域；
  - 检测短尾寡行（`--runt-threshold`，默认 `0.50`）、栏首/页首单行孤行（`--columns {auto,1,2}`）以及满足三条件的公式编号 `(N)` 掉行；
  - 将结果分层输出为 **确认问题** 与 **可疑项（需人工看图核实）**。

---

## 仓库结构

```text
paper-layout-polish/
├── SKILL.md                 # Skill 触发说明、硬约束与 4 步工作流
├── references/
│   └── checklist.md         # LaTeX 写法规范、正反措辞示例与终稿核查清单
├── scripts/
│   └── audit_paper.py       # .tex / .log / .pdf 自动化体检与 50% 缩略图拼图脚本
├── assets/                  # 六类不均匀空白问题的排版前后对比示例图
├── README.md
├── README_ZH.md
└── LICENSE
```

---

## 致谢

本 Skill 的视觉排版理念、六类不均匀空白分类体系及文中对比示例图均源自小红书作者 **叫我Alonzo就好了** 的原贴（[原文链接](https://xhslink.cn/o/3BDZx28rLWM)；网页转载整理版：[《消除文章的不均匀空白》](https://louaq.io/posts/e76071eaa3b7/)）。

共创者：**Gemini** & **Claude**。

## 开源协议

[MIT](./LICENSE)
