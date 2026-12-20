"""
app.py — Worksheet Factory v10 (Full)
- Default: n_problems=20, max_pages=3 (multi-page ready)
- "Force 1-page fit" checkbox for single-page mode
- Clear warnings if page count mismatch
"""
import io
import json
import base64
import hashlib
import re
import zipfile

import streamlit as st
import requests
from PIL import Image
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML

try:
    import pymupdf
    _pdfmod = pymupdf
except ImportError:
    import fitz as _pdfmod

import generators
from github_storage import GitHubStorage

st.set_page_config(page_title="📝 Worksheet Factory", page_icon="📝", layout="wide")

# ============================================================
# THEMES
# ============================================================
THEMES = {
    "Classic Blue":  {"primary": "#2c5aa0", "accent_bg": "#e8f0fb", "text": "#1a1a1a"},
    "Forest Green":  {"primary": "#2e7d4f", "accent_bg": "#e8f5ec", "text": "#1a1a1a"},
    "Sunny Orange":  {"primary": "#d97706", "accent_bg": "#fff4e6", "text": "#1a1a1a"},
    "Berry Pink":    {"primary": "#be185d", "accent_bg": "#fce7f3", "text": "#1a1a1a"},
    "Royal Purple":  {"primary": "#6d28d9", "accent_bg": "#ede9fe", "text": "#1a1a1a"},
    "Black & White": {"primary": "#000000", "accent_bg": "#f4f4f4", "text": "#000000"},
}

FONTS = {
    "Comic Neue (Playful)":      "Comic Neue",
    "Fredoka (Bold Kids)":       "Fredoka",
    "Nunito (Clean)":            "Nunito",
    "Poppins (Modern)":          "Poppins",
    "Quicksand (Soft)":          "Quicksand",
    "Patrick Hand (Handwriting)":"Patrick Hand",
    "Schoolbell (Primary)":      "Schoolbell",
    "Baloo 2 (Friendly)":        "Baloo 2",
    "Arial (Plain)":             "Arial",
    "Georgia (Serif)":           "Georgia",
    "Courier New (Mono)":        "Courier New",
}

BORDERS = {
    "None":         "",
    "Simple Line":  "border: 2.5px solid {primary}; padding: 14px;",
    "Double Line":  "border: 6px double {primary}; padding: 14px;",
    "Dashed":       "border: 2.5px dashed {primary}; padding: 14px;",
    "Dotted":       "border: 3px dotted {primary}; padding: 14px;",
    "Rounded":      "border: 2.5px solid {primary}; border-radius: 16px; padding: 16px;",
    "Thick + Thin": "border: 5px solid {primary}; outline: 1.5px solid {primary}; outline-offset: 4px; padding: 18px;",
    "Kids Frame":   "border: 4px solid {primary}; border-radius: 12px; padding: 16px; background: {accent};",
}

GRADE_PRESETS = {
    "Pre-K": {"font_size": 16.0, "title_size": 26, "img_size": 46, "columns": 2, "gap": 20, "row_gap": 18, "ak_columns": 2},
    "K":     {"font_size": 15.0, "title_size": 24, "img_size": 40, "columns": 2, "gap": 20, "row_gap": 16, "ak_columns": 3},
    "1":     {"font_size": 14.0, "title_size": 22, "img_size": 32, "columns": 2, "gap": 20, "row_gap": 14, "ak_columns": 3},
    "2":     {"font_size": 13.0, "title_size": 21, "img_size": 28, "columns": 2, "gap": 20, "row_gap": 12, "ak_columns": 3},
    "3":     {"font_size": 12.5, "title_size": 20, "img_size": 24, "columns": 2, "gap": 18, "row_gap": 11, "ak_columns": 3},
    "4":     {"font_size": 12.0, "title_size": 20, "img_size": 22, "columns": 3, "gap": 16, "row_gap": 10, "ak_columns": 4},
    "5":     {"font_size": 11.5, "title_size": 20, "img_size": 20, "columns": 3, "gap": 16, "row_gap": 10, "ak_columns": 4},
}

LAYOUTS = {
    "Auto (by Grade)":         {},
    "2 Columns (Recommended)": {"columns": 2, "gap": 20, "row_gap": 12, "visual_align": "left"},
    "3 Columns (Compact)":     {"columns": 3, "gap": 16, "row_gap": 10, "visual_align": "left"},
    "1 Column (Spacious)":     {"columns": 1, "gap": 0,  "row_gap": 22, "visual_align": "center"},
}

