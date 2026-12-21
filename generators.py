import hashlib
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
    "K": ["Add Within 10", "Subtract Within 10", "Ten Frames", "Counting to 20"],
    "1": ["Addition", "Subtraction", "Missing Addends", "Place Value"],
    "2": ["Addition", "Subtraction", "Telling Time", "Word Problems"],
    "3": ["Multiplication", "Division", "Fractions", "Word Problems"],
    "4": ["Multiplication", "Division", "Fractions", "Decimals"],
    "5": ["Fractions", "Decimals", "Multiplication & Division", "Word Problems"],
}

TOPIC_SUBFORMATS: Dict[str, List[str]] = {
    "Counting Objects": [
        "Picture Group Count", "Ten Frame Dots", "Circle the Number", "Match to Tally",
        "Missing in Sequence", "Compare Two Groups", "Color & Count", "Mini Word Problems",
    ],
    "Counting to 20": [
        "Picture Group Count", "Ten Frame Dots", "Number Line Hop", "Before & After",
        "Skip Count by 2s", "Fill Missing Grid", "Compare Sets", "Mini Word Problems",
    ],
    "Add Within 5": [
        "Standard Horizontal", "Picture Groups", "Number Line Jumps", "Missing Addend",
        "True or False", "Match Sum", "Mini Word Problems",
    ],
    "Add Within 10": [
        "Standard Horizontal", "Vertical Stack", "Number Line Jumps", "Ten Frame Visual",
        "Missing Addend", "Picture Groups", "True or False", "Fact Family",
        "Mini Word Problems", "Code Match",
    ],
    "Subtract Within 10": [
        "Standard Horizontal", "Vertical Stack", "Hop Back Number Line", "Cross-Out Pictures",
        "Missing Subtrahend", "True or False", "Fact Family", "Mini Word Problems",
    ],
    "Ten Frames": [
        "Fill to 10", "Read Ten Frame", "Frame Addition", "Frame Subtraction",
        "Compare Frames", "Missing Dots", "Mini Word Problems",
    ],
    "Shapes & Patterns": [
        "AB Pattern Next", "ABB Pattern Next", "ABC Pattern Next", "Count Sides",
        "Identify Shape", "Odd One Out", "Create Pattern",
    ],
    "More or Less": [
        "Circle More", "Circle Less", "Compare Signs (< = >)", "Add 1 More",
        "Take 1 Less", "Visual Balance", "Mini Word Problems",
    ],
    "Addition": [
        "Standard Horizontal", "Vertical Stack", "Number Line Jumps", "Ten Frame Visual",
        "Missing Addend", "Picture Groups", "True or False", "Fact Family",
        "Mini Word Problems", "Code Match",
    ],
    "Subtraction": [
        "Standard Horizontal", "Vertical Stack", "Hop Back Number Line", "Cross-Out Pictures",
        "Missing Subtrahend", "Input-Output Table", "Balance Equations", "True or False",
        "Mini Word Problems",
    ],
    "Missing Addends": [
        "Blank in Middle", "Blank at Start", "Number Line Bridge", "Ten Frame Gap",
        "Balance Both Sides", "True or False", "Mini Word Problems",
    ],
    "Place Value": [
        "Expanded Form", "Tens & Ones Blocks", "Standard Form", "Value of Digit",
        "Compare Numbers", "Rounding Base-10", "Mini Word Problems",
    ],
    "Telling Time": [
        "Read Hour Clock", "Read Half-Hour", "Read 5-Minute", "Elapsed Time +1h",
        "Elapsed Time +30m", "AM / PM Check", "Mini Word Problems",
    ],
    "Multiplication": [
        "Standard Horizontal", "Vertical Stack", "Equal Groups", "Array Grid",
        "Skip Count Jumps", "Missing Factor", "Fact Family", "True or False",
        "Two-Step Word Problems",
    ],
    "Division": [
        "Standard Horizontal", "Equal Sharing", "Repeated Subtract", "Missing Quotient",
        "Fact Family", "Remainder Check", "True or False", "Two-Step Word Problems",
    ],
    "Fractions": [
        "Shade the Fraction", "Fraction on Number Line", "Equivalent Fraction", "Compare Fractions",
        "Add Like Denominators", "Subtract Like Denominators", "Missing Numerator", "Mini Word Problems",
    ],
    "Decimals": [
        "Tenths & Hundredths", "Decimal to Fraction", "Compare Decimals", "Add Decimals",
        "Subtract Decimals", "Rounding Decimals", "Expanded Decimals", "Mini Word Problems",
    ],
    "Multiplication & Division": [
        "Mixed Facts", "Missing Operator", "Fact Family", "Input-Output Table",
        "Balance Equations", "Two-Step Word Problems", "True or False",
    ],
    "Word Problems": [
        "One-Step Add/Sub", "Comparison Story", "Missing Start Story", "Two-Step Story",
        "Table Data Story", "True or False Story", "Multi-Part Challenge",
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
        "Pre-K": {"base_pt": 13.5, "header_pt": 21.0, "svg_scale": 1.25},
        "K":     {"base_pt": 12.5, "header_pt": 20.0, "svg_scale": 1.18},
        "1":     {"base_pt": 11.5, "header_pt": 19.0, "svg_scale": 1.05},
        "2":     {"base_pt": 11.0, "header_pt": 18.5, "svg_scale": 1.00},
        "3":     {"base_pt": 10.2, "header_pt": 18.0, "svg_scale": 0.95},
        "4":     {"base_pt": 9.8,  "header_pt": 17.5, "svg_scale": 0.90},
        "5":     {"base_pt": 9.5,  "header_pt": 17.5, "svg_scale": 0.88},
    }
    return table.get(grade, {"base_pt": 11.0, "header_pt": 18.5, "svg_scale": 1.0})


def recommended_problem_count(grade: str, topic: str) -> int:
    t = topic.lower()
    if grade in ("Pre-K", "K"):
        return 10 if ("add within" in t or "subtract within" in t or "ten frame" in t) else 8
    if grade in ("1", "2"):
        return 12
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
    w, h = 170, 66
    cell_w, cell_h = 32, 28
    parts = [f'<svg viewBox="0 0 {w} {h}" width="100%" height="{h}" xmlns="http://www.w3.org/2000/svg">']
    for idx in range(10):
        r, c = divmod(idx, 5)
        x, y = 5 + c * cell_w, 4 + r * cell_h
        parts.append(f'<rect x="{x}" y="{y}" width="{cell_w}" height="{cell_h}" fill="#fff" stroke="#222" stroke-width="1.2"/>')
        if idx < filled:
            parts.append(f'<circle cx="{x + cell_w/2:.1f}" cy="{y + cell_h/2:.1f}" r="8.5" fill="#1f2937"/>')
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

    if "subtract" in t_low:
        cap = 10 if "10" in t_low or level in ("Pre-K", "K") else min(hi, 99)
        a = rng.randint(max(2, lo), cap)
        b = rng.randint(1, a)
        ans = str(a - b)
        svg = _number_line_svg(a, a - b, max_val=max(10, cap)) if (use_visual and "line" in fmt_low) else ""
        if "missing" in fmt_low:
            q = f"{a} − ___ = {a - b}"
            ans = str(b)
        elif "vertical" in fmt_low:
            q = f"[{a} − {b} vertical]"
        elif "true" in fmt_low:
            wrong = a - b + rng.choice([-1, 1])
            shown = ans if rng.random() < 0.5 else str(max(0, wrong))
            q = f"{a} − {b} = {shown} (T/F)"
            ans = "True" if shown == ans else "False"
        elif "fact" in fmt_low:
            q = f"Family: {a}, {b}, {a - b} → {a} − {b} ="
        elif "word" in fmt_low or "story" in fmt_low:
            q = f"Start with {a}, take away {b}. Left?"
        elif "balance" in fmt_low:
            q = f"{a} − {b} = ___ − 0"
        elif "input" in fmt_low:
            q = f"In: {a} (−{b}) → Out:"
        else:
            q = f"{a} − {b} = _____"
        return Problem(number, q, ans, svg=svg, image_uri=img_uri, sub_format=sub_format)

    if "multip" in t_low and "div" not in t_low:
        f_max = 5 if level in ("Pre-K", "K", "1") else (10 if level == "2" else 12)
        a = rng.randint(2, f_max)
        b = rng.randint(2, f_max)
        ans = str(a * b)
        svg = _ten_frame_svg(min(10, a)) if (use_visual and "group" in fmt_low) else ""
        if "missing" in fmt_low:
            q = f"{a} × ___ = {a * b}"
            ans = str(b)
        elif "vertical" in fmt_low:
            q = f"{a} × {b} (col)"
        elif "array" in fmt_low:
            q = f"Array {a} rows × {b} cols ="
        elif "skip" in fmt_low:
            q = f"Skip {a} × {b} ="
        elif "fact" in fmt_low:
            q = f"Family: {a}, {b}, {a * b} → {a} × {b} ="
        elif "true" in fmt_low:
            shown = str(a * b) if rng.random() < 0.5 else str(a * b + b)
            q = f"{a} × {b} = {shown} (T/F)"
            ans = "True" if shown == str(a * b) else "False"
        elif "word" in fmt_low or "story" in fmt_low:
            q = f"{a} boxes of {b} items. Total?"
        else:
            q = f"{a} × {b} = _____"
        return Problem(number, q, ans, svg=svg, image_uri=img_uri, sub_format=sub_format)

    if "divis" in t_low:
        b = rng.randint(2, 10)
        q_val = rng.randint(2, 12)
        a = b * q_val
        ans = str(q_val)
        if "missing" in fmt_low:
            q = f"{a} ÷ ___ = {q_val}"
            ans = str(b)
        elif "fact" in fmt_low:
            q = f"Family: {a}, {b}, {q_val} → {a} ÷ {b} ="
        elif "remainder" in fmt_low:
            rem = rng.randint(1, b - 1)
            q = f"{a + rem} ÷ {b} (R)"
            ans = f"{q_val} R{rem}"
        elif "true" in fmt_low:
            shown = str(q_val) if rng.random() < 0.5 else str(q_val + 1)
            q = f"{a} ÷ {b} = {shown} (T/F)"
            ans = "True" if shown == str(q_val) else "False"
        elif "word" in fmt_low or "story" in fmt_low:
            q = f"Share {a} evenly among {b} kids."
        else:
            q = f"{a} ÷ {b} = _____"
        return Problem(number, q, ans, image_uri=img_uri, sub_format=sub_format)

    if "fraction" in t_low:
        den = rng.choice([2, 3, 4, 5, 6, 8, 10])
        n1 = rng.randint(1, den - 1)
        n2 = rng.randint(1, max(1, den - n1))
        if "sub" in fmt_low:
            hi_n, lo_n = max(n1, n2), min(n1, n2)
            q = f"{hi_n}/{den} − {lo_n}/{den} ="
            ans = f"{hi_n - lo_n}/{den}"
        elif "compare" in fmt_low:
            q = f"{n1}/{den} ___ {n2}/{den}"
            ans = "=" if n1 == n2 else (">" if n1 > n2 else "<")
        elif "equiv" in fmt_low:
            q = f"{n1}/{den} = ___/{den * 2}"
            ans = str(n1 * 2)
        else:
            q = f"{n1}/{den} + {n2}/{den} ="
            ans = f"{n1 + n2}/{den}"
        return Problem(number, q, ans, image_uri=img_uri, sub_format=sub_format)

    if "decimal" in t_low:
        d1 = round(rng.uniform(0.1, 9.9), 1)
        d2 = round(rng.uniform(0.1, 9.9), 1)
        if "sub" in fmt_low:
            hi_d, lo_d = max(d1, d2), min(d1, d2)
            q = f"{hi_d:.1f} − {lo_d:.1f} ="
            ans = f"{hi_d - lo_d:.1f}"
        elif "compare" in fmt_low:
            q = f"{d1:.1f} ___ {d2:.1f}"
            ans = "=" if d1 == d2 else (">" if d1 > d2 else "<")
        elif "round" in fmt_low:
            q = f"Round {d1:.1f} to whole"
            ans = str(round(d1))
        else:
            q = f"{d1:.1f} + {d2:.1f} ="
            ans = f"{d1 + d2:.1f}"
        return Problem(number, q, ans, image_uri=img_uri, sub_format=sub_format)

    if "time" in t_low:
        hr = rng.randint(1, 12)
        mins = rng.choice([0, 15, 30, 45]) if "elapsed" not in fmt_low else 0
        add_m = 30 if "30m" in fmt_low else 60
        total_m = hr * 60 + mins + add_m
        nh = ((total_m // 60 - 1) % 12) + 1
        nm = total_m % 60
        q = f"{hr}:{mins:02d} + {add_m} min ="
        ans = f"{nh}:{nm:02d}"
        return Problem(number, q, ans, image_uri=img_uri, sub_format=sub_format)

    if "shape" in t_low or "pattern" in t_low:
        seq = ["▲", "●", "■", "★"]
        a_s, b_s = rng.sample(seq, 2)
        if "abb" in fmt_low:
            q = f"{a_s} {b_s} {b_s} {a_s} {b_s} ___"
            ans = b_s
        elif "abc" in fmt_low:
            c_s = [x for x in seq if x not in (a_s, b_s)][0]
            q = f"{a_s} {b_s} {c_s} {a_s} {b_s} ___"
            ans = c_s
        else:
            q = f"{a_s} {b_s} {a_s} {b_s} {a_s} ___"
            ans = b_s
        return Problem(number, q, ans, image_uri=img_uri, sub_format=sub_format)

    # Default: Addition / Counting / Place Value / Word Problems
    if "within 5" in t_low:
        target = 5
    elif "within 10" in t_low or "ten frame" in t_low:
        target = 10
    elif level in ("Pre-K", "K"):
        target = 10
    else:
        target = min(hi, 99)

    a = rng.randint(1, max(2, target - 1))
    b = rng.randint(1, max(1, target - a))
    ans = str(a + b)
    svg = ""
    if use_visual:
        if "frame" in fmt_low:
            svg = _ten_frame_svg(min(10, a + b))
        elif "line" in fmt_low:
            svg = _number_line_svg(a, a + b, max_val=max(10, target))

    if "missing" in fmt_low or "blank" in fmt_low:
        q = f"{a} + ___ = {a + b}"
        ans = str(b)
    elif "true" in fmt_low:
        shown = ans if rng.random() < 0.5 else str(a + b + 1)
        q = f"{a} + {b} = {shown} (T/F)"
        ans = "True" if shown == ans else "False"
    elif "fact" in fmt_low:
        q = f"Family: {a}, {b}, {a + b} → {a} + {b} ="
    elif "word" in fmt_low or "story" in fmt_low:
        q = f"Have {a}, get {b} more. Total?"
    elif "code" in fmt_low:
        q = f"Code {a}+{b} ="
    elif "count" in t_low and "group" in fmt_low:
        q = f"Count group ({a} + {b}) ="
    else:
        q = f"{a} + {b} = _____"
    return Problem(number, q, ans, svg=svg, image_uri=img_uri, sub_format=sub_format)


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
