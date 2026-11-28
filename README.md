# paper-layout-polish

English | [中文](./README_ZH.md)

**Eliminate uneven whitespace across your academic papers—don't merely reduce it.**

Zoom your PDF out to **50%** and look at the page silhouettes: in well-crafted top-venue papers, every column of text, figures, and tables merges into sharp, uniform rectangular ink blocks. Whitespace appears only in clean inter-column gutters, page margins, and intentional section transitions. Even a handful of awkward gaps undermines a reviewer's first impression of otherwise solid research.

`paper-layout-polish` is an Agent Skill (compatible with **Antigravity**, **Claude Code**, **Codex**, and any `SKILL.md`-compatible coding agent) paired with a zero-dependency-core Python audit script (`scripts/audit_paper.py`) for LaTeX sources, compile logs, and compiled PDFs.

---

## Six Categories of Uneven Whitespace

1. **Widows, Orphans & Runt Lines** — Eliminate 1–2 word paragraph "tails" (target **70%–80%+** final-line width; hard floor **50%**) and single-line column/page-top widows by cutting redundancy or pulling in existing facts—never hollow filler.
2. **Result Plots** — Prevent legends from occluding curves; align subplot heights, axis spines, and tick counts across side-by-side panels; fill column/text width cleanly.
3. **Architecture & Flow Diagrams** — Prioritize composition (~70%) over styling (~30%): arrange modules into dashed/tinted cards aligned with Method sections inside an elongated rectangular silhouette with uniform spacing.
4. **Sections, Subsections & Lists** — Replace `\subsubsection` on short 7–8 line blocks with `\paragraph` or `\noindent\textbf`; tighten lists globally via `enumitem` (`\setlist`); avoid non-breaking code tokens (`\texttt{Func()}`) in Method prose.
5. **Tables** — Unify table font sizes across the entire paper (slightly smaller than body text) and align edges to text margins using `\cmidrule` grouped headers or balanced padding.
6. **Mathematical Equations** — Catch overflow via `.log` (`detected at line` / `in alignment at lines`) and PDF checks for displaced `(N)` equation numbers; wrap long formulas cleanly with `\begin{align}` at operators without splitting complete mathematical terms.

---

## Non-Negotiable Guardrails

1. **Content Integrity**: Never alter experimental numbers, units, statistical claims or conclusion strength, equation semantics, or `\cite` / `\ref` targets. Any added detail must already be stated or directly supported elsewhere in the paper; never introduce new conditions, numbers, or claims.
2. **Journal & Venue Template Compliance**: Never use negative `\vspace`, shrink the base body font size, or alter template margins or line spacing. Only modify prose phrasing, float placement, figure sizing, and internal table formatting.

---

## Installation as an Agent Skill

### Antigravity (Global)
```bash
git clone https://github.com/Cheerssom/paper-layout-polish.git ~/.gemini/config/skills/paper-layout-polish
```

### Claude Code (Global)
```bash
git clone https://github.com/Cheerssom/paper-layout-polish.git ~/.claude/skills/paper-layout-polish
```

### Codex / Workspace-Local
Clone into your workspace's `.agents/skills/paper-layout-polish` (or `.claude/skills/paper-layout-polish`). Once installed, ask your agent to *"audit paper layout"* or *"polish this paper using paper-layout-polish"*.

---

## Standalone CLI Usage (`scripts/audit_paper.py`)

Core `.tex` and `.log` scanning uses **Python standard library only**. PDF rendering & text checks optionally use `PyMuPDF` (`pip install pymupdf`), `Pillow`, or `pdftoppm` (with graceful fallback when absent).

```bash
python scripts/audit_paper.py \
  --tex <tex_file_or_dir> \
  --log <main.log> \
  --pdf <main.pdf> \
  --columns auto \
  --runt-threshold 0.50 \
  --out layout_preview
```

### What `audit_paper.py` Checks
- **Multi-file LaTeX scan (`--tex`)**: Scans the entire source directory first for global `\setlist` declarations before checking individual files for uncompacted `itemize`/`enumerate`, `\subsubsection`, and non-breaking code-style `\texttt{...}`.
- **Full TeX log parsing (`--log`)**: Detects `Overfull \hbox` and `Underfull \hbox` across all three TeX formats: `in paragraph at lines` (prose), `detected at line` (equations), and `in alignment at lines` (tables/alignments).
- **PDF macro & text checks (`--pdf`)**:
  - Renders 50%-scale page thumbnails and `contact_sheet.png`.
  - Computes a whole-document body-font fingerprint and masks table/figure regions (`find_tables()`, `get_image_info()`, clustered `get_drawings()`, and numeric/unit fallback) to avoid false positives.
  - Flags short paragraph tail lines (`--runt-threshold`, default `0.50`), column/page-top single-line widows (`--columns {auto,1,2}`), and 3-condition displaced equation numbers `(N)`.
  - Separates findings into **确认问题** (confirmed issues) and **可疑项（需人工看图核实）** (suspect items for visual check).

---

## Repository Structure

```text
paper-layout-polish/
├── SKILL.md                 # Skill trigger metadata, guardrails, and 4-step workflow
├── references/
│   └── checklist.md         # LaTeX patterns, Do/Don't phrasing rules, and camera-ready checklist
├── scripts/
│   └── audit_paper.py       # Automated .tex / .log / .pdf layout audit & 50% contact-sheet tool
├── README.md
├── README_ZH.md
└── LICENSE
```

---

## Acknowledgements

The visual layout philosophy and six-category taxonomy in this skill are inspired by the original post on Xiaohongshu ([source](https://xhslink.cn/o/3BDZx28rLWM); web repost: [消除文章的不均匀空白](https://louaq.io/posts/e76071eaa3b7/)).

## License

[MIT](./LICENSE)
