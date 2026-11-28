#!/usr/bin/env python3
"""Audit LaTeX sources, compile logs, and compiled PDFs for uneven whitespace smells."""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys

LOG_HBOX_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(r"^(Overfull|Underfull) \\hbox \(([^)]+)\) in paragraph at lines? (\d+(?:--\d+)?)"),
        "正文",
    ),
    (
        re.compile(r"^(Overfull|Underfull) \\hbox \(([^)]+)\) detected at lines? (\d+(?:--\d+)?)"),
        "公式",
    ),
    (
        re.compile(r"^(Overfull|Underfull) \\hbox \(([^)]+)\) in alignment at lines? (\d+(?:--\d+)?)"),
        "表格",
    ),
]

EQ_NUMBER_RE = re.compile(r"^\(\d+(?:\.\d+)*[a-zA-Z]?\)$|^\([A-Z]\.\d+(?:\.\d+)*\)$")
CAPTION_RE = re.compile(r"^(?:Fig\.?|Figure|Table|Tab\.?|Algorithm|Alg\.?|Listing)\s*\d*\b", re.IGNORECASE)
PAGE_NUM_RE = re.compile(r"^(?:-?\s*\d+\s*-?|[ivxlcdmIVXLCDM]+|Page\s+\d+)$")
HEADING_RE = re.compile(
    r"^(?:\d+(?:\.\d+)*\.?\s+\S|[A-Z]\.\s+\S|(?:Abstract|Introduction|Related\s+Work|Background|"
    r"Method|Methodology|Approach|Experiments?|Evaluation|Results?|Discussion|Conclusion|Conclusions|"
    r"References|Acknowledgments?|Appendix\s+[A-Z0-9]+|CRediT\s+authorship|Declaration\s+of|Funding|"
    r"Data\s+availability)\b)",
    re.IGNORECASE,
)
LIST_ITEM_RE = re.compile(r"^(?:[•\-\*▪◦]|\d+[.)]|\([a-zA-Z0-9]+\)|\[\d+\])\s+")
SETLIST_RE = re.compile(r"\\setlist\s*(?:\[([^\]]*)\])?\s*\{([^}]*)\}", re.DOTALL)
COMPACT_LIST_KEYS = ("nosep", "itemsep", "leftmargin", "topsep", "partopsep", "parsep")
UNIT_TOKEN_RE = re.compile(r"^(?:\(?(?:%|ms|nm|um|μm|mm|cm|GHz|THz|s|Hz|dB|layers?)\)?|[±×*∗/–—-]+)$", re.IGNORECASE)


@dataclass
class Finding:
    location: str
    category: str
    detail: str
    severity: str = "confirmed"  # "confirmed" | "suspect"


def collect_tex_files(target: Path) -> list[Path]:
    if target.is_file():
        return [target]
    if target.is_dir():
        return sorted(target.rglob("*.tex"))
    return []


def strip_tex_comment(line: str) -> str:
    """Remove unescaped % comments from a TeX line."""
    escaped = False
    for idx, ch in enumerate(line):
        if ch == "\\" and not escaped:
            escaped = True
            continue
        if ch == "%" and not escaped:
            return line[:idx]
        escaped = False
    return line


def strip_comments_from_text(text: str) -> str:
    return "\n".join(strip_tex_comment(line) for line in text.splitlines())


def detect_global_setlist(tex_files: list[Path], target: Path) -> set[str]:
    """Scan the full source tree for global \\setlist configuration."""
    scan_files = list(tex_files)
    if target.is_file():
        sibling_tex = sorted(target.parent.glob("*.tex"))
        seen = set(scan_files)
        for p in sibling_tex:
            if p not in seen:
                scan_files.append(p)

    compacted_envs: set[str] = set()
    for path in scan_files:
        clean_text = strip_comments_from_text(path.read_text(encoding="utf-8", errors="replace"))
        for m in SETLIST_RE.finditer(clean_text):
            opt, props = m.group(1), m.group(2)
            if not any(k in props for k in COMPACT_LIST_KEYS):
                continue
            if opt is None or not opt.strip() or opt.strip().isdigit():
                compacted_envs.update({"itemize", "enumerate"})
                continue
            lowered = opt.lower()
            if "itemize" in lowered:
                compacted_envs.add("itemize")
            if "enumerate" in lowered:
                compacted_envs.add("enumerate")
    return compacted_envs


