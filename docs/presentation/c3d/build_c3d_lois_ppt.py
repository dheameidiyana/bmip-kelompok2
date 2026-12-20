"""Build the C3-D (Lois) close-out deck.

Source of truth: evidence/benchmark/closeout_20261130T0715/matrix.csv,
evidence/benchmark/b1-compaction-probe_20261130T074543Z.json,
evidence/benchmark/b2-partition-probe_20261130T074543Z.json,
evidence/recovery/rto.csv, and evidence/compliance/index.md.

Run from the repo root:
    .\.venv\Scripts\python.exe docs\presentation\c3d\build_c3d_lois_ppt.py
"""

from __future__ import annotations

import csv
import json
import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image, ImageOps
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
ASSETS = OUT / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)

# Plain white palette.
BG = RGBColor(0xFF, 0xFF, 0xFF)
CARD = RGBColor(0xF8, 0xFA, 0xFC)
BORDER = RGBColor(0xE2, 0xE8, 0xF0)
INK = RGBColor(0x0F, 0x17, 0x2A)
SLATE = RGBColor(0x33, 0x41, 0x55)
MUTED = RGBColor(0x64, 0x74, 0x8B)
PINK = RGBColor(0xDB, 0x27, 0x77)
PINK_SOFT = RGBColor(0xFC, 0xE7, 0xF3)
TEAL = RGBColor(0x0D, 0x94, 0x88)
GREEN = RGBColor(0x16, 0xA3, 0x4A)
BLUE = RGBColor(0x25, 0x63, 0xEB)
AMBER = RGBColor(0xD9, 0x77, 0x06)
DARK = RGBColor(0x0F, 0x17, 0x2A)

FONT = "Segoe UI"
FONT_BOLD = "Segoe UI Semibold"

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def add_rect(slide, x, y, w, h, fill, line=None, rounded=False, radius=0.08):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(0.75)
    if rounded:
        try:
            shape.adjustments[0] = radius
        except Exception:
            pass
    shape.shadow.inherit = False
    return shape


def add_text(
    slide,
    x,
    y,
    w,
    h,
    text,
    size=14,
    color=SLATE,
    bold=False,
    font=FONT,
    align=PP_ALIGN.LEFT,
    anchor=MSO_ANCHOR.TOP,
    line_spacing=1.0,
    space_after=0,
):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    lines = text.split("\n")
    for idx, line in enumerate(lines):
        para = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        para.alignment = align
        para.line_spacing = line_spacing
        para.space_after = Pt(space_after)
        run = para.add_run()
        run.text = line
        run.font.name = font
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
    return box


def add_badge(slide, text, x=0.72, y=0.58, w=None, color=PINK_SOFT):
    if w is None:
        w = max(1.9, 0.11 * len(text) + 0.45)
    add_rect(slide, x, y, w, 0.31, color, rounded=True, radius=0.35)
    add_text(
        slide,
        x + 0.16,
        y + 0.065,
        w - 0.32,
        0.2,
        text,
        size=8.5,
        color=PINK,
        bold=True,
        font=FONT_BOLD,
    )


def add_footer(slide, page: int, total: int = 4):
    add_text(slide, 0.72, 6.98, 7.0, 0.22, "BMIP  ·  C3-D  ·  Lois", size=8, color=MUTED)
    add_text(
        slide,
        12.0,
        6.98,
        0.62,
        0.22,
        f"{page} / {total}",
        size=8,
        color=MUTED,
        align=PP_ALIGN.RIGHT,
    )


def add_page_number(slide, number: str, x=12.55):
    add_text(slide, x, 0.62, 0.5, 0.24, number, size=11, color=MUTED, align=PP_ALIGN.RIGHT)


def add_kpi(slide, x, y, w, h, label, value, sub, accent):
    add_rect(slide, x, y, w, h, CARD, line=BORDER, rounded=True, radius=0.09)
    add_rect(slide, x, y, 0.065, h, accent)
    add_text(slide, x + 0.24, y + 0.17, w - 0.4, 0.2, label, size=7.8, color=MUTED, bold=True)
    add_text(slide, x + 0.24, y + 0.38, w - 0.4, 0.46, value, size=22, color=accent, bold=True, font=FONT_BOLD)
    add_text(slide, x + 0.24, y + 0.86, w - 0.4, 0.3, sub, size=8, color=SLATE)


def crop_cover(src: Path, dst: Path, box: tuple[int, int]) -> Path:
    img = Image.open(src).convert("RGB")
    fitted = ImageOps.fit(img, box, method=Image.LANCZOS, centering=(0.5, 0.35))
    fitted.save(dst, quality=92)
    return dst


