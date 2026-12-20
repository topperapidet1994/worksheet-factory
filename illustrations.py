"""
illustrations.py — SVG illustrations (WeasyPrint safe, compact)
"""
import math


def number_line(start=0, end=10, step=1, highlight=None, jump_from=None, jump_to=None, width=560):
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

    pad_l, pad_r, h = 18, 22, 82
    parts = [
        f'<svg viewBox="0 0 {width} {h}" preserveAspectRatio="xMidYMid meet" '
        f'xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;height:auto;display:block;margin:0;overflow:visible;">'
    ]
    y = h - 26

    line_end = width - pad_r - 10
    parts.append(
        f'<line x1="{pad_l}" y1="{y}" x2="{line_end}" y2="{y}" '
        f'stroke="#334155" stroke-width="2.2" stroke-linecap="round"/>'
    )
    parts.append(
        f'<polygon points="{line_end+9},{y} {line_end},{y-4.5} {line_end},{y+4.5}" fill="#334155"/>'
    )

    span = max(n * step, 1)

    if jump_from is not None and jump_to is not None:
        x1 = pad_l + (line_end - pad_l) * (jump_from - start) / span
        x2 = pad_l + (line_end - pad_l) * (jump_to - start) / span
        mx = (x1 + x2) / 2
        dx = abs(x2 - x1)
        arc_h = min(30, max(14, dx * 0.15))
        my = y - 14 - arc_h

        parts.append(
            f'<circle cx="{x1:.1f}" cy="{y}" r="4.5" fill="#2c5aa0" stroke="#ffffff" stroke-width="1.2"/>'
        )
        parts.append(
            f'<path d="M {x1:.1f} {y-6} Q {mx:.1f} {my:.1f} {x2:.1f} {y-10}" '
            f'fill="none" stroke="#d97706" stroke-width="2.4" stroke-dasharray="4,3"/>'
        )
        parts.append(
            f'<polygon points="{x2:.1f},{y-2} {x2-5:.1f},{y-11} {x2+5:.1f},{y-11}" fill="#d97706"/>'
        )

    for i in range(n + 1):
        val = start + i * step
        x = pad_l + (line_end - pad_l) * i / n
        if val == jump_from:
            col = "#2c5aa0"
        elif val == jump_to or val in highlight:
            col = "#d97706"
        else:
            col = "#334155"

        parts.append(f'<line x1="{x:.1f}" y1="{y-6}" x2="{x:.1f}" y2="{y+6}" stroke="{col}" stroke-width="2"/>')
        parts.append(
            f'<text x="{x:.1f}" y="{y+21}" text-anchor="middle" '
            f'font-family="Arial, sans-serif" font-size="13" font-weight="700" fill="{col}">{val}</text>'
        )

    parts.append('</svg>')
    return "".join(parts)


def fraction_circle(numerator=1, denominator=4, size=130):
    cx = cy = size / 2
    r = size * 0.40
    parts = [
        f'<svg viewBox="0 0 {size} {size}" xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;max-width:{size}px;height:auto;display:inline-block;margin:4px;">'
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
            f'fill="{fill}" stroke="#334155" stroke-width="2"/>'
        )
    parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="none" stroke="#334155" stroke-width="2.2"/>')
    parts.append('</svg>')
    return "".join(parts)


def fraction_bar(numerator=1, denominator=4, width=260, height=44):
    w = width / denominator
    parts = [
        f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;max-width:{width}px;height:auto;display:block;margin:5px 0;">'
    ]
    for i in range(denominator):
        fill = "#d97706" if i < numerator else "#ffffff"
        parts.append(
            f'<rect x="{i*w:.1f}" y="2" width="{w:.1f}" height="{height-4}" '
            f'fill="{fill}" stroke="#334155" stroke-width="2"/>'
        )
    parts.append('</svg>')
    return "".join(parts)


