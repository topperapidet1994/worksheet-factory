"""
generators.py
เครื่องสร้างโจทย์ใบงาน 9 ประเภท + คำนวณเฉลยอัตโนมัติ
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


# ---------------------------------------------------------
# ตัวช่วยสุ่มชื่อ / ของ / สถานการณ์
# ---------------------------------------------------------
NAMES = ["Anna", "Ben", "Cara", "Dan", "Emma", "Finn", "Gina", "Hugo", "Ivy", "Jack", "Lily", "Max"]
ITEMS = ["apples", "pencils", "stickers", "cookies", "books", "marbles", "crayons", "oranges", "balloons"]
PLACES = ["park", "library", "classroom", "garden", "store", "playground"]


def _safe_range(level: str):
    """คืนช่วงตัวเลขตามระดับชั้น"""
    if level == "K":
        return (1, 5)
    if level == "1":
        return (1, 10)
    if level == "2":
        return (1, 20)
    if level == "3":
        return (2, 50)
    if level == "4":
        return (5, 100)
    return (10, 200)  # Grade 5


# ---------------------------------------------------------
# 1. บวก (Addition)
# ---------------------------------------------------------
def gen_addition(n=20, level="1", use_visual=True):
    lo, hi = _safe_range(level)
    probs = []
    for i in range(1, n + 1):
        a = random.randint(lo, hi)
        b = random.randint(lo, hi)
        svg = ill.number_line(0, a + b, 1, highlight=[a, a + b], jump_from=a, jump_to=a + b) if (use_visual and a + b <= 20) else None
        probs.append(Problem(i, f"{a} + {b} = ______", str(a + b), svg=svg))
    return probs


# ---------------------------------------------------------
# 2. ลบ (Subtraction)
# ---------------------------------------------------------
def gen_subtraction(n=20, level="1", use_visual=True):
    lo, hi = _safe_range(level)
    probs = []
    for i in range(1, n + 1):
        a = random.randint(max(lo, 2), hi)
        b = random.randint(1, a)
        svg = ill.number_line(0, a, 1, highlight=[a - b, a], jump_from=a, jump_to=a - b) if (use_visual and a <= 20) else None
        probs.append(Problem(i, f"{a} − {b} = ______", str(a - b), svg=svg))
    return probs


# ---------------------------------------------------------
# 3. คูณ (Multiplication)
# ---------------------------------------------------------
def gen_multiplication(n=20, level="2", use_visual=True):
    max_f = 5 if level in ("1", "2") else (10 if level in ("3", "4") else 12)
    probs = []
    for i in range(1, n + 1):
        a = random.randint(1, max_f)
        b = random.randint(1, max_f)
        svg = ill.array_grid(a, b) if (use_visual and a <= 5 and b <= 5) else None
        probs.append(Problem(i, f"{a} × {b} = ______", str(a * b), svg=svg))
    return probs


# ---------------------------------------------------------
# 4. หาร (Division)
# ---------------------------------------------------------
def gen_division(n=20, level="3", use_visual=False):
    max_div = 5 if level == "2" else (10 if level in ("3", "4") else 12)
    probs = []
    for i in range(1, n + 1):
        b = random.randint(2, max_div)
        ans = random.randint(2, max_div)
        a = b * ans  # หารลงตัวเสมอ
        probs.append(Problem(i, f"{a} ÷ {b} = ______", str(ans)))
    return probs


# ---------------------------------------------------------
# 5. ผสม (+ − × ÷)
# ---------------------------------------------------------
def gen_mixed(n=20, level="2"):
    lo, hi = _safe_range(level)
    ops = ["+", "-", "×"] if level in ("1", "2") else ["+", "-", "×", "÷"]
    probs = []
    for i in range(1, n + 1):
        op = random.choice(ops)
        if op == "+":
            a, b = random.randint(lo, hi), random.randint(lo, hi)
            ans = a + b
        elif op == "-":
            a = random.randint(max(lo, 2), hi)
            b = random.randint(1, a)
            ans = a - b
        elif op == "×":
            a, b = random.randint(2, 10), random.randint(2, 10)
            ans = a * b
        else:
            b = random.randint(2, 10)
            ans = random.randint(2, 10)
            a = b * ans
        probs.append(Problem(i, f"{a} {op} {b} = ______", str(ans)))
    return probs


# ---------------------------------------------------------
# 6. โจทย์ปัญหา (Word Problems)
# ---------------------------------------------------------
def gen_word_problems(n=10, level="2", use_visual=True):
    probs = []
    for i in range(1, n + 1):
        name = random.choice(NAMES)
        item = random.choice(ITEMS)
        place = random.choice(PLACES)
        kind = random.choice(["add", "sub", "mul"])

        if kind == "add" or level in ("K", "1"):
            a, b = random.randint(3, 20), random.randint(2, 15)
            q = f"{name} has {a} {item}. {name} gets {b} more at the {place}. How many {item} does {name} have now?"
            ans = a + b
            svg = ill.bar_model([a, b], total=ans) if use_visual else None

        elif kind == "sub":
            a = random.randint(10, 30)
            b = random.randint(2, a - 2)
            q = f"{name} had {a} {item}. {name} gave {b} {item} to a friend. How many {item} are left?"
            ans = a - b
            svg = ill.bar_model([ans, b], total=a) if use_visual else None

        else:  # mul
            a, b = random.randint(2, 6), random.randint(2, 6)
            q = f"{name} has {a} bags. Each bag has {b} {item}. How many {item} are there in all?"
            ans = a * b
            svg = ill.array_grid(a, b) if use_visual else None

        probs.append(Problem(i, q, str(ans), svg=svg))
    return probs


# ---------------------------------------------------------
# 7. เศษส่วน (Fractions)
# ---------------------------------------------------------
def gen_fractions(n=12, level="3", use_visual=True):
    probs = []
    for i in range(1, n + 1):
        den = random.choice([2, 3, 4, 5, 6, 8])
        num = random.randint(1, den - 1)
        mode = random.choice(["identify", "add_like"])

        if mode == "identify" or level == "2":
            svg = ill.fraction_circle(num, den) if use_visual else None
            probs.append(Problem(i, f"What fraction is shaded? ______", f"{num}/{den}", svg=svg))
        else:
            # บวกเศษส่วนตัวส่วนเท่ากัน
            num2 = random.randint(1, den - num)
            ans_num = num + num2
            g = math.gcd(ans_num, den)
            ans = f"{ans_num//g}/{den//g}" if den // g != 1 else str(ans_num // g)
            svg = ill.fraction_bar(num, den) if use_visual else None
            probs.append(Problem(i, f"{num}/{den} + {num2}/{den} = ______", ans, svg=svg))
    return probs


# ---------------------------------------------------------
# 8. เวลา (Telling Time)
# ---------------------------------------------------------
def gen_time(n=10, level="2", use_visual=True):
    probs = []
    for i in range(1, n + 1):
        hour = random.randint(1, 12)
        if level in ("K", "1"):
            minute = 0
        elif level == "2":
            minute = random.choice([0, 30])
        else:
            minute = random.choice([0, 15, 30, 45])

        svg = ill.clock(hour, minute) if use_visual else None
        # รูปแบบคำตอบ
        m_str = f"{minute:02d}"
        ans = f"{hour}:{m_str}"
        probs.append(Problem(i, "What time is shown on the clock? ______", ans, svg=svg))
    return probs


# ---------------------------------------------------------
# 9. ค่าประจำหลัก (Place Value / Base-10)
# ---------------------------------------------------------
def gen_place_value(n=12, level="2", use_visual=True):
    probs = []
    for i in range(1, n + 1):
        if level in ("K", "1"):
            num = random.randint(11, 19)
            t, o = num // 10, num % 10
            svg = ill.base_ten(0, t, o) if use_visual else None
            probs.append(Problem(i, "Write the number shown by the blocks: ______", str(num), svg=svg))
        else:
            h = random.randint(1, 9)
            t = random.randint(1, 9)
            o = random.randint(1, 9)
            num = h * 100 + t * 10 + o
            svg = ill.base_ten(h, t, o) if use_visual else None
            probs.append(Problem(i, "Write the number shown by the blocks: ______", str(num), svg=svg))
    return probs


# ---------------------------------------------------------
# Registry (ให้ app.py เรียกใช้ง่ายๆ)
# ---------------------------------------------------------
GENERATOR_MAP = {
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


def generate(topic: str, n: int, level: str, use_visual: bool = True, seed=None):
    """ฟังก์ชันกลางสำหรับสร้างโจทย์"""
    if seed is not None:
        random.seed(seed)
    fn = GENERATOR_MAP.get(topic, gen_addition)
    return fn(n=n, level=level, use_visual=use_visual) if topic not in ("Division", "Mixed Operations") else fn(n=n, level=level)
