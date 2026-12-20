"""
illustrations.py — SVG illustrations (WeasyPrint safe, column-locked, kid-friendly)
"""
import math


def number_line(start=0, end=10, step=1, highlight=None, jump_from=None, jump_to=None, width=420):
    highlight = highlight or []
    vals_to_cover = [end, 10]
    if jump_from is not None:
        vals_to_cover.append(jump_from)
    if jump_to is not None:
        vals_to_cover.append(jump_to)
    vals_to_cover.extend(highlight)
    effective_end = max(vals_to_cover)

    step = max(step, 1)
    n = max((effective_end - start) // step, 1)
    if start + n * step < effective_end:
        n += 1

    pad_l, pad_r, h = 16, 18, 76
    parts = [
        f'<svg data-kind="number-line" viewBox="0 0 {width} {h}" preserveAspectRatio="xMidYMid meet" '
        f'xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;max-width:100%;height:auto;display:block;margin:0;">'
    ]
    y = h - 24

    line_end = width - pad_r - 8
    parts.append(
        f'<line x1="{pad_l}" y1="{y}" x2="{line_end}" y2="{y}" '
        f'stroke="#334155" stroke-width="2" stroke-linecap="round"/>'
    )
    parts.append(
        f'<polygon points="{line_end+7},{y} {line_end},{y-4} {line_end},{y+4}" fill="#334155"/>'
    )

    span = max(n * step, 1)
    tick_font = 11.5 if n <= 10 else (9.5 if n <= 20 else 8.0)

    if jump_from is not None and jump_to is not None:
        x1 = pad_l + (line_end - pad_l) * (jump_from - start) / span
        x2 = pad_l + (line_end - pad_l) * (jump_to - start) / span
        mx = (x1 + x2) / 2
        dx = abs(x2 - x1)
        arc_h = min(26, max(12, dx * 0.14))
        my = y - 12 - arc_h

        parts.append(
            f'<circle cx="{x1:.1f}" cy="{y}" r="4.2" fill="#2c5aa0" stroke="#ffffff" stroke-width="1.2"/>'
        )
        parts.append(
            f'<path d="M {x1:.1f} {y-5} Q {mx:.1f} {my:.1f} {x2:.1f} {y-9}" '
            f'fill="none" stroke="#d97706" stroke-width="2.2" stroke-dasharray="4,3"/>'
        )
        parts.append(
            f'<polygon points="{x2:.1f},{y-2} {x2-4.5:.1f},{y-10} {x2+4.5:.1f},{y-10}" fill="#d97706"/>'
        )

    label_every = 1 if n <= 12 else (2 if n <= 24 else 5)
    for i in range(n + 1):
        val = start + i * step
        x = pad_l + (line_end - pad_l) * i / n
        if val == jump_from:
            col = "#2c5aa0"
        elif val == jump_to or val in highlight:
            col = "#d97706"
        else:
            col = "#334155"

        is_major = (i % label_every == 0) or (val == jump_from) or (val == jump_to)
        tick_h = 5.5 if is_major else 3.5
        parts.append(f'<line x1="{x:.1f}" y1="{y-tick_h}" x2="{x:.1f}" y2="{y+tick_h}" stroke="{col}" stroke-width="1.8"/>')
        if is_major:
            parts.append(
                f'<text x="{x:.1f}" y="{y+19}" text-anchor="middle" '
                f'font-family="Arial, sans-serif" font-size="{tick_font}" font-weight="700" fill="{col}">{val}</text>'
            )

    parts.append('</svg>')
    return "".join(parts)


def fraction_circle(numerator=1, denominator=4, size=200):
    cx = cy = size / 2
    r = size * 0.43
    parts = [
        f'<svg data-kind="large-visual" viewBox="0 0 {size} {size}" xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;max-width:{size}px;height:auto;display:inline-block;margin:2px 0;">'
    ]
    for i in range(denominator):
        a1 = math.radians(i * 360 / denominator - 90)
        a2 = math.radians((i + 1) * 360 / denominator - 90)
        x1, y1 = cx + r * math.cos(a1), cy + r * math.sin(a1)
        x2, y2 = cx + r * math.cos(a2), cy + r * math.sin(a2)
        large = 1 if (360 / denominator) > 180 else 0
        fill = "#d97706" if i < numerator else "#ffffff"
        parts.append(
            f'<path d="M {cx:.1f} {cy:.1f} L {x1:.1f} {y1:.1f} '
            f'A {r:.1f} {r:.1f} 0 {large} 1 {x2:.1f} {y2:.1f} Z" '
            f'fill="{fill}" stroke="#334155" stroke-width="2.4"/>'
        )
    parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="none" stroke="#334155" stroke-width="2.6"/>')
    parts.append('</svg>')
    return "".join(parts)


def fraction_bar(numerator=1, denominator=4, width=320, height=58):
    w = width / denominator
    parts = [
        f'<svg data-kind="large-visual" viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;max-width:{width}px;height:auto;display:block;margin:3px 0;">'
    ]
    for i in range(denominator):
        fill = "#d97706" if i < numerator else "#ffffff"
        parts.append(
            f'<rect x="{i*w:.1f}" y="2" width="{w:.1f}" height="{height-4}" '
            f'fill="{fill}" stroke="#334155" stroke-width="2.4"/>'
        )
    parts.append('</svg>')
    return "".join(parts)


def clock(hour=3, minute=0, size=240):
    cx = cy = size / 2
    r = size * 0.44
    parts = [
        f'<svg data-kind="clock" viewBox="0 0 {size} {size}" xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;max-width:{size}px;height:auto;display:inline-block;margin:2px 0;">'
    ]
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#fff" stroke="#334155" stroke-width="4"/>')
    for h in range(1, 13):
        ang = math.radians(h * 30 - 90)
        x = cx + (r - size * 0.115) * math.cos(ang)
        y = cy + (r - size * 0.115) * math.sin(ang)
        parts.append(
            f'<text x="{x:.1f}" y="{y + size * 0.038:.1f}" text-anchor="middle" '
            f'font-family="Arial, sans-serif" font-size="{size*0.12:.1f}" '
            f'font-weight="700" fill="#334155">{h}</text>'
        )
    for m in range(60):
        ang = math.radians(m * 6 - 90)
        r1 = r - (size * 0.05 if m % 5 == 0 else size * 0.026)
        x1, y1 = cx + r1 * math.cos(ang), cy + r1 * math.sin(ang)
        x2, y2 = cx + r * math.cos(ang), cy + r * math.sin(ang)
        sw = 2.2 if m % 5 == 0 else 1.1
        parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#64748b" stroke-width="{sw}"/>')
    ha = math.radians((hour % 12) * 30 + minute * 0.5 - 90)
    hx, hy = cx + r * 0.50 * math.cos(ha), cy + r * 0.50 * math.sin(ha)
    parts.append(f'<line x1="{cx}" y1="{cy}" x2="{hx:.1f}" y2="{hy:.1f}" stroke="#1e293b" stroke-width="6" stroke-linecap="round"/>')
    ma = math.radians(minute * 6 - 90)
    mx, my = cx + r * 0.74 * math.cos(ma), cy + r * 0.74 * math.sin(ma)
    parts.append(f'<line x1="{cx}" y1="{cy}" x2="{mx:.1f}" y2="{my:.1f}" stroke="#d97706" stroke-width="4" stroke-linecap="round"/>')
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{size*0.034:.1f}" fill="#1e293b"/>')
    parts.append('</svg>')
    return "".join(parts)


def ten_frame(filled=4, total=10, size=240):
    """True 10-frame (5 columns x 2 rows) with clear borders and counters."""
    cols = 5
    rows = max(2, math.ceil(total / cols))
    pad = 5
    cell = 42
    w = pad * (cols + 1) + cell * cols
    h = pad * (rows + 1) + cell * rows
    parts = [
        f'<svg data-kind="ten-frame" viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid meet" '
        f'xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;max-width:{size}px;height:auto;display:inline-block;margin:2px 0;">'
    ]
    parts.append(
        f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="6" '
        f'fill="#ffffff" stroke="#1e293b" stroke-width="2.6"/>'
    )
    idx = 0
    for r in range(rows):
        for c in range(cols):
            x = pad + c * (cell + pad)
            y = pad + r * (cell + pad)
            parts.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="4" '
                f'fill="#f8fafc" stroke="#334155" stroke-width="2.2"/>'
            )
            if idx < filled:
                parts.append(
                    f'<circle cx="{x + cell/2:.1f}" cy="{y + cell/2:.1f}" r="{cell*0.33:.1f}" '
                    f'fill="#d97706" stroke="#92400e" stroke-width="1.5"/>'
                )
            idx += 1
    parts.append('</svg>')
    return "".join(parts)


