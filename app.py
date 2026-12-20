"""
app.py — Worksheet Factory v4 (Full)
- 8.5 x 11 in (US Letter), no footer below frame
- Top controls (no sidebar): Grade -> Topic cascade, Theme, Layout, Font, Border
- Age-appropriate typography (Pre-K to Grade 5, US Common Core)
- GitHub permanent clipart upload with custom categories
- Clipart integrated inside Counting / Comparing / Patterns / Addition / Subtraction
- Answer key shows visual answers (SVG/images)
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
# GRADE PRESETS (age-appropriate typography & spacing)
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
    "Auto (by Grade)":       {},
    "2 Columns (Recommended)": {"columns": 2, "gap": 20, "row_gap": 12, "work_space": 0, "visual_align": "left"},
    "3 Columns (Compact)":     {"columns": 3, "gap": 16, "row_gap": 10, "work_space": 0, "visual_align": "left"},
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
# Cached helpers
# ============================================================
@st.cache_data(show_spinner=False)
def render_pdf(template_name: str, ctx_json: str) -> bytes:
    ctx = json.loads(ctx_json)
    html = env.get_template(template_name).render(**ctx)
    return HTML(string=html, base_url=".").write_pdf()


def first_page_png(pdf_bytes: bytes, dpi: int = 110) -> bytes:
    doc = _pdfmod.open(stream=pdf_bytes, filetype="pdf")
    pix = doc[0].get_pixmap(dpi=dpi)
    return pix.tobytes("png")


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
    """Download + resize clipart -> compact PNG/SVG data URI (crisp & small PDF)"""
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
# Header
# ============================================================
st.title("📝 Worksheet Factory")
st.caption("US Common Core–aligned K–5 worksheets + answer keys. Built for TPT sellers.")

st.markdown("##### ⚙️ Settings")

# ============================================================
# Row 1: Grade & Topic cascade + Theme + Layout + Problems
# ============================================================
grades = generators.get_grades()
if "grade" not in st.session_state:
    st.session_state.grade = "2"


def _on_grade_change():
    g = st.session_state.grade
    topics = generators.get_topics(g)
    if st.session_state.get("topic") not in topics:
        st.session_state.topic = topics[0]


r1c1, r1c2, r1c3, r1c4, r1c5 = st.columns([1.1, 2.4, 1.6, 1.8, 1.2])

with r1c1:
    grade = st.selectbox("🎓 Grade", grades, key="grade", on_change=_on_grade_change)

topics_available = generators.get_topics(grade)
if "topic" not in st.session_state or st.session_state.topic not in topics_available:
    st.session_state.topic = topics_available[0]

with r1c2:
    topic = st.selectbox("📚 Topic", topics_available, key="topic")

with r1c3:
    theme_name = st.selectbox("🎨 Theme", list(THEMES.keys()), key="theme")

with r1c4:
    layout_name = st.selectbox("📐 Layout", list(LAYOUTS.keys()), key="layout")

with r1c5:
    n_problems = st.number_input("🔢 Problems", min_value=5, max_value=30, value=10, step=1, key="n_problems")

# ============================================================
# Row 2: Font + Border + Visuals
# ============================================================
r2c1, r2c2, r2c3, r2c4 = st.columns([2, 2, 1.3, 1.5])

with r2c1:
    font_name = st.selectbox("🔤 Font", list(FONTS.keys()), key="font")

with r2c2:
    border_name = st.selectbox("🖼️ Border", list(BORDERS.keys()), key="border")

with r2c3:
    use_math_visuals = st.checkbox("📊 Math Visuals", value=True, key="use_math_visuals")

with r2c4:
    use_clipart = st.checkbox("🖼️ Use Clipart in Problems", value=False, key="use_clipart")

# ============================================================
# Variant controls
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
    st.caption(f"Variant **#{st.session_state.variant}** — Theme / Font / Border changes keep same questions.")

# ============================================================
# Clipart Library (GitHub permanent storage)
# ============================================================
selected_clipart_uris = []
storage = get_storage()

if "clipart_picks" not in st.session_state:
    st.session_state.clipart_picks = {}  # {category: [download_urls]}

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
            "**เลือกภาพที่จะใช้ในโจทย์** (ติ๊กใช้ภาพไหนก็ได้ ถ้าไม่ติ๊กเลยแต่เปิด 🖼️ Use Clipart in Problems "
            "= ใช้ทุกภาพในหมวดที่กำลังดู)"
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

                # Aggregate picks across categories; if none, use all in current category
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
# Build layout from Grade Preset + Layout selection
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

# Cap image size based on column count so visuals never wrap awkwardly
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
# Seed + Generate Problems
# ============================================================
seed_str = f"{grade}|{topic}|{st.session_state.variant}|{n_problems}"
seed = int(hashlib.md5(seed_str.encode()).hexdigest()[:8], 16)

with st.spinner("Generating worksheet…"):
    image_pool = selected_clipart_uris if (use_clipart and selected_clipart_uris) else None

    problems = generators.generate(
        topic=topic,
        n=int(n_problems),
        grade=grade,
        use_visual=use_math_visuals,
        seed=seed,
        image_pool=image_pool,
    )

    ctx = {
        "problems": [p.__dict__ for p in problems],
        "theme": theme,
        "layout": layout,
        "border_css": border_css,
        "meta": {
            "title": topic,
            "subtitle": f"Grade {grade} · US Common Core Math",
            "badge": f"Grade {grade}",
            "directions": generators.get_directions(topic),
            "show_student_info": True,
        },
    }

    ctx_json = json.dumps(ctx, ensure_ascii=False)
    worksheet_pdf = render_pdf("worksheet.html", ctx_json)
    answer_pdf = render_pdf("answer_key.html", ctx_json)

# ============================================================
# Summary
# ============================================================
try:
    n_pages = pdf_page_count(worksheet_pdf)
    pages_txt = f"**{n_pages}** page(s)"
except Exception:
    pages_txt = "?"

clipart_status = f"✅ {len(selected_clipart_uris)} imgs" if (use_clipart and selected_clipart_uris) else "—"

st.info(
    f"**{topic}** · Grade **{grade}** · **{len(problems)}** problems · {pages_txt} · "
    f"Font: **{font_name}** · Border: **{border_name}** · Clipart: {clipart_status}"
)

# ============================================================
# Preview + Downloads
# ============================================================
left, right = st.columns([2.2, 1])

with left:
    st.subheader("👁️ Preview (Page 1)")
    try:
        preview_png = first_page_png(worksheet_pdf, dpi=110)
        st.image(preview_png, use_container_width=True)
    except Exception as e:
        st.warning(f"Preview unavailable: {e}")

with right:
    st.subheader("⬇️ Downloads")

    safe_topic = (
        topic.lower()
        .replace(" ", "_")
        .replace("&", "and")
        .replace("(", "")
        .replace(")", "")
    )
    safe_grade = grade.lower().replace("-", "").replace(" ", "")
    base = f"{safe_topic}_{safe_grade}_v{st.session_state.variant:02d}"

    st.download_button(
        "📄 Worksheet PDF",
        data=worksheet_pdf,
        file_name=f"{base}_worksheet.pdf",
        mime="application/pdf",
        use_container_width=True,
    )

    st.download_button(
        "🔑 Answer Key PDF",
        data=answer_pdf,
        file_name=f"{base}_answer_key.pdf",
        mime="application/pdf",
        use_container_width=True,
    )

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
        f"Answer key: {len(answer_pdf)//1024} KB"
    )

st.markdown("---")
st.caption(
    "💡 Same settings + variant = same worksheet. Click 🎲 **New Problems** or change **Variant #** for new questions. "
    "Theme / Font / Border changes keep the same questions."
)
