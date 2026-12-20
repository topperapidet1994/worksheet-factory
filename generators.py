"""
generators.py — Grade-specific worksheets (US Common Core aligned)
Pre-K through Grade 5, with distinct topics per grade.
"""
import random
import math
from dataclasses import dataclass, field
from typing import Optional, List
import illustrations as ill


@dataclass
class Problem:
    number: int
    question: str
    answer: str
    svg: Optional[str] = None
    sub_svgs: List[str] = field(default_factory=list)
    decorative_img: Optional[str] = None


NAMES = ["Anna", "Ben", "Cara", "Dan", "Emma", "Finn", "Gina", "Hugo", "Ivy", "Jack", "Lily", "Max"]
ITEMS = ["apples", "pencils", "stickers", "cookies", "books", "marbles", "crayons", "oranges", "balloons"]
PLACES = ["park", "library", "classroom", "garden", "store", "playground"]


def _rect_svg(w, h):
    return (
        f'<svg viewBox="0 0 200 130" xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;max-width:180px;height:auto;display:block;margin:4px 0;">'
        f'<rect x="30" y="20" width="140" height="80" fill="#93c5fd" fill-opacity="0.35" stroke="#1e293b" stroke-width="2"/>'
        f'<text x="100" y="118" text-anchor="middle" font-family="Arial" font-size="14" font-weight="700" fill="#1e293b">{w}</text>'
        f'<text x="14" y="65" text-anchor="middle" font-family="Arial" font-size="14" font-weight="700" fill="#1e293b">{h}</text>'
        f'</svg>'
    )


# ---------- Pre-K / K ----------
def gen_counting_to_10(n=15, use_visual=True):
    probs = []
    for i in range(1, n + 1):
        count = random.randint(1, 10)
        svg = ill.ten_frame(count, 10) if use_visual else None
        probs.append(Problem(i, "How many? ______", str(count), svg=svg))
    return probs


def gen_counting_to_20(n=15, use_visual=True):
    probs = []
    for i in range(1, n + 1):
        count = random.randint(11, 20)
        svg = ill.ten_frame(count, 20) if use_visual else None
        probs.append(Problem(i, "How many? ______", str(count), svg=svg))
    return probs


def gen_shapes(n=10, use_visual=True):
    shapes = ["triangle", "square", "rectangle", "circle"]
    probs = []
    for i in range(1, n + 1):
        sh = random.choice(shapes)
        svg = ill.shape_svg(sh) if use_visual else None
        probs.append(Problem(i, "What shape is this? ______", sh.capitalize(), svg=svg))
    return probs


def gen_patterns(n=10, use_visual=True):
    shapes = ["🔴", "🔵", "🟡", "🟢", "🟠", "🟣"]
    probs = []
    for i in range(1, n + 1):
        a, b = random.sample(shapes, 2)
        seq = [a, b, a, b, a, b]
        probs.append(Problem(i, f"What comes next?  {' '.join(seq)}  ___", b))
    return probs


def gen_number_bonds(n=15, use_visual=True):
    probs = []
    for i in range(1, n + 1):
        total = random.randint(3, 10)
        part1 = random.randint(1, total - 1)
        part2 = total - part1
        svg = ill.ten_frame(total, 10) if use_visual else None
        probs.append(Problem(i, f"{part1} + ___ = {total}", str(part2), svg=svg))
    return probs


def gen_comparing(n=15, use_visual=False):
    probs = []
    for i in range(1, n + 1):
        a, b = random.randint(1, 20), random.randint(1, 20)
        sym = ">" if a > b else ("<" if a < b else "=")
        probs.append(Problem(i, f"{a} ___ {b}   (>, <, =)", sym))
    return probs


# ---------- Arithmetic ----------
def gen_addition_within(max_sum, n=20, use_visual=True):
    probs = []
    for i in range(1, n + 1):
        a = random.randint(1, max_sum - 1)
        b = random.randint(1, max_sum - a)
        svg = None
        if use_visual and max_sum <= 20:
            svg = ill.number_line(0, max_sum, 1, highlight=[a, a + b], jump_from=a, jump_to=a + b)
        probs.append(Problem(i, f"{a} + {b} = ______", str(a + b), svg=svg))
    return probs


def gen_subtraction_within(max_val, n=20, use_visual=True):
    probs = []
    for i in range(1, n + 1):
        a = random.randint(2, max_val)
        b = random.randint(1, a)
        svg = None
        if use_visual and max_val <= 20:
            svg = ill.number_line(0, max_val, 1, highlight=[a - b, a], jump_from=a, jump_to=a - b)
        probs.append(Problem(i, f"{a} − {b} = ______", str(a - b), svg=svg))
    return probs