def make_rto_chart(path: Path) -> Path:
    rows = read_csv(ROOT / "evidence/recovery/rto.csv")
    labels, values, colors = [], [], []
    for row in reversed(rows):
        name = row["fault"]
        rto = row["rto_seconds"].strip()
        if not rto:
            value = 1.5
            label = f"{name} (skipped)"
            color = "#D9A441"
        else:
            value = float(rto)
            label = name
            color = "#16A34A" if row["status"] == "PASS" else "#D97706"
        labels.append(label)
        values.append(value)
        colors.append(color)

    fig, ax = plt.subplots(figsize=(7.4, 5.6), dpi=190)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    bars = ax.barh(labels, values, color=colors, height=0.62)
    for bar, value, label in zip(bars, values, labels):
        if "(skipped)" in label:
            ax.text(value + 1.2, bar.get_y() + bar.get_height() / 2, "n/a", va="center", ha="left", color="#D97706", fontsize=8.5)
        else:
            ax.text(value + 1.2, bar.get_y() + bar.get_height() / 2, f"{value:.1f}s", va="center", ha="left", color="#334155", fontsize=8.5)
    ax.set_xlim(0, 98)
    ax.set_xlabel("RTO (detik)", color="#64748B", fontsize=9)
    ax.tick_params(axis="x", colors="#64748B", labelsize=8)
    ax.tick_params(axis="y", colors="#0F172A", labelsize=9)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.grid(axis="x", color="#E2E8F0", linewidth=0.8, alpha=1.0)
    ax.set_axisbelow(True)
    ax.set_title("10 skenario fault  ·  8 PASS / 2 PARTIAL", color="#0F172A", fontsize=12, fontweight="bold", loc="left", pad=12)
    fig.tight_layout()
    fig.savefig(path, facecolor=fig.get_facecolor())
    plt.close(fig)
    return path


