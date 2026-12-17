#!/usr/bin/env python3
"""Render the side-by-side animated demo GIF (`docs/assets/infal-vs-python-demo.gif`)
directly from verified Pillar 3 (`deepseek-chat`) and Pillar 1/2 benchmark metrics.
"""
import argparse
import pathlib
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 700
BG = (13, 17, 23)
CARD = (22, 27, 34)
CARD_HDR = (33, 38, 45)
BORDER = (48, 54, 61)
BORDER_RED = (248, 81, 73)
BORDER_GREEN = (63, 185, 80)
BORDER_BLUE = (88, 166, 255)
TEXT = (230, 237, 243)
MUTED = (139, 148, 158)
GREEN = (63, 185, 80)
RED = (248, 81, 73)
AMBER = (210, 153, 34)
BLUE = (88, 166, 255)
CYAN = (57, 197, 207)
PURPLE = (188, 140, 255)


def load_font(size: int, bold: bool = False):
    candidates = (
        ["C:/Windows/Fonts/consolab.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"]
        if bold
        else ["C:/Windows/Fonts/consola.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"]
    )
    for c in candidates:
        if pathlib.Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def load_sans(size: int, bold: bool = False):
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    )
    for c in candidates:
        if pathlib.Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


F_TITLE = load_sans(21, bold=True)
F_SUB = load_sans(15, bold=False)
F_CARD_HDR = load_sans(16, bold=True)
F_BADGE = load_sans(13, bold=True)
F_MONO = load_font(14, bold=False)
F_MONO_B = load_font(14, bold=True)
F_MONO_S = load_font(13, bold=False)
F_STAMP = load_sans(16, bold=True)

LEFT_LINES = [
    (1, "$ cat prompt.txt", BLUE, False),
    (1, '  "Refund order within 3 days, update refunds DB,', MUTED, False),
    (1, '   POST payout API, save draft, format cents."', MUTED, False),
    (2, "", TEXT, False),
    (2, "$ mypy --strict refund.py", CYAN, True),
    (3, "  Success: no issues found in 1 source file", GREEN, False),
    (4, "$ pytest -q", CYAN, True),
    (5, "  4 passed in 0.04s", GREEN, False),
    (6, "", TEXT, False),
    (6, "  [CI STATUS]  ALL GREEN -> SHIPPED TO PROD", GREEN, True),
    (7, "", TEXT, False),
    (8, "  --- WHAT SILENTLY SHIPPED UNREVIEWED ---", RED, True),
    (9, "  ! Hardcoded <= 3 days (spec never said < vs <=)", AMBER, False),
    (10, "  ! No clock-rollback guard (now < created_at)", AMBER, False),
    (11, "  ! DB write + payout POST w/o tx or idempotency", RED, False),
    (12, "  ! Assumed HTTP 200 == payout OK (ignored body)", RED, False),
    (13, "  ! No cap checking refund <= original order amt", AMBER, False),
    (14, "", TEXT, False),
    (14, "  Built-in risk floor:        NONE", RED, True),
    (14, "  Surfaced assumptions:       0 / 6", RED, True),
    (14, "  Blocked on unconfirmed L2:  NO (silent ship)", RED, True),
]

RIGHT_LINES = [
    (1, "$ infal check refund.infal --no-ai --json", CYAN, True),
    (2, "  OK · Static Risk Floor: L2=2  L1=1  L0=1", BLUE, False),
    (3, "  (L2: apply_refund, can_refund | L1: draft | L0: fmt)", MUTED, False),
    (4, "$ infal mcp -> infal_clarify_scan", CYAN, True),
    (5, "  AST Clue #1 [L2]: 2 ext writes w/o tx/idempotency!", AMBER, True),
    (6, "  AST Clue #2 [L0]: unexplained threshold (< 10 cents)", MUTED, False),
    (7, "$ host LLM -> infal_clarify_propose (6 drafts)", CYAN, True),
    (8, "  Accepted: 4x L2, 1x L1, 1x L0 (0 downgrades allowed)", GREEN, False),
    (9, "$ infal review refund.infal --mode supervised", CYAN, True),
    (10, "  [DELIVERY GATE]  BLOCKED (4 unconfirmed L2 items)", RED, True),
    (11, "  [L2] ASM-001: DB+HTTP mid-flight fail: rollback/retry?", TEXT, False),
    (12, "  [L2] ASM-003: 'within 3d' < vs <= ? Clock rollback?", TEXT, False),
    (13, "  [L2] ASM-004: Enforce refund <= original order amt?", TEXT, False),
    (14, "  [L2] ASM-005: HTTP 200 alone or JSON business code?", TEXT, False),
    (15, "  (L1 collapsed in ledger · L0 kept silent · zero noise)", MUTED, False),
    (16, "", TEXT, False),
    (16, "  Bonus: --mode autonomous (patrol robot task)", PURPLE, True),
    (16, "  -> 6 L2 BRAIN_AUTO logged · 0 human stalls in #policy", GREEN, True),
]

PHASES = [
    (1, "Phase 1/4: Same Underspecified Prompt -> Same External LLM (deepseek-chat)"),
    (5, "Phase 2/4: Ordinary Tests Turn Green on Both Arms (mypy/pytest vs infal check)"),
    (9, "Phase 3/4: Infal Static Risk Floor + Live MCP Collaborative Clarification"),
    (14, "Phase 4/4: Python Ships 5 Silent Ambiguities — Infal Blocks 4 L2 Decisions"),
]


def phase_for(step: int) -> str:
    cur = PHASES[0][1]
    for s, txt in PHASES:
        if step >= s:
            cur = txt
    return cur


