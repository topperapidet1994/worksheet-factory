"""
generators.py
เครื่องสร้างโจทย์ใบงานตามหลักสูตร US (Pre-K – Grade 5) สำหรับ TpT
คงหัวข้อเดิมและเพิ่มหัวข้อย่อยแยกตามช่วงวัย
"""
import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import illustrations as ill


@dataclass
class Problem:
    number: int
    question: str
    answer: str
    svg: Optional[str] = None
    sub_svgs: List[str] = field(default_factory=list)
    overlay_text: Optional[str] = None  # ใช้สำหรับเฉลยแบบซ้อนทับบนใบงาน


NAMES = ["Anna", "Ben", "Cara", "Dan", "Emma", "Finn", "Gina", "Hugo", "Ivy", "Jack", "Lily", "Max"]
ITEMS = ["apples", "pencils", "stickers", "cookies", "books", "marbles", "crayons", "oranges", "balloons"]
PLACES = ["park", "library", "classroom", "garden", "store", "playground"]

# หัวข้อย่อยแยกตามระดับชั้น (US Common Core / TpT style)
GRADE_TOPICS: Dict[str, List[str]] = {
    "Pre-K": [
        "Counting (1–5)",
        "Ten Frames (1–10)",
        "Shapes Recognition",
        "Visual Addition (Within 5)",
        "Visual Subtraction (Within 5)",
    ],
    "K": [
        "Addition",
        "Subtraction",
        "Ten Frames & Counting",
        "Place Value",
        "Telling Time",
        "Shapes & Attributes",
        "Word Problems",
    ],
    "1": [
        "Addition",
        "Subtraction",
        "Mixed Operations",
        "Place Value",
        "Telling Time",
        "Word Problems",
        "Fractions (Halves & Quarters)",
    ],
    "2": [
        "Addition",
        "Subtraction",
        "Multiplication",
        "Mixed Operations",
        "Place Value",
        "Telling Time",
        "Fractions",
        "Word Problems",
    ],
    "3": [
        "Multiplication",
        "Division",
        "Mixed Operations",
        "Fractions",
        "Place Value",
        "Telling Time",
        "Word Problems",
    ],
    "4": [
        "Multiplication",
        "Division",
        "Mixed Operations",
        "Fractions",
        "Place Value",
        "Word Problems",
        "Telling Time",
    ],
    "5": [
        "Mixed Operations",
        "Multiplication",
        "Division",
        "Fractions",
        "Place Value",
        "Word Problems",
    ],
}

ALL_TOPICS: List[str] = []
for _g, _ts in GRADE_TOPICS.items():
    for _t in _ts:
        if _t not in ALL_TOPICS:
            ALL_TOPICS.append(_t)


def recommended_problem_count(grade: str, topic: str) -> int:
    """จำนวนข้อที่เหมาะสมกับช่วงวัยและหัวข้อ (Auto-fit)"""
    if grade == "Pre-K":
        return 6 if "Shapes" in topic or "Frames" in topic else 8
    if grade == "K":
        return 10 if topic in ("Word Problems", "Telling Time") else 12
    if grade == "1":
        return 12 if topic in ("Word Problems", "Fractions (Halves & Quarters)") else 16
    if grade == "2":
        return 12 if topic == "Word Problems" else 20
    if grade == "3":
        return 12 if topic == "Word Problems" else 24
    if grade == "4":
        return 12 if topic == "Word Problems" else 24
    return 12 if topic == "Word Problems" else 24


def _safe_range(level: str) -> Tuple[int, int]:
    ranges = {
        "Pre-K": (1, 3),
        "K": (1, 5),
        "1": (1, 10),
        "2": (1, 20),
        "3": (2, 50),
        "4": (5, 100),
        "5": (10, 200),
    }
    return ranges.get(level, (1, 20))


def _attach_custom_image(prob: Problem, custom_images: Optional[List[str]], use_visual: bool) -> Problem:
    """แนบรูปจาก GitHub (data URI) หากผู้ใช้เลือกหมวดภาพเอง"""
    if use_visual and custom_images:
        uri = random.choice(custom_images)
        img_html = (
            f'<img src="{uri}" alt="visual" '
            f'style="max-width:110px;max-height:80px;object-fit:contain;display:inline-block;margin:4px;" />'
        )
        prob.svg = f"{prob.svg}{img_html}" if prob.svg else img_html
    return prob


