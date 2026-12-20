"""
app.py — Worksheet Factory v6 (Full)
- Auto-fit to EXACTLY 1 page (binary search scale)
- Flex column layout distributes problems to fill page
- Preview ALL pages (worksheet + answer key)
- Grade → Topic → Style cascade
- GitHub clipart upload
"""
import io
import json
import base64
import hashlib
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

# ============================================================
# FONTS
# ============================================================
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

# ============================================================
# BORDERS
# ============================================================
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

# ============================================================
# GRADE PRESETS
# ============================================================
GRADE_PRESETS = {
    "Pre-K": {"font_size": 15.0, "title_size": 24, "max_svg_height": 110, "img_size": 34, "columns": 2, "gap": 20, "row_gap": 14, "work_space": 0, "ak_columns": 2},
    "K":     {"font_size": 14.5, "title_size": 23, "max_svg_height": 100, "img_size": 30, "columns": 2, "gap": 20, "row_gap": 12, "work_space": 0, "ak_columns": 3},
    "1":     {"font_size": 13.5, "title_size": 22, "max_svg_height": 95,  "img_size": 28, "columns": 2, "gap": 20, "row_gap": 12, "work_space": 0, "ak_columns": 3},
    "2":     {"font_size": 13.0, "title_size": 21, "max_svg_height": 90,  "img_size": 26, "columns": 2, "gap": 20, "row_gap": 11, "work_space": 0, "ak_columns": 3},
    "3":     {"font_size": 12.5, "title_size": 20, "max_svg_height": 85,  "img_size": 24, "columns": 2, "gap": 20, "row_gap": 10, "work_space": 0, "ak_columns": 3},
    "4":     {"font_size": 12.0, "title_size": 20, "max_svg_height": 80,  "img_size": 24, "columns": 3, "gap": 16, "row_gap": 10, "work_space": 0, "ak_columns": 4},
    "5":     {"font_size": 11.5, "title_size": 20, "max_svg_height": 80,  "img_size": 24, "columns": 3, "gap": 16, "row_gap": 10, "work_space": 0, "ak_columns": 4},
}

# ============================================================
# LAYOUTS
# ============================================================
LAYOUTS = {
    "Auto (by Grade)":         {},
    "2 Columns (Recommended)": {"columns": 2, "gap": 20, "row_gap": 12, "work_space": 0,  "visual_align": "left"},
    "3 Columns (Compact)":     {"columns": 3, "gap": 16, "row_gap": 10, "work_space": 0,  "visual_align": "left"},
    "1 Column (Spacious)":     {"columns": 1, "gap": 0,  "row_gap": 22, "work_space": 14, "visual_align": "center"},
}

env = Environment(loader=FileSystemLoader("templates"))


# ============================================================
# GitHub helpers
# ============================================================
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


# ============================================================
# Rendering helpers
# ============================================================
@st.cache_data(show_spinner=False)
def render_pdf(template_name: str, ctx_json: str) -> bytes:
    ctx = json.loads(ctx_json)
    html = env.get_template(template_name).render(**ctx)
    return HTML(string=html, base_url=".").write_pdf()


def all_pages_png(pdf_bytes: bytes, dpi: int = 110):
    doc = _pdfmod.open(stream=pdf_bytes, filetype="pdf")
    return [doc[i].get_pixmap(dpi=dpi).tobytes("png") for i in range(doc.page_count)]


def pdf_page_count(pdf_bytes: bytes) -> int:
    doc = _pdfmod.open(stream=pdf_bytes, filetype="pdf")
    return doc.page_count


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
        im.thumbnail((180, 180), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="PNG", optimize=True)
        b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
        return f"data:image/png;base64,{b64}"
    except Exception:
        return None


# ============================================================
# Auto-fit helpers
# ============================================================
def split_into_columns(items, n_cols):
    """Split items into N equal-ish sequential chunks."""
    if n_cols <= 1 or not items:
        return [items] if items else [[]]
    n = len(items)
    base = n // n_cols
    extra = n % n_cols
    cols = []
    idx = 0
    for c in range(n_cols):
        size = base + (1 if c < extra else 0)
        cols.append(items[idx:idx + size])
        idx += size
    return cols