def clock(hour=3, minute=0, size=150):
    cx = cy = size / 2
    r = size * 0.43
    parts = [
        f'<svg viewBox="0 0 {size} {size}" xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;max-width:{size}px;height:auto;display:inline-block;margin:4px;">'
    ]
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#fff" stroke="#334155" stroke-width="3"/>')
    for h in range(1, 13):
        ang = math.radians(h * 30 - 90)
        x = cx + (r - 16) * math.cos(ang)
        y = cy + (r - 16) * math.sin(ang)
        parts.append(
            f'<text x="{x:.1f}" y="{y+4:.1f}" text-anchor="middle" '
            f'font-family="Arial, sans-serif" font-size="{size*0.105:.1f}" '
            f'font-weight="700" fill="#334155">{h}</text>'
        )
    for m in range(60):
        ang = math.radians(m * 6 - 90)
        r1 = r - (7 if m % 5 == 0 else 4)
        x1, y1 = cx + r1 * math.cos(ang), cy + r1 * math.sin(ang)
        x2, y2 = cx + r * math.cos(ang), cy + r * math.sin(ang)
        parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#64748b" stroke-width="1.2"/>')
    ha = math.radians((hour % 12) * 30 + minute * 0.5 - 90)
    hx, hy = cx + r * 0.48 * math.cos(ha), cy + r * 0.48 * math.sin(ha)
    parts.append(f'<line x1="{cx}" y1="{cy}" x2="{hx:.1f}" y2="{hy:.1f}" stroke="#1e293b" stroke-width="4.5" stroke-linecap="round"/>')
    ma = math.radians(minute * 6 - 90)
    mx, my = cx + r * 0.72 * math.cos(ma), cy + r * 0.72 * math.sin(ma)
    parts.append(f'<line x1="{cx}" y1="{cy}" x2="{mx:.1f}" y2="{my:.1f}" stroke="#d97706" stroke-width="3" stroke-linecap="round"/>')
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="4.5" fill="#1e293b"/>')
    parts.append('</svg>')
    return "".join(parts)


def ten_frame(filled=4, total=10, size=170):
    cols = 5
    rows = max(total // cols, 1)
    pad = 6
    cw = (size - pad * (cols + 1)) / cols
    ch = cw
    h = pad + rows * (ch + pad)
    parts = [
        f'<svg viewBox="0 0 {size} {h:.1f}" xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;max-width:{size}px;height:auto;display:inline-block;margin:4px;">'
    ]
    idx = 0
    for r in range(rows):
        for c in range(cols):
            x = pad + c * (cw + pad)
            y = pad + r * (ch + pad)
            parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cw:.1f}" height="{ch:.1f}" fill="#fff" stroke="#334155" stroke-width="1.8" rx="3"/>')
            if idx < filled:
                parts.append(f'<circle cx="{x+cw/2:.1f}" cy="{y+ch/2:.1f}" r="{min(cw,ch)*0.32:.1f}" fill="#d97706"/>')
            idx += 1
    parts.append('</svg>')
    return "".join(parts)


def base_ten(hundreds=1, tens=2, ones=3):
    w, h = 260, 90
    parts = [
        f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;max-width:{w}px;height:auto;display:block;margin:5px 0;">'
    ]
    x = 12
    for _ in range(hundreds):
        parts.append(f'<rect x="{x}" y="10" width="46" height="46" fill="#93c5fd" stroke="#1d4ed8" stroke-width="1.5"/>')
        for i in range(1, 10):
            parts.append(f'<line x1="{x + i*4.6:.1f}" y1="10" x2="{x + i*4.6:.1f}" y2="56" stroke="#1d4ed8" stroke-width="0.6"/>')
            parts.append(f'<line x1="{x}" y1="{10 + i*4.6:.1f}" x2="{x+46}" y2="{10 + i*4.6:.1f}" stroke="#1d4ed8" stroke-width="0.6"/>')
        x += 54
    for _ in range(tens):
        parts.append(f'<rect x="{x}" y="10" width="11" height="46" fill="#fcd34d" stroke="#b45309" stroke-width="1.5"/>')
        for i in range(1, 10):
            parts.append(f'<line x1="{x}" y1="{10 + i*4.6:.1f}" x2="{x+11}" y2="{10 + i*4.6:.1f}" stroke="#b45309" stroke-width="0.6"/>')
        x += 16
    for _ in range(ones):
        parts.append(f'<rect x="{x}" y="34" width="10" height="10" fill="#86efac" stroke="#15803d" stroke-width="1.3"/>')
        x += 13
    parts.append('</svg>')
    return "".join(parts)