def scan_tex_file(path: Path, root: Path, global_compacted_envs: set[str]) -> list[Finding]:
    findings: list[Finding] = []
    rel = path.relative_to(root) if path != root else path.name
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()

    for lineno, raw in enumerate(lines, start=1):
        line = strip_tex_comment(raw)
        if not line.strip():
            continue

        loc = f"{rel}:{lineno}"

        if re.search(r"\\subsubsection\*?\s*\{", line):
            findings.append(Finding(
                loc,
                "Sections",
                "Uses \\subsubsection{...}; consider \\paragraph{...} or \\noindent\\textbf{...} for short blocks.",
                severity="confirmed",
            ))

        for m in re.finditer(r"\\texttt\{([^}]{12,})\}", line):
            token = m.group(1)
            if any(sym in token for sym in ("(", ")", "_", "::", ".")):
                findings.append(Finding(
                    loc,
                    "Prose/Code",
                    f"Long non-breaking \\texttt{{{token}}} may stretch word spacing; prefer math symbols or prose.",
                    severity="suspect",
                ))

        list_match = re.search(r"\\begin\{(itemize|enumerate)\}(?!\s*\[)", line)
        if list_match:
            env_name = list_match.group(1)
            if env_name not in global_compacted_envs:
                findings.append(Finding(
                    loc,
                    "Lists",
                    f"Uncompacted {env_name} without [...] options or global \\setlist; tighten via enumitem.",
                    severity="confirmed",
                ))

    return findings


def scan_log_file(log_path: Path) -> list[Finding]:
    findings: list[Finding] = []
    if not log_path.is_file():
        return [Finding(str(log_path), "Log", "Log file not found.", severity="suspect")]

    lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
    for idx, line in enumerate(lines, start=1):
        for pattern, category_label in LOG_HBOX_PATTERNS:
            m = pattern.search(line)
            if m:
                kind, amount, tex_lines = m.groups()
                findings.append(Finding(
                    f"{log_path.name}:{idx}",
                    f"{kind} hbox ({category_label})",
                    f"{amount} at TeX line(s) {tex_lines}",
                    severity="confirmed",
                ))
                break
    return findings


def render_pdf_preview(
    pdf_path: Path,
    out_dir: Path,
    scale: float,
    runt_threshold: float,
    columns_mode: str,
) -> tuple[list[Path], list[Finding]]:
    """Render PDF pages at 50% scale and run PDF layout checks if PyMuPDF or pdftoppm exists."""
    out_dir.mkdir(parents=True, exist_ok=True)
    rendered: list[Path] = []
    findings: list[Finding] = []

    try:
        import fitz  # type: ignore
    except ImportError:
        fitz = None

    if fitz is not None:
        doc = fitz.open(pdf_path)
        body_font, body_size = detect_body_fingerprint(doc)
        matrix = fitz.Matrix(scale, scale)
        for i, page in enumerate(doc, start=1):
            pix = page.get_pixmap(matrix=matrix, alpha=False)
            page_png = out_dir / f"page_{i:02d}.png"
            pix.save(page_png)
            rendered.append(page_png)
            findings.extend(
                check_pdf_page_layout(page, i, runt_threshold, columns_mode, body_font, body_size)
            )

        sheet_path = build_contact_sheet_with_pillow(rendered, out_dir / "contact_sheet.png")
        if sheet_path:
            rendered.insert(0, sheet_path)
        return rendered, findings

    pdftoppm = shutil.which("pdftoppm")
    if pdftoppm:
        dpi = max(36, int(round(72 * scale)))
        prefix = out_dir / "page"
        subprocess.run([pdftoppm, "-png", "-r", str(dpi), str(pdf_path), str(prefix)], check=True)
        rendered = sorted(out_dir.glob("page-*.png"))
        sheet_path = build_contact_sheet_with_pillow(rendered, out_dir / "contact_sheet.png")
        if sheet_path:
            rendered.insert(0, sheet_path)
        findings.append(Finding(
            str(pdf_path),
            "PDF Analysis",
            "Rendered via pdftoppm; install `pymupdf` to enable automated runt/widow/equation-number text checks.",
            severity="suspect",
        ))
        return rendered, findings

    findings.append(Finding(
        str(pdf_path),
        "PDF Preview",
        "Neither PyMuPDF (fitz) nor pdftoppm is installed; install `pip install pymupdf` or install Poppler (`pdftoppm`).",
        severity="suspect",
    ))
    return rendered, findings


