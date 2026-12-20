"""
generators.py — US Common Core aligned, image-aware generators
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
    visual_html: Optional[str] = None
    answer_html: Optional[str] = None
    decorative_img: Optional[str] = None
    sub_svgs: List[str] = field(default_factory=list)


NAMES = ["Anna", "Ben", "Cara", "Dan", "Emma", "Finn", "Gina", "Hugo", "Ivy", "Jack", "Lily", "Max"]
ITEMS = ["apples", "pencils", "stickers", "cookies", "books", "marbles", "crayons", "oranges", "balloons"]
PLACES = ["park", "library", "classroom", "garden", "store", "playground"]
SHAPES = ["circle", "triangle", "square", "star", "heart"]
SHAPE_NAMES = {"circle": "Circle", "triangle": "Triangle", "square": "Square", "star": "Star", "heart": "Heart"}


def _pick_img(image_pool):
    return random.choice(image_pool) if image_pool else None


def _imgs_html(uri, count, cls="count-img", max_cols=5):
    if not uri or count <= 0:
        return ""
    imgs = "".join(f'<img src="{uri}" class="{cls}" alt=""/>' for _ in range(count))
    return f'<div class="img-grid" style="--cols:{max_cols};">{imgs}</div>'


def _compare_html(uri, a, b):
    ga = "".join(f'<img src="{uri}" class="count-img" alt=""/>' for _ in range(a))
    gb = "".join(f'<img src="{uri}" class="count-img" alt=""/>' for _ in range(b))
    return f'''
    <div class="compare-row">
      <div class="compare-box">
        <div class="compare-num">{a}</div>
        <div class="img-grid">{ga}</div>
      </div>
      <div class="compare-symbol">___</div>
      <div class="compare-box">
        <div class="compare-num">{b}</div>
        <div class="img-grid">{gb}</div>
      </div>
    </div>'''


def _rect_svg(w, h):
    return (
        f'<svg viewBox="0 0 200 130" xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;max-width:160px;height:auto;display:block;margin:4px 0;">'
        f'<rect x="30" y="20" width="140" height="80" fill="#93c5fd" fill-opacity="0.35" stroke="#1e293b" stroke-width="2"/>'
        f'<text x="100" y="118" text-anchor="middle" font-family="Arial" font-size="14" font-weight="700" fill="#1e293b">{w}</text>'
        f'<text x="14" y="65" text-anchor="middle" font-family="Arial" font-size="14" font-weight="700" fill="#1e293b">{h}</text>'
        f'</svg>'
    )


# ---------------- Counting ----------------
def gen_counting_to_10(n=15, level="Pre-K", use_visual=True, image_pool=None):
    probs = []
    for i in range(1, n + 1):
        count = random.randint(1, 10)
        svg, vh = None, None
        if use_visual:
            uri = _pick_img(image_pool)
            if uri:
                vh = _imgs_html(uri, count, max_cols=5)
            else:
                svg = ill.ten_frame(count, 10)
        probs.append(Problem(i, "How many? Write the number: ______", str(count), svg=svg, visual_html=vh))
    return probs


def gen_counting_to_20(n=15, level="K", use_visual=True, image_pool=None):
    probs = []
    for i in range(1, n + 1):
        count = random.randint(11, 20)
        svg, vh = None, None
        if use_visual:
            uri = _pick_img(image_pool)
            if uri:
                vh = _imgs_html(uri, count, max_cols=10)
            else:
                svg = ill.ten_frame(count, 20)
        probs.append(Problem(i, "How many? Write the number: ______", str(count), svg=svg, visual_html=vh))
    return probs


def gen_shapes(n=10, level="Pre-K", use_visual=True, image_pool=None):
    probs = []
    for i in range(1, n + 1):
        sh = random.choice(["triangle", "square", "rectangle", "circle"])
        svg = ill.shape_svg(sh) if use_visual else None
        probs.append(Problem(i, "What shape is this? ______", sh.capitalize(), svg=svg))
    return probs


def gen_patterns(n=10, level="Pre-K", use_visual=True, image_pool=None):
    probs = []
    for i in range(1, n + 1):
        if use_visual and image_pool:
            if len(image_pool) >= 2:
                a_img, b_img = random.sample(image_pool, 2)
            else:
                a_img = b_img = image_pool[0]
            seq = [a_img, b_img, a_img, b_img, a_img]
            row = "".join(f'<img src="{u}" class="pattern-img" alt=""/>' for u in seq)
            vh = f'<div class="pattern-row">{row}<span class="pattern-blank"></span></div>'
            ans_html = f'<img src="{b_img}" class="ans-img" alt=""/>'
            probs.append(Problem(i, "What comes next in the pattern?", "Image B", visual_html=vh, answer_html=ans_html))
        elif use_visual:
            s1, s2 = random.sample(SHAPES, 2)
            seq = [s1, s2, s1, s2, s1]
            vh = ill.pattern_svg(seq)
            ans_html = ill.shape_icon_svg(s2, size=24)
            probs.append(Problem(i, "What comes next in the pattern? ______", SHAPE_NAMES[s2], visual_html=vh, answer_html=ans_html))
        else:
            a = random.randint(1, 9)
            step = random.choice([1, 2])
            seq = [a, a + step, a + 2 * step, a + 3 * step]
            q = "What comes next? " + ", ".join(map(str, seq)) + ", ______"
            probs.append(Problem(i, q, str(a + 4 * step)))
    return probs


def gen_number_bonds(n=15, level="K", use_visual=True, image_pool=None):
    probs = []
    for i in range(1, n + 1):
        total = random.randint(3, 10)
        p1 = random.randint(1, total - 1)
        p2 = total - p1
        svg, vh = None, None
        if use_visual:
            uri = _pick_img(image_pool)
            if uri:
                vh = _imgs_html(uri, total, max_cols=5)
            else:
                svg = ill.ten_frame(total, 10)
        probs.append(Problem(i, f"{p1} + ___ = {total}", str(p2), svg=svg, visual_html=vh))
    return probs


def gen_comparing(n=15, level="K", use_visual=True, image_pool=None, max_val=10):
    probs = []
    for i in range(1, n + 1):
        a, b = random.randint(1, max_val), random.randint(1, max_val)
        sym = ">" if a > b else ("<" if a < b else "=")
        vh = None
        q = f"{a} ___ {b}   (>, <, =)"
        if use_visual:
            uri = _pick_img(image_pool)
            if uri and max_val <= 10:
                vh = _compare_html(uri, a, b)
                q = "Compare. Write >, <, or = in the box."
        probs.append(Problem(i, q, sym, visual_html=vh))
    return probs


# ---------------- Addition / Subtraction ----------------
def gen_addition_within(max_sum, n=20, level="K", use_visual=True, image_pool=None):
    probs = []
    for i in range(1, n + 1):
        a = random.randint(1, max_sum - 1)
        b = random.randint(1, max_sum - a)
        svg, vh = None, None
        if use_visual:
            uri = _pick_img(image_pool)
            if uri and max_sum <= 10:
                ga = "".join(f'<img src="{uri}" class="count-img" alt=""/>' for _ in range(a))
                gb = "".join(f'<img src="{uri}" class="count-img" alt=""/>' for _ in range(b))
                vh = (
                    f'<div class="add-row"><div class="img-grid">{ga}</div>'
                    f'<span class="math-op">+</span><div class="img-grid">{gb}</div>'
                    f'<span class="math-op">=</span><span class="blank-box"></span></div>'
                )
            elif max_sum <= 20:
                svg = ill.number_line(0, max_sum, 1, highlight=[a, a + b], jump_from=a, jump_to=a + b)
        probs.append(Problem(i, f"{a} + {b} = ______", str(a + b), svg=svg, visual_html=vh))
    return probs


def gen_subtraction_within(max_val, n=20, level="K", use_visual=True, image_pool=None):
    probs = []
    for i in range(1, n + 1):
        a = random.randint(2, max_val)
        b = random.randint(1, a)
        svg, vh = None, None
        if use_visual:
            uri = _pick_img(image_pool)
            if uri and max_val <= 10:
                imgs = []
                for idx in range(a):
                    cls = "count-img crossed" if idx >= a - b else "count-img"
                    imgs.append(f'<img src="{uri}" class="{cls}" alt=""/>')
                vh = f'<div class="img-grid">{"".join(imgs)}</div>'
            elif max_val <= 20:
                svg = ill.number_line(0, max_val, 1, highlight=[a - b, a], jump_from=a, jump_to=a - b)
        probs.append(Problem(i, f"{a} − {b} = ______", str(a - b), svg=svg, visual_html=vh))
    return probs


def gen_multiplication(n=20, level="2", use_visual=True, image_pool=None):
    probs = []
    for i in range(1, n + 1):
        a, b = random.randint(1, 10), random.randint(1, 10)
        svg = ill.array_grid(a, b) if (use_visual and a <= 5 and b <= 5) else None
        probs.append(Problem(i, f"{a} × {b} = ______", str(a * b), svg=svg))
    return probs


def gen_multiplication_multidigit(n=12, level="4", use_visual=False, image_pool=None):
    probs = []
    for i in range(1, n + 1):
        a, b = random.randint(10, 99), random.randint(2, 9)
        probs.append(Problem(i, f"{a} × {b} = ______", str(a * b)))
    return probs


def gen_division(n=20, level="3", use_visual=False, image_pool=None):
    probs = []
    for i in range(1, n + 1):
        b = random.randint(2, 10)
        ans = random.randint(2, 10)
        probs.append(Problem(i, f"{b * ans} ÷ {b} = ______", str(ans)))
    return probs


def gen_division_long(n=12, level="4", use_visual=False, image_pool=None):
    probs = []
    for i in range(1, n + 1):
        b = random.randint(2, 12)
        ans = random.randint(10, 50)
        probs.append(Problem(i, f"{b * ans} ÷ {b} = ______", str(ans)))
    return probs


def gen_place_value(n=12, level="1", use_visual=True, image_pool=None):
    probs = []
    for i in range(1, n + 1):
        if level in ("Pre-K", "K", "1"):
            num = random.randint(11, 19)
            t, o = num // 10, num % 10
            svg = ill.base_ten(0, t, o) if use_visual else None
        else:
            h, t, o = random.randint(1, 9), random.randint(1, 9), random.randint(1, 9)
            num = h * 100 + t * 10 + o
            svg = ill.base_ten(h, t, o) if use_visual else None
        probs.append(Problem(i, "Write the number shown: ______", str(num), svg=svg))
    return probs


def gen_time(n=10, level="2", use_visual=True, image_pool=None):
    probs = []
    for i in range(1, n + 1):
        hour = random.randint(1, 12)
        minute = random.choice([0, 30]) if level in ("K", "1", "2") else random.choice([0, 15, 30, 45])
        svg = ill.clock(hour, minute) if use_visual else None
        probs.append(Problem(i, "What time is shown? ______", f"{hour}:{minute:02d}", svg=svg))
    return probs


def gen_fractions(n=12, level="3", use_visual=True, image_pool=None):
    probs = []
    for i in range(1, n + 1):
        den = random.choice([2, 3, 4, 5, 6, 8])
        num = random.randint(1, den - 1)
        svg = ill.fraction_circle(num, den) if use_visual else None
        probs.append(Problem(i, "What fraction is shaded? ______", f"{num}/{den}", svg=svg))
    return probs


def gen_fraction_ops(n=12, level="5", use_visual=False, image_pool=None):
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
        if ans_n == 0:
            ans = "0"
        else:
            g = math.gcd(ans_n, den)
            ans = str(ans_n // g) if den // g == 1 else f"{ans_n // g}/{den // g}"
        probs.append(Problem(i, f"{n1}/{den} {op} {n2}/{den} = ______", ans))
    return probs


def gen_decimals(n=15, level="4", use_visual=False, image_pool=None):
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


def gen_money(n=12, level="2", use_visual=False, image_pool=None):
    probs = []
    fmt = lambda c: f"${c // 100}.{c % 100:02d}"
    for i in range(1, n + 1):
        c1, c2 = random.randint(5, 500), random.randint(5, 500)
        probs.append(Problem(i, f"{fmt(c1)} + {fmt(c2)} = ______", fmt(c1 + c2)))
    return probs


def gen_area_perimeter(n=10, level="3", use_visual=True, image_pool=None):
    probs = []
    for i in range(1, n + 1):
        w, h = random.randint(2, 12), random.randint(2, 12)
        svg = _rect_svg(w, h) if use_visual else None
        if random.random() < 0.5:
            probs.append(Problem(i, f"Find the area: {w} × {h} = ______ sq units", str(w * h), svg=svg))
        else:
            probs.append(Problem(i, f"Find the perimeter: 2 × ({w} + {h}) = ______ units", str(2 * (w + h)), svg=svg))
    return probs


def gen_angles(n=10, level="4", use_visual=False, image_pool=None):
    probs = []
    for i in range(1, n + 1):
        deg = random.choice([30, 45, 60, 90, 120, 135, 150, 180])
        kind = "acute" if deg < 90 else ("right" if deg == 90 else ("obtuse" if deg < 180 else "straight"))
        probs.append(Problem(i, f"Classify the angle: {deg}° → ______", kind))
    return probs


def gen_factors(n=10, level="4", use_visual=False, image_pool=None):
    probs = []
    for i in range(1, n + 1):
        num = random.choice([12, 16, 18, 20, 24, 30, 36, 40, 48])
        factors = [j for j in range(1, num + 1) if num % j == 0]
        if random.random() < 0.5:
            probs.append(Problem(i, f"How many factors does {num} have?", str(len(factors))))
        else:
            probs.append(Problem(i, f"List all factors of {num}.", ", ".join(map(str, factors))))
    return probs


def gen_order_of_ops(n=12, level="5", use_visual=False, image_pool=None):
    probs = []
    for i in range(1, n + 1):
        a, b, c = random.randint(1, 10), random.randint(1, 5), random.randint(1, 10)
        probs.append(Problem(i, f"{a} + {b} × {c} = ______", str(a + b * c)))
    return probs


def gen_volume(n=10, level="5", use_visual=False, image_pool=None):
    probs = []
    for i in range(1, n + 1):
        l, w, h = random.randint(2, 10), random.randint(2, 10), random.randint(2, 10)
        probs.append(Problem(i, f"Find the volume: {l} × {w} × {h} = ______ cu units", str(l * w * h)))
    return probs


def gen_word_problems(n=10, level="2", use_visual=True, image_pool=None):
    probs = []
    for i in range(1, n + 1):
        name, item, place = random.choice(NAMES), random.choice(ITEMS), random.choice(PLACES)
        kind = random.choice(["add", "sub"]) if level in ("Pre-K", "K", "1", "2") else random.choice(["add", "sub", "mul"])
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
        deco = _pick_img(image_pool) if (use_visual and image_pool) else None
        probs.append(Problem(i, q, str(ans), decorative_img=deco))
    return probs


# =========================================================
# Grade → Topics map (US Common Core aligned)
# =========================================================
GRADES = ["Pre-K", "K", "1", "2", "3", "4", "5"]

TOPIC_MAP = {
    "Pre-K": [
        ("Counting to 10", gen_counting_to_10),
        ("Shapes", gen_shapes),
        ("Patterns", gen_patterns),
        ("Compare Numbers (to 10)", lambda n, level, use_visual, image_pool: gen_comparing(n, level, use_visual, image_pool, max_val=10)),
        ("Addition within 5", lambda n, level, use_visual, image_pool: gen_addition_within(5, n, level, use_visual, image_pool)),
    ],
    "K": [
        ("Counting to 20", gen_counting_to_20),
        ("Number Bonds", gen_number_bonds),
        ("Addition within 5", lambda n, level, use_visual, image_pool: gen_addition_within(5, n, level, use_visual, image_pool)),
        ("Subtraction within 5", lambda n, level, use_visual, image_pool: gen_subtraction_within(5, n, level, use_visual, image_pool)),
        ("Shapes", gen_shapes),
        ("Patterns", gen_patterns),
        ("Compare Numbers (to 10)", lambda n, level, use_visual, image_pool: gen_comparing(n, level, use_visual, image_pool, max_val=10)),
    ],
    "1": [
        ("Addition within 20", lambda n, level, use_visual, image_pool: gen_addition_within(20, n, level, use_visual, image_pool)),
        ("Subtraction within 20", lambda n, level, use_visual, image_pool: gen_subtraction_within(20, n, level, use_visual, image_pool)),
        ("Place Value (teens)", gen_place_value),
        ("Telling Time (hour/half)", lambda n, level, use_visual, image_pool: gen_time(n, "2", use_visual, image_pool)),
        ("Compare Numbers (to 20)", lambda n, level, use_visual, image_pool: gen_comparing(n, level, use_visual, image_pool, max_val=20)),
        ("Word Problems", gen_word_problems),
    ],
    "2": [
        ("Addition within 100", lambda n, level, use_visual, image_pool: gen_addition_within(100, n, level, use_visual, image_pool)),
        ("Subtraction within 100", lambda n, level, use_visual, image_pool: gen_subtraction_within(100, n, level, use_visual, image_pool)),
        ("Multiplication (Arrays)", gen_multiplication),
        ("Place Value (hundreds)", gen_place_value),
        ("Telling Time (5 min)", lambda n, level, use_visual, image_pool: gen_time(n, "3", use_visual, image_pool)),
        ("Money", gen_money),
        ("Word Problems", gen_word_problems),
    ],
    "3": [
        ("Multiplication", gen_multiplication),
        ("Division", gen_division),
        ("Fractions", gen_fractions),
        ("Area & Perimeter", gen_area_perimeter),
        ("Word Problems", gen_word_problems),
    ],
    "4": [
        ("Multiplication (2-digit)", gen_multiplication_multidigit),
        ("Division (long)", gen_division_long),
        ("Fractions", gen_fractions),
        ("Decimals", gen_decimals),
        ("Factors & Multiples", gen_factors),
        ("Area & Perimeter", gen_area_perimeter),
        ("Angles", gen_angles),
        ("Word Problems", gen_word_problems),
    ],
    "5": [
        ("Fraction Operations", gen_fraction_ops),
        ("Decimal Operations", gen_decimals),
        ("Order of Operations", gen_order_of_ops),
        ("Volume", gen_volume),
        ("Word Problems", gen_word_problems),
    ],
}

DIRECTIONS = {
    "Counting to 10": "Count the pictures. Write the number on the line.",
    "Counting to 20": "Count the pictures. Write the number on the line.",
    "Shapes": "Identify the shape. Write its name on the line.",
    "Patterns": "Look at the pattern. What comes next?",
    "Compare Numbers (to 10)": "Compare the two groups. Write >, <, or =.",
    "Compare Numbers (to 20)": "Compare the two numbers. Write >, <, or =.",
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
    return [name for name, _ in TOPIC_MAP.get(grade, TOPIC_MAP["K"])]


def get_directions(topic):
    return DIRECTIONS.get(topic, "Solve each problem.")


def generate(topic, n, grade, use_visual=True, seed=None, image_pool=None):
    if seed is not None:
        random.seed(seed)
    probs = []
    for name, fn in TOPIC_MAP.get(grade, TOPIC_MAP["K"]):
        if name == topic:
            probs = fn(n=n, level=grade, use_visual=use_visual, image_pool=image_pool)
            break
    return probs