env = Environment(loader=FileSystemLoader("templates"))


def blank_to_box(text):
    if not text:
        return ""
    return re.sub(r'_{3,}', '<span class="answer-box-inline"></span>', text)


env.filters["blank_to_box"] = blank_to_box


def get_github_creds():
    try:
        return (
            st.secrets.get("GITHUB_TOKEN", ""),
            st.secrets.get("GITHUB_REPO", ""),
            st.secrets.get("GITHUB_BRANCH", "main"),
        )
    except Exception:
        return "", "", "main"


def get_storage():
    token, repo, branch = get_github_creds()
    if not token or not repo:
        return None
    return GitHubStorage(token, repo, branch)


@st.cache_data(show_spinner=False)
def render_pdf(template_name: str, ctx_json: str) -> bytes:
    ctx = json.loads(ctx_json)
    html = env.get_template(template_name).render(**ctx)
    return HTML(string=html, base_url=".").write_pdf()


def all_pages_png(pdf_bytes: bytes, dpi: int = 100):
    doc = _pdfmod.open(stream=pdf_bytes, filetype="pdf")
    return [doc[i].get_pixmap(dpi=dpi).tobytes("png") for i in range(doc.page_count)]


def pdf_page_count(pdf_bytes: bytes) -> int:
    doc = _pdfmod.open(stream=pdf_bytes, filetype="pdf")
    return doc.page_count


def add_pdf_metadata(pdf_bytes: bytes, title: str, author: str, subject: str) -> bytes:
    doc = _pdfmod.open(stream=pdf_bytes, filetype="pdf")
    doc.set_metadata({
        "title": title,
        "author": author,
        "subject": subject,
        "creator": "Worksheet Factory",
        "producer": "Worksheet Factory",
    })
    result = doc.tobytes()
    doc.close()
    return result


@st.cache_data(show_spinner=False, ttl=300)
def cached_categories(token: str, repo: str, branch: str):
    return GitHubStorage(token, repo, branch).list_categories()


@st.cache_data(show_spinner=False, ttl=300)
def cached_images(token: str, repo: str, branch: str, category: str):
    return GitHubStorage(token, repo, branch).list_images(category)


@st.cache_data(show_spinner=False, ttl=600)
def cached_data_uri(url: str):
    try:
        r = requests.get(url, timeout=15)
        if r.status_code != 200:
            return None
        if url.lower().endswith(".svg"):
            b64 = base64.b64encode(r.content).decode("utf-8")
            return f"data:image/svg+xml;base64,{b64}"
        im = Image.open(io.BytesIO(r.content))
        if im.mode in ("RGBA", "P"):
            im = im.convert("RGBA")
        im.thumbnail((200, 200), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="PNG", optimize=True)
        b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
        return f"data:image/png;base64,{b64}"
    except Exception:
        return None


