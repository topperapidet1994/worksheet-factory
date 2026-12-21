import hashlib
import math
import random
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple


@dataclass
class Problem:
    number: int
    question: str
    answer: str
    svg: str = ""
    image_uri: str = ""
    sub_format: str = "Standard Horizontal"


GRADES = ["Pre-K", "K", "1", "2", "3", "4", "5"]

GRADE_TOPICS: Dict[str, List[str]] = {
    "Pre-K": ["Counting Objects", "Add Within 5", "Shapes & Patterns", "More or Less"],
    "K": ["Add Within 10", "Subtract Within 10", "Ten Frames", "Counting to 20", "Telling Time (Hour)"],
    "1": ["Addition", "Subtraction", "Missing Addends", "Place Value", "Telling Time"],
    "2": ["Addition", "Subtraction", "Telling Time", "Word Problems"],
    "3": ["Multiplication", "Division", "Fractions", "Word Problems"],
    "4": ["Multiplication", "Division", "Fractions", "Decimals"],
    "5": ["Fractions", "Decimals", "Multiplication & Division", "Word Problems"],
}

TOPIC_SUBFORMATS: Dict[str, List[str]] = {
    "Counting Objects": [
        "Picture Group Count", "Ten Frame Dots", "Tally Marks", "Before & After",
        "Compare Sets", "Skip Count by 2s", "Mini Word Problems",
    ],
    "Counting to 20": [
        "Picture Group Count", "Ten Frame Dots", "Tally Marks", "Number Line Hop",
        "Before & After", "Compare Sets", "Mini Word Problems",
    ],
    "Add Within 5": [
        "Standard Horizontal", "Picture Groups", "Number Line Jumps", "Missing Addend",
        "True or False", "Mini Word Problems",
    ],
    "Add Within 10": [
        "Standard Horizontal", "Vertical Stack", "Number Line Jumps", "Ten Frame Visual",
        "Missing Addend", "Picture Groups", "True or False", "Fact Family",
        "Mini Word Problems", "Code Match",
    ],
    "Subtract Within 10": [
        "Standard Horizontal", "Vertical Stack", "Hop Back Number Line", "Missing Subtrahend",
        "True or False", "Fact Family", "Mini Word Problems",
    ],
    "Ten Frames": [
        "Fill to 10", "Read Ten Frame", "Frame Addition", "Frame Subtraction",
        "Compare Frames", "Missing Dots", "Mini Word Problems",
    ],
    "Shapes & Patterns": [
        "AB Pattern Next", "ABB Pattern Next", "ABC Pattern Next", "Identify Shape",
    ],
    "More or Less": [
        "Compare Signs (< = >)", "Add 1 More", "Take 1 Less", "Mini Word Problems",
    ],
    "Addition": [
        "Standard Horizontal", "Vertical Stack", "Number Line Jumps", "Ten Frame Visual",
        "Missing Addend", "True or False", "Fact Family", "Mini Word Problems",
    ],
    "Subtraction": [
        "Standard Horizontal", "Vertical Stack", "Hop Back Number Line", "Missing Subtrahend",
        "Input-Output Table", "Balance Equations", "True or False", "Mini Word Problems",
    ],
    "Missing Addends": [
        "Blank in Middle", "Blank at Start", "Number Line Bridge", "Ten Frame Gap",
        "Balance Both Sides", "Mini Word Problems",
    ],
    "Place Value": [
        "Expanded Form", "Tens & Ones Blocks", "Standard Form", "Value of Digit",
        "Compare Numbers", "Mini Word Problems",
    ],
    "Telling Time (Hour)": [
        "Read Hour Clock", "Draw Hands (Hour)", "Digital Match", "Elapsed +1h",
    ],
    "Telling Time": [
        "Read Hour Clock", "Read Half-Hour", "Read 5-Minute", "Draw Hands",
        "Elapsed Time +1h", "Elapsed Time +30m", "Mini Word Problems",
    ],
    "Multiplication": [
        "Standard Horizontal", "Vertical Stack", "Equal Groups", "Array Grid",
        "Skip Count Jumps", "Missing Factor", "Fact Family", "True or False",
        "Two-Step Word Problems",
    ],
    "Division": [
        "Standard Horizontal", "Missing Quotient", "Fact Family", "Remainder Check",
        "True or False", "Two-Step Word Problems",
    ],
    "Fractions": [
        "Equivalent Fraction", "Compare Fractions", "Add Like Denominators",
        "Subtract Like Denominators", "Missing Numerator", "Mini Word Problems",
    ],
    "Decimals": [
        "Compare Decimals", "Add Decimals", "Subtract Decimals",
        "Rounding Decimals", "Mini Word Problems",
    ],
    "Multiplication & Division": [
        "Mixed Facts", "Missing Operator", "Fact Family", "Input-Output Table",
        "Balance Equations", "Two-Step Word Problems",
    ],
    "Word Problems": [
        "One-Step Add/Sub", "Comparison Story", "Missing Start Story", "Two-Step Story",
        "True or False Story",
    ],
}

