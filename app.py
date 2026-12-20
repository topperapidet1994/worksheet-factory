"""
app.py — Worksheet Factory (v2)
- Top controls (no sidebar)
- Grade → Topic cascade (US Common Core)
- Font dropdown + Border dropdown before preview
- GitHub permanent image upload with categories
- Toggle math visuals + decorative clipart
"""
import io
import json
import hashlib
import zipfile

import streamlit as st
import requests
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML

try:
    import pymupdf
    _pdfmod = pymupdf
except ImportError:
    import fitz as _pdfmod

import generators
from github_storage import GitHubStorage, url_to_data_uri

st.set_page_config(page_title="📝 Worksheet Factory", page_icon="📝", layout="wide")

# ============================================================
# Config tables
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
    "Comic Neue (Playful)": "Comic Neue",
    "Fredoka (Bold Kids)": "Fredoka",
    "Nunito (Clean)": "Nunito",
    "Poppins (Modern)": "Poppins",
    "Quicksand (Soft)": "Quicksand",
    "Patrick Hand (Handwriting)": "Patrick Hand",
    "Schoolbell (Primary)": "Schoolbell",
    "Baloo 2 (Friendly)": "Baloo 2",
    "Arial (Plain)": "Arial",
    "Georgia (Serif)": "Georgia",
    "Courier New (Mono)": "Courier New",
}

BORDERS = {
    "None": "",
    "Simple Line": "border: 2.5px solid {primary}; padding: 14px;",
    "Double Line": "border: 6px double {primary}; padding: 14px;",
    "Dashed": "border: 2.5px dashed {primary}; padding: 14px;",
    "Dotted": "border: 3px dotted {primary}; padding: 14px;",
    "Rounded": "border: 2.5px solid {primary}; border-radius: 16px; padding: 16px;",
    "Thick + Thin": "border: 5px solid {primary}; outline: 1.5px solid {primary}; outline-offset: 4px; padding: 18px;",
    "Kids Frame": "border: 4px solid {primary}; border-radius: 12px; padding: 16px; background: {accent};",
}

LAYOUTS = {
    "2 Columns (Recommended)": {
        "columns": 2, "gap": 22, "row_gap": 16, "font_size": 12,
        "work_space": 0, "show_visual": True, "visual_align": "left",
        "max_svg_height": 90, "ak_columns": 3,
    },
    "3 Columns (Compact)": {
        "columns": 3, "gap": 18, "row_gap": 12, "font_size": 11,
        "work_space": 0, "show_visual": True, "visual_align": "left",
        "max_svg_height": 75, "ak_columns": 4,
    },
    "1 Column (Spacious)": {
        "columns": 1, "gap": 0, "row_gap": 26, "font_size": 13,
        "work_space": 20, "show_visual": True, "visual_align": "center",
        "max_svg_height": 120, "ak_columns": 2,
    },
}

env = Environment(loader=FileSystemLoader("templates"))

# ============================================================
# GitHub credentials (from Streamlit secrets)
# ============================================================
def get_github_creds():
    try:
        token = st.secrets.get("GITHUB_TOKEN", "")
        repo = st.secrets.get("GITHUB_REPO", "")
        branch = st.secrets.get("GITHUB_BRANCH", "main")
        return token, repo, branch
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
    s = GitHubStorage(token, repo, branch)
    return s.list_categories()


@st.cache_data(show_spinner=False, ttl=300)
def cached_images(token: str, repo: str, branch: str, category: str):
    s = GitHubStorage(token, repo, branch)
    return s.list_images(category)


@st.cache_data(show_spinner=False, ttl=600)
def cached_data_uri(url: str):
    return url_to_data_uri(url)


# ============================================================
# Header
# ============================================================
st.title("📝 Worksheet Factory")
st.caption("Generate US Common Core–aligned K–5 worksheets + answer keys. Built for TPT sellers.")

# ============================================================
# Controls on top (no sidebar)
# ============================================================
st.markdown("##### ⚙️ Settings")

# --- Grade & Topic (cascade) ---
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
    grade = st.selectbox(
        "🎓 Grade",
        grades,
        index=grades.index(st.session_state.grade),
        key="grade",
        on_change=_on_grade_change,
    )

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
    n_problems = st.number_input("🔢 Problems", min_value=5, max_value=40, value=20, step=1, key="n_problems")

# --- Font + Border ---
r2c1, r2c2, r2c3, r2c4 = st.columns([2, 2, 1.2, 1.2])

with r2c1:
    font_name = st.selectbox("🔤 Font", list(FONTS.keys()), key="font")

with r2c2:
    border_name = st.selectbox("🖼️ Border", list(BORDERS.keys()), key="border")

with r2c3:
    use_math_visuals = st.checkbox("📊 Math Visuals", value=True, key="use_math_visuals")

