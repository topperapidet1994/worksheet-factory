"""
app.py — Worksheet Factory v12 (Full)
Page-by-page generation:
- Pick Pages (1-100) + Problems per Page (fixed)
- Every page has SAME title/header/directions/count, DIFFERENT problems & images
- Render each page as single page -> merge with PyMuPDF (no clipping/overlap)
- Answer key matches page count and numbering
- Preview ALL pages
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
# Config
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
    "Simple Line":  "border: 2.5px solid {primary}; padding: 12px;",
    "Double Line":  "border: 6px double {primary}; padding: 12px;",
    "Dashed":       "border: 2.5px dashed {primary}; padding: 12px;",
    "Dotted":       "border: 3px dotted {primary}; padding: 12px;",
    "Rounded":      "border: 2.5px solid {primary}; border-radius: 16px; padding: 14px;",
    "Thick + Thin": "border: 5px solid {primary}; outline: 1.5px solid {primary}; outline-offset: 4px; padding: 16px;",
    "Kids Frame":   "border: 4px solid {primary}; border-radius: 12px; padding: 14px; background: {accent};",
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

# Suggested problems per page default by grade
DEFAULT_PROBLEMS_PER_PAGE = {
    "Pre-K": 8,
    "K": 10,
    "1": 12,
    "2": 12,
    "3": 15,
    "4": 15,
    "5": 15,
}

env = Environment(loader=FileSystemLoader("templates"))


def blank_to_box(text):
    if not text:
        return ""
    return re.sub(r'_{3,}', '<span class="answer-box-inline"></span>', text)


env.filters["blank_to_box"] = blank_to_box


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
def render_single_pdf(template_name: str, ctx_json: str) -> bytes:
    ctx = json.loads(ctx_json)
    html = env.get_template(template_name).render(**ctx)
    return HTML(string=html, base_url=".").write_pdf()


@st.cache_data(show_spinner=False)
def pdf_to_pngs_cached(pdf_bytes_hash: str, pdf_bytes: bytes, dpi: int):
    doc = _pdfmod.open(stream=pdf_bytes, filetype="pdf")
    out = [doc[i].get_pixmap(dpi=dpi).tobytes("png") for i in range(doc.page_count)]
    doc.close()
    return out


def pdf_page_count(pdf_bytes: bytes) -> int:
    doc = _pdfmod.open(stream=pdf_bytes, filetype="pdf")
    c = doc.page_count
    doc.close()
    return c


def merge_pdfs(pdf_list, title, author, subject):
    out = _pdfmod.open()
    for b in pdf_list:
        src = _pdfmod.open(stream=b, filetype="pdf")
        out.insert_pdf(src)
        src.close()
    out.set_metadata({
        "title": title,
        "author": author,
        "subject": subject,
        "creator": "Worksheet Factory",
        "producer": "Worksheet Factory",
    })
    data = out.tobytes()
    out.close()
    return data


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
# Layout + fitting helpers
# ============================================================
def build_layout(layout_name, preset):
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
    return layout


def make_scale_ctx(problems_dicts, theme, layout_base, border_css, meta, scale, topic):
    has_visual = any(p.get("visual_html") or p.get("svg") for p in problems_dicts)
    n = len(problems_dicts)
    base_ws = 0
    if not has_visual:
        base_ws = 48 if n <= 12 else 22
    if topic == "Word Problems":
        base_ws = 64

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
        "meta": meta,
    }


def fit_single_page(problems_dicts, theme, layout_base, border_css, meta, topic,
                     min_scale=0.35, start_scale=1.0):
    """Find largest scale that renders on EXACTLY 1 page."""
    def _try(sc):
        ctx = make_scale_ctx(problems_dicts, theme, layout_base, border_css, meta, sc, topic)
        pdf = render_single_pdf("worksheet.html", json.dumps(ctx, ensure_ascii=False))
        return pdf, pdf_page_count(pdf)

    pdf0, pages0 = _try(start_scale)
    if pages0 == 1:
        return pdf0, start_scale

    lo, hi = min_scale, start_scale
    best_pdf, best_scale = pdf0, min_scale
    for _ in range(5):
        mid = (lo + hi) / 2
        pdf_try, pages_try = _try(mid)
        if pages_try == 1:
            best_pdf, best_scale = pdf_try, mid
            lo = mid
        else:
            hi = mid
    # final safety at min_scale
    if best_scale == min_scale and pages0 != 1:
        pdf_fallback, _ = _try(min_scale)
        return pdf_fallback, min_scale
    return best_pdf, best_scale


# ============================================================
# UI
# ============================================================
st.title("📝 Worksheet Factory")
st.caption("Multi-page worksheet sets · Same title/count on every page · Fresh problems & images per page")

st.markdown("##### ⚙️ Step 1 — Worksheet Settings")

grades = generators.get_grades()
if "grade" not in st.session_state:
    st.session_state.grade = "2"

r1c1, r1c2, r1c3, r1c4, r1c5 = st.columns([1.0, 2.0, 1.8, 1.3, 1.3])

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

r2c1, r2c2, r2c3 = st.columns([2, 2, 2])
with r2c1:
    font_name = st.selectbox("🔤 Font", list(FONTS.keys()), key="font")
with r2c2:
    border_name = st.selectbox("🖼️ Border", list(BORDERS.keys()), key="border")
with r2c3:
    use_clipart = st.checkbox("🖼️ Use Clipart in Problems", value=False, key="use_clipart")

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

# ============================================================
# Step 2 — Pages + Problems per page + Generate
# ============================================================
st.markdown("##### 📄 Step 2 — Pages & Generate")

default_ppp = DEFAULT_PROBLEMS_PER_PAGE.get(grade, 10)

pg_c1, pg_c2, pg_c3 = st.columns([1.2, 1.4, 2.0])

with pg_c1:
    num_pages = st.number_input(
        "📄 Pages (1–100)",
        min_value=1, max_value=100, value=3, step=1,
        key="num_pages",
        help="จำนวนหน้าของชุดใบงาน (ทุกหน้าจะมีหัวเรื่องและจำนวนข้อเท่ากัน)",
    )

with pg_c2:
    problems_per_page = st.number_input(
        "🔢 Problems / Page",
        min_value=3, max_value=30, value=default_ppp, step=1,
        key="problems_per_page",
        help="จำนวนข้อเท่ากันทุกหน้า (แต่ละหน้าเปลี่ยนโจทย์/ภาพใหม่)",
    )

with pg_c3:
    st.write("")
    st.write("")
    generate_btn = st.button(
        "✨ Generate Worksheet",
        type="primary",
        use_container_width=True,
        key="generate_btn",
    )

if "variant" not in st.session_state:
    st.session_state.variant = 1


def _bump_variant():
    st.session_state.variant = int(st.session_state.variant) + 1


v1, v2, v3 = st.columns([1.2, 1.2, 4])
with v1:
    st.button("🎲 New Set", on_click=_bump_variant, use_container_width=True)
with v2:
    st.number_input("Set #", min_value=1, max_value=9999, step=1, key="variant")
with v3:
    st.caption(
        f"Set **#{st.session_state.variant}** — click 🎲 then ✨ Generate for a fresh set of pages."
    )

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
            cat_choice = st.selectbox(
                "หมวดหมู่",
                (cats + ["+ สร้างหมวดใหม่"]) if cats else ["+ สร้างหมวดใหม่"],
                key="upload_cat_choice",
            )
        with u2:
            new_cat = st.text_input("ชื่อหมวดใหม่", key="new_cat_name", placeholder="เช่น animals") \
                if (cat_choice == "+ สร้างหมวดใหม่" or not cats) else ""
        upload_category = new_cat.strip() if (cat_choice == "+ สร้างหมวดใหม่" or not cats) else cat_choice

        uploaded = st.file_uploader(
            "เลือกรูป",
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
                        if st.checkbox("ใช้ภาพนี้",
                                       value=(im["download_url"] in prev_picks),
                                       key=f"pick_{browse_cat}_{im['name']}"):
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
# Build config
# ============================================================
preset = GRADE_PRESETS.get(grade, GRADE_PRESETS["K"])
layout = build_layout(layout_name, preset)

theme = dict(THEMES[theme_name])
theme["font_family"] = FONTS[font_name]
theme["title_size"] = preset["title_size"]

border_css = BORDERS[border_name].format(
    primary=theme["primary"], accent=theme["accent_bg"]
)

base_seed_str = f"{grade}|{topic}|{style_name}|{st.session_state.variant}"
base_seed = int(hashlib.md5(base_seed_str.encode()).hexdigest()[:8], 16)

common_meta = {
    "title": f"{topic} — {style_name}",
    "subtitle": f"Grade {grade} · US Common Core Math",
    "badge": f"Grade {grade}",
    "directions": generators.get_directions(topic),
    "show_student_info": True,
    "footer_text": (footer_text.strip() or "© Your Store · Personal & Classroom Use Only").replace('"', "'"),
}

# ============================================================
# Generate (page-by-page + merge)
# ============================================================
if generate_btn:
    total_pages = int(num_pages)
    ppp = int(problems_per_page)
    image_pool = selected_clipart_uris if (use_clipart and selected_clipart_uris) else None

    progress = st.progress(0, text="Generating pages…") if total_pages > 1 else None

    ws_pdfs = []
    ak_pdfs = []

    # Step 1: generate problems per page
    pages_problems = []
    for p_idx in range(total_pages):
        page_seed = int(hashlib.md5(f"{base_seed}|p{p_idx}".encode()).hexdigest()[:8], 16)
        probs = generators.generate(
            topic=topic,
            style=style_name,
            n=ppp,
            grade=grade,
            seed=page_seed,
            image_pool=image_pool,
        )
        pages_problems.append([p.__dict__ for p in probs])

    # Step 2: fit page 1 to find UNIFORM scale
    meta_p1 = dict(common_meta)
    meta_p1["page_num"] = 1
    meta_p1["total_pages"] = total_pages

    _, uniform_scale = fit_single_page(
        pages_problems[0], theme, layout, border_css, meta_p1, topic,
        min_scale=0.35, start_scale=1.0,
    )

    # Step 3: render every page at uniform scale (verify 1 page each)
    for p_idx in range(total_pages):
        probs_dicts = pages_problems[p_idx]
        meta_pg = dict(common_meta)
        meta_pg["page_num"] = p_idx + 1
        meta_pg["total_pages"] = total_pages

        ctx = make_scale_ctx(
            probs_dicts, theme, layout, border_css, meta_pg, uniform_scale, topic
        )
        pdf_pg = render_single_pdf("worksheet.html", json.dumps(ctx, ensure_ascii=False))

        # Safety: if a specific page still overflows (e.g. long word problems), fit that page
        if pdf_page_count(pdf_pg) > 1:
            pdf_pg, _ = fit_single_page(
                probs_dicts, theme, layout, border_css, meta_pg, topic,
                min_scale=0.30, start_scale=uniform_scale,
            )

        ws_pdfs.append(pdf_pg)

        # Answer key page (same page number/count, compact)
        ak_ctx = {
            "problems": probs_dicts,
            "theme": dict(theme),
            "layout": dict(layout),
            "border_css": border_css,
            "meta": meta_pg,
        }
        ak_pdf_pg = render_single_pdf("answer_key.html", json.dumps(ak_ctx, ensure_ascii=False))
        ak_pdfs.append(ak_pdf_pg)

        if progress is not None:
            progress.progress(
                int((p_idx + 1) / total_pages * 100),
                text=f"Rendering page {p_idx + 1} of {total_pages}…",
            )

    # Step 4: merge PDFs
    author_name = store_name.strip() or "Worksheet Factory"
    worksheet_pdf = merge_pdfs(
        ws_pdfs,
        title=f"{common_meta['title']} — Grade {grade}",
        author=author_name,
        subject=f"US Common Core Math Worksheet · Grade {grade} · {total_pages} pages",
    )
    answer_pdf = merge_pdfs(
        ak_pdfs,
        title=f"{common_meta['title']} — Answer Key — Grade {grade}",
        author=author_name,
        subject=f"Answer Key · Grade {grade} · {total_pages} pages",
    )

    if progress is not None:
        progress.empty()

    st.session_state.last_result = {
        "worksheet_pdf": worksheet_pdf,
        "answer_pdf": answer_pdf,
        "actual_pages": pdf_page_count(worksheet_pdf),
        "ak_pages": pdf_page_count(answer_pdf),
        "n_per_page": ppp,
        "total_problems": ppp * total_pages,
        "scale_used": uniform_scale,
        "settings": {
            "topic": topic,
            "style": style_name,
            "grade": grade,
            "num_pages": total_pages,
            "problems_per_page": ppp,
            "font": font_name,
            "border": border_name,
            "theme": theme_name,
            "variant": st.session_state.variant,
        },
    }

# ============================================================
# Preview ALL pages
# ============================================================
if "last_result" not in st.session_state:
    st.markdown("---")
    st.info(
        "👆 **ตั้งค่า → เลือก Pages (1–100) และ Problems / Page → กด ✨ Generate Worksheet**\n\n"
        "ทุกหน้าจะมีหัวเรื่อง/จำนวนข้อเท่ากัน แต่เปลี่ยนโจทย์และภาพใหม่ในแต่ละหน้า"
    )
else:
    res = st.session_state.last_result
    actual_pages = res["actual_pages"]
    ak_pages = res["ak_pages"]
    stt = res["settings"]

    st.markdown("---")
    st.markdown("##### 👁️ Step 3 — Preview (ALL Pages)")

    st.success(
        f"✅ **Generated {actual_pages} page{'s' if actual_pages > 1 else ''}** · "
        f"**{stt['problems_per_page']}** problems/page × {actual_pages} pages = "
        f"**{res['total_problems']}** total problems · "
        f"Uniform scale **{res['scale_used']*100:.0f}%** · "
        f"Grade **{stt['grade']}** · Topic **{stt['topic']}** · Style **{stt['style']}**"
    )

    tab1, tab2 = st.tabs([
        f"👁️ Worksheet — {actual_pages} page{'s' if actual_pages > 1 else ''}",
        f"🔑 Answer Key — {ak_pages} page{'s' if ak_pages > 1 else ''}",
    ])

    # Cache previews by PDF hash
    ws_hash = hashlib.md5(res["worksheet_pdf"]).hexdigest()
    ak_hash = hashlib.md5(res["answer_pdf"]).hexdigest()

    with tab1:
        if actual_pages == 1:
            pngs = pdf_to_pngs_cached(ws_hash, res["worksheet_pdf"], 110)
            st.image(pngs[0], use_container_width=True)
        else:
            dpi_preview = 60 if actual_pages > 24 else (75 if actual_pages > 9 else 90)
            pngs = pdf_to_pngs_cached(ws_hash, res["worksheet_pdf"], dpi_preview)
            cols_per_row = 3
            for i in range(0, len(pngs), cols_per_row):
                row_cols = st.columns(cols_per_row)
                for j, col in enumerate(row_cols):
                    if i + j < len(pngs):
                        with col:
                            st.image(
                                pngs[i + j],
                                caption=f"Page {i + j + 1} of {actual_pages}",
                                use_container_width=True,
                            )

    with tab2:
        if ak_pages == 1:
            pngs = pdf_to_pngs_cached(ak_hash, res["answer_pdf"], 110)
            st.image(pngs[0], use_container_width=True)
        else:
            dpi_preview = 60 if ak_pages > 24 else (75 if ak_pages > 9 else 90)
            pngs = pdf_to_pngs_cached(ak_hash, res["answer_pdf"], dpi_preview)
            cols_per_row = 3
            for i in range(0, len(pngs), cols_per_row):
                row_cols = st.columns(cols_per_row)
                for j, col in enumerate(row_cols):
                    if i + j < len(pngs):
                        with col:
                            st.image(
                                pngs[i + j],
                                caption=f"Page {i + j + 1} of {ak_pages}",
                                use_container_width=True,
                            )

    # Downloads
    st.subheader("⬇️ Downloads")
    safe_topic = stt["topic"].lower().replace(" ", "_").replace("&", "and").replace("(", "").replace(")", "")
    safe_style = stt["style"].lower().replace(" ", "_").replace("(", "").replace(")", "").replace("/", "")
    safe_grade = stt["grade"].lower().replace("-", "").replace(" ", "")
    base = f"{safe_topic}_{safe_style}_{safe_grade}_v{stt['variant']:02d}"

    col_d1, col_d2, col_d3 = st.columns(3)
    with col_d1:
        st.download_button(
            f"📄 Worksheet PDF ({actual_pages}p)",
            data=res["worksheet_pdf"],
            file_name=f"{base}_worksheet.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
    with col_d2:
        st.download_button(
            f"🔑 Answer Key ({ak_pages}p)",
            data=res["answer_pdf"],
            file_name=f"{base}_answer_key.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
    with col_d3:
        zip_buf = io.BytesIO()
        with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr(f"{base}_worksheet.pdf", res["worksheet_pdf"])
            zf.writestr(f"{base}_answer_key.pdf", res["answer_pdf"])
        st.download_button(
            "📦 Both (ZIP)",
            data=zip_buf.getvalue(),
            file_name=f"{base}_bundle.zip",
            mime="application/zip",
            use_container_width=True,
        )

    st.caption(
        f"Worksheet: {len(res['worksheet_pdf'])//1024} KB ({actual_pages} pages) · "
        f"Answer Key: {len(res['answer_pdf'])//1024} KB ({ak_pages} pages) · "
        f"Scale: {res['scale_used']:.2f}×"
    )