DEFAULT_SUBFORMATS = [
    "Standard Horizontal", "Vertical Stack", "Number Line Jumps", "Missing Addend",
    "True or False", "Fact Family", "Mini Word Problems",
]


def get_subformats(topic: str) -> List[str]:
    return list(TOPIC_SUBFORMATS.get(topic, DEFAULT_SUBFORMATS))


def grade_typography(grade: str) -> Dict[str, float]:
    table = {
        "Pre-K": {"base_pt": 13.0, "header_pt": 20.5, "svg_scale": 1.22},
        "K":     {"base_pt": 12.0, "header_pt": 19.5, "svg_scale": 1.15},
        "1":     {"base_pt": 11.2, "header_pt": 19.0, "svg_scale": 1.05},
        "2":     {"base_pt": 10.8, "header_pt": 18.5, "svg_scale": 1.00},
        "3":     {"base_pt": 10.2, "header_pt": 18.0, "svg_scale": 0.95},
        "4":     {"base_pt": 9.8,  "header_pt": 17.5, "svg_scale": 0.90},
        "5":     {"base_pt": 9.5,  "header_pt": 17.5, "svg_scale": 0.88},
    }
    return table.get(grade, {"base_pt": 11.0, "header_pt": 18.5, "svg_scale": 1.0})


def recommended_problem_count(grade: str, topic: str) -> int:
    t = topic.lower()
    if "time" in t:
        return 8
    if grade in ("Pre-K", "K"):
        return 10 if ("add within" in t or "subtract within" in t or "ten frame" in t) else 8
    return 12


def normalize_problem_signature(question: str, answer: str, sub_format: str = "") -> Tuple[str, str]:
    q_norm = " ".join(str(question).lower().split())
    a_norm = " ".join(str(answer).lower().split())
    fmt_tag = f"[{sub_format.lower().strip()}] " if sub_format else ""
    return (f"{fmt_tag}{q_norm}", a_norm)


def _number_line_svg(start: int, end: int, max_val: int = 10) -> str:
    w, h = 240, 46
    pad_x, y = 14, 26
    span = max(max_val, end, 1)
    step = (w - pad_x * 2) / span
    parts = [f'<svg viewBox="0 0 {w} {h}" width="100%" height="{h}" xmlns="http://www.w3.org/2000/svg">']
    parts.append(f'<line x1="{pad_x}" y1="{y}" x2="{w - pad_x}" y2="{y}" stroke="#222" stroke-width="1.6"/>')
    for i in range(span + 1):
        x = pad_x + i * step
        parts.append(f'<line x1="{x:.1f}" y1="{y - 5}" x2="{x:.1f}" y2="{y + 5}" stroke="#222" stroke-width="1.1"/>')
        if span <= 12 or i % 2 == 0:
            col = "#b45309" if i in (start, end) else "#333"
            parts.append(f'<text x="{x:.1f}" y="{y + 16}" font-size="8" text-anchor="middle" fill="{col}">{i}</text>')
    x1 = pad_x + max(0, min(start, span)) * step
    x2 = pad_x + max(0, min(end, span)) * step
    mid_x = (x1 + x2) / 2
    ctrl_y = max(4, y - min(18, abs(x2 - x1) * 0.35 + 6))
    parts.append(
        f'<path d="M {x1:.1f} {y - 2} Q {mid_x:.1f} {ctrl_y:.1f} {x2:.1f} {y - 2}" '
        f'fill="none" stroke="#b45309" stroke-width="1.5" stroke-dasharray="3,2"/>'
    )
    parts.append(f'<circle cx="{x2:.1f}" cy="{y - 2}" r="2.5" fill="#b45309"/>')
    parts.append("</svg>")
    return "".join(parts)


