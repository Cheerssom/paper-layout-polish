# Paper Layout Polish Reference Checklist

Detailed patterns, LaTeX snippets, content-preserving phrasing adjustments, and figure/diagram guidelines for eliminating uneven whitespace.

> **Guardrails reminder:** Never alter experimental numbers, units, conclusion strength, equation semantics, or `\cite`/`\ref` targets. Added detail must already be stated or directly supported elsewhere in the paper; never introduce new conditions, numbers, or claims. Never use negative `\vspace`, shrink base body font size, or alter journal template margins/line spacing.

---

## 1. Widows, Orphans & Runt Lines

### Targets
- **Paragraph last line**: Target **70%–80%+** of line width (hard floor: **50%**, matching `--runt-threshold 0.50`). Never leave a 1–2 word tail like `"loss."` or `"et al."`.
- **Column/page breaks**: Never leave 1 orphan/widow line alone at the top or bottom of a column or page; ensure at least **2 lines** stay together.

### Phrasing Adjustment Principle: Cut Redundancy / Add Substance
Do **not** swap concise words for bloated filler (`due to the fact that`, `achieves superior performance over`, `in the manner of`) just to stretch a line. Reviewers spot hollow padding immediately.

#### Shortening (-2 to -5 words): Cut Redundancy, Keep Every Fact
| Don't (Changes meaning / drops info) | Do (Cuts wordiness cleanly) |
| :--- | :--- |
| Drop `"at 60 FPS"` or `"by 3.2%"` to fit on one line. | `"In order to accelerate inference, our method performs pruning"` -> `"To accelerate inference, our method prunes..."` |
| Soften `"significantly outperforms"` to `"is better"` or drop `\cite{...}`. | `"It should be noted that the proposed loss function plays an important role in stabilizing training."` -> `"The proposed loss stabilizes training."` |
| Replace accurate terms with vague pronouns. | `"As can be clearly seen from the results reported in Table 2..."` -> `"As Table 2 shows..."` |

#### Lengthening (+2 to +5 words): Add Useful Technical Detail, Never Filler
Only pull in facts already stated or directly supported elsewhere in the paper—never fabricate new conditions, numbers, or claims.

| Don't (Hollow padding / distorted meaning) | Do (Adds concrete condition, mechanism, or metric context) |
| :--- | :--- |
| `"via X"` -> `"in the manner of X"` *(changes meaning)* | `"via X"` -> `"via X under a fixed 10 ms budget"` *(adds exact operating condition)* |
| `"because X"` -> `"due to the fact that X"` *(bloated filler)* | `"because X"` -> `"because X suppresses high-frequency boundary artifacts"` *(specifies the mechanism)* |
| `"outperforms Baseline"` -> `"achieves superior performance over Baseline"` *(wordy hype)* | `"outperforms Baseline"` -> `"outperforms Baseline across all four weather splits in Table 1"` *(adds concrete scope without changing the claim)* |

### LaTeX Penalties (Safety Net Only)
```latex
\widowpenalty=10000
\clubpenalty=10000
```
Use penalties only as guardrails; still inspect the compiled PDF visually because `10000` can push vertical gaps into earlier section transitions.

---

## 2. Result Plots (Visual Alignment)

- **Zero Curve Occlusion**: Verify the legend never overlaps lines, markers, error bands, or Pareto frontiers. Move it to an empty quadrant, place a shared horizontal legend above subplots (`bbox_to_anchor=(0.5, 1.02), loc='lower center', ncol=...`), or widen `ylim` slightly for clean headroom.
- **Multi-Subplot Height & Spine Alignment**:
  - Give side-by-side panels the same `figsize` height, identical `fontsize`, and aligned title/label baselines.
  - Avoid `bbox_inches='tight'` producing mismatched heights across separately exported panels; prefer a single multi-panel Matplotlib figure (`plt.subplots(1, N, ...)` with `constrained_layout=True`) or align y-label padding consistently.
- **Tick Harmonization (Sweet Spot)**: When Subplot A has 5 y-ticks and Subplot B has 3 y-ticks with mismatched margins, tune `yticks` / `ylim` on each panel (or use log/relative scaling where appropriate) so gridlines and tick intervals align visually across panels.
- **Full-Width Fit**: Size figure widths to match `\linewidth` (single column) or `\textwidth` (double column) at native aspect ratio so `\includegraphics[width=\linewidth]` causes zero font-size mismatch.

---

## 3. Architecture & Flow Diagrams

- **Composition First (70/30 Rule)**: Lock down rectangular layout and spacing before tuning icons, gradients, or colors.
- **Elongated Rectangular Silhouette**: Target a wide rectangle filling the full width (often ~3:1 to 4:1 for two-column banners). Eliminate L-shaped cutouts or empty corners by balancing parallel branches or placing loss/auxiliary blocks symmetrically.
- **Method Correspondence**: Wrap logical stages in dashed borders or subtle tinted cards labeled with the exact names used in the Method section (e.g., *Spatiotemporal Encoding*, *Flow-Guided Generation*).
- **Uniform Granularity Spacing**: Keep gaps uniform at every level—page margin <-> outer figure border <-> module card padding <-> inner node gaps.

---

## 4. Sections, Subsections & Lists