def render_worksheet_auto_fit(topic, style, n, grade, theme, layout_base,
                               border_css, base_meta, image_pool, seed):
    """
    Auto-fit worksheet to EXACTLY 1 page.
    - Try scale 1.0 first
    - If overflows → binary search smaller scale down to 0.45
    - Flex column distributes problems to fill page naturally
    Returns: (worksheet_pdf, answer_pdf, layout_used, scale_used)
    """
    problems = generators.generate(
        topic=topic, style=style, n=n, grade=grade, seed=seed, image_pool=image_pool
    )
    problems_dicts = [p.__dict__ for p in problems]

    def _build_ctx(scale):
        layout = dict(layout_base)
        layout["font_size"] = round(layout_base["font_size"] * scale, 2)
        layout["img_size"] = max(8, int(round(layout_base["img_size"] * scale)))
        layout["max_svg_height"] = max(30, int(round(layout_base["max_svg_height"] * scale)))
        layout["gap"] = max(6, int(round(layout_base["gap"] * scale)))
        th = dict(theme)
        th["title_size"] = round(theme["title_size"] * scale, 1)
        cols = split_into_columns(problems_dicts, layout["columns"])
        return {
            "problems": problems_dicts,
            "problem_columns": cols,
            "theme": th,
            "layout": layout,
            "border_css": border_css,
            "meta": base_meta,
        }

    def _render(scale):
        ctx = _build_ctx(scale)
        ctx_json = json.dumps(ctx, ensure_ascii=False)
        return render_pdf("worksheet.html", ctx_json), ctx

    # 1) Try scale = 1.0
    pdf, ctx = _render(1.0)
    scale = 1.0
    if pdf_page_count(pdf) > 1:
        # Binary search smaller scale
        lo, hi = 0.45, 1.0
        best = None
        for _ in range(5):
            mid = (lo + hi) / 2
            pdf_try, ctx_try = _render(mid)
            if pdf_page_count(pdf_try) == 1:
                best = (pdf_try, ctx_try, mid)
                lo = mid
            else:
                hi = mid
        if best:
            pdf, ctx, scale = best
        else:
            pdf, ctx = _render(lo)
            scale = lo

    # 2) Answer key: use unscaled layout (compact, easy to read)
    ak_ctx = {
        "problems": problems_dicts,
        "problem_columns": split_into_columns(problems_dicts, layout_base["columns"]),
        "theme": dict(theme),
        "layout": dict(layout_base),
        "border_css": border_css,
        "meta": base_meta,
    }
    ak_json = json.dumps(ak_ctx, ensure_ascii=False)
    answer_pdf = render_pdf("answer_key.html", ak_json)

    return pdf, answer_pdf, ctx["layout"], scale


# ============================================================
# Header
# ============================================================
st.title("📝 Worksheet Factory")
st.caption("US Common Core–aligned K–5 worksheets · Auto-fits to exactly 1 page.")

st.markdown("##### ⚙️ Settings")

# ============================================================
# Row 1
# ============================================================
grades = generators.get_grades()
if "grade" not in st.session_state:
    st.session_state.grade = "2"

r1c1, r1c2, r1c3, r1c4, r1c5, r1c6 = st.columns([1.0, 1.9, 1.8, 1.3, 1.3, 1.0])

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
    n_problems = st.number_input("🔢 Problems", min_value=5, max_value=40, value=10, step=1, key="n_problems")

# ============================================================
# Row 2
# ============================================================
r2c1, r2c2, r2c3 = st.columns([2, 2, 2])

with r2c1:
    font_name = st.selectbox("🔤 Font", list(FONTS.keys()), key="font")

with r2c2:
    border_name = st.selectbox("🖼️ Border", list(BORDERS.keys()), key="border")

with r2c3:
    use_clipart = st.checkbox("🖼️ Use Clipart in Problems", value=False, key="use_clipart")