def base_ten(hundreds=1, tens=2, ones=3):
    w, h = 300, 104
    parts = [
        f'<svg data-kind="large-visual" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;max-width:{w}px;height:auto;display:block;margin:3px 0;">'
    ]
    x = 10
    for _ in range(hundreds):
        parts.append(f'<rect x="{x}" y="12" width="52" height="52" fill="#93c5fd" stroke="#1d4ed8" stroke-width="1.6"/>')
        for i in range(1, 10):
            parts.append(f'<line x1="{x + i*5.2:.1f}" y1="12" x2="{x + i*5.2:.1f}" y2="64" stroke="#1d4ed8" stroke-width="0.6"/>')
            parts.append(f'<line x1="{x}" y1="{12 + i*5.2:.1f}" x2="{x+52}" y2="{12 + i*5.2:.1f}" stroke="#1d4ed8" stroke-width="0.6"/>')
        x += 60
    for _ in range(tens):
        parts.append(f'<rect x="{x}" y="12" width="13" height="52" fill="#fcd34d" stroke="#b45309" stroke-width="1.6"/>')
        for i in range(1, 10):
            parts.append(f'<line x1="{x}" y1="{12 + i*5.2:.1f}" x2="{x+13}" y2="{12 + i*5.2:.1f}" stroke="#b45309" stroke-width="0.6"/>')
        x += 18
    for _ in range(ones):
        parts.append(f'<rect x="{x}" y="38" width="12" height="12" fill="#86efac" stroke="#15803d" stroke-width="1.4"/>')
        x += 15
    parts.append('</svg>')
    return "".join(parts)