def detect_body_fingerprint(doc: object) -> tuple[str, float]:
    """Identify the dominant (font_name, font_size) of body text across the whole PDF."""
    counts: Counter[tuple[str, float]] = Counter()
    for page in doc:  # type: ignore[attr-defined]
        try:
            data = page.get_text("dict")
        except Exception:
            continue
        for block in data.get("blocks", []):
            if block.get("type") != 0:
                continue
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    txt = span.get("text", "")
                    n_chars = sum(1 for ch in txt if not ch.isspace())
                    if n_chars == 0:
                        continue
                    font = str(span.get("font", ""))
                    size = round(float(span.get("size", 0.0)), 1)
                    if font and size >= 7.0:
                        counts[(font, size)] += n_chars
    if not counts:
        return ("", 0.0)
    return counts.most_common(1)[0][0]


def _block_matches_body_fingerprint(block: dict, body_font: str, body_size: float) -> bool:
    """True if >= 60% of non-whitespace chars match the document body font and size (+/-0.5pt)."""
    if not body_font or body_size <= 0.0:
        return True
    total = 0
    matched = 0
    for line in block.get("lines", []):
        for span in line.get("spans", []):
            txt = span.get("text", "")
            n_chars = sum(1 for ch in txt if not ch.isspace())
            if n_chars == 0:
                continue
            total += n_chars
            font = str(span.get("font", ""))
            size = float(span.get("size", 0.0))
            if font == body_font and abs(size - body_size) <= 0.5:
                matched += n_chars
    return total > 0 and (matched / total) >= 0.60


def _rects_intersect(a: tuple[float, float, float, float], b: tuple[float, float, float, float], pad: float = 0.0) -> bool:
    return not (a[2] + pad < b[0] or b[2] + pad < a[0] or a[3] + pad < b[1] or b[3] + pad < a[1])


def _cluster_rects(rects: list[tuple[float, float, float, float]], pad: float = 8.0) -> list[tuple[float, float, float, float]]:
    clusters = list(rects)
    merged = True
    while merged:
        merged = False
        next_clusters: list[tuple[float, float, float, float]] = []
        used = [False] * len(clusters)
        for i in range(len(clusters)):
            if used[i]:
                continue
            cur = clusters[i]
            used[i] = True
            changed = True
            while changed:
                changed = False
                for j in range(i + 1, len(clusters)):
                    if not used[j] and _rects_intersect(cur, clusters[j], pad=pad):
                        cur = (
                            min(cur[0], clusters[j][0]),
                            min(cur[1], clusters[j][1]),
                            max(cur[2], clusters[j][2]),
                            max(cur[3], clusters[j][3]),
                        )
                        used[j] = True
                        changed = True
                        merged = True
            next_clusters.append(cur)
        clusters = next_clusters
    return clusters