# ============================================================
# Variant
# ============================================================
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

with st.expander("🖼️ Clipart Library (GitHub) — upload & choose images for problems", expanded=False):
    if storage is None:
        st.warning(
            "⚠️ ยังไม่ได้ตั้งค่า GitHub secrets — ใส่ `GITHUB_TOKEN`, `GITHUB_REPO`, `GITHUB_BRANCH` "
            "ใน Streamlit Cloud → Settings → Secrets"
        )
    else:
        token, repo, branch = get_github_creds()
        cats = cached_categories(token, repo, branch)

        st.markdown("**Upload new clipart**")
        u1, u2 = st.columns([1.6, 2.4])
        with u1:
            if cats:
                cat_choice = st.selectbox("หมวดหมู่", cats + ["+ สร้างหมวดใหม่"], key="upload_cat_choice")
            else:
                cat_choice = "+ สร้างหมวดใหม่"
        with u2:
            if cat_choice == "+ สร้างหมวดใหม่" or not cats:
                new_cat = st.text_input("ชื่อหมวดใหม่", key="new_cat_name", placeholder="เช่น animals, school")
            else:
                new_cat = ""

        upload_category = new_cat.strip() if (cat_choice == "+ สร้างหมวดใหม่" or not cats) else cat_choice

        uploaded = st.file_uploader(
            "เลือกรูป (PNG, JPG, SVG, WEBP)",
            type=["png", "jpg", "jpeg", "svg", "webp"],
            accept_multiple_files=True,
            key="clipart_uploader",
        )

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
                st.success(f"อัปโหลดสำเร็จ {ok} ไฟล์" + (f" (ล้มเหลว {fail})" if fail else ""))
                cached_categories.clear()
                cached_images.clear()
                st.rerun()

        st.markdown("---")
        st.markdown(
            "**เลือกภาพที่จะใช้ในโจทย์** — ติ๊กใช้ภาพไหนก็ได้ ถ้าไม่ติ๊กเลยแต่เปิด 🖼️ Use Clipart "
            "= ใช้ทุกภาพในหมวดที่กำลังดู"
        )

        if cats:
            browse_cat = st.selectbox("ดูหมวดหมู่", cats, key="browse_cat")
            imgs = cached_images(token, repo, branch, browse_cat)

            if not imgs:
                st.info(f"หมวด '{browse_cat}' ยังไม่มีรูป")
            else:
                prev_picks = st.session_state.clipart_picks.get(browse_cat, [])
                cols = st.columns(5)
                picks = []

                for idx, im in enumerate(imgs):
                    with cols[idx % 5]:
                        try:
                            st.image(im["download_url"], use_container_width=True, caption=im["name"])
                        except Exception:
                            st.text(im["name"])
                        checked = st.checkbox(
                            "ใช้ภาพนี้",
                            value=(im["download_url"] in prev_picks),
                            key=f"pick_{browse_cat}_{im['name']}",
                        )
                        if checked:
                            picks.append(im["download_url"])

                st.session_state.clipart_picks[browse_cat] = picks

                all_picked = []
                for urls in st.session_state.clipart_picks.values():
                    all_picked.extend(urls)

                urls_to_use = all_picked if all_picked else [im["download_url"] for im in imgs]
                for u in urls_to_use:
                    uri = cached_data_uri(u)
                    if uri:
                        selected_clipart_uris.append(uri)

                st.caption(
                    f"จะใช้ภาพทั้งหมด {len(selected_clipart_uris)} รูปในโจทย์ "
                    "(ถ้าติ๊ก 🖼️ Use Clipart in Problems)"
                )
        else:
            st.info("ยังไม่มีหมวดหมู่ — อัปโหลดรูปแรกได้เลย")

# ============================================================
# Build layout
# ============================================================
preset = GRADE_PRESETS.get(grade, GRADE_PRESETS["K"])