def gen_addition(n=20, level="1", use_visual=True, custom_images=None):
    lo, hi = _safe_range(level)
    if level == "Pre-K":
        hi = 3
    probs = []
    for i in range(1, n + 1):
        a = random.randint(lo, hi)
        b = random.randint(lo, hi)
        svg = (
            ill.number_line(0, a + b, 1, highlight=[a, a + b], jump_from=a, jump_to=a + b)
            if (use_visual and a + b <= 20)
            else None
        )
        ans = str(a + b)
        p = Problem(i, f"{a} + {b} = ______", ans, svg=svg, overlay_text=ans)
        probs.append(_attach_custom_image(p, custom_images, use_visual))
    return probs


def gen_subtraction(n=20, level="1", use_visual=True, custom_images=None):
    lo, hi = _safe_range(level)
    probs = []
    for i in range(1, n + 1):
        a = random.randint(max(lo, 2), hi)
        b = random.randint(1, a)
        svg = (
            ill.number_line(0, a, 1, highlight=[a - b, a], jump_from=a, jump_to=a - b)
            if (use_visual and a <= 20)
            else None
        )
        ans = str(a - b)
        p = Problem(i, f"{a} − {b} = ______", ans, svg=svg, overlay_text=ans)
        probs.append(_attach_custom_image(p, custom_images, use_visual))
    return probs


def gen_multiplication(n=20, level="2", use_visual=True, custom_images=None):
    max_f = 5 if level in ("1", "2") else (10 if level in ("3", "4") else 12)
    probs = []
    for i in range(1, n + 1):
        a = random.randint(1, max_f)
        b = random.randint(1, max_f)
        svg = ill.array_grid(a, b) if (use_visual and a <= 5 and b <= 5) else None
        ans = str(a * b)
        p = Problem(i, f"{a} × {b} = ______", ans, svg=svg, overlay_text=ans)
        probs.append(_attach_custom_image(p, custom_images, use_visual))
    return probs


def gen_division(n=20, level="3", use_visual=False, custom_images=None):
    max_div = 5 if level == "2" else (10 if level in ("3", "4") else 12)
    probs = []
    for i in range(1, n + 1):
        b = random.randint(2, max_div)
        ans_val = random.randint(2, max_div)
        a = b * ans_val
        ans = str(ans_val)
        p = Problem(i, f"{a} ÷ {b} = ______", ans, overlay_text=ans)
        probs.append(_attach_custom_image(p, custom_images, use_visual))
    return probs


def gen_mixed(n=20, level="2", use_visual=False, custom_images=None):
    lo, hi = _safe_range(level)
    ops = ["+", "-"] if level in ("K", "1") else (["+", "-", "×"] if level == "2" else ["+", "-", "×", "÷"])
    probs = []
    for i in range(1, n + 1):
        op = random.choice(ops)
        if op == "+":
            a, b = random.randint(lo, hi), random.randint(lo, hi)
            ans_val = a + b
        elif op == "-":
            a = random.randint(max(lo, 2), hi)
            b = random.randint(1, a)
            ans_val = a - b
        elif op == "×":
            a, b = random.randint(2, 10), random.randint(2, 10)
            ans_val = a * b
        else:
            b = random.randint(2, 10)
            ans_val = random.randint(2, 10)
            a = b * ans_val
        ans = str(ans_val)
        p = Problem(i, f"{a} {op} {b} = ______", ans, overlay_text=ans)
        probs.append(_attach_custom_image(p, custom_images, use_visual))
    return probs


def gen_word_problems(n=10, level="2", use_visual=True, custom_images=None):
    probs = []
    for i in range(1, n + 1):
        name = random.choice(NAMES)
        item = random.choice(ITEMS)
        place = random.choice(PLACES)
        kind = random.choice(["add", "sub", "mul"])

        if kind == "add" or level in ("Pre-K", "K", "1"):
            a, b = random.randint(1, 10 if level in ("Pre-K", "K") else 20), random.randint(1, 5 if level in ("Pre-K", "K") else 15)
            q = f"{name} has {a} {item}. {name} gets {b} more at the {place}. How many {item} does {name} have now?"
            ans_val = a + b
            svg = ill.bar_model([a, b], total=ans_val) if use_visual else None
        elif kind == "sub":
            a = random.randint(10, 30)
            b = random.randint(2, a - 2)
            q = f"{name} had {a} {item}. {name} gave {b} {item} to a friend. How many {item} are left?"
            ans_val = a - b
            svg = ill.bar_model([ans_val, b], total=a) if use_visual else None
        else:
            a, b = random.randint(2, 6), random.randint(2, 6)
            q = f"{name} has {a} bags. Each bag has {b} {item}. How many {item} are there in all?"
            ans_val = a * b
            svg = ill.array_grid(a, b) if use_visual else None

        ans = str(ans_val)
        p = Problem(i, q, ans, svg=svg, overlay_text=ans)
        probs.append(_attach_custom_image(p, custom_images, use_visual))
    return probs


