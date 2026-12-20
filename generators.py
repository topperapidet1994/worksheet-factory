"""
generators.py — Multiple styles per topic
Aligned with worksheet.html v7 CSS classes:
  answer-box, answer-box-inline, answer-row, math-row, math-col, math-num, math-op,
  group-grid, sub-eq, sub-grid, compare-row, compare-box, compare-num, compare-blank,
  pattern-row, pattern-blank, img-grid, img-wrap, img-wrap.crossed, tf-wrap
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


# ============================================================
# Constants
# ============================================================
NAMES = ["Anna", "Ben", "Cara", "Dan", "Emma", "Finn", "Gina", "Hugo", "Ivy", "Jack", "Lily", "Max"]
ITEMS = ["apples", "pencils", "stickers", "cookies", "books", "marbles", "crayons", "oranges", "balloons"]
PLACES = ["park", "library", "classroom", "garden", "store", "playground"]
BUILTIN_SHAPES = ["star", "heart", "circle", "square", "triangle"]
SHAPE_NAMES = {"circle": "Circle", "triangle": "Triangle", "square": "Square", "star": "Star", "heart": "Heart"}
SHAPE_COLORS = ["#2c5aa0", "#d97706", "#2e7d4f", "#be185d", "#6d28d9"]


# ============================================================
# Helpers
# ============================================================
def _sample(items, n):
    if not items:
        return []
    pool = list(items)
    random.shuffle(pool)
    if n <= len(pool):
        return pool[:n]
    out = []
    while len(out) < n:
        random.shuffle(pool)
        out.extend(pool)
    return out[:n]


def _icon_svg(shape="star", color="#2c5aa0"):
    if shape == "circle":
        inner = f'<circle cx="50" cy="50" r="38" fill="{color}"/>'
    elif shape == "square":
        inner = f'<rect x="14" y="14" width="72" height="72" rx="8" fill="{color}"/>'
    elif shape == "triangle":
        inner = f'<polygon points="50,10 88,86 12,86" fill="{color}"/>'
    elif shape == "heart":
        inner = f'<path d="M50 86 C15 55 14 22 50 36 C86 22 85 55 50 86 Z" fill="{color}"/>'
    else:
        inner = ('<polygon points="50,8 61,38 93,38 67,57 77,89 50,70 '
                 '23,89 33,57 7,38 39,38" fill="' + color + '"/>')
    return (f'<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg" '
            f'style="width:100%;height:100%;display:block;">{inner}</svg>')


def _img_span(uri, crossed=False):
    cls = "img-wrap crossed" if crossed else "img-wrap"
    return f'<span class="{cls}"><img src="{uri}" alt=""/></span>'


def _icon_span(shape, color, crossed=False):
    cls = "img-wrap crossed" if crossed else "img-wrap"
    return f'<span class="{cls}">{_icon_svg(shape, color)}</span>'


def _grid(items, cls="img-grid"):
    return f'<div class="{cls}">{"".join(items)}</div>'


def _rect_svg(w, h):
    return (
        f'<svg viewBox="0 0 200 130" xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;max-width:150px;height:auto;display:block;margin:4px 0;">'
        f'<rect x="30" y="20" width="140" height="80" fill="#93c5fd" fill-opacity="0.35" stroke="#1e293b" stroke-width="2"/>'
        f'<text x="100" y="118" text-anchor="middle" font-family="Arial" font-size="14" font-weight="700" fill="#1e293b">{w}</text>'
        f'<text x="14" y="65" text-anchor="middle" font-family="Arial" font-size="14" font-weight="700" fill="#1e293b">{h}</text>'
        f'</svg>'
    )


def _make_items(count, image_pool, crossed_indices=None):
    """Return list of <span class="img-wrap"> items (image OR built-in icon)."""
    crossed = crossed_indices or set()
    items = []
    if image_pool:
        uri = random.choice(image_pool)
        for i in range(count):
            items.append(_img_span(uri, crossed=(i in crossed)))
    else:
        sh = random.choice(BUILTIN_SHAPES)
        col = random.choice(SHAPE_COLORS)
        for i in range(count):
            items.append(_icon_span(sh, col, crossed=(i in crossed)))
    return items


def _add_col_html(a, b, image_pool):
    """Small-sum addition: num above group of images + + + images + = + answer-box."""
    ga = "".join(_make_items(a, image_pool))
    gb = "".join(_make_items(b, image_pool))
    return ('<div class="math-row">'
            f'<div class="math-col"><div class="math-num">{a}</div>'
            f'<div class="group-grid">{ga}</div></div>'
            '<div class="math-op">+</div>'
            f'<div class="math-col"><div class="math-num">{b}</div>'
            f'<div class="group-grid">{gb}</div></div>'
            '<div class="math-op">=</div>'
            '<div class="answer-box"></div>'
            '</div>')


def _add_tf_html(a, b):
    """Large-sum addition: ten-frame for each addend."""
    tf_a = ill.ten_frame(a, 20, size=110)
    tf_b = ill.ten_frame(b, 20, size=110)
    return ('<div class="math-row">'
            f'<div class="math-col"><div class="math-num">{a}</div>'
            f'<div class="tf-wrap">{tf_a}</div></div>'
            '<div class="math-op">+</div>'
            f'<div class="math-col"><div class="math-num">{b}</div>'
            f'<div class="tf-wrap">{tf_b}</div></div>'
            '<div class="math-op">=</div>'
            '<div class="answer-box"></div>'
            '</div>')


# ============================================================
# COUNTING
# ============================================================
def _counting_ten_frame(n, max_val, image_pool):
    probs = []
    total_cells = 10 if max_val <= 10 else 20
    for i in range(1, n + 1):
        count = random.randint(1, max_val)
        svg = ill.ten_frame(count, total_cells)
        vh = (f'<div class="tf-wrap">{svg}</div>'
              '<div class="answer-row"><span class="answer-box"></span></div>')
        probs.append(Problem(i, "", str(count), visual_html=vh))
    return probs


def _counting_clipart(n, max_val, image_pool):
    probs = []
    for i in range(1, n + 1):
        count = random.randint(1, max_val)
        items = _make_items(count, image_pool)
        vh = _grid(items) + '<div class="answer-row"><span class="answer-box"></span></div>'
        probs.append(Problem(i, "", str(count), visual_html=vh))
    return probs


def _counting_dots(n, max_val, image_pool):
    probs = []
    for i in range(1, n + 1):
        count = random.randint(1, max_val)
        dots = "".join(
            '<span style="display:inline-block;width:14px;height:14px;'
            'background:#2c5aa0;border-radius:50%;margin:2px;"></span>'
            for _ in range(count)
        )
        vh = (f'<div style="padding:3px 0;">{dots}</div>'
              '<div class="answer-row"><span class="answer-box"></span></div>')
        probs.append(Problem(i, "", str(count), visual_html=vh))
    return probs


# ============================================================
# NUMBER BONDS
# ============================================================
def _nb_pictures(n, image_pool):
    probs = []
    for i in range(1, n + 1):
        total = random.randint(3, 10)
        p1 = random.randint(1, total - 1)
        p2 = total - p1
        items = _make_items(total, image_pool)
        vh = _grid(items)
        probs.append(Problem(i, f"{p1} + ___ = {total}", str(p2), visual_html=vh))
    return probs


def _nb_line(n):
    probs = []
    for i in range(1, n + 1):
        total = random.randint(3, 10)
        p1 = random.randint(1, total - 1)
        p2 = total - p1
        svg = ill.number_line(0, 10, 1, highlight=[p1, total], jump_from=p1, jump_to=total)
        probs.append(Problem(i, f"{p1} + ___ = {total}", str(p2), svg=svg))
    return probs


def _nb_simple(n):
    probs = []
    for i in range(1, n + 1):
        total = random.randint(3, 10)
        p1 = random.randint(1, total - 1)
        p2 = total - p1
        probs.append(Problem(i, f"{p1} + ___ = {total}", str(p2)))
    return probs


# ============================================================
# ADDITION
# ============================================================
def _add_pictures(n, max_sum, image_pool):
    pairs = [(a, b) for a in range(1, max_sum) for b in range(1, max_sum - a + 1) if a + b <= max_sum]
    picked = _sample(pairs, n)
    probs = []
    for i, (a, b) in enumerate(picked, 1):
        if a + b <= 10:
            vh = _add_col_html(a, b, image_pool)
        else:
            vh = _add_tf_html(a, b)
        probs.append(Problem(i, "", str(a + b), visual_html=vh))
    return probs


def _add_line(n, max_sum):
    pairs = [(a, b) for a in range(1, max_sum) for b in range(1, max_sum - a + 1) if a + b <= max_sum]
    picked = _sample(pairs, n)
    probs = []
    for i, (a, b) in enumerate(picked, 1):
        svg = ill.number_line(0, max_sum, 1, highlight=[a], jump_from=a, jump_to=a + b)
        probs.append(Problem(i, f"{a} + {b} = ______", str(a + b), svg=svg))
    return probs


def _add_simple(n, max_sum):
    pairs = [(a, b) for a in range(1, max_sum) for b in range(1, max_sum - a + 1) if a + b <= max_sum]
    picked = _sample(pairs, n)
    probs = []
    for i, (a, b) in enumerate(picked, 1):
        probs.append(Problem(i, f"{a} + {b} = ______", str(a + b)))
    return probs


# ============================================================
# SUBTRACTION
# ============================================================
def _sub_pictures(n, max_val, image_pool):
    pairs = [(a, b) for a in range(2, max_val + 1) for b in range(1, a)]
    picked = _sample(pairs, n)
    probs = []
    for i, (a, b) in enumerate(picked, 1):
        crossed = set(range(a - b, a))
        items = _make_items(a, image_pool, crossed_indices=crossed)
        vh = ('<div class="sub-eq">'
              f'{a} − {b} = <span class="answer-box" style="margin-left:4px;"></span>'
              '</div>'
              f'<div class="sub-grid">{"".join(items)}</div>')
        probs.append(Problem(i, "", str(a - b), visual_html=vh))
    return probs


def _sub_line(n, max_val):
    pairs = [(a, b) for a in range(2, max_val + 1) for b in range(1, a)]
    picked = _sample(pairs, n)
    probs = []
    for i, (a, b) in enumerate(picked, 1):
        svg = ill.number_line(0, max_val, 1, highlight=[a], jump_from=a, jump_to=a - b)
        probs.append(Problem(i, f"{a} − {b} = ______", str(a - b), svg=svg))
    return probs


def _sub_simple(n, max_val):
    pairs = [(a, b) for a in range(2, max_val + 1) for b in range(1, a)]
    picked = _sample(pairs, n)
    probs = []
    for i, (a, b) in enumerate(picked, 1):
        probs.append(Problem(i, f"{a} − {b} = ______", str(a - b)))
    return probs


# ============================================================
# COMPARE
# ============================================================
def _cmp_pictures(n, max_val, image_pool):
    if max_val > 10:
        return _cmp_line(n, max_val)
    pairs = [(a, b) for a in range(1, max_val + 1) for b in range(1, max_val + 1)]
    picked = _sample(pairs, n)
    if n >= 6 and not any(a == b for a, b in picked):
        picked[random.randrange(n)] = (random.randint(1, max_val),) * 2
    probs = []
    for i, (a, b) in enumerate(picked, 1):
        sym = ">" if a > b else ("<" if a < b else "=")
        ga = "".join(_make_items(a, image_pool))
        gb = "".join(_make_items(b, image_pool))
        vh = ('<div class="compare-row">'
              f'<div class="compare-box"><div class="compare-num">{a}</div>'
              f'<div class="img-grid">{ga}</div></div>'
              '<div class="compare-blank"></div>'
              f'<div class="compare-box"><div class="compare-num">{b}</div>'
              f'<div class="img-grid">{gb}</div></div>'
              '</div>')
        probs.append(Problem(i, "", sym, visual_html=vh))
    return probs


def _cmp_line(n, max_val):
    pairs = [(a, b) for a in range(1, max_val + 1) for b in range(1, max_val + 1)]
    picked = _sample(pairs, n)
    probs = []
    for i, (a, b) in enumerate(picked, 1):
        sym = ">" if a > b else ("<" if a < b else "=")
        svg = ill.number_line(0, max_val, 1, highlight=[a, b])
        probs.append(Problem(i, f"{a} ___ {b}", sym, svg=svg))
    return probs


def _cmp_simple(n, max_val):
    pairs = [(a, b) for a in range(1, max_val + 1) for b in range(1, max_val + 1)]
    picked = _sample(pairs, n)
    probs = []
    for i, (a, b) in enumerate(picked, 1):
        sym = ">" if a > b else ("<" if a < b else "=")
        probs.append(Problem(i, f"{a} ___ {b}", sym))
    return probs


# ============================================================
# PATTERNS
# ============================================================
def _pat_shapes(n, level):
    probs = []
    for i in range(1, n + 1):
        s1, s2 = random.sample(BUILTIN_SHAPES, 2)
        c1, c2 = random.choice(SHAPE_COLORS), random.choice(SHAPE_COLORS)
        pat_type = random.choice(["ABAB", "AABB"])
        if pat_type == "ABAB":
            seq = [(s1, c1), (s2, c2), (s1, c1), (s2, c2), (s1, c1)]
            nxt = (s2, c2)
        else:
            seq = [(s1, c1), (s1, c1), (s2, c2), (s2, c2), (s1, c1), (s1, c1)]
            nxt = (s2, c2)
        items = [_icon_span(sh, col) for sh, col in seq]
        vh = '<div class="pattern-row">' + "".join(items) + '<span class="pattern-blank"></span></div>'
        ans_html = (
            '<span style="display:inline-block;width:22px;height:22px;vertical-align:middle;">'
            f'{_icon_svg(nxt[0], nxt[1])}</span>'
        )
        probs.append(Problem(i, "", SHAPE_NAMES.get(nxt[0], nxt[0]), visual_html=vh, answer_html=ans_html))
    return probs


def _pat_images(n, level, image_pool):
    if not image_pool:
        return _pat_shapes(n, level)
    probs = []
    for i in range(1, n + 1):
        k = 2 if level in ("Pre-K", "K") else random.choice([2, 3])
        chosen = random.sample(image_pool, k) if len(image_pool) >= k else (image_pool * k)[:k]
        pat_type = random.choice(["ABAB", "AABB"] + (["ABC"] if k >= 3 else []))
        if pat_type == "ABAB":
            seq = [chosen[0], chosen[1], chosen[0], chosen[1], chosen[0]]
            nxt = chosen[1]
        elif pat_type == "AABB":
            seq = [chosen[0], chosen[0], chosen[1], chosen[1], chosen[0], chosen[0]]
            nxt = chosen[1]
        else:
            seq = [chosen[0], chosen[1], chosen[2], chosen[0], chosen[1]]
            nxt = chosen[2]
        items = [_img_span(u) for u in seq]
        vh = '<div class="pattern-row">' + "".join(items) + '<span class="pattern-blank"></span></div>'
        ans_html = f'<img src="{nxt}" class="ans-img" alt=""/>'
        probs.append(Problem(i, "", "Next image", visual_html=vh, answer_html=ans_html))
    return probs


def _pat_numbers(n, level):
    probs = []
    for i in range(1, n + 1):
        a = random.randint(1, 9)
        step = random.choice([1, 2, 3])
        seq = [a, a + step, a + 2 * step, a + 3 * step]
        probs.append(Problem(i, f"{', '.join(map(str, seq))}, ______", str(a + 4 * step)))
    return probs


# ============================================================
# SHAPES
# ============================================================
def _shapes_identify(n, image_pool):
    probs = []
    for i in range(1, n + 1):
        sh = random.choice(["triangle", "square", "rectangle", "circle"])
        svg = ill.shape_svg(sh)
        probs.append(Problem(i, "______", sh.capitalize(), svg=svg))
    return probs


def _shapes_sides(n, image_pool):
    sides = {"triangle": 3, "square": 4, "rectangle": 4, "circle": 0}
    probs = []
    for i in range(1, n + 1):
        sh = random.choice(["triangle", "square", "rectangle", "circle"])
        svg = ill.shape_svg(sh)
        probs.append(Problem(i, "How many sides? ______", str(sides[sh]), svg=svg))
    return probs


# ============================================================
# MULTIPLICATION / DIVISION
# ============================================================
def _mult_array(n, image_pool):
    probs = []
    for i in range(1, n + 1):
        a, b = random.randint(1, 10), random.randint(1, 10)
        svg = ill.array_grid(a, b) if (a <= 5 and b <= 5) else None
        probs.append(Problem(i, f"{a} × {b} = ______", str(a * b), svg=svg))
    return probs


def _mult_simple(n, image_pool):
    probs = []
    for i in range(1, n + 1):
        a, b = random.randint(1, 10), random.randint(1, 10)
        probs.append(Problem(i, f"{a} × {b} = ______", str(a * b)))
    return probs


def _mult_2digit(n, image_pool):
    probs = []
    for i in range(1, n + 1):
        a, b = random.randint(10, 99), random.randint(2, 9)
        probs.append(Problem(i, f"{a} × {b} = ______", str(a * b)))
    return probs


def _div_simple(n, image_pool):
    probs = []
    for i in range(1, n + 1):
        b = random.randint(2, 10)
        ans = random.randint(2, 10)
        probs.append(Problem(i, f"{b * ans} ÷ {b} = ______", str(ans)))
    return probs


def _div_long(n, image_pool):
    probs = []
    for i in range(1, n + 1):
        b = random.randint(2, 12)
        ans = random.randint(10, 50)
        probs.append(Problem(i, f"{b * ans} ÷ {b} = ______", str(ans)))
    return probs


# ============================================================
# PLACE VALUE
# ============================================================
def _pv_blocks(n, level, image_pool):
    probs = []
    for i in range(1, n + 1):
        if level in ("Pre-K", "K", "1"):
            num = random.randint(11, 19)
            t, o = num // 10, num % 10
            svg = ill.base_ten(0, t, o)
        else:
            h, t, o = random.randint(1, 9), random.randint(1, 9), random.randint(1, 9)
            num = h * 100 + t * 10 + o
            svg = ill.base_ten(h, t, o)
        probs.append(Problem(i, "______", str(num), svg=svg))
    return probs


def _pv_digits(n, level, image_pool):
    probs = []
    for i in range(1, n + 1):
        if level in ("Pre-K", "K", "1"):
            num = random.randint(11, 19)
            t, o = num // 10, num % 10
            probs.append(Problem(i, f"{t} tens + {o} ones = ______", str(num)))
        else:
            num = random.randint(100, 999)
            h, t, o = num // 100, (num // 10) % 10, num % 10
            probs.append(Problem(i, f"{h} hundreds + {t} tens + {o} ones = ______", str(num)))
    return probs


# ============================================================
# TIME
# ============================================================
def _time_analog(n, level, image_pool):
    probs = []
    for i in range(1, n + 1):
        hour = random.randint(1, 12)
        minute = random.choice([0, 30]) if level in ("K", "1", "2") else random.choice([0, 15, 30, 45])
        svg = ill.clock(hour, minute)
        probs.append(Problem(i, "______", f"{hour}:{minute:02d}", svg=svg))
    return probs


def _time_elapsed(n, level, image_pool):
    probs = []
    for i in range(1, n + 1):
        hour = random.randint(1, 11)
        add = random.choice([15, 30, 45, 60])
        total_min = hour * 60 + add
        new_h = (total_min // 60) % 12 or 12
        new_m = total_min % 60
        probs.append(Problem(i, f"It is {hour}:00. What time is it {add} minutes later? ______",
                             f"{new_h}:{new_m:02d}"))
    return probs


# ============================================================
# FRACTIONS
# ============================================================
def _frac_circle(n, level, image_pool):
    probs = []
    for i in range(1, n + 1):
        den = random.choice([2, 3, 4, 5, 6, 8])
        num = random.randint(1, den - 1)
        svg = ill.fraction_circle(num, den)
        probs.append(Problem(i, "______", f"{num}/{den}", svg=svg))
    return probs


def _frac_bar(n, level, image_pool):
    probs = []
    for i in range(1, n + 1):
        den = random.choice([2, 3, 4, 5, 6, 8])
        num = random.randint(1, den - 1)
        svg = ill.fraction_bar(num, den)
        probs.append(Problem(i, "______", f"{num}/{den}", svg=svg))
    return probs


def _frac_ops(n, level, image_pool):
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


# ============================================================
# DECIMALS / MONEY / AREA / ANGLES / FACTORS / VOLUME
# ============================================================
def _decimals(n, image_pool):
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


def _money(n, image_pool):
    probs = []
    fmt = lambda c: f"${c // 100}.{c % 100:02d}"
    for i in range(1, n + 1):
        c1, c2 = random.randint(5, 500), random.randint(5, 500)
        probs.append(Problem(i, f"{fmt(c1)} + {fmt(c2)} = ______", fmt(c1 + c2)))
    return probs


def _area_diagram(n, image_pool):
    probs = []
    for i in range(1, n + 1):
        w, h = random.randint(2, 12), random.randint(2, 12)
        svg = _rect_svg(w, h)
        if random.random() < 0.5:
            probs.append(Problem(i, "Area = ______ sq units", str(w * h), svg=svg))
        else:
            probs.append(Problem(i, "Perimeter = ______ units", str(2 * (w + h)), svg=svg))
    return probs


def _area_simple(n, image_pool):
    probs = []
    for i in range(1, n + 1):
        w, h = random.randint(2, 12), random.randint(2, 12)
        if random.random() < 0.5:
            probs.append(Problem(i, f"Area: {w} × {h} = ______", str(w * h)))
        else:
            probs.append(Problem(i, f"Perimeter: 2 × ({w} + {h}) = ______", str(2 * (w + h))))
    return probs


def _angles(n, image_pool):
    probs = []
    for i in range(1, n + 1):
        deg = random.choice([30, 45, 60, 90, 120, 135, 150, 180])
        kind = "acute" if deg < 90 else ("right" if deg == 90 else ("obtuse" if deg < 180 else "straight"))
        probs.append(Problem(i, f"Classify: {deg}° → ______", kind))
    return probs


def _factors(n, image_pool):
    probs = []
    for i in range(1, n + 1):
        num = random.choice([12, 16, 18, 20, 24, 30, 36, 40, 48])
        factors = [j for j in range(1, num + 1) if num % j == 0]
        if random.random() < 0.5:
            probs.append(Problem(i, f"How many factors does {num} have? ______", str(len(factors))))
        else:
            probs.append(Problem(i, f"List all factors of {num}: ______", ", ".join(map(str, factors))))
    return probs


def _order_ops(n, image_pool):
    probs = []
    for i in range(1, n + 1):
        a, b, c = random.randint(1, 10), random.randint(1, 5), random.randint(1, 10)
        probs.append(Problem(i, f"{a} + {b} × {c} = ______", str(a + b * c)))
    return probs


def _volume(n, image_pool):
    probs = []
    for i in range(1, n + 1):
        l, w, h = random.randint(2, 10), random.randint(2, 10), random.randint(2, 10)
        probs.append(Problem(i, f"Volume: {l} × {w} × {h} = ______ cu units", str(l * w * h)))
    return probs


def _wp_bar(n, level, image_pool):
    probs = []
    for i in range(1, n + 1):
        name, item, place = random.choice(NAMES), random.choice(ITEMS), random.choice(PLACES)
        kind = (random.choice(["add", "sub"]) if level in ("Pre-K", "K", "1", "2")
                else random.choice(["add", "sub", "mul"]))
        if kind == "add":
            a, b = random.randint(3, 20), random.randint(2, 15)
            q = (f"{name} has {a} {item}. {name} gets {b} more at the {place}. "
                 f"How many {item} does {name} have now? ______")
            ans = a + b
        elif kind == "sub":
            a = random.randint(10, 30)
            b = random.randint(2, a - 2)
            q = (f"{name} had {a} {item}. {name} gave {b} {item} to a friend. "
                 f"How many are left? ______")
            ans = a - b
        else:
            a, b = random.randint(2, 6), random.randint(2, 6)
            q = f"{name} has {a} bags. Each bag has {b} {item}. How many {item} in all? ______"
            ans = a * b
        deco = random.choice(image_pool) if image_pool else None
        probs.append(Problem(i, q, str(ans), decorative_img=deco))
    return probs


def _wp_plain(n, level, image_pool):
    return _wp_bar(n, level, None)


# ============================================================
# REGISTRY: topic → {style → function}
# ============================================================
def _registry():
    return {
        # ---------- COUNTING ----------
        "Counting to 10": {
            "Ten Frame":      lambda n, l, ip: _counting_ten_frame(n, 10, ip),
            "Clipart Images": lambda n, l, ip: _counting_clipart(n, 10, ip),
            "Simple Dots":    lambda n, l, ip: _counting_dots(n, 10, ip),
        },
        "Counting to 20": {
            "Ten Frame":      lambda n, l, ip: _counting_ten_frame(n, 20, ip),
            "Clipart Images": lambda n, l, ip: _counting_clipart(n, 20, ip),
            "Simple Dots":    lambda n, l, ip: _counting_dots(n, 20, ip),
        },
        # ---------- NUMBER BONDS ----------
        "Number Bonds": {
            "Pictures (Ten Frame)": lambda n, l, ip: _nb_pictures(n, ip),
            "Number Line":          lambda n, l, ip: _nb_line(n),
            "Simple Equation":      lambda n, l, ip: _nb_simple(n),
        },
        # ---------- ADDITION ----------
        "Addition within 5": {
            "Pictures":        lambda n, l, ip: _add_pictures(n, 5, ip),
            "Number Line":     lambda n, l, ip: _add_line(n, 5),
            "Simple Equation": lambda n, l, ip: _add_simple(n, 5),
        },
        "Addition within 20": {
            "Pictures":        lambda n, l, ip: _add_pictures(n, 20, ip),
            "Number Line":     lambda n, l, ip: _add_line(n, 20),
            "Simple Equation": lambda n, l, ip: _add_simple(n, 20),
        },
        "Addition within 100": {
            "Simple Equation": lambda n, l, ip: _add_simple(n, 100),
        },
        # ---------- SUBTRACTION ----------
        "Subtraction within 5": {
            "Cross Out Pictures": lambda n, l, ip: _sub_pictures(n, 5, ip),
            "Number Line":        lambda n, l, ip: _sub_line(n, 5),
            "Simple Equation":    lambda n, l, ip: _sub_simple(n, 5),
        },
        "Subtraction within 20": {
            # Cap pictures at 10 for readability (larger numbers use Number Line)
            "Cross Out Pictures": lambda n, l, ip: _sub_pictures(n, 10, ip),
            "Number Line":        lambda n, l, ip: _sub_line(n, 20),
            "Simple Equation":    lambda n, l, ip: _sub_simple(n, 20),
        },
        "Subtraction within 100": {
            "Simple Equation": lambda n, l, ip: _sub_simple(n, 100),
        },
        # ---------- COMPARE ----------
        "Compare Numbers": {
            "Pictures in Boxes": lambda n, l, ip: _cmp_pictures(n, 10, ip),
            "Number Line":       lambda n, l, ip: _cmp_line(n, 5 if l == "Pre-K" else (10 if l == "K" else 20)),
            "Simple Symbols":    lambda n, l, ip: _cmp_simple(n, 5 if l == "Pre-K" else (10 if l == "K" else 20)),
        },
        # ---------- PATTERNS ----------
        "Patterns": {
            "Shape Patterns":  lambda n, l, ip: _pat_shapes(n, l),
            "Image Patterns":  lambda n, l, ip: _pat_images(n, l, ip),
            "Number Patterns": lambda n, l, ip: _pat_numbers(n, l),
        },
        # ---------- SHAPES ----------
        "Shapes": {
            "Identify Shape": lambda n, l, ip: _shapes_identify(n, ip),
            "Count Sides":    lambda n, l, ip: _shapes_sides(n, ip),
        },
        # ---------- MULTIPLICATION / DIVISION ----------
        "Multiplication (Arrays)": {
            "Array Grid":      lambda n, l, ip: _mult_array(n, ip),
            "Simple Equation": lambda n, l, ip: _mult_simple(n, ip),
        },
        "Multiplication": {
            "Array Grid":      lambda n, l, ip: _mult_array(n, ip),
            "Simple Equation": lambda n, l, ip: _mult_simple(n, ip),
        },
        "Multiplication (2-digit)": {
            "Simple Equation": lambda n, l, ip: _mult_2digit(n, ip),
        },
        "Division": {
            "Simple Equation": lambda n, l, ip: _div_simple(n, ip),
        },
        "Division (long)": {
            "Simple Equation": lambda n, l, ip: _div_long(n, ip),
        },
        # ---------- PLACE VALUE ----------
        "Place Value": {
            "Base Ten Blocks": lambda n, l, ip: _pv_blocks(n, l, ip),
            "Expanded Form":   lambda n, l, ip: _pv_digits(n, l, ip),
        },
        # ---------- TIME ----------
        "Telling Time": {
            "Analog Clock": lambda n, l, ip: _time_analog(n, l, ip),
            "Elapsed Time": lambda n, l, ip: _time_elapsed(n, l, ip),
        },
        # ---------- FRACTIONS ----------
        "Fractions": {
            "Circle Model": lambda n, l, ip: _frac_circle(n, l, ip),
            "Bar Model":    lambda n, l, ip: _frac_bar(n, l, ip),
        },
        "Fraction Operations": {
            "Simple Equation": lambda n, l, ip: _frac_ops(n, l, ip),
        },
        # ---------- DECIMALS / MONEY / AREA / ANGLES / FACTORS / VOLUME ----------
        "Decimals":            {"Simple Equation": lambda n, l, ip: _decimals(n, ip)},
        "Decimal Operations":  {"Simple Equation": lambda n, l, ip: _decimals(n, ip)},
        "Money":               {"Simple Addition": lambda n, l, ip: _money(n, ip)},
        "Area & Perimeter": {
            "Rectangle Diagram": lambda n, l, ip: _area_diagram(n, ip),
            "Simple Text":       lambda n, l, ip: _area_simple(n, ip),
        },
        "Angles":              {"Simple Text": lambda n, l, ip: _angles(n, ip)},
        "Factors & Multiples": {"Simple Text": lambda n, l, ip: _factors(n, ip)},
        "Order of Operations": {"Simple Equation": lambda n, l, ip: _order_ops(n, ip)},
        "Volume":              {"Simple Text": lambda n, l, ip: _volume(n, ip)},
        # ---------- WORD PROBLEMS ----------
        "Word Problems": {
            "With Clipart": lambda n, l, ip: _wp_bar(n, l, ip),
            "Plain Text":   lambda n, l, ip: _wp_plain(n, l, ip),
        },
    }


# ============================================================
# GRADE → TOPICS mapping (US Common Core aligned)
# ============================================================
GRADES = ["Pre-K", "K", "1", "2", "3", "4", "5"]

TOPIC_MAP = {
    "Pre-K": ["Counting to 10", "Shapes", "Patterns", "Compare Numbers", "Addition within 5"],
    "K":     ["Counting to 20", "Number Bonds", "Addition within 5", "Subtraction within 5", "Shapes", "Patterns", "Compare Numbers"],
    "1":     ["Addition within 20", "Subtraction within 20", "Place Value", "Telling Time", "Compare Numbers", "Word Problems"],
    "2":     ["Addition within 100", "Subtraction within 100", "Multiplication (Arrays)", "Place Value", "Telling Time", "Money", "Word Problems"],
    "3":     ["Multiplication", "Division", "Fractions", "Area & Perimeter", "Word Problems"],
    "4":     ["Multiplication (2-digit)", "Division (long)", "Fractions", "Decimals", "Factors & Multiples", "Area & Perimeter", "Angles", "Word Problems"],
    "5":     ["Fraction Operations", "Decimal Operations", "Order of Operations", "Volume", "Word Problems"],
}

DIRECTIONS = {
    "Counting to 10":          "Count and write the number in the box.",
    "Counting to 20":          "Count and write the number in the box.",
    "Number Bonds":            "Find the missing number. Write it in the box.",
    "Addition within 5":       "Add. Write the answer in the box.",
    "Addition within 20":      "Add. Write the answer in the box.",
    "Addition within 100":     "Add. Write your answer in the box.",
    "Subtraction within 5":    "Cross out to subtract. Write the answer in the box.",
    "Subtraction within 20":   "Subtract. Write the answer in the box.",
    "Subtraction within 100":  "Subtract. Write your answer in the box.",
    "Compare Numbers":         "Compare. Write >, <, or = in the box.",
    "Patterns":                "What comes next? Draw or write in the box.",
    "Shapes":                  "Look at each shape. Answer in the box.",
    "Multiplication (Arrays)": "Find each product. Use the array if shown.",
    "Multiplication":          "Find each product. Write the answer in the box.",
    "Multiplication (2-digit)":"Find each product. Show your work.",
    "Division":                "Find each quotient. Write the answer in the box.",
    "Division (long)":         "Find each quotient. Show your work.",
    "Place Value":             "Read each number. Write the answer in the box.",
    "Telling Time":            "Write the time in the box.",
    "Fractions":               "Write the fraction shown in the box.",
    "Fraction Operations":     "Solve each fraction problem. Write the answer in the box.",
    "Decimals":                "Solve each decimal problem. Write the answer in the box.",
    "Decimal Operations":      "Solve each decimal problem. Write the answer in the box.",
    "Money":                   "Add the amounts. Write the total in the box.",
    "Area & Perimeter":        "Find the area or perimeter. Write the answer in the box.",
    "Angles":                  "Classify each angle. Write the answer in the box.",
    "Factors & Multiples":     "Find all factors. Write the answer in the box.",
    "Order of Operations":     "Solve using the correct order. Write the answer in the box.",
    "Volume":                  "Find the volume. Write the answer in the box.",
    "Word Problems":           "Read each problem. Show your work. Write the answer in the box.",
}


# ============================================================
# Public API
# ============================================================
def get_grades():
    return GRADES


def get_topics(grade):
    return TOPIC_MAP.get(grade, TOPIC_MAP["K"])


def get_styles(grade, topic):
    reg = _registry()
    styles = reg.get(topic, {})
    return list(styles.keys()) if styles else ["Default"]


def get_directions(topic):
    return DIRECTIONS.get(topic, "Solve each problem.")


def generate(topic, style, n, grade, seed=None, image_pool=None):
    if seed is not None:
        random.seed(seed)
    reg = _registry()
    styles = reg.get(topic, {})
    fn = styles.get(style)
    if fn is None and styles:
        fn = next(iter(styles.values()))
    if fn is None:
        return []
    return fn(n, grade, image_pool)