def _ten_frame_svg(filled: int) -> str:
    filled = max(0, min(10, filled))
    w, h = 170, 64
    cell_w, cell_h = 32, 27
    parts = [f'<svg viewBox="0 0 {w} {h}" width="100%" height="{h}" xmlns="http://www.w3.org/2000/svg">']
    for idx in range(10):
        r, c = divmod(idx, 5)
        x, y = 5 + c * cell_w, 4 + r * cell_h
        parts.append(f'<rect x="{x}" y="{y}" width="{cell_w}" height="{cell_h}" fill="#fff" stroke="#222" stroke-width="1.2"/>')
        if idx < filled:
            parts.append(f'<circle cx="{x + cell_w/2:.1f}" cy="{y + cell_h/2:.1f}" r="8.2" fill="#1f2937"/>')
    parts.append("</svg>")
    return "".join(parts)


def _dots_group_svg(count: int) -> str:
    count = max(1, min(20, count))
    cols = 5
    rows = math.ceil(count / cols)
    w, h = 180, max(36, rows * 20 + 8)
    parts = [f'<svg viewBox="0 0 {w} {h}" width="100%" height="{h}" xmlns="http://www.w3.org/2000/svg">']
    for i in range(count):
        r, c = divmod(i, cols)
        cx = 22 + c * 32
        cy = 14 + r * 20
        parts.append(f'<circle cx="{cx}" cy="{cy}" r="6.5" fill="#1f2937"/>')
    parts.append("</svg>")
    return "".join(parts)


def _tally_svg(count: int) -> str:
    count = max(1, min(20, count))
    groups = math.ceil(count / 5)
    w = max(80, groups * 42 + 12)
    h = 36
    parts = [f'<svg viewBox="0 0 {w} {h}" width="100%" height="{h}" xmlns="http://www.w3.org/2000/svg">']
    rem = count
    for g in range(groups):
        gx = 10 + g * 42
        n_lines = min(5, rem)
        for k in range(min(4, n_lines)):
            x = gx + k * 7
            parts.append(f'<line x1="{x}" y1="6" x2="{x}" y2="28" stroke="#111" stroke-width="2"/>')
        if n_lines == 5:
            parts.append(f'<line x1="{gx - 3}" y1="24" x2="{gx + 25}" y2="10" stroke="#b45309" stroke-width="2"/>')
        rem -= n_lines
    parts.append("</svg>")
    return "".join(parts)


def _clock_svg(hour: int, minute: int, blank_hands: bool = False) -> str:
    cx, cy, r = 46, 46, 38
    parts = [f'<svg viewBox="0 0 92 92" width="92" height="92" xmlns="http://www.w3.org/2000/svg">']
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#fff" stroke="#111" stroke-width="2"/>')
    for h_num in range(1, 13):
        ang = math.radians(h_num * 30 - 90)
        tx = cx + math.cos(ang) * (r - 10)
        ty = cy + math.sin(ang) * (r - 10) + 3
        parts.append(f'<text x="{tx:.1f}" y="{ty:.1f}" font-size="8.5" text-anchor="middle" fill="#111">{h_num}</text>')
    if not blank_hands:
        m_ang = math.radians(minute * 6 - 90)
        h_ang = math.radians((hour % 12 + minute / 60.0) * 30 - 90)
        parts.append(
            f'<line x1="{cx}" y1="{cy}" x2="{cx + math.cos(h_ang)*20:.1f}" y2="{cy + math.sin(h_ang)*20:.1f}" '
            f'stroke="#111" stroke-width="2.8" stroke-linecap="round"/>'
        )
        parts.append(
            f'<line x1="{cx}" y1="{cy}" x2="{cx + math.cos(m_ang)*29:.1f}" y2="{cy + math.sin(m_ang)*29:.1f}" '
            f'stroke="#b45309" stroke-width="1.8" stroke-linecap="round"/>'
        )
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="2.8" fill="#111"/>')
    parts.append("</svg>")
    return "".join(parts)


def _grade_bounds(grade: str) -> Tuple[int, int]:
    bounds = {
        "Pre-K": (1, 5),
        "K": (1, 10),
        "1": (2, 20),
        "2": (10, 99),
        "3": (12, 120),
        "4": (25, 999),
        "5": (50, 9999),
    }
    return bounds.get(grade, (1, 20))