def array_grid(rows=3, cols=4, size=180):
    pad = 14
    w = size
    h = max(62, int(size * rows / max(cols, 1)))
    parts = [
        f'<svg data-kind="large-visual" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;max-width:{w}px;height:auto;display:inline-block;margin:2px 0;">'
    ]
    step_x = (w - 2*pad) / max(cols - 1, 1) if cols > 1 else 0
    step_y = (h - 2*pad) / max(rows - 1, 1) if rows > 1 else 0
    for r in range(rows):
        for c in range(cols):
            cx = pad + c * step_x if cols > 1 else w / 2
            cy = pad + r * step_y if rows > 1 else h / 2
            parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="7.5" fill="#2c5aa0"/>')
    parts.append('</svg>')
    return "".join(parts)


def bar_model(parts_list=None, total=None, width=340, height=52):
    parts_list = parts_list or [20, 15]
    s = max(sum(parts_list), 1)
    parts = [
        f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;max-width:{width}px;height:auto;display:block;margin:3px 0;">'
    ]
    x = 4
    colors = ["#93c5fd", "#fcd34d", "#86efac", "#fca5a5"]
    for i, val in enumerate(parts_list):
        bw = (width - 8) * val / s
        parts.append(f'<rect x="{x:.1f}" y="8" width="{bw:.1f}" height="{height-16}" fill="{colors[i%4]}" stroke="#334155" stroke-width="1.8"/>')
        parts.append(f'<text x="{x+bw/2:.1f}" y="{height/2+5:.1f}" text-anchor="middle" font-family="Arial, sans-serif" font-size="14" font-weight="700" fill="#1e293b">{val}</text>')
        x += bw
    if total is not None:
        parts.append(f'<text x="{width/2:.1f}" y="{height-2}" text-anchor="middle" font-family="Arial, sans-serif" font-size="11" fill="#64748b">Total = {total}</text>')
    parts.append('</svg>')
    return "".join(parts)


