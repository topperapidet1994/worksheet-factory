"""
generators.py
เครื่องสร้างโจทย์ใบงานตามหลักสูตร US (Pre-K – Grade 5) สำหรับ TpT
คงหัวข้อเดิมและเพิ่มรูปแบบย่อย (Sub-topics) แยกตามช่วงวัย + บังคับไม่ให้โจทย์ซ้ำใน 1 หน้า
"""
import math
import random
import re
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Set, Tuple
import illustrations as ill


@dataclass
class Problem:
    number: int
    question: str
    answer: str
    svg: Optional[str] = None
    sub_svgs: List[str] = field(default_factory=list)
    overlay_text: Optional[str] = None
    span_cols: int = 1


NAMES = ["Anna", "Ben", "Cara", "Dan", "Emma", "Finn", "Gina", "Hugo", "Ivy", "Jack", "Lily", "Max"]
ITEMS = ["apples", "pencils", "stickers", "cookies", "books", "marbles", "crayons", "oranges", "balloons"]
PLACES = ["park", "library", "classroom", "garden", "store", "playground"]

GRADE_TOPICS: Dict[str, List[str]] = {
    "Pre-K": [
        "Counting (1–5)",
        "Counting (1–10)",
        "Ten Frames (1–5)",
        "Ten Frames (1–10)",
        "Shapes Recognition",
        "Visual Addition (Within 5)",
        "Visual Subtraction (Within 5)",
        "More or Less (1–5)",
    ],
    "K": [
        "Add Within 5",
        "Add Within 10",
        "Missing Addends (To 10)",
        "Subtract Within 5",
        "Subtract Within 10",
        "Ten Frames & Counting",
        "Teen Numbers (11–19)",
        "Place Value",
        "Telling Time (Hour)",
        "Shapes & Attributes",
        "Word Problems (Within 10)",
    ],
    "1": [
        "Add Within 10",
        "Add Within 20",
        "Make 10 Strategy",
        "Missing Addends (To 20)",
        "Subtract Within 10",
        "Subtract Within 20",
        "Fact Families (Add/Sub)",
        "Mixed Operations (Within 20)",
        "Place Value (Tens & Ones)",
        "Telling Time (Hour & Half)",
        "Fractions (Halves & Quarters)",
        "Word Problems (Add/Sub)",
    ],
    "2": [
        "Add 2-Digit (No Regrouping)",
        "Add 2-Digit (Regrouping)",
        "Subtract 2-Digit (No Regrouping)",
        "Subtract 2-Digit (Regrouping)",
        "Arrays & Repeated Addition",
        "Multiplication (Facts 1–5)",
        "Mixed Add & Sub (To 100)",
        "Place Value (Hundreds, Tens, Ones)",
        "Expanded Form",
        "Telling Time (5 Minutes)",
        "Fractions (Halves, Thirds, Fourths)",
        "Word Problems (2-Step)",
    ],
    "3": [
        "Multiplication Facts (1–10)",
        "Multiply by Multiples of 10",
        "Missing Factors (To 10)",
        "Division Facts (1–10)",
        "Fact Families (Mul/Div)",
        "Mixed Operations (+ − × ÷)",
        "Fractions (Identify & Shade)",
        "Fractions (Add Like Denominators)",
        "Equivalent Fractions",
        "Place Value (To 1,000)",
        "Telling Time (Quarter Hour)",
        "Word Problems (Mul/Div)",
    ],
    "4": [
        "Multi-Digit Addition (To 10,000)",
        "Multi-Digit Subtraction (To 10,000)",
        "Multiply 2-Digit × 1-Digit",
        "Multiply 2-Digit × 2-Digit",
        "Division (Basic & Facts)",
        "Division With Remainders",
        "Mixed Operations (+ − × ÷)",
        "Fractions (Add Like Denominators)",
        "Equivalent & Simplifying Fractions",
        "Place Value (Thousands)",
        "Telling Time (Exact Minutes)",
        "Word Problems (Multi-Step)",
    ],
    "5": [
        "Order of Operations (PEMDAS)",
        "Multi-Digit Multiplication",
        "Division (Up to 12s)",
        "Mixed Operations (+ − × ÷)",
        "Fractions (Add Like Denominators)",
        "Fractions (Unlike Denominators)",
        "Place Value (Decimals & Hundreds)",
        "Word Problems (Advanced)",
    ],
}