# ============================================================
# Auto-fit engine
# ============================================================
def render_multipage(topic, style, n, grade, theme, layout_base, border_css,
                     base_meta, image_pool, seed, max_pages):
    problems = generators.generate(
        topic=topic, style=style, n=n, grade=grade, seed=seed, image_pool=image_pool
    )
    problems_dicts = [p.__dict__ for p in problems]

    has_visual = any(p.visual_html or p.svg for p in problems)
    base_ws = 0
    if not has_visual:
        base_ws = 52 if int(n) <= 12 else 24
    if topic == "Word Problems":
        base_ws = 70

    FORCE_SAFE_TOPICS = {
        "Counting to 10", "Counting to 20", "Number Bonds",
        "Addition within 5", "Addition within 20",
        "Subtraction within 5", "Subtraction within 20",
        "Compare Numbers", "Patterns",
    }
    force_max_scale = 0.85 if (topic in FORCE_SAFE_TOPICS and int(n) >= 10) else 1.45

    def _build_ctx(scale):
        layout = dict(layout_base)
        layout["font_size"] = round(layout_base["font_size"] * scale, 2)
        layout["img_size"] = max(10, int(round(layout_base["img_size"] * scale)))
        layout["gap"] = max(8, int(round(layout_base["gap"] * scale)))
        layout["row_gap"] = max(6, int(round(layout_base["row_gap"] * scale)))
        layout["work_space"] = int(round(base_ws * scale))
        layout["show_visual"] = True
        th = dict(theme)
        th["title_size"] = round(theme["title_size"] * scale, 1)
        return {
            "problems": problems_dicts,
            "theme": th,
            "layout": layout,
            "border_css": border_css,
            "meta": base_meta,
        }

    def _render(scale):
        ctx = _build_ctx(scale)
        ctx_json = json.dumps(ctx, ensure_ascii=False)
        return render_pdf("worksheet.html", ctx_json), ctx

    pdf0, ctx0 = _render(1.0)
    pages0 = pdf_page_count(pdf0)

    if pages0 > max_pages:
        lo, hi = 0.35, 1.0
        best = None
        for _ in range(6):
            mid = (lo + hi) / 2
            pdf_try, ctx_try = _render(mid)
            if pdf_page_count(pdf_try) <= max_pages:
                best = (pdf_try, ctx_try, mid)
                lo = mid
            else:
                hi = mid
        if best is None:
            pdf, ctx = _render(0.35)
            scale_used = 0.35
        else:
            pdf, ctx, scale_used = best
    elif max_pages == 1 and pages0 == 1:
        lo, hi = 1.0, force_max_scale
        best = (pdf0, ctx0, 1.0)
        if force_max_scale > 1.0:
            for _ in range(4):
                mid = (lo + hi) / 2
                pdf_try, ctx_try = _render(mid)
                if pdf_page_count(pdf_try) == 1:
                    best = (pdf_try, ctx_try, mid)
                    lo = mid
                else:
                    hi = mid
        pdf, ctx, scale_used = best
    else:
        pdf, ctx, scale_used = pdf0, ctx0, 1.0

    ws_pages = pdf_page_count(pdf)

    def _render_ak(scale):
        layout = dict(layout_base)
        layout["font_size"] = round(layout_base["font_size"] * scale, 2)
        th = dict(theme)
        th["title_size"] = round(theme["title_size"] * scale, 1)
        ak_ctx = {
            "problems": problems_dicts,
            "theme": th,
            "layout": layout,
            "border_css": border_css,
            "meta": base_meta,
        }
        return render_pdf("answer_key.html", json.dumps(ak_ctx, ensure_ascii=False))

    ak_pdf = _render_ak(1.0)
    if pdf_page_count(ak_pdf) > max_pages:
        lo, hi = 0.35, 1.0
        best_ak = None
        for _ in range(6):
            mid = (lo + hi) / 2
            ak_try = _render_ak(mid)
            if pdf_page_count(ak_try) <= max_pages:
                best_ak = ak_try
                lo = mid
            else:
                hi = mid
        ak_pdf = best_ak if best_ak else _render_ak(0.35)

    return pdf, ak_pdf, ctx["layout"], scale_used, ws_pages


# ============================================================
# UI
# ============================================================
st.title("📝 Worksheet Factory")
st.caption("US Common Core–aligned K–5 worksheets · Auto-fit up to 100 pages · Professional PDF output")

st.markdown("##### ⚙️ Settings")

grades = generators.get_grades()
if "grade" not in st.session_state:
    st.session_state.grade = "2"

# Row 1: Grade, Topic, Style, Theme, Layout, Problems, Max Pages
r1c1, r1c2, r1c3, r1c4, r1c5, r1c6, r1c7 = st.columns([1.0, 1.7, 1.5, 1.1, 1.1, 0.9, 1.0])

with r1c1:
    grade = st.selectbox("🎓 Grade", grades, key="grade")

topics_available = generators.get_topics(grade)
if st.session_state.get("topic") not in topics_available:
    st.session_state.topic = topics_available[0]

with r1c2:
    topic = st.selectbox("📚 Topic", topics_available, key="topic")

styles_available = generators.get_styles(grade, st.session_state.topic)
if st.session_state.get("style") not in styles_available:
    st.session_state.style = styles_available[0]

with r1c3:
    style_name = st.selectbox("🎨 Style", styles_available, key="style")

with r1c4:
    theme_name = st.selectbox("🎨 Theme", list(THEMES.keys()), key="theme")

with r1c5:
    layout_name = st.selectbox("📐 Layout", list(LAYOUTS.keys()), key="layout")

with r1c6:
    n_problems = st.number_input(
        "🔢 Problems",
        min_value=5, max_value=500, value=20, step=1,
        key="n_problems",
        help="Increase to spread across more pages",
    )

with r1c7:
    max_pages = st.number_input(
        "📄 Max Pages (cap)",
        min_value=1, max_value=100, value=3, step=1,
        key="max_pages",
        help="Auto-fit ≤ this. Higher number = more pages allowed.",
    )