def shape_icon_svg(shape="circle", color="#2c5aa0", size=34):
    if shape == "circle":
        inner = f'<circle cx="{size/2}" cy="{size/2}" r="{size*0.38}" fill="{color}"/>'
    elif shape == "square":
        inner = f'<rect x="{size*0.14}" y="{size*0.14}" width="{size*0.72}" height="{size*0.72}" rx="3" fill="{color}"/>'
    elif shape == "triangle":
        inner = f'<polygon points="{size/2},{size*0.12} {size*0.88},{size*0.85} {size*0.12},{size*0.85}" fill="{color}"/>'
    elif shape == "star":
        pts = []
        cx = cy = size / 2
        for i in range(10):
            ang = math.radians(i * 36 - 90)
            r = size * (0.40 if i % 2 == 0 else 0.17)
            pts.append(f"{cx + r*math.cos(ang):.1f},{cy + r*math.sin(ang):.1f}")
        inner = f'<polygon points="{" ".join(pts)}" fill="{color}"/>'
    elif shape == "heart":
        inner = f'<path d="M {size/2} {size*0.85} C {size*0.15} {size*0.55}, {size*0.15} {size*0.2}, {size/2} {size*0.35} C {size*0.85} {size*0.2}, {size*0.85} {size*0.55}, {size/2} {size*0.85} Z" fill="{color}"/>'
    else:
        inner = f'<circle cx="{size/2}" cy="{size/2}" r="{size*0.38}" fill="{color}"/>'
    return (
        f'<svg viewBox="0 0 {size} {size}" xmlns="http://www.w3.org/2000/svg" '
        f'style="width:{size}px;height:{size}px;vertical-align:middle;margin:2px;">{inner}</svg>'
    )


def pattern_svg(seq, colors=None, size=36):
    colors = colors or ["#2c5aa0", "#d97706", "#2e7d4f", "#be185d"]
    icons = []
    for i, shape in enumerate(seq):
        col = colors[i % len(colors)]
        icons.append(shape_icon_svg(shape, col, size))
    blank = f'<span style="display:inline-block;width:{size+16}px;height:{size}px;border:2px solid #334155;border-radius:5px;margin-left:4px;"></span>'
    return (
        '<div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin:4px 0;">'
        + "".join(icons) + blank + '</div>'
    )


def shape_svg(shape="triangle", color="#2c5aa0", label="", size=170):
    parts = [
        f'<svg data-kind="large-visual" viewBox="0 0 {size} {size}" xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;max-width:{size}px;height:auto;display:inline-block;margin:2px 0;">'
    ]
    if shape == "triangle":
        pts = f"{size/2},14 {size-14},{size-18} 14,{size-18}"
        parts.append(f'<polygon points="{pts}" fill="{color}" fill-opacity="0.25" stroke="{color}" stroke-width="3.4"/>')
    elif shape == "square":
        parts.append(f'<rect x="18" y="18" width="{size-36}" height="{size-36}" fill="{color}" fill-opacity="0.25" stroke="{color}" stroke-width="3.4"/>')
    elif shape == "rectangle":
        parts.append(f'<rect x="12" y="34" width="{size-24}" height="{size-68}" fill="{color}" fill-opacity="0.25" stroke="{color}" stroke-width="3.4"/>')
    else:
        parts.append(f'<circle cx="{size/2}" cy="{size/2}" r="{size/2-18}" fill="{color}" fill-opacity="0.25" stroke="{color}" stroke-width="3.4"/>')
    if label:
        parts.append(f'<text x="{size/2}" y="{size/2+6}" text-anchor="middle" font-family="Arial, sans-serif" font-size="16" font-weight="700" fill="#1e293b">{label}</text>')
    parts.append('</svg>')
    return "".join(parts)