def grade_typography(grade: str) -> Dict[str, float]:
    table = {
        "Pre-K": {"base_pt": 16.5, "header_pt": 22.0, "svg_scale": 1.35},
        "K":     {"base_pt": 15.0, "header_pt": 21.0, "svg_scale": 1.25},
        "1":     {"base_pt": 13.5, "header_pt": 20.0, "svg_scale": 1.15},
        "2":     {"base_pt": 12.2, "header_pt": 19.5, "svg_scale": 1.08},
        "3":     {"base_pt": 11.2, "header_pt": 19.0, "svg_scale": 1.00},
        "4":     {"base_pt": 10.6, "header_pt": 18.5, "svg_scale": 0.96},
        "5":     {"base_pt": 10.2, "header_pt": 18.5, "svg_scale": 0.94},
    }
    return table.get(grade, table["2"])


def recommended_problem_count(grade: str, topic: str) -> int:
    t = topic.lower()
    if "word problems" in t:
        return 6 if grade in ("Pre-K", "K", "1") else 8
    if "shapes" in t or "more or less" in t:
        return 6
    if "telling time" in t or "fractions" in t or "ten frames" in t or "counting" in t:
        return 6 if grade == "Pre-K" else (8 if grade in ("K", "1") else 12)
    if grade == "Pre-K":
        return 6
    if grade == "K":
        return 10
    if grade == "1":
        return 12
    if grade == "2":
        return 16
    return 18


def normalize_problem_signature(question: str, answer: str) -> Tuple[str, str]:
    """ลายเซ็นโจทย์เพื่อตรวจซ้ำ (ไม่นับเครื่องหมายเท่ากับ/ขีดว่าง)"""
    q_norm = re.sub(r"[=_\s]+", " ", question.lower()).strip()
    return (q_norm, answer.strip().lower())


def _problem_signature(prob: Problem) -> Tuple[str, str]:
    return normalize_problem_signature(prob.question, prob.answer)


def _attach_custom_image(prob: Problem, custom_images: Optional[List[str]], use_visual: bool) -> Problem:
    if use_visual and custom_images:
        uri = random.choice(custom_images)
        img_html = (
            f'<img src="{uri}" alt="visual" '
            f'style="max-width:120px;max-height:85px;object-fit:contain;display:inline-block;margin:2px;" />'
        )
        prob.svg = f"{prob.svg}{img_html}" if prob.svg else img_html
    return prob