def gen_multiplication(n=20, use_visual=True):
    probs = []
    for i in range(1, n + 1):
        a, b = random.randint(1, 10), random.randint(1, 10)
        svg = ill.array_grid(a, b) if (use_visual and a <= 5 and b <= 5) else None
        probs.append(Problem(i, f"{a} × {b} = ______", str(a * b), svg=svg))
    return probs


def gen_multiplication_multidigit(n=12, use_visual=False):
    probs = []
    for i in range(1, n + 1):
        a = random.randint(10, 99)
        b = random.randint(2, 9)
        probs.append(Problem(i, f"{a} × {b} = ______", str(a * b)))
    return probs


def gen_division(n=20, use_visual=False):
    probs = []
    for i in range(1, n + 1):
        b = random.randint(2, 10)
        ans = random.randint(2, 10)
        probs.append(Problem(i, f"{b * ans} ÷ {b} = ______", str(ans)))
    return probs


def gen_division_long(n=12, use_visual=False):
    probs = []
    for i in range(1, n + 1):
        b = random.randint(2, 12)
        ans = random.randint(10, 50)
        probs.append(Problem(i, f"{b * ans} ÷ {b} = ______", str(ans)))
    return probs


# ---------- Place Value / Time ----------
def gen_place_value(n=12, level="1", use_visual=True):
    probs = []
    for i in range(1, n + 1):
        if level in ("K", "1"):
            num = random.randint(11, 19)
            t, o = num // 10, num % 10
            svg = ill.base_ten(0, t, o) if use_visual else None
        else:
            h, t, o = random.randint(1, 9), random.randint(1, 9), random.randint(1, 9)
            num = h * 100 + t * 10 + o
            svg = ill.base_ten(h, t, o) if use_visual else None
        probs.append(Problem(i, "Write the number shown: ______", str(num), svg=svg))
    return probs


def gen_time(n=10, level="2", use_visual=True):
    probs = []
    for i in range(1, n + 1):
        hour = random.randint(1, 12)
        minute = random.choice([0, 30]) if level == "2" else random.choice([0, 15, 30, 45])
        svg = ill.clock(hour, minute) if use_visual else None
        probs.append(Problem(i, "What time is shown? ______", f"{hour}:{minute:02d}", svg=svg))
    return probs


# ---------- Fractions ----------
def gen_fractions(n=12, level="3", use_visual=True):
    probs = []
    for i in range(1, n + 1):
        den = random.choice([2, 3, 4, 5, 6, 8])
        num = random.randint(1, den - 1)
        svg = ill.fraction_circle(num, den) if use_visual else None
        probs.append(Problem(i, "What fraction is shaded? ______", f"{num}/{den}", svg=svg))
    return probs