# Row 2: Font, Border, Clipart, Force 1-page
r2c1, r2c2, r2c3, r2c4 = st.columns([2, 2, 1.8, 2])

with r2c1:
    font_name = st.selectbox("🔤 Font", list(FONTS.keys()), key="font")

with r2c2:
    border_name = st.selectbox("🖼️ Border", list(BORDERS.keys()), key="border")

with r2c3:
    use_clipart = st.checkbox("🖼️ Use Clipart", value=False, key="use_clipart")

with r2c4:
    force_1_page = st.checkbox(
        "📌 Force 1-page fit",
        value=False,
        key="force_1_page",
        help="Ignore Max Pages and auto-fit to exactly 1 page",
    )

# Row 3: Branding
r3c1, r3c2 = st.columns([2, 2])
with r3c1:
    footer_text = st.text_input(
        "✏️ Footer Text (branding)",
        value="© Your Store · Personal & Classroom Use Only",
        key="footer_text",
    )
with r3c2:
    store_name = st.text_input(
        "🏪 Store / Author Name (metadata)",
        value="Worksheet Factory",
        key="store_name",
    )

if "variant" not in st.session_state:
    st.session_state.variant = 1


def _bump_variant():
    st.session_state.variant = int(st.session_state.variant) + 1


v1, v2, v3 = st.columns([1.2, 1.2, 4])
with v1:
    st.button("🎲 New Problems", on_click=_bump_variant, use_container_width=True)
with v2:
    st.number_input("Variant #", min_value=1, max_value=9999, step=1, key="variant")
with v3:
    st.caption(f"Variant **#{st.session_state.variant}** — Style/Theme/Font/Border changes keep same questions.")

# ============================================================
# Clipart Library
# ============================================================
selected_clipart_uris = []
storage = get_storage()
if "clipart_picks" not in st.session_state:
    st.session_state.clipart_picks = {}

with st.expander("🖼️ Clipart Library (GitHub) — upload & choose images", expanded=False):
    if storage is None:
        st.warning("⚠️ ตั้งค่า `GITHUB_TOKEN`, `GITHUB_REPO`, `GITHUB_BRANCH` ใน Streamlit Secrets")
    else:
        token, repo, branch = get_github_creds()
        cats = cached_categories(token, repo, branch)

        st.markdown("**Upload new clipart**")
        u1, u2 = st.columns([1.6, 2.4])
        with u1:
            cat_choice = st.selectbox("หมวดหมู่", (cats + ["+ สร้างหมวดใหม่"]) if cats else ["+ สร้างหมวดใหม่"], key="upload_cat_choice")
        with u2:
            new_cat = st.text_input("ชื่อหมวดใหม่", key="new_cat_name", placeholder="เช่น animals") if (cat_choice == "+ สร้างหมวดใหม่" or not cats) else ""
        upload_category = new_cat.strip() if (cat_choice == "+ สร้างหมวดใหม่" or not cats) else cat_choice

        uploaded = st.file_uploader("เลือกรูป", type=["png", "jpg", "jpeg", "svg", "webp"], accept_multiple_files=True, key="clipart_uploader")
        if uploaded and st.button("⬆️ Upload to GitHub", type="primary"):
            if not upload_category:
                st.error("กรุณาใส่ชื่อหมวดหมู่")
            else:
                ok, fail = 0, 0
                for f in uploaded:
                    try:
                        storage.upload_image(upload_category, f.name, f.getvalue())
                        ok += 1
                    except Exception as e:
                        fail += 1
                        st.error(f"{f.name}: {e}")
                st.success(f"สำเร็จ {ok} ไฟล์" + (f" (ล้มเหลว {fail})" if fail else ""))
                cached_categories.clear()
                cached_images.clear()
                st.rerun()

        st.markdown("---")
        if cats:
            browse_cat = st.selectbox("ดูหมวดหมู่", cats, key="browse_cat")
            imgs = cached_images(token, repo, branch, browse_cat)
            if imgs:
                prev_picks = st.session_state.clipart_picks.get(browse_cat, [])
                cols = st.columns(5)
                picks = []
                for idx, im in enumerate(imgs):
                    with cols[idx % 5]:
                        try:
                            st.image(im["download_url"], use_container_width=True, caption=im["name"])
                        except Exception:
                            st.text(im["name"])
                        if st.checkbox("ใช้ภาพนี้", value=(im["download_url"] in prev_picks), key=f"pick_{browse_cat}_{im['name']}"):
                            picks.append(im["download_url"])
                st.session_state.clipart_picks[browse_cat] = picks
                all_picked = [u for urls in st.session_state.clipart_picks.values() for u in urls]
                urls_to_use = all_picked if all_picked else [im["download_url"] for im in imgs]
                for u in urls_to_use:
                    uri = cached_data_uri(u)
                    if uri:
                        selected_clipart_uris.append(uri)
                st.caption(f"ใช้ {len(selected_clipart_uris)} รูป (ถ้าติ๊ก Use Clipart)")
            else:
                st.info(f"หมวด '{browse_cat}' ยังไม่มีรูป")
        else:
            st.info("ยังไม่มีหมวดหมู่ — อัปโหลดรูปแรก")