def _collect_excluded_regions(page: object, page_w: float, page_h: float) -> list[tuple[float, float, float, float]]:
    """Collect table bboxes, bitmap image bboxes, and clustered vector-drawing figure regions."""
    excluded: list[tuple[float, float, float, float]] = []

    if hasattr(page, "find_tables"):
        try:
            tables_obj = page.find_tables()  # type: ignore[attr-defined]
            tables = getattr(tables_obj, "tables", tables_obj)
            for tab in tables:
                bbox = getattr(tab, "bbox", None)
                if bbox and len(bbox) == 4:
                    excluded.append((float(bbox[0]), float(bbox[1]), float(bbox[2]), float(bbox[3])))
        except Exception:
            pass

    if hasattr(page, "get_image_info"):
        try:
            for img in page.get_image_info():  # type: ignore[attr-defined]
                bbox = img.get("bbox")
                if bbox and len(bbox) == 4:
                    excluded.append((float(bbox[0]), float(bbox[1]), float(bbox[2]), float(bbox[3])))
        except Exception:
            pass

    if hasattr(page, "get_drawings"):
        try:
            raw_draw_rects: list[tuple[float, float, float, float]] = []
            for d in page.get_drawings():  # type: ignore[attr-defined]
                rect = d.get("rect")
                if not rect:
                    continue
                x0, y0, x1, y1 = float(rect[0]), float(rect[1]), float(rect[2]), float(rect[3])
                w, h = x1 - x0, y1 - y0
                if w < 5.0 or h < 5.0 or (w * h) < 64.0:
                    continue
                if w >= page_w * 0.95 and h >= page_h * 0.95:
                    continue
                raw_draw_rects.append((x0, y0, x1, y1))

            for cluster in _cluster_rects(raw_draw_rects, pad=8.0):
                cw = cluster[2] - cluster[0]
                ch = cluster[3] - cluster[1]
                if cw >= 60.0 and ch >= 40.0 and not (cw >= page_w * 0.95 and ch >= page_h * 0.95):
                    excluded.append(cluster)
        except Exception:
            pass

    return excluded


def _in_excluded_region(bbox: tuple[float, float, float, float], regions: list[tuple[float, float, float, float]]) -> bool:
    bx0, by0, bx1, by1 = bbox
    cx = (bx0 + bx1) * 0.5
    cy = (by0 + by1) * 0.5
    b_area = max(1.0, (bx1 - bx0) * (by1 - by0))
    for rx0, ry0, rx1, ry1 in regions:
        if rx0 <= cx <= rx1 and ry0 <= cy <= ry1:
            return True
        ix = max(0.0, min(bx1, rx1) - max(bx0, rx0))
        iy = max(0.0, min(by1, ry1) - max(by0, ry0))
        if (ix * iy) / b_area > 0.40:
            return True
    return False


def _is_numeric_or_unit_block(text: str) -> bool:
    tokens = text.split()
    if not tokens:
        return True
    num_like = sum(1 for tok in tokens if any(ch.isdigit() for ch in tok) or UNIT_TOKEN_RE.match(tok))
    return (num_like / len(tokens)) >= 0.50


def _line_text_and_style(line_dict: dict) -> tuple[str, float, bool]:
    spans = line_dict.get("spans", [])
    text = "".join(span.get("text", "") for span in spans).strip()
    sizes = [float(span.get("size", 0.0)) for span in spans if span.get("text", "").strip()]
    avg_size = sum(sizes) / len(sizes) if sizes else 0.0
    non_empty_spans = [s for s in spans if s.get("text", "").strip()]
    is_bold = bool(non_empty_spans) and all(
        (int(s.get("flags", 0)) & 16) or ("bold" in str(s.get("font", "")).lower())
        for s in non_empty_spans
    )
    return text, avg_size, is_bold


def _vertical_overlap_in_column(
    target_bbox: tuple[float, float, float, float],
    line_records: list[dict],
    col_min: float,
    col_max: float,
) -> bool:
    """Return True if another non-identical line shares the same horizontal band in the column."""
    tx0, ty0, tx1, ty1 = target_bbox
    th = max(1.0, ty1 - ty0)
    for rec in line_records:
        bbox = rec["bbox"]
        if bbox == target_bbox or not rec["text"]:
            continue
        bx0, by0, bx1, by1 = bbox
        cx = (bx0 + bx1) * 0.5
        if cx < col_min or cx > col_max:
            continue
        overlap = min(ty1, by1) - max(ty0, by0)
        if overlap > 0.3 * min(th, max(1.0, by1 - by0)):
            return True
    return False


def _is_excluded_top_line(text: str, font_size: float, is_bold: bool, body_size: float) -> bool:
    if not text:
        return True
    if PAGE_NUM_RE.match(text):
        return True
    if CAPTION_RE.match(text):
        return True
    if EQ_NUMBER_RE.match(text):
        return True
    if HEADING_RE.match(text):
        return True
    if body_size > 0 and font_size > body_size * 1.08:
        return True
    if is_bold and not text.endswith((".", "!", "?")):
        return True
    return False