def gen_fraction_ops(n=12, use_visual=False):
    probs = []
    for i in range(1, n + 1):
        den = random.choice([4, 6, 8, 10, 12])
        n1, n2 = random.randint(1, den - 1), random.randint(1, den - 1)
        mode = random.choice(["add", "sub"])
        if mode == "add":
            ans_n, op = n1 + n2, "+"
        else:
            if n1 < n2:
                n1, n2 = n2, n1
            ans_n, op = n1 - n2, "−"
        g = math.gcd(ans_n, den) if ans_n > 0 else 1
        if ans_n == 0:
            ans = "0"
        elif den // g == 1:
            ans = str(ans_n // g)
        else:
            ans = f"{ans_n // g}/{den // g}"
        probs.append(Problem(i, f"{n1}/{den} {op} {n2}/{den} = ______", ans))
    return probs


# ---------- Decimals / Money ----------
def gen_decimals(n=15, use_visual=False):
    probs = []
    for i in range(1, n + 1):
        a, b = random.randint(1, 99) / 10, random.randint(1, 99) / 10
        if random.random() < 0.5:
            ans = round(a + b, 2)
            probs.append(Problem(i, f"{a:.1f} + {b:.1f} = ______", f"{ans:.1f}"))
        else:
            if a < b:
                a, b = b, a
            ans = round(a - b, 2)
            probs.append(Problem(i, f"{a:.1f} − {b:.1f} = ______", f"{ans:.1f}"))
    return probs


def gen_money(n=12, use_visual=False):
    probs = []
    for i in range(1, n + 1):
        c1, c2 = random.randint(5, 500), random.randint(5, 500)
        fmt = lambda c: f"${c // 100}.{c % 100:02d}"
        probs.append(Problem(i, f"{fmt(c1)} + {fmt(c2)} = ______", fmt(c1 + c2)))
    return probs


# ---------- Geometry ----------
def gen_area_perimeter(n=10, use_visual=True):
    probs = []
    for i in range(1, n + 1):
        w, h = random.randint(2, 12), random.randint(2, 12)
        svg = _rect_svg(w, h) if use_visual else None
        if random.random() < 0.5:
            probs.append(Problem(i, f"Find the area: {w} × {h} = ______ sq units", str(w * h), svg=svg))
        else:
            probs.append(Problem(i, f"Find the perimeter: 2 × ({w} + {h}) = ______ units", str(2 * (w + h)), svg=svg))
    return probs


def gen_angles(n=10, use_visual=False):
    probs = []
    for i in range(1, n + 1):
        deg = random.choice([30, 45, 60, 90, 120, 135, 150, 180])
        kind = "acute" if deg < 90 else ("right" if deg == 90 else ("obtuse" if deg < 180 else "straight"))
        probs.append(Problem(i, f"Classify the angle: {deg}° → ______", kind))
    return probs


# ---------- Grade 4 / 5 ----------
def gen_factors(n=10, use_visual=False):
    probs = []
    for i in range(1, n + 1):
        num = random.choice([12, 16, 18, 20, 24, 30, 36, 40, 48])
        factors = [j for j in range(1, num + 1) if num % j == 0]
        if random.random() < 0.5:
            probs.append(Problem(i, f"How many factors does {num} have?", str(len(factors))))
        else:
            probs.append(Problem(i, f"List all factors of {num}.", ", ".join(map(str, factors))))
    return probs


def gen_order_of_ops(n=12, use_visual=False):
    probs = []
    for i in range(1, n + 1):
        a, b, c = random.randint(1, 10), random.randint(1, 5), random.randint(1, 10)
        probs.append(Problem(i, f"{a} + {b} × {c} = ______", str(a + b * c)))
    return probs


def gen_volume(n=10, use_visual=False):
    probs = []
    for i in range(1, n + 1):
        l, w, h = random.randint(2, 10), random.randint(2, 10), random.randint(2, 10)
        probs.append(Problem(i, f"Find the volume: {l} × {w} × {h} = ______ cu units", str(l * w * h)))
    return probs


# ---------- Word Problems ----------
def gen_word_problems(n=10, level="1", use_visual=True):
    probs = []
    for i in range(1, n + 1):
        name, item, place = random.choice(NAMES), random.choice(ITEMS), random.choice(PLACES)
        kind = random.choice(["add", "sub"]) if level in ("1", "2") else random.choice(["add", "sub", "mul"])
        if kind == "add":
            a, b = random.randint(3, 20), random.randint(2, 15)
            q = f"{name} has {a} {item}. {name} gets {b} more at the {place}. How many {item} does {name} have now?"
            ans = a + b
        elif kind == "sub":
            a = random.randint(10, 30)
            b = random.randint(2, a - 2)
            q = f"{name} had {a} {item}. {name} gave {b} {item} to a friend. How many are left?"
            ans = a - b
        else:
            a, b = random.randint(2, 6), random.randint(2, 6)
            q = f"{name} has {a} bags. Each bag has {b} {item}. How many {item} are there in all?"
            ans = a * b
        probs.append(Problem(i, q, str(ans)))
    return probs


# =========================================================
# Topic registry per grade (US Common Core aligned)
# =========================================================
GRADES = ["Pre-K", "K", "1", "2", "3", "4", "5"]


def _t(fn):
    return lambda n, level, use_visual: fn(n=n, use_visual=use_visual)


TOPIC_MAP = {
    "Pre-K": [
        ("Counting to 10", _t(gen_counting_to_10)),
        ("Shapes", _t(gen_shapes)),
        ("Patterns", _t(gen_patterns)),
    ],
    "K": [
        ("Counting to 20", _t(gen_counting_to_20)),
        ("Addition within 5", lambda n, level, use_visual: gen_addition_within(5, n, use_visual)),
        ("Subtraction within 5", lambda n, level, use_visual: gen_subtraction_within(5, n, use_visual)),
        ("Shapes", _t(gen_shapes)),
        ("Comparing Numbers", _t(gen_comparing)),
        ("Number Bonds", _t(gen_number_bonds)),
    ],
    "1": [
        ("Addition within 20", lambda n, level, use_visual: gen_addition_within(20, n, use_visual)),
        ("Subtraction within 20", lambda n, level, use_visual: gen_subtraction_within(20, n, use_visual)),
        ("Place Value (teens)", gen_place_value),
        ("Telling Time (hour/half)", lambda n, level, use_visual: gen_time(n, "2", use_visual)),
        ("Comparing Numbers", _t(gen_comparing)),
        ("Word Problems", gen_word_problems),
    ],
    "2": [
        ("Addition within 100", lambda n, level, use_visual: gen_addition_within(100, n, use_visual)),
        ("Subtraction within 100", lambda n, level, use_visual: gen_subtraction_within(100, n, use_visual)),
        ("Multiplication (Arrays)", _t(gen_multiplication)),
        ("Place Value (hundreds)", gen_place_value),
        ("Telling Time (5 min)", lambda n, level, use_visual: gen_time(n, "3", use_visual)),
        ("Money", _t(gen_money)),
        ("Word Problems", gen_word_problems),
    ],
    "3": [
        ("Multiplication", _t(gen_multiplication)),
        ("Division", _t(gen_division)),
        ("Fractions", gen_fractions),
        ("Area & Perimeter", _t(gen_area_perimeter)),
        ("Word Problems", gen_word_problems),
    ],
    "4": [
        ("Multiplication (2-digit)", _t(gen_multiplication_multidigit)),
        ("Division (long)", _t(gen_division_long)),
        ("Fractions", gen_fractions),
        ("Decimals", _t(gen_decimals)),
        ("Factors & Multiples", _t(gen_factors)),
        ("Area & Perimeter", _t(gen_area_perimeter)),
        ("Angles", _t(gen_angles)),
        ("Word Problems", gen_word_problems),
    ],
    "5": [
        ("Fraction Operations", _t(gen_fraction_ops)),
        ("Decimal Operations", _t(gen_decimals)),
        ("Order of Operations", _t(gen_order_of_ops)),
        ("Volume", _t(gen_volume)),
        ("Word Problems", gen_word_problems),
    ],
}

DIRECTIONS = {
    "Counting to 10": "Count the items. Write the number on the line.",
    "Counting to 20": "Count the items. Write the number on the line.",
    "Shapes": "Identify the shape. Write its name on the line.",
    "Patterns": "Look at the pattern. What comes next?",
    "Comparing Numbers": "Compare the numbers. Write >, <, or =.",
    "Number Bonds": "Find the missing number.",
    "Addition within 5": "Add. Write your answer on the line.",
    "Subtraction within 5": "Subtract. Write your answer on the line.",
    "Addition within 20": "Add. Write your answer on the line.",
    "Subtraction within 20": "Subtract. Write your answer on the line.",
    "Addition within 100": "Add. Write your answer on the line.",
    "Subtraction within 100": "Subtract. Write your answer on the line.",
    "Place Value (teens)": "Count the base-ten blocks. Write the number.",
    "Place Value (hundreds)": "Count the base-ten blocks. Write the number.",
    "Telling Time (hour/half)": "Look at the clock. Write the time.",
    "Telling Time (5 min)": "Look at the clock. Write the time.",
    "Money": "Add the amounts. Write the total in dollars.",
    "Multiplication (Arrays)": "Find each product. Use the array to help.",
    "Multiplication": "Find each product. Write your answer.",
    "Multiplication (2-digit)": "Find each product. Show your work.",
    "Division": "Find each quotient.",
    "Division (long)": "Find each quotient. Show your work.",
    "Fractions": "Identify the fraction shown. Write in simplest form.",
    "Fraction Operations": "Solve each fraction problem.",
    "Decimals": "Solve each decimal problem.",
    "Decimal Operations": "Solve each decimal problem.",
    "Factors & Multiples": "Find all factors of each number.",
    "Area & Perimeter": "Find the area or perimeter of each rectangle.",
    "Angles": "Classify each angle (acute, right, obtuse, straight).",
    "Order of Operations": "Solve using the correct order of operations.",
    "Volume": "Find the volume of each rectangular prism.",
    "Word Problems": "Read each problem. Show your work.",
}


def get_grades():
    return GRADES


def get_topics(grade):
    return [name for name, _ in TOPIC_MAP.get(grade, TOPIC_MAP["1"])]


def get_directions(topic):
    return DIRECTIONS.get(topic, "Solve each problem.")


def generate(topic, n, grade, use_visual=True, seed=None, image_pool=None):
    """Return list[Problem]. Optionally attach random decorative images."""
    if seed is not None:
        random.seed(seed)
    probs = []
    for name, fn in TOPIC_MAP.get(grade, TOPIC_MAP["1"]):
        if name == topic:
            probs = fn(n=n, level=grade, use_visual=use_visual)
            break
    if image_pool:
        for p in probs:
            p.decorative_img = random.choice(image_pool)
    return probs