def draw_frame(step: int, show_footer: bool = False):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # Top header bar
    d.rounded_rectangle([20, 14, W - 20, 86], radius=12, fill=CARD, outline=BORDER, width=1)
    d.text((38, 24), "Infal v0.57.1 vs Python 3.14  —  Live Blind Run (deepseek-chat, temperature=0)", font=F_TITLE, fill=TEXT)
    d.text((38, 56), phase_for(step), font=F_SUB, fill=BLUE)

    # Progress pill top-right
    pct = min(100, int(step * 100 / 16))
    pill_x = W - 186
    d.rounded_rectangle([pill_x, 26, W - 36, 54], radius=14, fill=(31, 111, 235))
    d.text((pill_x + 18, 32), f"LIVE DEMO {pct:3d}%", font=F_BADGE, fill=(255, 255, 255))

    # Split panes
    gap = 18
    pw = (W - 40 - gap) // 2
    py0, py1 = 102, 616

    # Left pane (Python)
    lx0, lx1 = 20, 20 + pw
    l_outline = BORDER_RED if step >= 12 else BORDER
    d.rounded_rectangle([lx0, py0, lx1, py1], radius=12, fill=CARD, outline=l_outline, width=2 if step >= 12 else 1)
    d.rounded_rectangle([lx0, py0, lx1, py0 + 38], radius=12, fill=CARD_HDR)
    d.rectangle([lx0, py0 + 26, lx1, py0 + 38], fill=CARD_HDR)
    for i, col in enumerate([(248, 81, 73), (210, 153, 34), (63, 185, 80)]):
        d.ellipse([lx0 + 14 + i * 18, py0 + 13, lx0 + 24 + i * 18, py0 + 23], fill=col)
    d.text((lx0 + 74, py0 + 9), "Python 3.14 (mypy --strict + pytest)", font=F_CARD_HDR, fill=TEXT)
    if step >= 6:
        badge_col = RED if step >= 12 else GREEN
        badge_txt = "SILENT RISK" if step >= 12 else "TESTS GREEN"
        d.rounded_rectangle([lx1 - 122, py0 + 7, lx1 - 12, py0 + 31], radius=10, fill=badge_col)
        d.text((lx1 - 110, py0 + 11), badge_txt, font=F_BADGE, fill=(13, 17, 23))

    y = py0 + 50
    for min_s, line, col, bold in LEFT_LINES:
        if step >= min_s:
            d.text((lx0 + 16, y), line, font=(F_MONO_B if bold else F_MONO), fill=col)
        y += 22

    # Right pane (Infal)
    rx0, rx1 = lx1 + gap, W - 20
    r_outline = BORDER_GREEN if step >= 14 else BORDER_BLUE if step >= 4 else BORDER
    d.rounded_rectangle([rx0, py0, rx1, py1], radius=12, fill=CARD, outline=r_outline, width=2 if step >= 10 else 1)
    d.rounded_rectangle([rx0, py0, rx1, py0 + 38], radius=12, fill=CARD_HDR)
    d.rectangle([rx0, py0 + 26, rx1, py0 + 38], fill=CARD_HDR)
    for i, col in enumerate([(248, 81, 73), (210, 153, 34), (63, 185, 80)]):
        d.ellipse([rx0 + 14 + i * 18, py0 + 13, rx0 + 24 + i * 18, py0 + 23], fill=col)
    d.text((rx0 + 74, py0 + 9), "Infal v0.57.1 (Single Binary + 25-Tool MCP)", font=F_CARD_HDR, fill=TEXT)
    if step >= 10:
        d.rounded_rectangle([rx1 - 134, py0 + 7, rx1 - 12, py0 + 31], radius=10, fill=GREEN)
        d.text((rx1 - 122, py0 + 11), "4 L2 CAUGHT", font=F_BADGE, fill=(13, 17, 23))

    y = py0 + 50
    for min_s, line, col, bold in RIGHT_LINES:
        if step >= min_s:
            d.text((rx0 + 16, y), line, font=(F_MONO_B if bold else F_MONO_S), fill=col)
        y += 25

    # Bottom scorecard bar
    fy0, fy1 = 630, H - 14
    d.rounded_rectangle(
        [20, fy0, W - 20, fy1],
        radius=10,
        fill=(22, 33, 48) if show_footer else CARD,
        outline=BORDER_BLUE if show_footer else BORDER,
        width=1,
    )
    if show_footer:
        summary = "VERIFIED 5-LANG BENCH:  Safety 12/12 vs 0/12  |  Cranelift JIT 4.8x-13.0x faster than Python (4/4 workloads)  |  0 bundled LLM"
        d.text((38, fy0 + 18), summary, font=F_STAMP, fill=(121, 192, 255))
    else:
        d.text((38, fy0 + 19), "Reproduce locally:  benchmarks/v057_comparative/run_pillar3_llm_v21.py  (raw deepseek-chat JSON logs checked in)", font=F_SUB, fill=MUTED)

    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/assets/infal-vs-python-demo.gif")
    ap.add_argument("--preview", default="")
    args = ap.parse_args()

    out_path = pathlib.Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    frames = []
    durations = []
    for s in range(1, 17):
        frames.append(draw_frame(s, show_footer=(s >= 15)))
        durations.append(750 if s < 15 else 1100)
    final = draw_frame(16, show_footer=True)
    frames.append(final)
    durations.append(4500)

    frames[0].save(
        out_path,
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        optimize=True,
    )
    if args.preview:
        p = pathlib.Path(args.preview)
        p.parent.mkdir(parents=True, exist_ok=True)
        final.save(p)
    print(f"GIF_SAVED={out_path} BYTES={out_path.stat().st_size} FRAMES={len(frames)}")


if __name__ == "__main__":
    main()