### Avoid `\subsubsection` for Short Blocks
When subsections like *Datasets*, *Evaluation Metrics*, or *Implementation Details* are only ~5–8 lines long, `\subsubsection` adds disproportionate vertical spacing and noisy numbering.

Replace:
```latex
\subsubsection{Datasets}
We evaluate on...
```
With:
```latex
\paragraph{Datasets.}
We evaluate on...
```
Or, for maximum compactness without extra vertical skip:
```latex
\noindent\textbf{Datasets.}\;
We evaluate on...
```

### Compact `itemize` / `enumerate` Globally in the Preamble
Default LaTeX lists indent deeply and leave large gaps between bullets. Configure `enumitem` once in the preamble (`main.tex`):
```latex
\usepackage{enumitem}
\setlist[itemize]{leftmargin=*, nosep, topsep=2pt, partopsep=0pt}
\setlist[enumerate]{leftmargin=*, nosep, topsep=2pt, partopsep=0pt}
```
(Or apply locally via `\begin{itemize}[leftmargin=*, itemsep=1pt, topsep=2pt]`.)

### Replace Code-Style `\texttt{...}` in Method Prose
`\texttt{CrossAttn(Q, K, V)}` resists hyphenation, forcing huge inter-word spaces on the preceding line (especially in two-column venues).
- **Avoid in Method prose:** `We apply \texttt{MultiHeadCrossAttn()} followed by \texttt{UpSample()}.`
- **Prefer:** Mathematical symbols (`$\operatorname{Attn}(\mathbf{Q}, \mathbf{K}, \mathbf{V})$`, `$\mathcal{U}(\cdot)$`) or normal hyphenatable prose (`multi-head cross-attention`, `upsampling`). Reserve `\texttt` for genuine CLI flags, filenames, or code listings.

---

## 5. Tables

- **Global Size & Font Consistency**: All tables in the paper should share a consistent font size slightly smaller than body text (e.g., `\small` or `\footnotesize`, not `\tiny` on Table 1 and `\normalsize` on Table 2).
- **Align Edges to Margin**: Never leave a small table floating with 20%–30% blank space on left and right.
- **Too Wide -> Grouped Headers (`\cmidrule`)**:
```latex
\begin{table}[t]
\centering
\small
\setlength{\tabcolsep}{4pt}
\begin{tabular}{lcccc}
\toprule
 & \multicolumn{2}{c}{Dataset A} & \multicolumn{2}{c}{Dataset B} \\
\cmidrule(lr){2-3} \cmidrule(lr){4-5}
Method & PSNR$\uparrow$ & SSIM$\uparrow$ & PSNR$\uparrow$ & SSIM$\uparrow$ \\
\midrule
...
\bottomrule
\end{tabular}
\end{table}
```
- **Too Narrow -> Expand Padding or Column Descriptions**: Prefer `tabular*` with `@{\extracolsep{\fill}}`, slightly wider `\tabcolsep`, or clearer first-column labels so font size stays uniform across tables without distorting text.

---

## 6. Mathematical Equations

- **Diagnose with `.log` + PDF, Not Source Length**: Check `.log` for `Overfull \hbox ... detected at line N` (equations) and `in alignment at lines N--M` (`align`/tables). Also inspect the compiled PDF because `amsmath` can silently push `(N)` onto a new line below a slightly wide equation *without* emitting an `Overfull \hbox` warning.
- **Reserve Space for Equation Numbers**: Keep equation width slightly narrower than `\linewidth` so `(1)` stays inline on the right.
- **Break at Operators with `align`, Never Inside Terms**:
```latex
% Good: break before + / - / = and align cleanly, keeping (1) inline
\begin{align}
\mathcal{L}_{\text{total}} &= \lambda_{\text{rec}} \lVert \hat{x} - x \rVert_2^2
  + \lambda_{\text{perc}} \mathcal{L}_{\text{LPIPS}}(\hat{x}, x) \nonumber \\
  &\quad + \lambda_{\text{adv}} \mathbb{E}\big[\log(1 - D(\hat{x}))\big].
\label{eq:loss}
\end{align}
```
- Put `\nonumber` on intermediate lines so only the final logical line carries the number, leaving plenty of horizontal room at the right margin.

---

## Final Camera-Ready Sign-Off

Before finishing any paper polish:
- [ ] Zero altered numbers, units, claim strengths, equation semantics, or `\cite`/`\ref` targets; zero template hacks (`\vspace{-...}`, body font/margin/line-spacing edits).
- [ ] At 50% PDF zoom (viewing `contact_sheet.png` in an image viewer), every page reads as clean, even rectangular blocks.
- [ ] Zero paragraph tail lines under 50% width (aim 70%–80%+); zero single-line column/page-top widows.
- [ ] Zero legend-over-curve occlusions; multi-panel plots aligned in height and ticks.
- [ ] Diagrams form filled rectangles without L-shaped dead zones.
- [ ] No `\subsubsection` on short paragraphs; lists tightened; no long `\texttt{...}` forcing stretched lines.
- [ ] All tables share uniform font size and align with column/text margins; zero `in alignment at lines` overflow warnings.
- [ ] Zero equation numbers `(N)` pushed onto a separate line; zero `detected at line` overflow warnings.