# ============================================================
# Build layout + theme
# ============================================================
preset = GRADE_PRESETS.get(grade, GRADE_PRESETS["K"])

if layout_name == "Auto (by Grade)":
    cols = preset["columns"]
    layout = {
        "columns": cols,
        "gap": preset["gap"],
        "row_gap": preset["row_gap"],
        "font_size": preset["font_size"],
        "show_visual": True,
        "visual_align": "left",
        "ak_columns": preset["ak_columns"],
    }
else:
    base = LAYOUTS[layout_name]
    cols = base["columns"]
    layout = {
        "columns": cols,
        "gap": base["gap"],
        "row_gap": base["row_gap"],
        "font_size": preset["font_size"],
        "show_visual": True,
        "visual_align": base.get("visual_align", "left"),
        "ak_columns": preset["ak_columns"],
    }

if cols == 1:
    img_size = preset["img_size"]
elif cols == 2:
    img_size = min(preset["img_size"], 42)
else:
    img_size = min(preset["img_size"], 24)

layout["img_size"] = img_size

theme = dict(THEMES[theme_name])
theme["font_family"] = FONTS[font_name]
theme["title_size"] = preset["title_size"]

border_css = BORDERS[border_name].format(primary=theme["primary"], accent=theme["accent_bg"])

seed_str = f"{grade}|{topic}|{style_name}|{st.session_state.variant}|{n_problems}"
seed = int(hashlib.md5(seed_str.encode()).hexdigest()[:8], 16)

base_meta = {
    "title": f"{topic} — {style_name}",
    "subtitle": f"Grade {grade} · US Common Core Math",
    "badge": f"Grade {grade}",
    "directions": generators.get_directions(topic),
    "show_student_info": True,
    "footer_text": footer_text.strip() or "© Your Store · Personal & Classroom Use Only",
}

# ============================================================
# Effective max pages (Force 1-page overrides)
# ============================================================
effective_max_pages = 1 if force_1_page else int(max_pages)

with st.spinner(f"Generating worksheet (auto-fit ≤ {effective_max_pages} page{'s' if effective_max_pages > 1 else ''})…"):
    image_pool = selected_clipart_uris if (use_clipart and selected_clipart_uris) else None
    worksheet_pdf, answer_pdf, used_layout, scale_used, ws_pages = render_multipage(
        topic=topic,
        style=style_name,
        n=int(n_problems),
        grade=grade,
        theme=theme,
        layout_base=layout,
        border_css=border_css,
        base_meta=base_meta,
        image_pool=image_pool,
        seed=seed,
        max_pages=effective_max_pages,
    )

    author_name = store_name.strip() or "Worksheet Factory"
    worksheet_pdf = add_pdf_metadata(
        worksheet_pdf,
        title=f"{base_meta['title']} — Grade {grade}",
        author=author_name,
        subject=f"US Common Core Math Worksheet · Grade {grade}",
    )
    answer_pdf = add_pdf_metadata(
        answer_pdf,
        title=f"{base_meta['title']} — Answer Key — Grade {grade}",
        author=author_name,
        subject=f"Answer Key · Grade {grade}",
    )

ak_pages = pdf_page_count(answer_pdf)

# ============================================================
# Summary + warnings
# ============================================================
if scale_used >= 0.999:
    fit_status = f"✅ scale {scale_used*100:.0f}%"
else:
    fit_status = f"⚙️ Auto-scaled to {scale_used*100:.0f}%"

clipart_status = f"✅ {len(selected_clipart_uris)} imgs" if (use_clipart and selected_clipart_uris) else "—"
mode_label = "🔒 Single-page mode" if force_1_page else f"📚 Multi-page (cap {effective_max_pages})"