def build() -> Path:
    closeout = read_csv(ROOT / "evidence/benchmark/closeout_20261130T0715/matrix.csv")
    rows = {(r["scenario"], r["run"]): r for r in closeout}
    b1 = json.loads((ROOT / "evidence/benchmark/b1-compaction-probe_20261130T074543Z.json").read_text())
    b2 = json.loads((ROOT / "evidence/benchmark/b2-partition-probe_20261130T074543Z.json").read_text())

    dashboard = crop_cover(
        ROOT / "evidence/deploy/dashboard-c3d_20261129T200006Z.png",
        ASSETS / "dashboard-crop.png",
        (1300, 980),
    )
    catalog = crop_cover(
        ROOT / "evidence/deploy/catalog-c3d_20261129T200006Z.png",
        ASSETS / "catalog-crop.png",
        (1300, 980),
    )
    rto_chart = make_rto_chart(ASSETS / "rto.png")

    dq_s = float(rows[("dq-runtime", "1")]["duration_s"])
    train_s = float(rows[("training", "1")]["duration_s"])
    latest_p95 = max(float(rows[(f"api-latest", str(i))]["p95_ms"]) for i in (1, 2, 3))
    range_p95 = max(float(rows[(f"api-range-14d", str(i))]["p95_ms"]) for i in (1, 2, 3))
    inference = rows[("inference", "1")]["detail"]

    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank = prs.slide_layouts[6]

    # ---------------------------------------------------------------- slide 1
    s = prs.slides.add_slide(blank)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = BG
    add_rect(s, 0, 0, 0.16, 7.5, PINK)
    add_badge(s, "C3-D  ·  EVIDENCE & CLOSE-OUT", w=3.25)
    add_text(s, 0.72, 1.06, 8.1, 1.5, "Evidence Completion\n& Close-Out", size=38, color=INK, bold=True, font=FONT_BOLD, line_spacing=1.02)
    add_text(
        s,
        0.74,
        2.72,
        7.6,
        0.7,
        "Membuktikan kualitas data, 42 test, benchmark, fault injection,\ndan clean clone final sampai tag v1.0-demo.",
        size=13,
        color=SLATE,
        line_spacing=1.12,
    )
    add_rect(s, 0.74, 3.62, 4.6, 0.02, BORDER)
    add_text(s, 0.74, 3.8, 6.2, 0.28, "Lois  ·  Slot C3-D  ·  2026-11-30", size=11, color=SLATE, bold=True)
    add_text(s, 0.74, 4.14, 6.4, 0.24, "Commit 0bf5a53  ·  Tag c3-d-ok + v1.0-demo", size=8.5, color=MUTED)

    add_kpi(s, 8.35, 1.05, 1.98, 1.4, "DQ-01..08", "8/8", "sesuai harapan", TEAL)
    add_kpi(s, 10.48, 1.05, 1.98, 1.4, "T-01..T-42", "42", "41 PASS · 1 PARTIAL", GREEN)
    add_kpi(s, 8.35, 2.6, 1.98, 1.4, "FAULT + RTO", "8 / 2", "PASS / PARTIAL", BLUE)
    add_kpi(s, 10.48, 2.6, 1.98, 1.4, "EVIDENCE", "350", "file · 0 link mati", PINK)

    add_rect(s, 8.35, 4.2, 4.11, 1.55, CARD, line=BORDER, rounded=True, radius=0.09)
    add_text(s, 8.6, 4.38, 1.4, 0.2, "STATUS", size=7.8, color=MUTED, bold=True)
    add_text(s, 8.6, 4.6, 1.5, 0.42, "PASS", size=24, color=GREEN, bold=True, font=FONT_BOLD)
    add_text(s, 8.6, 5.12, 3.55, 0.48, "PR #5 merged; tag final dibuat.\nReview approval PR #5 masih terbuka.", size=9, color=SLATE, line_spacing=1.15)
    add_footer(s, 1)

    # ---------------------------------------------------------------- slide 2
    s = prs.slides.add_slide(blank)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = BG
    add_rect(s, 0, 0, 0.16, 7.5, PINK)
    add_badge(s, "BUKTI KUALITAS", w=2.05)
    add_text(s, 0.72, 0.98, 7.0, 0.9, "8 kasus DQ, 42 test,\nclean clone final", size=30, color=INK, bold=True, font=FONT_BOLD, line_spacing=1.04)
    add_page_number(s, "02")

    y = 2.05
    cards = [
        ("DQ-01..DQ-08", "8/8 PASS", "7 suite baseline hijau  ·  3 record quarantine", TEAL),
        ("SAPUAN T-01..T-42", "41 PASS + 1 PARTIAL", "T-42 ditutup 2026-11-30 menjadi PASS", GREEN),
        ("CLEAN CLONE T-25", "PASS", "volume baru  ·  168k replay  ·  doctor PASS", PINK),
    ]
    for label, value, sub, accent in cards:
        add_rect(s, 0.72, y, 6.25, 1.28, CARD, line=BORDER, rounded=True, radius=0.09)
        add_rect(s, 0.72, y, 0.06, 1.28, accent)
        add_text(s, 0.98, y + 0.17, 3.4, 0.2, label, size=8, color=MUTED, bold=True)
        add_text(s, 0.98, y + 0.4, 5.7, 0.42, value, size=18, color=accent, bold=True, font=FONT_BOLD)
        add_text(s, 0.98, y + 0.9, 5.7, 0.26, sub, size=9, color=SLATE)
        y += 1.48

    add_text(s, 0.74, 6.48, 6.3, 0.26, "Sumber: evidence/compliance/index.md · dq/dq_report_c3d · deploy/clean-clone-final", size=7.5, color=MUTED)

    add_rect(s, 7.55, 1.82, 5.05, 4.25, CARD, line=BORDER, rounded=True, radius=0.04)
    pic = s.shapes.add_picture(str(dashboard), Inches(7.7), Inches(1.97), width=Inches(4.75))
    pic.height = Inches(4.75 * 980 / 1300)
    add_text(s, 7.75, 6.22, 4.7, 0.24, "Dashboard final T-25 (clean clone)", size=8, color=MUTED)
    add_footer(s, 2)

    # ---------------------------------------------------------------- slide 3
    s = prs.slides.add_slide(blank)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = BG
    add_rect(s, 0, 0, 0.16, 7.5, PINK)
    add_badge(s, "BENCHMARK & RESILIENSI", w=2.85)
    add_text(s, 0.72, 0.98, 7.4, 0.65, "Target performa dan RTO", size=30, color=INK, bold=True, font=FONT_BOLD)
    add_page_number(s, "03")

    stats = [
        ("DQ RUNTIME", f"{dq_s:.1f} s", "target <= 120 s", TEAL),
        ("TRAINING", f"{train_s:.1f} s", "target <= 300 s", GREEN),
        ("INFERENCE", "100/100", "status ok", PINK),
        ("API LATEST", f"{latest_p95:.0f} ms", "p95 target < 300 ms", BLUE),
        ("API RANGE 14D", f"{range_p95:.0f} ms", "p95 target < 2.000 ms", AMBER),
        ("B1 COMPACTION", f"{b1['files_before']} -> {b1['files_after']}", f"{b1['elapsed_ms']:.0f} ms rewrite", TEAL),
        ("B2 PARTITION", f"{b2['speedup']:.1f}x", f"{b2['full_ms']:.0f} vs {b2['pruned_ms']:.0f} ms", GREEN),
        ("COLD CACHE", "29 ms", "first latest call", BLUE),
    ]
    x0, y0, w, h = 0.72, 1.82, 2.95, 1.1
    for i, (label, value, sub, accent) in enumerate(stats):
        col, row = i % 2, i // 2
        x = x0 + col * (w + 0.22)
        y = y0 + row * (h + 0.18)
        add_rect(s, x, y, w, h, CARD, line=BORDER, rounded=True, radius=0.1)
        add_text(s, x + 0.2, y + 0.13, w - 0.32, 0.18, label, size=7.2, color=MUTED, bold=True)
        add_text(s, x + 0.2, y + 0.33, w - 0.32, 0.36, value, size=17, color=accent, bold=True, font=FONT_BOLD)
        add_text(s, x + 0.2, y + 0.73, w - 0.32, 0.22, sub, size=7.6, color=SLATE)

    add_rect(s, 6.95, 1.78, 5.7, 4.78, CARD, line=BORDER, rounded=True, radius=0.04)
    s.shapes.add_picture(str(rto_chart), Inches(7.05), Inches(1.9), width=Inches(5.5))
    add_text(s, 7.1, 6.18, 5.3, 0.26, "Sumber: evidence/recovery/rto.csv · closeout matrix 2026-11-30 · probe B1/B2", size=7.2, color=MUTED)
    add_footer(s, 3)

    # ---------------------------------------------------------------- slide 4
    s = prs.slides.add_slide(blank)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = BG
    add_rect(s, 0, 0, 0.16, 7.5, PINK)
    add_badge(s, "PENUTUP", w=1.55)
    add_text(s, 0.72, 0.98, 7.2, 0.65, "Status akhir dan sisa yang tercatat", size=28, color=INK, bold=True, font=FONT_BOLD)
    add_page_number(s, "04")

    add_rect(s, 0.72, 1.82, 3.55, 3.55, CARD, line=BORDER, rounded=True, radius=0.06)
    add_rect(s, 0.72, 1.82, 0.06, 3.55, GREEN)
    add_text(s, 0.98, 2.02, 3.0, 0.22, "SELESAI", size=8, color=GREEN, bold=True)
    add_text(s, 0.98, 2.28, 3.0, 0.3, "Sudah terbukti", size=14, color=INK, bold=True, font=FONT_BOLD)
    done = [
        "DQ-01..DQ-08  8/8",
        "42 test sweep",
        "Benchmark B1-B4",
        "10 fault + RTO",
        "Clean clone T-25",
        "Evidence 350 file",
        "Tag v1.0-demo",
    ]
    add_text(s, 0.98, 2.72, 3.0, 2.4, "\n".join(done), size=10.5, color=SLATE, line_spacing=1.45)

    add_rect(s, 4.5, 1.82, 3.9, 3.55, CARD, line=BORDER, rounded=True, radius=0.06)
    add_rect(s, 4.5, 1.82, 0.06, 3.55, AMBER)
    add_text(s, 4.76, 2.02, 3.3, 0.22, "SISA / PARTIAL", size=8, color=AMBER, bold=True)
    add_text(s, 4.76, 2.28, 3.3, 0.3, "Dengan alasan tertulis", size=14, color=INK, bold=True, font=FONT_BOLD)
    gaps = [
        "Retention produksi dry-run",
        "GX Data Docs static",
        "B1 < target 128 MB",
        "Cold cache = process only",
        "Spek.md tidak ada",
    ]
    add_text(s, 4.76, 2.72, 3.4, 2.0, "\n".join(f"- {g}" for g in gaps), size=10, color=SLATE, line_spacing=1.35)

    add_rect(s, 0.72, 5.6, 7.68, 0.92, CARD, line=BORDER, rounded=True, radius=0.12)
    add_rect(s, 0.72, 5.6, 0.06, 0.92, PINK)
    add_text(s, 0.98, 5.76, 7.1, 0.24, "SATU ITEM PROSES TERBUKA", size=7.8, color=PINK, bold=True)
    add_text(s, 0.98, 6.0, 7.1, 0.34, "Review approval PR #5 (DoD 3.1) belum masuk saat evidence freeze.", size=10.5, color=SLATE)

    add_rect(s, 8.6, 1.82, 4.05, 4.7, CARD, line=BORDER, rounded=True, radius=0.04)
    pic = s.shapes.add_picture(str(catalog), Inches(8.75), Inches(1.97), width=Inches(3.75))
    pic.height = Inches(3.75 * 980 / 1300)
    add_text(s, 8.8, 6.18, 3.7, 0.24, "Catalog 11 dataset (final T-25)", size=7.6, color=MUTED)
    add_footer(s, 4)

    out = Path(os.environ.get("BMIP_PPT_OUT", OUT / "c3-d-lois-slides.pptx"))
    prs.save(out)
    return out


if __name__ == "__main__":
    path = build()
    print(path)