def _make_single_problem(
    rng: random.Random,
    topic: str,
    level: str,
    sub_format: str,
    use_visual: bool,
    custom_images: Optional[List[str]],
    number: int,
) -> Problem:
    lo, hi = _grade_bounds(level)
    t_low = topic.lower()
    fmt_low = sub_format.lower()
    img_uri = rng.choice(custom_images) if (use_visual and custom_images) else ""

    # 1. Counting / Ten Frames
    if "count" in t_low or "ten frame" in t_low:
        max_c = 10 if ("10" in t_low or "ten frame" in t_low or level == "Pre-K") else 20
        cnt = rng.randint(1, max_c)
        if "tally" in fmt_low:
            return Problem(number, "Count tallies: ___", str(cnt), svg=_tally_svg(cnt) if use_visual else "", sub_format=sub_format)
        if "before" in fmt_low:
            n = rng.randint(2, max_c - 1)
            return Problem(number, f"___ , {n} , ___", f"{n - 1}, {n + 1}", sub_format=sub_format)
        if "compare" in fmt_low:
            a_c = rng.randint(1, max_c)
            b_c = rng.randint(1, max_c)
            sign = "=" if a_c == b_c else (">" if a_c > b_c else "<")
            return Problem(number, f"{a_c} ___ {b_c}", sign, svg=_dots_group_svg(a_c) if use_visual else "", sub_format=sub_format)
        if "skip" in fmt_low:
            step = 2
            s = rng.randint(1, 5) * step
            return Problem(number, f"{s}, {s+step}, ___", str(s + step * 2), sub_format=sub_format)
        if "fill to 10" in fmt_low or "missing dots" in fmt_low:
            shown = rng.randint(1, 9)
            return Problem(number, f"Add ___ to make 10", str(10 - shown), svg=_ten_frame_svg(shown) if use_visual else "", sub_format=sub_format)
        if "ten frame" in fmt_low or "ten frame" in t_low:
            return Problem(number, "Dots in frame: ___", str(cnt), svg=_ten_frame_svg(cnt) if use_visual else "", sub_format=sub_format)
        if "word" in fmt_low:
            return Problem(number, f"You see {cnt} apples. Write {cnt}: ___", str(cnt), sub_format=sub_format)
        return Problem(number, "How many? ___", str(cnt), svg=_dots_group_svg(cnt) if use_visual else "", image_uri=img_uri, sub_format=sub_format)

    # 2. Telling Time
    if "time" in t_low:
        hr = rng.randint(1, 12)
        if "hour" in t_low and "half" not in fmt_low and "5-minute" not in fmt_low:
            mins = 0
        elif "half" in fmt_low:
            mins = 30
        elif "5-minute" in fmt_low:
            mins = rng.choice([0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55])
        else:
            mins = rng.choice([0, 30])
        if "draw" in fmt_low:
            return Problem(number, f"Draw {hr}:{mins:02d}", f"{hr}:{mins:02d}", svg=_clock_svg(hr, mins, blank_hands=True) if use_visual else "", sub_format=sub_format)
        if "elapsed" in fmt_low:
            add_m = 30 if "30m" in fmt_low else 60
            tot = hr * 60 + mins + add_m
            nh = ((tot // 60 - 1) % 12) + 1
            nm = tot % 60
            return Problem(number, f"{hr}:{mins:02d} + {add_m} min = ___", f"{nh}:{nm:02d}", sub_format=sub_format)
        return Problem(number, "Time shown: ___", f"{hr}:{mins:02d}", svg=_clock_svg(hr, mins, blank_hands=False) if use_visual else "", sub_format=sub_format)

    # 3. Subtraction
    if "subtract" in t_low:
        cap = 10 if "10" in t_low or level in ("Pre-K", "K") else min(hi, 99)
        a = rng.randint(max(2, lo), cap)
        b = rng.randint(1, a)
        ans = str(a - b)
        if "vertical" in fmt_low:
            return Problem(number, f"  {a}\n− {b}\n────", ans, sub_format=sub_format)
        if "line" in fmt_low:
            return Problem(number, f"{a} − {b} = ___", ans, svg=_number_line_svg(a, a - b, max_val=max(10, cap)) if use_visual else "", sub_format=sub_format)
        if "missing" in fmt_low:
            return Problem(number, f"{a} − ___ = {a - b}", str(b), sub_format=sub_format)
        if "true" in fmt_low:
            shown = ans if rng.random() < 0.5 else str(max(0, a - b + 1))
            return Problem(number, f"{a} − {b} = {shown} (T/F)", "True" if shown == ans else "False", sub_format=sub_format)
        if "fact" in fmt_low:
            return Problem(number, f"[{a}, {b}, {a-b}] {a} − {b} = ___", ans, sub_format=sub_format)
        if "word" in fmt_low:
            return Problem(number, f"Have {a}, lose {b}. Left?", ans, sub_format=sub_format)
        return Problem(number, f"{a} − {b} = ___", ans, image_uri=img_uri, sub_format=sub_format)

    # 4. Multiplication
    if "multip" in t_low and "div" not in t_low:
        f_max = 5 if level in ("Pre-K", "K", "1") else (10 if level == "2" else 12)
        a = rng.randint(2, f_max)
        b = rng.randint(2, f_max)
        ans = str(a * b)
        if "vertical" in fmt_low:
            return Problem(number, f"  {a}\n× {b}\n────", ans, sub_format=sub_format)
        if "group" in fmt_low:
            return Problem(number, f"{a} groups of {b} = ___", ans, svg=_dots_group_svg(min(20, a * b)) if use_visual else "", sub_format=sub_format)
        if "missing" in fmt_low:
            return Problem(number, f"{a} × ___ = {a * b}", str(b), sub_format=sub_format)
        if "true" in fmt_low:
            shown = ans if rng.random() < 0.5 else str(a * b + b)
            return Problem(number, f"{a} × {b} = {shown} (T/F)", "True" if shown == ans else "False", sub_format=sub_format)
        return Problem(number, f"{a} × {b} = ___", ans, sub_format=sub_format)

    # 5. Division
    if "divis" in t_low:
        b = rng.randint(2, 10)
        q_val = rng.randint(2, 12)
        a = b * q_val
        if "missing" in fmt_low:
            return Problem(number, f"{a} ÷ ___ = {q_val}", str(b), sub_format=sub_format)
        if "remainder" in fmt_low:
            rem = rng.randint(1, b - 1)
            return Problem(number, f"{a + rem} ÷ {b} = ___", f"{q_val} R{rem}", sub_format=sub_format)
        return Problem(number, f"{a} ÷ {b} = ___", str(q_val), sub_format=sub_format)

    # 6. Addition & Default
    target = 5 if "within 5" in t_low else (10 if ("within 10" in t_low or level in ("Pre-K", "K")) else min(hi, 99))
    a = rng.randint(1, max(2, target - 1))
    b = rng.randint(1, max(1, target - a))
    ans = str(a + b)
    if "vertical" in fmt_low:
        return Problem(number, f"  {a}\n+ {b}\n────", ans, sub_format=sub_format)
    if "frame" in fmt_low:
        return Problem(number, f"{a} + {b} = ___", ans, svg=_ten_frame_svg(min(10, a + b)) if use_visual else "", sub_format=sub_format)
    if "line" in fmt_low:
        return Problem(number, f"{a} + {b} = ___", ans, svg=_number_line_svg(a, a + b, max_val=max(10, target)) if use_visual else "", sub_format=sub_format)
    if "missing" in fmt_low or "blank" in fmt_low:
        return Problem(number, f"{a} + ___ = {a + b}", str(b), sub_format=sub_format)
    if "true" in fmt_low:
        shown = ans if rng.random() < 0.5 else str(a + b + 1)
        return Problem(number, f"{a} + {b} = {shown} (T/F)", "True" if shown == ans else "False", sub_format=sub_format)
    if "fact" in fmt_low:
        return Problem(number, f"[{a}, {b}, {a+b}] {a} + {b} = ___", ans, sub_format=sub_format)
    if "word" in fmt_low:
        return Problem(number, f"Have {a}, get {b} more. Total?", ans, sub_format=sub_format)
    return Problem(number, f"{a} + {b} = ___", ans, image_uri=img_uri, sub_format=sub_format)


def generate(
    topic: str,
    n: int,
    level: str,
    use_visual: bool = True,
    seed: int = 1,
    custom_images: Optional[List[str]] = None,
    blocked_sigs: Optional[Set[Tuple[str, str]]] = None,
    sub_formats: Optional[List[str]] = None,
) -> List[Problem]:
    rng = random.Random(seed)
    formats = sub_formats if sub_formats else get_subformats(topic)
    seen_local: Set[Tuple[str, str]] = set()
    out: List[Problem] = []

    for i in range(1, n + 1):
        fmt = formats[(i - 1) % len(formats)]
        chosen: Optional[Problem] = None
        for _ in range(35):
            cand = _make_single_problem(rng, topic, level, fmt, use_visual, custom_images, i)
            sig = normalize_problem_signature(cand.question, cand.answer, fmt)
            if sig in seen_local:
                continue
            if blocked_sigs and sig in blocked_sigs:
                continue
            seen_local.add(sig)
            chosen = cand
            break
        if chosen is None:
            chosen = _make_single_problem(
                random.Random(seed + i * 101), topic, level, fmt, use_visual, custom_images, i
            )
        out.append(chosen)
    return out