def array_grid(rows=3, cols=4, size=150):
    pad = 14
    w = size
    h = max(50, int(size * rows / max(cols, 1)))
    parts = [
        f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;max-width:{w}px;height:auto;display:inline-block;margin:4px;">'
    ]
    step_x = (w - 2*pad) / max(cols - 1, 1) if cols > 1 else 0
    step_y = (h - 2*pad) / max(rows - 1, 1) if rows > 1 else 0
    for r in range(rows):
        for c in range(cols):
            cx = pad + c * step_x if cols > 1 else w / 2
            cy = pad + r * step_y if rows > 1 else h / 2
            parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="6" fill="#2c5aa0"/>')
    parts.append('</svg>')
    return "".join(parts)


def bar_model(parts_list=None, total=None, width=320, height=46):
    parts_list = parts_list or [20, 15]
    s = max(sum(parts_list), 1)
    parts = [
        f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;max-width:{width}px;height:auto;display:block;margin:5px 0;">'
    ]
    x = 4
    colors = ["#93c5fd", "#fcd34d", "#86efac", "#fca5a5"]
    for i, val in enumerate(parts_list):
        bw = (width - 8) * val / s
        parts.append(f'<rect x="{x:.1f}" y="8" width="{bw:.1f}" height="{height-16}" fill="{colors[i%4]}" stroke="#334155" stroke-width="1.8"/>')
        parts.append(f'<text x="{x+bw/2:.1f}" y="{height/2+5:.1f}" text-anchor="middle" font-family="Arial, sans-serif" font-size="13" font-weight="700" fill="#1e293b">{val}</text>')
        x += bw
    if total is not None:
        parts.append(f'<text x="{width/2:.1f}" y="{height-2}" text-anchor="middle" font-family="Arial, sans-serif" font-size="11" fill="#64748b">Total = {total}</text>')
    parts.append('</svg>')
    return "".join(parts)


def shape_icon_svg(shape="circle", color="#2c5aa0", size=28):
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


def pattern_svg(seq, colors=None, size=30):
    colors = colors or ["#2c5aa0", "#d97706", "#2e7d4f", "#be185d"]
    icons = []
    for i, shape in enumerate(seq):
        col = colors[i % len(colors)]
        icons.append(shape_icon_svg(shape, col, size))
    blank = f'<span style="display:inline-block;width:{size+14}px;height:{size}px;border-bottom:2.5px solid #334155;margin-left:4px;"></span>'
    return (
        '<div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin:4px 0;">'
        + "".join(icons) + blank + '</div>'
    )


def shape_svg(shape="triangle", color="#2c5aa0", label="", size=110):
    parts = [
        f'<svg viewBox="0 0 {size} {size}" xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;max-width:{size}px;height:auto;display:inline-block;margin:4px;">'
    ]
    if shape == "triangle":
        pts = f"{size/2},12 {size-12},{size-16} 12,{size-16}"
        parts.append(f'<polygon points="{pts}" fill="{color}" fill-opacity="0.25" stroke="{color}" stroke-width="3"/>')
    elif shape == "square":
        parts.append(f'<rect x="16" y="16" width="{size-32}" height="{size-32}" fill="{color}" fill-opacity="0.25" stroke="{color}" stroke-width="3"/>')
    elif shape == "rectangle":
        parts.append(f'<rect x="10" y="28" width="{size-20}" height="{size-56}" fill="{color}" fill-opacity="0.25" stroke="{color}" stroke-width="3"/>')
    else:
        parts.append(f'<circle cx="{size/2}" cy="{size/2}" r="{size/2-16}" fill="{color}" fill-opacity="0.25" stroke="{color}" stroke-width="3"/>')
    if label:
        parts.append(f'<text x="{size/2}" y="{size/2+6}" text-anchor="middle" font-family="Arial, sans-serif" font-size="15" font-weight="700" fill="#1e293b">{label}</text>')
    parts.append('</svg>')
    return "".join(parts)