def check_pdf_page_layout(
    page: object,
    page_num: int,
    runt_threshold: float,
    columns_mode: str,
    body_font: str,
    body_size: float,
) -> list[Finding]:
    """Check a PDF page using body-font fingerprint, table/figure masks, and column detection."""
    findings: list[Finding] = []
    try:
        data = page.get_text("dict")  # type: ignore[attr-defined]
        rect = page.rect  # type: ignore[attr-defined]
        page_w = float(rect.width)
        page_h = float(rect.height)
    except Exception:
        return findings

    excluded_regions = _collect_excluded_regions(page, page_w, page_h)
    text_blocks = [b for b in data.get("blocks", []) if b.get("type") == 0 and b.get("lines")]

    body_blocks: list[dict] = []
    line_records: list[dict] = []

    for b_idx, block in enumerate(text_blocks):
        bx0, by0, bx1, by1 = (float(v) for v in block["bbox"])
        in_header_footer = by0 < page_h * 0.08 or by1 > page_h * 0.92
        in_table_or_fig = _in_excluded_region((bx0, by0, bx1, by1), excluded_regions)
        is_body_fp = _block_matches_body_fingerprint(block, body_font, body_size)
        block_text = " ".join(_line_text_and_style(ln)[0] for ln in block["lines"]).strip()
        is_num_unit = _is_numeric_or_unit_block(block_text)

        is_body_prose = (not in_header_footer) and (not in_table_or_fig) and is_body_fp and (not is_num_unit)
        if is_body_prose:
            body_blocks.append(block)

        n_lines = len(block["lines"])
        for l_idx, line in enumerate(block["lines"]):
            text, size, is_bold = _line_text_and_style(line)
            if text:
                line_records.append({
                    "bbox": tuple(float(v) for v in line["bbox"]),
                    "text": text,
                    "size": size,
                    "is_bold": is_bold,
                    "block_idx": b_idx,
                    "block_bbox": (bx0, by0, bx1, by1),
                    "line_idx": l_idx,
                    "block_lines": n_lines,
                    "is_body_prose": is_body_prose,
                    "in_table_or_fig": in_table_or_fig,
                })

    # Determine single vs two-column layout from body prose blocks only
    mid_x = page_w * 0.5
    left_body = [b for b in body_blocks if b["bbox"][2] <= page_w * 0.53]
    right_body = [b for b in body_blocks if b["bbox"][0] >= page_w * 0.47]
    if columns_mode == "1":
        is_two_col = False
    elif columns_mode == "2":
        is_two_col = True
    else:
        is_two_col = (
            len(left_body) >= 2
            and len(right_body) >= 2
            and all((b["bbox"][2] - b["bbox"][0]) < page_w * 0.55 for b in body_blocks)
        )

    # Estimate effective text column widths
    def _col_text_width(blocks: list[dict], fallback_w: float) -> float:
        widths = [b["bbox"][2] - b["bbox"][0] for b in blocks if (b["bbox"][2] - b["bbox"][0]) >= 120]
        return max(widths) if widths else fallback_w

    full_col_w = _col_text_width(body_blocks, page_w * 0.68)
    left_col_w = _col_text_width(left_body, page_w * 0.40)
    right_col_w = _col_text_width(right_body, page_w * 0.40)

    # 1. Displaced equation numbers (3-condition check)
    for rec in line_records:
        text = rec["text"]
        if not EQ_NUMBER_RE.match(text) or rec["in_table_or_fig"]:
            continue
        x0, y0, x1, y1 = rec["bbox"]
        if y0 < page_h * 0.08 or y1 > page_h * 0.92:
            continue

        if is_two_col:
            in_left = (x0 + x1) * 0.5 < mid_x
            col_min, col_max = (0.0, page_w * 0.53) if in_left else (page_w * 0.47, page_w)
            col_w = left_col_w if in_left else right_col_w
        else:
            col_min, col_max = 0.0, page_w
            col_w = full_col_w

        # Condition 1: (N) sits alone on its own horizontal line
        if _vertical_overlap_in_column(rec["bbox"], line_records, col_min, col_max):
            continue

        # Find the immediately preceding line above (N) in the same column
        line_h = max(8.0, y1 - y0)
        above = [
            other for other in line_records
            if other["bbox"] != rec["bbox"]
            and not other["in_table_or_fig"]
            and not EQ_NUMBER_RE.match(other["text"])
            and col_min <= (other["bbox"][0] + other["bbox"][2]) * 0.5 <= col_max
            and other["bbox"][3] <= y0 + 2.0
            and (y0 - other["bbox"][3]) <= 3.0 * line_h
        ]
        if not above:
            continue
        prev = max(above, key=lambda r: r["bbox"][3])

        # Condition 2: preceding line is equation content (not normal prose ending a sentence) and >= 85% width
        prev_w = prev["bbox"][2] - prev["bbox"][0]
        looks_like_eq = (not prev["is_body_prose"]) or any(op in prev["text"] for op in ("=", "+", "−", "∑", "∫"))
        if not looks_like_eq or prev_w < 0.85 * col_w:
            continue

        # Condition 3: (N) appears strictly below the last line of that equation block
        if rec["block_idx"] == prev["block_idx"]:
            if rec["line_idx"] != rec["block_lines"] - 1 or y0 < prev["bbox"][3] - 1.0:
                continue
        elif y0 < prev["block_bbox"][3] - 2.0:
            continue

        findings.append(Finding(
            f"PDF p.{page_num}",
            "Displaced Equation Number",
            f"Equation number `{text}` pushed below wide line ({prev_w / col_w:.0%} width): \"{prev['text']}\"",
            severity="confirmed",
        ))

    # 2. Body-prose runt paragraph tail lines
    for block in body_blocks:
        lines = block["lines"]
        if len(lines) < 3:
            continue
        bx0, _, bx1, _ = block["bbox"]
        block_w = bx1 - bx0
        if block_w < 120:
            continue
        first_text, first_size, first_bold = _line_text_and_style(lines[0])
        if CAPTION_RE.match(first_text) or LIST_ITEM_RE.match(first_text) or HEADING_RE.match(first_text):
            continue
        if body_size > 0 and first_size > body_size * 1.08 and first_bold:
            continue

        last = lines[-1]
        lx0, _, lx1, _ = last["bbox"]
        last_w = lx1 - lx0
        last_text, _, _ = _line_text_and_style(last)
        ratio = last_w / block_w
        if last_text and ratio < runt_threshold:
            sev = "confirmed" if ratio < 0.25 else "suspect"
            findings.append(Finding(
                f"PDF p.{page_num}",
                "Possible Runt Line",
                f"Paragraph tail is {ratio:.0%} width (< {runt_threshold:.0%}): \"{last_text}\"",
                severity=sev,
            ))

    # 3. Column-top / page-top single-line widow check (body blocks only; skip page 1 frontmatter)
    columns = [("Left Col", left_body), ("Right Col", right_body)] if is_two_col else [("Page", body_blocks)]
    for col_idx, (col_label, col_blocks) in enumerate(columns):
        if page_num == 1 and col_idx == 0:
            continue
        candidates = []
        for block in sorted(col_blocks, key=lambda b: (b["bbox"][1], b["bbox"][0])):
            first_text, first_size, first_bold = _line_text_and_style(block["lines"][0])
            if _is_excluded_top_line(first_text, first_size, first_bold, body_size):
                continue
            if LIST_ITEM_RE.match(first_text):
                continue
            if not any(ch.isalpha() for ch in first_text):
                continue
            candidates.append(block)

        if candidates and len(candidates[0]["lines"]) == 1:
            top_text, _, _ = _line_text_and_style(candidates[0]["lines"][0])
            findings.append(Finding(
                f"PDF p.{page_num} ({col_label})",
                "Top Single-Line Widow",
                f"Top body block has only 1 line: \"{top_text}\"",
                severity="suspect",
            ))

    return findings