def gen_addition(n=12, level="1", use_visual=True, custom_images=None, topic="Addition"):
    t = topic.lower()
    probs = []
    for i in range(1, n + 1):
        svg = None
        if "within 5" in t or level == "Pre-K":
            a = random.randint(1, 4)
            b = random.randint(1, 5 - a)
        elif "within 10" in t or level == "K":
            a = random.randint(1, 8)
            b = random.randint(1, 10 - a)
        elif "make 10" in t:
            a = random.randint(1, 9)
            b = 10 - a
        elif "missing addends" in t:
            hi = 10 if "10" in t else 20
            ans_val = random.randint(4, hi)
            a = random.randint(1, ans_val - 1)
            b = ans_val - a
            svg = ill.number_line(0, hi, 1, highlight=[a, ans_val]) if use_visual else None
            p = Problem(i, f"{a} + ___ = {ans_val}", str(b), svg=svg, overlay_text=str(b))
            probs.append(_attach_custom_image(p, custom_images, use_visual))
            continue
        elif "2-digit (no regrouping)" in t:
            a = random.randint(1, 6) * 10 + random.randint(1, 4)
            b = random.randint(1, 3) * 10 + random.randint(1, 9 - (a % 10))
        elif "2-digit (regrouping)" in t:
            a = random.randint(15, 68)
            b = random.randint(15, 29)
            if (a % 10) + (b % 10) < 10:
                b = (b // 10) * 10 + (10 - (a % 10))
        elif "multi-digit addition" in t:
            a, b = random.randint(1200, 5800), random.randint(1100, 3900)
        elif level == "1":
            a, b = random.randint(1, 12), random.randint(1, 8)
        elif level == "2":
            a, b = random.randint(10, 50), random.randint(5, 45)
        elif level == "3":
            a, b = random.randint(25, 250), random.randint(15, 200)
        elif level == "4":
            a, b = random.randint(200, 2500), random.randint(100, 2000)
        else:
            a, b = random.randint(500, 5000), random.randint(250, 4000)

        ans_val = a + b
        if use_visual and ans_val <= 20 and level in ("Pre-K", "K", "1"):
            svg = ill.number_line(0, ans_val, 1, highlight=[a, ans_val], jump_from=a, jump_to=ans_val)
        ans = str(ans_val)
        p = Problem(i, f"{a} + {b} = ______", ans, svg=svg, overlay_text=ans)
        probs.append(_attach_custom_image(p, custom_images, use_visual))
    return probs


def gen_subtraction(n=12, level="1", use_visual=True, custom_images=None, topic="Subtraction"):
    t = topic.lower()
    probs = []
    for i in range(1, n + 1):
        svg = None
        if "within 5" in t or level == "Pre-K":
            a = random.randint(2, 5)
            b = random.randint(1, a - 1)
        elif "within 10" in t or level == "K":
            a = random.randint(3, 10)
            b = random.randint(1, a)
        elif "2-digit (no regrouping)" in t:
            a = random.randint(3, 9) * 10 + random.randint(5, 9)
            b = random.randint(1, (a // 10) - 1) * 10 + random.randint(1, a % 10)
        elif "2-digit (regrouping)" in t:
            a = random.randint(30, 88)
            b = random.randint(12, a - 10)
            if (a % 10) >= (b % 10):
                b = min((b // 10) * 10 + min(9, (a % 10) + 2), a - 1)
        elif "multi-digit subtraction" in t:
            a = random.randint(3000, 9500)
            b = random.randint(1100, a - 500)
        elif level == "1":
            a = random.randint(4, 20)
            b = random.randint(1, a)
        else:
            a = random.randint(20, 120)
            b = random.randint(5, a)

        ans_val = a - b
        if use_visual and a <= 20 and level in ("Pre-K", "K", "1"):
            svg = ill.number_line(0, a, 1, highlight=[ans_val, a], jump_from=a, jump_to=ans_val)
        ans = str(ans_val)
        p = Problem(i, f"{a} − {b} = ______", ans, svg=svg, overlay_text=ans)
        probs.append(_attach_custom_image(p, custom_images, use_visual))
    return probs


def gen_multiplication(n=12, level="2", use_visual=True, custom_images=None, topic="Multiplication"):
    t = topic.lower()
    probs = []
    for i in range(1, n + 1):
        svg = None
        if "arrays" in t:
            a, b = random.randint(2, 5), random.randint(2, 5)
            svg = ill.array_grid(a, b) if use_visual else None
            ans_val, q = a * b, f"{a} rows × {b} = ______"
        elif "multiples of 10" in t:
            a, b = random.randint(2, 9) * 10, random.randint(2, 9)
            ans_val, q = a * b, f"{a} × {b} = ______"
        elif "missing factors" in t:
            b, ans_val = random.randint(2, 9), random.randint(2, 9)
            a = b * ans_val
            p = Problem(i, f"___ × {b} = {a}", str(ans_val), overlay_text=str(ans_val))
            probs.append(_attach_custom_image(p, custom_images, use_visual))
            continue
        elif "2-digit × 2-digit" in t or "multi-digit multiplication" in t:
            a, b = random.randint(12, 48), random.randint(11, 29)
            ans_val, q = a * b, f"{a} × {b} = ______"
        elif "2-digit × 1-digit" in t:
            a, b = random.randint(12, 89), random.randint(2, 9)
            ans_val, q = a * b, f"{a} × {b} = ______"
        else:
            max_f = 5 if level in ("1", "2") else (10 if level in ("3", "4") else 12)
            a, b = random.randint(2, max_f), random.randint(2, max_f)
            svg = ill.array_grid(a, b) if (use_visual and a <= 5 and b <= 5) else None
            ans_val, q = a * b, f"{a} × {b} = ______"

        ans = str(ans_val)
        p = Problem(i, q, ans, svg=svg, overlay_text=ans)
        probs.append(_attach_custom_image(p, custom_images, use_visual))
    return probs


def gen_division(n=12, level="3", use_visual=False, custom_images=None, topic="Division"):
    t = topic.lower()
    max_div = 6 if level == "3" else 12
    probs = []
    for i in range(1, n + 1):
        b = random.randint(2, max_div)
        q_val = random.randint(2, max_div)
        if "remainders" in t:
            rem = random.randint(1, b - 1)
            a, ans = b * q_val + rem, f"{q_val} R{rem}"
        else:
            a, ans = b * q_val, str(q_val)
        p = Problem(i, f"{a} ÷ {b} = ______", ans, overlay_text=ans)
        probs.append(_attach_custom_image(p, custom_images, use_visual))
    return probs


def gen_mixed(n=12, level="2", use_visual=False, custom_images=None, topic="Mixed Operations"):
    t = topic.lower()
    probs = []
    for i in range(1, n + 1):
        if "pemdas" in t or "order of operations" in t:
            a, b, c = random.randint(2, 8), random.randint(2, 6), random.randint(2, 5)
            ans_val, q = a + b * c, f"{a} + {b} × {c} = ______"
        elif "to 100" in t or level == "2":
            if random.choice([True, False]):
                a, b = random.randint(10, 60), random.randint(10, 35)
                ans_val, q = a + b, f"{a} + {b} = ______"
            else:
                a = random.randint(25, 95)
                b = random.randint(5, a - 5)
                ans_val, q = a - b, f"{a} − {b} = ______"
        elif level in ("K", "1"):
            a, b = random.randint(2, 12), random.randint(1, 8)
            if random.choice([True, False]):
                ans_val, q = a + b, f"{a} + {b} = ______"
            else:
                ans_val, q = a - b, f"{a} − {b} = ______"
        else:
            op = random.choice(["+", "−", "×", "÷"])
            if op == "+":
                a, b = random.randint(12, 120), random.randint(10, 90)
                ans_val = a + b
            elif op == "−":
                a = random.randint(30, 180)
                b = random.randint(5, a - 5)
                ans_val = a - b
            elif op == "×":
                a, b = random.randint(2, 12), random.randint(2, 12)
                ans_val = a * b
            else:
                b, ans_val = random.randint(2, 12), random.randint(2, 12)
                a = b * ans_val
            q = f"{a} {op} {b} = ______"
        ans = str(ans_val)
        p = Problem(i, q, ans, overlay_text=ans)
        probs.append(_attach_custom_image(p, custom_images, use_visual))
    return probs


def gen_fact_families(n=12, level="1", use_visual=False, custom_images=None, topic="Fact Families"):
    probs = []
    for i in range(1, n + 1):
        a, b = random.randint(2, 9), random.randint(2, 9)
        if "mul/div" in topic.lower():
            c = a * b
            ans, q = f"{c}÷{a}={b}", f"Family ({a}, {b}, {c}): {c} ÷ {a} = ___"
        else:
            c = a + b
            ans, q = f"{c}−{a}={b}", f"Family ({a}, {b}, {c}): {c} − {a} = ___"
        p = Problem(i, q, ans, overlay_text=ans)
        probs.append(_attach_custom_image(p, custom_images, use_visual))
    return probs


def gen_word_problems(n=8, level="2", use_visual=True, custom_images=None, topic="Word Problems"):
    probs = []
    for i in range(1, n + 1):
        name, item, place = random.choice(NAMES), random.choice(ITEMS), random.choice(PLACES)
        kind = random.choice(["add", "sub", "mul"])
        if kind == "add" or level in ("Pre-K", "K", "1"):
            a = random.randint(1, 8 if level in ("Pre-K", "K") else 25)
            b = random.randint(1, 5 if level in ("Pre-K", "K") else 20)
            q = f"{name} has {a} {item}. {name} gets {b} more at the {place}. How many now?"
            ans_val = a + b
            svg = ill.bar_model([a, b], total=ans_val) if use_visual else None
        elif kind == "sub":
            a = random.randint(12, 45)
            b = random.randint(2, a - 3)
            q = f"{name} had {a} {item}. {name} gave {b} away. How many are left?"
            ans_val = a - b
            svg = ill.bar_model([ans_val, b], total=a) if use_visual else None
        else:
            a, b = random.randint(2, 7), random.randint(2, 7)
            q = f"{name} has {a} packs of {b} {item}. How many in all?"
            ans_val = a * b
            svg = ill.array_grid(a, b) if use_visual else None
        ans = str(ans_val)
        p = Problem(i, q, ans, svg=svg, overlay_text=ans, span_cols=1)
        probs.append(_attach_custom_image(p, custom_images, use_visual))
    return probs


def gen_fractions(n=10, level="3", use_visual=True, custom_images=None, topic="Fractions"):
    t = topic.lower()
    probs = []
    for i in range(1, n + 1):
        if "halves & quarters" in t:
            den = random.choice([2, 4])
        elif "halves, thirds, fourths" in t:
            den = random.choice([2, 3, 4])
        else:
            den = random.choice([2, 3, 4, 5, 6, 8])
        num = random.randint(1, den - 1)
        if "unlike" in t:
            den2, num2 = (4 if den == 2 else 6), 1
            g = math.gcd(num * den2 + num2 * den, den * den2)
            ans = f"{(num*den2+num2*den)//g}/{(den*den2)//g}"
            q = f"{num}/{den} + {num2}/{den2} = ___"
            svg = ill.fraction_bar(num, den) if use_visual else None
        elif "add like" in t:
            num2 = random.randint(1, den - num)
            ans_num = num + num2
            g = math.gcd(ans_num, den)
            ans = f"{ans_num//g}/{den//g}" if den // g != 1 else str(ans_num // g)
            q = f"{num}/{den} + {num2}/{den} = ___"
            svg = ill.fraction_bar(num, den) if use_visual else None
        elif "equivalent" in t:
            k = random.randint(2, 3)
            ans, q = f"{num*k}/{den*k}", f"{num}/{den} = ___/{den*k}"
            svg = ill.fraction_circle(num, den) if use_visual else None
        else:
            ans, q = f"{num}/{den}", "Fraction shaded: ___"
            svg = ill.fraction_circle(num, den) if use_visual else None
        p = Problem(i, q, ans, svg=svg, overlay_text=ans)
        probs.append(_attach_custom_image(p, custom_images, use_visual))
    return probs


def gen_time(n=10, level="2", use_visual=True, custom_images=None, topic="Telling Time"):
    t = topic.lower()
    probs = []
    for i in range(1, n + 1):
        hour = random.randint(1, 12)
        if "hour)" in t or level in ("K", "1"):
            minute = 0
        elif "half" in t:
            minute = random.choice([0, 30])
        elif "5 minutes" in t:
            minute = random.choice([0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55])
        elif "quarter" in t:
            minute = random.choice([0, 15, 30, 45])
        else:
            minute = random.randint(0, 59)
        svg = ill.clock(hour, minute) if use_visual else None
        ans = f"{hour}:{minute:02d}"
        p = Problem(i, "Time shown: ______", ans, svg=svg, overlay_text=ans)
        probs.append(_attach_custom_image(p, custom_images, use_visual))
    return probs


def gen_place_value(n=10, level="2", use_visual=True, custom_images=None, topic="Place Value"):
    t = topic.lower()
    probs = []
    for i in range(1, n + 1):
        if "teen" in t or level in ("K", "1"):
            num = random.randint(11, 19)
            svg = ill.base_ten(0, num // 10, num % 10) if use_visual else None
            q, ans = "Blocks value: ___", str(num)
        elif "expanded" in t:
            h, tens, ones = random.randint(1, 9), random.randint(1, 9), random.randint(1, 9)
            num = h * 100 + tens * 10 + ones
            q, ans, svg = f"{h*100} + {tens*10} + {ones} = ___", str(num), None
        elif "decimals" in t:
            a, b = random.randint(1, 9), random.randint(1, 9)
            q, ans, svg = f"{a} ones + {b} tenths = ___", f"{a}.{b}", None
        else:
            h = 0 if level == "1" else random.randint(1, 9)
            tens, ones = random.randint(1, 9), random.randint(1, 9)
            num = h * 100 + tens * 10 + ones
            svg = ill.base_ten(h, tens, ones) if use_visual else None
            q, ans = "Blocks value: ___", str(num)
        p = Problem(i, q, ans, svg=svg, overlay_text=ans)
        probs.append(_attach_custom_image(p, custom_images, use_visual))
    return probs


def gen_counting(n=8, level="Pre-K", use_visual=True, custom_images=None, topic="Counting"):
    t = topic.lower()
    hi = 5 if ("1–5" in t or "within 5" in t or level == "Pre-K") else 10
    probs = []
    for i in range(1, n + 1):
        val = random.randint(1, hi)
        svg = ill.ten_frame(val, total=10) if use_visual else None
        ans = str(val)
        p = Problem(i, f"Count (1–{hi}): ___", ans, svg=svg, overlay_text=ans)
        probs.append(_attach_custom_image(p, custom_images, use_visual))
    return probs


def gen_compare(n=6, level="Pre-K", use_visual=True, custom_images=None, topic="More or Less"):
    probs = []
    for i in range(1, n + 1):
        a, b = random.randint(1, 5), random.randint(1, 5)
        while a == b:
            b = random.randint(1, 5)
        ans = str(max(a, b))
        svg = ill.ten_frame(a, total=10) if use_visual else None
        p = Problem(i, f"Compare {a} & {b} (More): ___", ans, svg=svg, overlay_text=ans)
        probs.append(_attach_custom_image(p, custom_images, use_visual))
    return probs


def gen_shapes(n=6, level="Pre-K", use_visual=True, custom_images=None, topic="Shapes"):
    shapes = [("triangle", "Triangle"), ("square", "Square"), ("rectangle", "Rectangle"), ("circle", "Circle")]
    probs = []
    for i in range(1, n + 1):
        key, label = random.choice(shapes)
        svg = ill.shape_svg(shape=key) if use_visual else None
        p = Problem(i, "Shape name: ______", label, svg=svg, overlay_text=label)
        probs.append(_attach_custom_image(p, custom_images, use_visual))
    return probs


def _dispatch_topic(topic: str) -> Callable:
    t = topic.lower()
    if "more or less" in t:
        return gen_compare
    if "counting" in t or "ten frames" in t:
        return gen_counting
    if "shape" in t:
        return gen_shapes
    if "fact families" in t:
        return gen_fact_families
    if "word problems" in t:
        return gen_word_problems
    if "fraction" in t:
        return gen_fractions
    if "time" in t:
        return gen_time
    if "place value" in t or "expanded" in t or "teen" in t or "decimals" in t:
        return gen_place_value
    if "mixed" in t or "pemdas" in t:
        return gen_mixed
    if "division" in t:
        return gen_division
    if "multipl" in t or "arrays" in t or "factors" in t:
        return gen_multiplication
    if "subtract" in t:
        return gen_subtraction
    return gen_addition


GENERATOR_MAP = {t: _dispatch_topic(t) for ts in GRADE_TOPICS.values() for t in ts}


def _dedupe_page_problems(
    fn: Callable,
    n: int,
    level: str,
    use_visual: bool,
    custom_images: Optional[List[str]],
    topic: str,
    blocked_sigs: Optional[Set[Tuple[str, str]]] = None,
) -> List[Problem]:
    """กรองไม่ให้โจทย์ซ้ำในหน้าเดียวกัน (และหลีกเลี่ยงซ้ำข้ามหน้าในโหมด Batch)"""
    unique: List[Problem] = []
    seen_local: Set[Tuple[str, str]] = set()
    blocked = blocked_sigs or set()

    # รอบที่ 1: เลี่ยงทั้งในหน้าและข้ามหน้า
    for _ in range(max(n * 25, 120)):
        if len(unique) >= n:
            break
        batch = fn(n=n, level=level, use_visual=use_visual, custom_images=custom_images, topic=topic)
        for p in batch:
            sig = _problem_signature(p)
            if sig not in seen_local and sig not in blocked:
                seen_local.add(sig)
                unique.append(p)
                if len(unique) >= n:
                    break

    # รอบที่ 2: บังคับห้ามซ้ำในหน้าเดียวกันอย่างน้อยที่สุด
    if len(unique) < n:
        for _ in range(max(n * 25, 120)):
            if len(unique) >= n:
                break
            batch = fn(n=n, level=level, use_visual=use_visual, custom_images=custom_images, topic=topic)
            for p in batch:
                sig = _problem_signature(p)
                if sig not in seen_local:
                    seen_local.add(sig)
                    unique.append(p)
                    if len(unique) >= n:
                        break

    for idx, p in enumerate(unique, start=1):
        p.number = idx
    return unique


def generate(
    topic: str,
    n: int,
    level: str,
    use_visual: bool = True,
    seed: Optional[int] = None,
    custom_images: Optional[List[str]] = None,
    blocked_sigs: Optional[Set[Tuple[str, str]]] = None,
) -> List[Problem]:
    if seed is not None:
        random.seed(seed)
    fn = _dispatch_topic(topic)
    return _dedupe_page_problems(
        fn=fn,
        n=n,
        level=level,
        use_visual=use_visual,
        custom_images=custom_images,
        topic=topic,
        blocked_sigs=blocked_sigs,
    )
