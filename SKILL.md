---
name: paper-layout-polish
description: >-
  Audits and polishes academic paper visual layout and LaTeX typesetting for camera-ready
  and conference/journal submissions by eliminating uneven whitespace. Use when the user
  asks to polish paper formatting, review PDF page layout, fix widows/orphans/runts,
  align multi-panel plots or architecture diagrams, tighten sections/lists/tables, or fix
  overlong equations and displaced equation numbers.
---

# Paper Layout Polish

Polish academic papers so that at **50% PDF zoom** every column and page reads as sharp, uniform rectangular ink blocks—whitespace appears only in clean inter-column gutters, page margins, and intentional section transitions.

**Core principle:** Treat uneven whitespace as an all-or-nothing bar—*eliminate* it across every page, not merely reduce it. Even a handful of awkward gaps undermines the first impression of an otherwise solid paper.

## Hard Guardrails (Non-Negotiable)

1. **Content Integrity**: When adjusting prose to fix line breaks or whitespace, **never** alter experimental numbers, units, statistical claims or conclusion strength, equation semantics, or `\cite` / `\ref` targets. Added detail must already be stated or directly supported elsewhere in the paper; never introduce new conditions, numbers, or claims.
2. **Journal & Venue Template Compliance**: **Never** use negative `\vspace`, shrink the document's base body font size, or alter template margins or line spacing (`\geometry`, `\linespread`, `\baselinestretch`). Only modify prose phrasing, float placement (`[t]` / `[tp]`), figure sizing, and internal table formatting (`\tabcolsep`, `\cmidrule`, table font size).

## Workflow

### 1. Baseline Audit

Run the helper script on the paper source directory, compile log, and/or compiled PDF:

```bash
python "<skill_dir>/scripts/audit_paper.py" --tex <tex_file_or_dir> --log <build_log> --pdf <paper.pdf> --out <preview_dir> --runt-threshold 0.50 --columns auto
```

- `--tex` scans the whole source tree first for global `\setlist` settings, then flags `\subsubsection`, non-breaking code-style `\texttt{...}` in prose, and uncompacted lists.
- `--log` extracts `Overfull \hbox` and `Underfull \hbox` warnings across prose (`正文`), equations (`公式`), and tables/alignments (`表格`).
- `--pdf` renders 50%-scale page thumbnails and `contact_sheet.png` (requires `pymupdf` or `pdftoppm`), builds a whole-document body-font fingerprint (excluding tables/figures), and reports two severity tiers (**确认问题** vs **可疑项（需人工看图核实）**) covering runt lines (`--runt-threshold`, default `0.50`), column/page-top widows (`--columns {auto,1,2}`), and 3-condition displaced equation numbers `(N)`.

### 2. 50% Macro-View Inspection

Open `contact_sheet.png` (and individual page PNGs when needed) with an image viewer tool before editing prose or LaTeX:

- Squint at the page silhouettes: look for jagged column bottoms, short tail lines, column/page-top single-line widows, L-shaped or lopsided diagrams, shrunken or oversized tables, and displaced equation numbers.
- Record concrete page/line targets so every edit fixes an observed visual defect.

### 3. Six-Category Systematic Fix

Apply fixes in priority order. See [references/checklist.md](./references/checklist.md) for concrete LaTeX patterns, Do/Don't phrasing adjustment examples, and plotting guidelines.

1. **Widows, Orphans & Runt Lines**
   - Aim for every paragraph's final line to span **>= 70%–80%** of column/text width (hard floor: **50%**, matching `--runt-threshold 0.50`). Eliminate 1–2 word "tail" lines.
   - Eliminate single-line column-top or page-top widows: either tighten phrasing to pull that line back onto the previous column/page, or expand slightly with concrete technical detail so at least **2 lines** carry over.
   - **Shorten by cutting redundancy; lengthen by adding informative technical substance** (conditions, mechanisms, or experimental details)—never pad with hollow filler phrases.
2. **Result Plots**
   - Legends must **never** occlude data curves or markers; place them in empty plot space or cleanly outside.
   - Visually align side-by-side subplots: match total rendered height, align top/bottom axis spines with margins, and tune tick counts/ranges to a visual **sweet spot** even when y-axes have different units or scales.
   - Scale figures cleanly to fill column/text width without aspect-ratio distortion.
3. **Architecture & Flow Diagrams**
   - Prioritize composition (~70%) before styling/colors (~30%).
   - Group components into dashed or lightly tinted modular cards that match the Method section structure.
   - Fill an **elongated rectangular silhouette** spanning the full column or page width (avoid L-shaped cutouts); balance whitespace uniformly at every component granularity.
4. **Sections, Subsections & Lists**
   - Never go deeper than `\subsection` (`\subsubsection` creates excessive gaps around short 7–8 line blocks like Datasets or Metrics). Replace with `\paragraph{...}` or `\noindent\textbf{...}`.
   - Tighten `itemize`/`enumerate` globally via `enumitem` (`\setlist[itemize]{leftmargin=*, nosep}`) in the preamble.
   - Avoid non-breaking code tokens (`\texttt{CrossAttn()}`, `\texttt{UpSample()}`) in Method prose—they disable hyphenation and force ugly wide word spacing. Use standard mathematical notation in Method sections.
5. **Tables**
   - Keep table font size **consistent across the entire paper** (slightly smaller than body text) and align left/right edges to column/text margins.
   - For overly wide tables, stack grouped headers with `\cmidrule` (e.g., dataset row above metric columns).
   - For sparse/narrow tables, widen column padding (`\tabcolsep`) or make first-column labels more descriptive so the table fills the text/column width cleanly.
6. **Mathematical Equations**
   - Rely on `.log` overflow warnings (`detected at line` / `in alignment at lines`) and PDF inspection—not source character count—to identify overlong equations.
   - Reserve margin room for the equation number `(N)` so it stays inline on the right rather than wrapping onto an extra line below (`amsmath` can push `(N)` down silently without an `Overfull \hbox` warning).
   - Wrap overlong equations with `\begin{align}` anchored via `&` at operators (`+`, `=`, `-`), **never** splitting a semantically complete mathematical term across lines.

### 4. Recompile & Re-verify Loop

1. Recompile the LaTeX document (`pdflatex` / `xelatex` / `latexmk`).
2. Re-run `audit_paper.py` on the updated `--tex`, `--log`, and `--pdf` to confirm resolved `Overfull \hbox` warnings (prose, equations, tables) and zero displaced `(N)` or runt flags.
3. Re-open `contact_sheet.png` with an image viewer tool and verify every page passes the 50% silhouette check. Repeat if any uneven whitespace remains.