def build_contact_sheet_with_pillow(page_pngs: list[Path], out_path: Path) -> Path | None:
    if not page_pngs:
        return None
    try:
        from PIL import Image, ImageDraw  # type: ignore
    except ImportError:
        return None

    opened = [Image.open(p) for p in page_pngs]
    try:
        cols = min(4, len(opened))
        rows = math.ceil(len(opened) / cols)
        cell_w = max(im.width for im in opened)
        cell_h = max(im.height for im in opened)
        pad = 16
        sheet = Image.new("RGB", (cols * cell_w + (cols + 1) * pad, rows * cell_h + (rows + 1) * pad), (240, 240, 240))
        draw = ImageDraw.Draw(sheet)

        for idx, im in enumerate(opened):
            r, c = divmod(idx, cols)
            x = pad + c * (cell_w + pad)
            y = pad + r * (cell_h + pad)
            sheet.paste(im, (x, y))
            draw.rectangle([x, y, x + im.width - 1, y + im.height - 1], outline=(180, 180, 180), width=1)
        sheet.save(out_path)
        return out_path
    finally:
        for im in opened:
            im.close()


def _print_findings_table(title: str, items: list[Finding]) -> None:
    print(f"## {title} ({len(items)})\n")
    if not items:
        print("None.\n")
        return
    print("| Location | Category | Detail |")
    print("| :--- | :--- | :--- |")
    for f in items:
        detail = f.detail.replace("|", "\\|")
        print(f"| `{f.location}` | {f.category} | {detail} |")
    print()