if layout_name == "Auto (by Grade)":
    cols = preset["columns"]
    layout = {
        "columns": cols,
        "gap": preset["gap"],
        "row_gap": preset["row_gap"],
        "font_size": preset["font_size"],
        "work_space": preset["work_space"],
        "show_visual": True,
        "visual_align": "left",
        "max_svg_height": preset["max_svg_height"],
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
        "work_space": base["work_space"],
        "show_visual": True,
        "visual_align": base.get("visual_align", "left"),
        "max_svg_height": preset["max_svg_height"],
        "ak_columns": preset["ak_columns"],
    }

if cols == 1:
    img_size = preset["img_size"]
elif cols == 2:
    img_size = min(preset["img_size"], 26)
else:
    img_size = min(preset["img_size"], 18)

layout["img_size"] = img_size

theme = dict(THEMES[theme_name])
theme["font_family"] = FONTS[font_name]
theme["title_size"] = preset["title_size"]

border_css = BORDERS[border_name].format(primary=theme["primary"], accent=theme["accent_bg"])

# ============================================================
# Seed + Generate + Auto-fit
# ============================================================
seed_str = f"{grade}|{topic}|{style_name}|{st.session_state.variant}|{n_problems}"
seed = int(hashlib.md5(seed_str.encode()).hexdigest()[:8], 16)

base_meta = {
    "title": f"{topic} — {style_name}",
    "subtitle": f"Grade {grade} · US Common Core Math",
    "badge": f"Grade {grade}",
    "directions": generators.get_directions(topic),
    "show_student_info": True,
}

with st.spinner("Generating worksheet (auto-fitting to 1 page)…"):
    image_pool = selected_clipart_uris if (use_clipart and selected_clipart_uris) else None
    worksheet_pdf, answer_pdf, used_layout, scale_used = render_worksheet_auto_fit(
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
    )

# ============================================================
# Summary
# ============================================================
ws_pages = pdf_page_count(worksheet_pdf)
ak_pages = pdf_page_count(answer_pdf)

if scale_used >= 0.999:
    fit_status = "✅ Fits 1 page"
else:
    fit_status = f"⚙️ Auto-scaled to {scale_used*100:.0f}% to fit 1 page"

clipart_status = f"✅ {len(selected_clipart_uris)} imgs" if (use_clipart and selected_clipart_uris) else "—"

st.info(
    f"**{topic}** · Style: **{style_name}** · Grade **{grade}** · **{int(n_problems)}** problems · "
    f"{fit_status} · Font: **{font_name}** · Border: **{border_name}** · Clipart: {clipart_status}"
)

# ============================================================
# Preview ALL pages (tabs)
# ============================================================
tab1, tab2 = st.tabs([
    f"👁️ Worksheet — {ws_pages} page{'s' if ws_pages > 1 else ''}",
    f"🔑 Answer Key — {ak_pages} page{'s' if ak_pages > 1 else ''}",
])

with tab1:
    ws_pngs = all_pages_png(worksheet_pdf, dpi=110)
    for i, png in enumerate(ws_pngs, 1):
        st.image(png, caption=(f"Page {i}" if ws_pages > 1 else ""), use_container_width=True)

with tab2:
    ak_pngs = all_pages_png(answer_pdf, dpi=110)
    for i, png in enumerate(ak_pngs, 1):
        st.image(png, caption=(f"Page {i}" if ak_pages > 1 else ""), use_container_width=True)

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
        "📄 Worksheet PDF",
        data=worksheet_pdf,
        file_name=f"{base}_worksheet.pdf",
        mime="application/pdf",
        use_container_width=True,
    )
with col_d2:
    st.download_button(
        "🔑 Answer Key PDF",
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
    f"Worksheet: {len(worksheet_pdf)//1024} KB · "
    f"Answer key: {len(answer_pdf)//1024} KB · "
    f"Scale used: {scale_used:.2f}×"
)

st.markdown("---")
st.caption(
    "💡 **Auto-fit:** content is automatically scaled to fit exactly 1 page. "
    "Flex layout distributes problems evenly to fill the page. "
    "Click 🎲 **New Problems** for fresh questions."
)