st.info(
    f"**{topic}** · Style: **{style_name}** · Grade **{grade}** · **{int(n_problems)}** problems · "
    f"**{ws_pages}** page{'s' if ws_pages > 1 else ''} · {mode_label} · {fit_status} · "
    f"Font: **{font_name}** · Border: **{border_name}** · Clipart: {clipart_status}"
)

# Warnings
if ws_pages > effective_max_pages:
    st.warning(
        f"⚠️ Could not fit in {effective_max_pages} page(s) — got **{ws_pages}** pages. "
        f"Reduce **Problems** or increase **Max Pages**."
    )
elif not force_1_page and ws_pages < effective_max_pages:
    st.info(
        f"ℹ️ Only **{ws_pages}** page(s) generated (cap = {effective_max_pages}). "
        f"Increase **Problems** to spread across more pages."
    )

# ============================================================
# Preview ALL pages
# ============================================================
tab1, tab2 = st.tabs([
    f"👁️ Worksheet — {ws_pages} page{'s' if ws_pages > 1 else ''}",
    f"🔑 Answer Key — {ak_pages} page{'s' if ak_pages > 1 else ''}",
])

with tab1:
    if ws_pages == 1:
        pngs = all_pages_png(worksheet_pdf, dpi=110)
        st.image(pngs[0], use_container_width=True)
    else:
        dpi_preview = 75 if ws_pages > 9 else (85 if ws_pages > 4 else 95)
        pngs = all_pages_png(worksheet_pdf, dpi=dpi_preview)
        cols_per_row = 3
        for i in range(0, len(pngs), cols_per_row):
            row_cols = st.columns(cols_per_row)
            for j, col in enumerate(row_cols):
                if i + j < len(pngs):
                    with col:
                        st.image(pngs[i + j], caption=f"Page {i + j + 1}", use_container_width=True)

with tab2:
    if ak_pages == 1:
        pngs = all_pages_png(answer_pdf, dpi=110)
        st.image(pngs[0], use_container_width=True)
    else:
        dpi_preview = 75 if ak_pages > 9 else (85 if ak_pages > 4 else 95)
        pngs = all_pages_png(answer_pdf, dpi=dpi_preview)
        cols_per_row = 3
        for i in range(0, len(pngs), cols_per_row):
            row_cols = st.columns(cols_per_row)
            for j, col in enumerate(row_cols):
                if i + j < len(pngs):
                    with col:
                        st.image(pngs[i + j], caption=f"Page {i + j + 1}", use_container_width=True)

# ============================================================
# Downloads
# ============================================================
st.subheader("⬇️ Downloads")

safe_topic = topic.lower().replace(" ", "_").replace("&", "and").replace("(", "").replace(")", "")
safe_style = style_name.lower().replace(" ", "_").replace("(", "").replace(")", "").replace("/", "")
safe_grade = grade.lower().replace("-", "").replace(" ", "")
base = f"{safe_topic}_{safe_style}_{safe_grade}_v{st.session_state.variant:02d}"

col_d1, col_d2, col_d3 = st.columns(3)
with col_d1:
    st.download_button(
        f"📄 Worksheet PDF ({ws_pages}p)",
        data=worksheet_pdf,
        file_name=f"{base}_worksheet.pdf",
        mime="application/pdf",
        use_container_width=True,
    )
with col_d2:
    st.download_button(
        f"🔑 Answer Key ({ak_pages}p)",
        data=answer_pdf,
        file_name=f"{base}_answer_key.pdf",
        mime="application/pdf",
        use_container_width=True,
    )
with col_d3:
    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"{base}_worksheet.pdf", worksheet_pdf)
        zf.writestr(f"{base}_answer_key.pdf", answer_pdf)
    st.download_button(
        "📦 Both (ZIP)",
        data=zip_buf.getvalue(),
        file_name=f"{base}_bundle.zip",
        mime="application/zip",
        use_container_width=True,
    )

st.caption(
    f"Worksheet: {len(worksheet_pdf)//1024} KB ({ws_pages} pages) · "
    f"Answer Key: {len(answer_pdf)//1024} KB ({ak_pages} pages) · "
    f"Scale: {scale_used:.2f}×"
)

st.markdown("---")
st.caption(
    "💡 **Multi-page:** set **Max Pages** 2–100 + increase **Problems** (e.g. 50). "
    "**Force 1-page fit** = auto-fit to exactly 1 page regardless of Max Pages. "
    "Page 2+ uses compact running header · Page numbers on every page."
)