with r2c4:
    use_clipart = st.checkbox("🎨 Clipart", value=False, key="use_clipart")

# --- Variant controls ---
st.session_state.setdefault("variant", 1)


def _bump_variant():
    st.session_state.variant = st.session_state.variant + 1


v1, v2, v3 = st.columns([1.2, 1.2, 4])
with v1:
    st.button("🎲 New Problems", on_click=_bump_variant, use_container_width=True)
with v2:
    st.number_input("Variant #", min_value=1, max_value=9999, step=1, key="variant")
with v3:
    st.caption(f"Variant **#{st.session_state.variant}** — changing Theme/Font/Border keeps same questions.")

# ============================================================
# Clipart Library (GitHub) — expander
# ============================================================
selected_clipart_uris = []
storage = get_storage()

with st.expander("🖼️ Clipart Library (GitHub) — upload & manage", expanded=False):
    if storage is None:
        st.warning(
            "⚠️ ยังไม่ได้ตั้งค่า GitHub credentials — ไปที่ Streamlit Cloud → Settings → Secrets "
            "แล้วใส่ `GITHUB_TOKEN`, `GITHUB_REPO`, `GITHUB_BRANCH`"
        )
    else:
        token, repo, branch = get_github_creds()
        cats = cached_categories(token, repo, branch)

        st.markdown("**Upload new clipart**")
        u1, u2 = st.columns([1.5, 2.5])
        with u1:
            if cats:
                cat_options = cats + ["+ สร้างหมวดใหม่"]
                cat_choice = st.selectbox("หมวดหมู่", cat_options, key="upload_cat_choice")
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

        # --- Browse & select ---
        st.markdown("---")
        st.markdown("**Browse & select clipart to use**")
        if not cats:
            st.info("ยังไม่มีหมวดหมู่ — อัปโหลดรูปแรกได้เลย")
        else:
            browse_cat = st.selectbox("เลือกหมวดหมู่", cats, key="browse_cat")
            imgs = cached_images(token, repo, branch, browse_cat)
            if not imgs:
                st.info(f"หมวด '{browse_cat}' ยังไม่มีรูป")
            else:
                st.caption(f"พบ {len(imgs)} รูป — ติ๊กเลือกรูปที่จะใช้ (ถ้าไม่ติ๊กและเปิด Clipart = สุ่มทั้งหมด)")
                cols = st.columns(5)
                selected_files = []
                for idx, im in enumerate(imgs):
                    with cols[idx % 5]:
                        try:
                            st.image(im["download_url"], use_container_width=True, caption=im["name"])
                        except Exception:
                            st.text(im["name"])
                        if st.checkbox("ใช้", key=f"pick_{browse_cat}_{im['name']}"):
                            selected_files.append(im)

                if selected_files:
                    for im in selected_files:
                        uri = cached_data_uri(im["download_url"])
                        if uri:
                            selected_clipart_uris.append(uri)
                else:
                    # ถ้าไม่ได้ติ๊ก แต่เปิด Clipart → สุ่มจากทุกไฟล์
                    for im in imgs:
                        uri = cached_data_uri(im["download_url"])
                        if uri:
                            selected_clipart_uris.append(uri)

# ============================================================
# Seed
# ============================================================
seed_str = f"{grade}|{topic}|{st.session_state.variant}|{n_problems}"
seed = int(hashlib.md5(seed_str.encode()).hexdigest()[:8], 16)

# ============================================================
# Generate + Render
# ============================================================
with st.spinner("Generating worksheet…"):
    image_pool = selected_clipart_uris if use_clipart else None
    problems = generators.generate(
        topic=topic,
        n=int(n_problems),
        grade=grade,
        use_visual=use_math_visuals,
        seed=seed,
        image_pool=image_pool,
    )

    theme = dict(THEMES[theme_name])
    theme["font_family"] = FONTS[font_name]
    layout = LAYOUTS[layout_name]

    border_css = BORDERS[border_name].format(
        primary=theme["primary"],
        accent=theme["accent_bg"],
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
            "footer_left": "© Your Store · Personal & Classroom Use Only",
            "footer_right": "worksheet-factory.streamlit.app",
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

st.info(
    f"**{topic}** · Grade **{grade}** · **{len(problems)}** problems · {pages_txt} · "
    f"Font: **{font_name}** · Border: **{border_name}** · "
    f"Clipart: {'✅' if use_clipart and selected_clipart_uris else '—'}"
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
    safe_topic = topic.lower().replace(" ", "_").replace("&", "and")
    safe_grade = grade.lower().replace(" ", "")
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
    "💡 Same settings + variant = same worksheet. "
    "Click 🎲 **New Problems** or change **Variant #** for new questions. "
    "Theme / Font / Border changes keep the same problems."
)