def print_report(findings: list[Finding], rendered: list[Path]) -> None:
    print("# Paper Layout Audit Report\n")
    if rendered:
        print("## Rendered Previews")
        for path in rendered:
            print(f"- `{path}`")
        print()

    if not findings:
        print("No automated layout warnings detected. Still inspect the 50% contact sheet visually.")
        return

    confirmed = [f for f in findings if f.severity == "confirmed"]
    suspect = [f for f in findings if f.severity != "confirmed"]
    _print_findings_table("确认问题", confirmed)
    _print_findings_table("可疑项（需人工看图核实）", suspect)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Audit LaTeX sources, compile logs, and PDFs for uneven whitespace issues."
    )
    parser.add_argument("--tex", type=Path, help="Path to a .tex file or directory of .tex files.")
    parser.add_argument("--log", type=Path, help="Path to LaTeX compilation .log file.")
    parser.add_argument("--pdf", type=Path, help="Path to compiled .pdf file for 50%% preview rendering.")
    parser.add_argument("--out", type=Path, default=Path("layout_preview"), help="Output directory for rendered PNGs.")
    parser.add_argument("--scale", type=float, default=1.0, help="Render scale factor (1.0 = 72 DPI, ~50%% screen size).")
    parser.add_argument(
        "--runt-threshold",
        type=float,
        default=0.50,
        help="Minimum paragraph tail-line width ratio before flagging a runt line (default: 0.50).",
    )
    parser.add_argument(
        "--columns",
        choices=("auto", "1", "2"),
        default="auto",
        help="Column layout for PDF checks: auto, 1 (single-column), or 2 (two-column). Default: auto.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv if argv is not None else sys.argv[1:])
    if not any((args.tex, args.log, args.pdf)):
        print("Specify at least one of --tex, --log, or --pdf. Run with --help for usage.", file=sys.stderr)
        return 2
    if not (0.0 < args.runt_threshold <= 1.0):
        print("--runt-threshold must be in (0.0, 1.0].", file=sys.stderr)
        return 2

    findings: list[Finding] = []
    rendered: list[Path] = []

    if args.tex:
        tex_files = collect_tex_files(args.tex)
        if not tex_files:
            findings.append(Finding(str(args.tex), "TeX", "No .tex files found.", severity="suspect"))
        else:
            global_compacted_envs = detect_global_setlist(tex_files, args.tex)
            root_dir = args.tex if args.tex.is_dir() else args.tex.parent
            for tf in tex_files:
                findings.extend(scan_tex_file(tf, root_dir, global_compacted_envs))

    if args.log:
        findings.extend(scan_log_file(args.log))

    if args.pdf:
        if args.pdf.is_file():
            rendered, pdf_findings = render_pdf_preview(
                args.pdf, args.out, args.scale, args.runt_threshold, args.columns
            )
            findings.extend(pdf_findings)
        else:
            findings.append(Finding(str(args.pdf), "PDF", "PDF file not found.", severity="suspect"))

    print_report(findings, rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