def gen_fractions(n=12, level="3", use_visual=True, custom_images=None):
    probs = []
    for i in range(1, n + 1):
        den = random.choice([2, 4] if level in ("1", "Pre-K") else [2, 3, 4, 5, 6, 8])
        num = random.randint(1, den - 1)
        if level in ("Pre-K", "K", "1", "2"):
            svg = ill.fraction_circle(num, den) if use_visual else None
            ans = f"{num}/{den}"
            p = Problem(i, "What fraction is shaded? ______", ans, svg=svg, overlay_text=ans)
        else:
            num2 = random.randint(1, den - num)
            ans_num = num + num2
            g = math.gcd(ans_num, den)
            ans = f"{ans_num//g}/{den//g}" if den // g != 1 else str(ans_num // g)
            svg = ill.fraction_bar(num, den) if use_visual else None
            p = Problem(i, f"{num}/{den} + {num2}/{den} = ______", ans, svg=svg, overlay_text=ans)
        probs.append(_attach_custom_image(p, custom_images, use_visual))
    return probs


def gen_time(n=10, level="2", use_visual=True, custom_images=None):
    probs = []
    for i in range(1, n + 1):
        hour = random.randint(1, 12)
        if level in ("Pre-K", "K", "1"):
            minute = 0
        elif level == "2":
            minute = random.choice([0, 30])
        else:
            minute = random.choice([0, 15, 30, 45])
        svg = ill.clock(hour, minute) if use_visual else None
        ans = f"{hour}:{minute:02d}"
        p = Problem(i, "What time is shown on the clock? ______", ans, svg=svg, overlay_text=ans)
        probs.append(_attach_custom_image(p, custom_images, use_visual))
    return probs


def gen_place_value(n=12, level="2", use_visual=True, custom_images=None):
    probs = []
    for i in range(1, n + 1):
        if level in ("Pre-K", "K", "1"):
            num = random.randint(11, 19)
            t, o = num // 10, num % 10
            svg = ill.base_ten(0, t, o) if use_visual else None
        else:
            h = random.randint(1, 9)
            t = random.randint(1, 9)
            o = random.randint(1, 9)
            num = h * 100 + t * 10 + o
            svg = ill.base_ten(h, t, o) if use_visual else None
        ans = str(num)
        p = Problem(i, "Write the number shown by the blocks: ______", ans, svg=svg, overlay_text=ans)
        probs.append(_attach_custom_image(p, custom_images, use_visual))
    return probs


def gen_counting(n=8, level="Pre-K", use_visual=True, custom_images=None):
    hi = 5 if level == "Pre-K" else 10
    probs = []
    for i in range(1, n + 1):
        val = random.randint(1, hi)
        svg = ill.ten_frame(val, total=10) if use_visual else None
        ans = str(val)
        p = Problem(i, f"Count and write the number (1–{hi}): ______", ans, svg=svg, overlay_text=ans)
        probs.append(_attach_custom_image(p, custom_images, use_visual))
    return probs


def gen_shapes(n=6, level="Pre-K", use_visual=True, custom_images=None):
    shapes = [("triangle", "Triangle"), ("square", "Square"), ("rectangle", "Rectangle"), ("circle", "Circle")]
    probs = []
    for i in range(1, n + 1):
        key, label = random.choice(shapes)
        svg = ill.shape_svg(shape=key) if use_visual else None
        p = Problem(i, "Circle/write the shape name: ______", label, svg=svg, overlay_text=label)
        probs.append(_attach_custom_image(p, custom_images, use_visual))
    return probs


GENERATOR_MAP = {
    "Counting (1–5)": gen_counting,
    "Ten Frames (1–10)": gen_counting,
    "Ten Frames & Counting": gen_counting,
    "Shapes Recognition": gen_shapes,
    "Shapes & Attributes": gen_shapes,
    "Visual Addition (Within 5)": gen_addition,
    "Visual Subtraction (Within 5)": gen_subtraction,
    "Fractions (Halves & Quarters)": gen_fractions,
    "Addition": gen_addition,
    "Subtraction": gen_subtraction,
    "Multiplication": gen_multiplication,
    "Division": gen_division,
    "Mixed Operations": gen_mixed,
    "Word Problems": gen_word_problems,
    "Fractions": gen_fractions,
    "Telling Time": gen_time,
    "Place Value": gen_place_value,
}


def generate(
    topic: str,
    n: int,
    level: str,
    use_visual: bool = True,
    seed: Optional[int] = None,
    custom_images: Optional[List[str]] = None,
) -> List[Problem]:
    if seed is not None:
        random.seed(seed)
    fn = GENERATOR_MAP.get(topic, gen_addition)
    return fn(n=n, level=level, use_visual=use_visual, custom_images=custom_images)
