"""
app.py — Worksheet Factory v13 (Full)
- Real-time Review (1-page preview) with sliders: Font Scale, Image Scale, Title, Border
- Generate N pages (1-100) — same header/count, fresh problems/images per page
- Answer Key = same layout with red overlay answers
- Fixed overlap: table layout + per-page fit + auto-reduce if needed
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

DEFAULT_PROBLEMS_PER_PAGE = {
    "Pre-K": 8, "K": 10, "1": 12, "2": 12, "3": 15, "4": 15, "5": 15,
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
# Cached render
# ============================================================
@st.cache_data(show_spinner=False)
def render_single_pdf(template_name: str, ctx_json: str) -> bytes:
    ctx = json.loads(ctx_json)
    html = env.get_template(template_name).render(**ctx)
    return HTML(string=html, base_url=".").write_pdf()


@st.cache_data(show_spinner=False)
def pdf_to_pngs_cached(pdf_hash: str, pdf_bytes: bytes, dpi: int):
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
        "title": title, "author": author, "subject": subject,
        "creator": "Worksheet Factory", "producer": "Worksheet Factory",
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
# Layout / context helpers
# ============================================================
def build_layout(layout_name, preset, font_scale=1.0, img_scale=1.0):
    if layout_name == "Auto (by Grade)":
        cols = preset["columns"]
        layout = {
            "columns": cols, "gap": preset["gap"], "row_gap": preset["row_gap"],
            "font_size": preset["font_size"], "show_visual": True,
            "visual_align": "left", "ak_columns": preset["ak_columns"],
        }
    else:
        base = LAYOUTS[layout_name]
        cols = base["columns"]
        layout = {
            "columns": cols, "gap": base["gap"], "row_gap": base["row_gap"],
            "font_size": preset["font_size"], "show_visual": True,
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
    layout["font_size"] = round(layout["font_size"] * font_scale, 2)
    layout["img_size"] = max(12, int(round(layout["img_size"] * img_scale)))
    return layout


def split_cols_balanced(items, n_cols):
    if n_cols <= 1:
        return [items]
    n = len(items)
    base = n // n_cols
    extra = n % n_cols
    out, idx = [], 0
    for c in range(n_cols):
        size = base + (1 if c < extra else 0)
        out.append(items[idx:idx + size])
        idx += size
    return out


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
    layout["row_gap"] = max(4, int(round(layout_base["row_gap"] * scale)))
    layout["work_space"] = int(round(base_ws * scale))
    layout["show_visual"] = True

    th = dict(theme)
    th["title_size"] = round(theme["title_size"] * scale, 1)

    cols = split_cols_balanced(problems_dicts, layout["columns"])

    return {
        "problems": problems_dicts,
        "problem_columns": cols,
        "theme": th,
        "layout": layout,
        "border_css": border_css,
        "meta": meta,
    }


def prepare_ak_problems(problems_dicts):
    """Prepare answer key versions with answers injected (red)."""
    out = []
    for p in problems_dicts:
        p = dict(p)
        ans = str(p.get("answer", ""))
        q = p.get("question", "")
        if "___" in q:
            q = re.sub(r'_{3,}', f'<span class="answer-box-inline ak">{ans}</span>', q)
        p["question_ak"] = q

        vh = p.get("visual_html", "")
        if vh:
            vh = re.sub(
                r'<(div|span)\s+class="answer-box([^"]*)"([^>]*)?\s*>\s*</\1>',
                lambda m: f'<{m.group(1)} class="answer-box{m.group(2)} ak"{m.group(3) or ""}>{ans}</{m.group(1)}>',
                vh,
            )
        p["visual_html_ak"] = vh
        out.append(p)
    return out


def make_ak_ctx(problems_dicts, theme, layout_base, border_css, meta, scale, topic):
    ak_probs = prepare_ak_problems(problems_dicts)
    has_visual = any(p.get("visual_html_ak") or p.get("visual_html") or p.get("svg") for p in ak_probs)
    n = len(ak_probs)
    base_ws = 0
    if not has_visual:
        base_ws = 48 if n <= 12 else 22
    if topic == "Word Problems":
        base_ws = 64

    layout = dict(layout_base)
    layout["font_size"] = round(layout_base["font_size"] * scale, 2)
    layout["img_size"] = max(10, int(round(layout_base["img_size"] * scale)))
    layout["row_gap"] = max(4, int(round(layout_base["row_gap"] * scale)))
    layout["work_space"] = int(round(base_ws * scale))
    layout["show_visual"] = True

    th = dict(theme)
    th["title_size"] = round(theme["title_size"] * scale, 1)

    cols = split_cols_balanced(ak_probs, layout["columns"])
    return {
        "problems": ak_probs,
        "problem_columns": cols,
        "theme": th,
        "layout": layout,
        "border_css": border_css,
        "meta": meta,
    }


def fit_page_guaranteed(problems_dicts, theme, layout_base, border_css, meta, topic,
                         scales=None):
    """Find best scale for 1 page. Returns (pdf, scale) or (None, None)."""
    if scales is None:
        scales = [1.0, 0.9, 0.85, 0.8, 0.75, 0.7, 0.65, 0.6, 0.55, 0.5, 0.45, 0.4, 0.35]
    for sc in scales:
        ctx = make_scale_ctx(problems_dicts, theme, layout_base, border_css, meta, sc, topic)
        pdf = render_single_pdf("worksheet.html", json.dumps(ctx, ensure_ascii=False))
        if pdf_page_count(pdf) == 1:
            return pdf, sc
    return None, None


def fit_ak_guaranteed(problems_dicts, theme, layout_base, border_css, meta, topic,
                       scales=None):
    if scales is None:
        scales = [1.0, 0.9, 0.85, 0.8, 0.75, 0.7, 0.65, 0.6, 0.55, 0.5, 0.45, 0.4, 0.35]
    for sc in scales:
        ctx = make_ak_ctx(problems_dicts, theme, layout_base, border_css, meta, sc, topic)
        pdf = render_single_pdf("answer_key.html", json.dumps(ctx, ensure_ascii=False))
        if pdf_page_count(pdf) == 1:
            return pdf, sc
    return None, None


# ============================================================
# UI — Header
# ============================================================
st.title("📝 Worksheet Factory")
st.caption("1) Preview & fine-tune → 2) Generate N pages → 3) Answer key with red overlay")

# ============================================================
# Step 1 — Base settings
# ============================================================
st.markdown("##### ⚙️ Step 1 — Content & Style")

grades = generators.get_grades()
if "grade" not in st.session_state:
    st.session_state.grade = "2"

r1c1, r1c2, r1c3, r1c4, r1c5 = st.columns([1.0, 2.0, 1.7, 1.3, 1.3])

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
        f"Set **#{st.session_state.variant}** — click 🎲 then ✨ Generate for fresh problems."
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
            "เลือกรูป", type=["png", "jpg", "jpeg", "svg", "webp"],
            accept_multiple_files=True, key="clipart_uploader",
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
# Step 2 — Real-time Review (fine-tune + preview 1 page)
# ============================================================
st.markdown("##### 🎨 Step 2 — Fine-tune & Preview (real-time)")

ft_c1, ft_c2, ft_c3, ft_c4 = st.columns([1.2, 1.2, 2.0, 1.2])

with ft_c1:
    font_scale = st.slider(
        "🔤 Font Size ×", min_value=0.7, max_value=1.4, value=1.0, step=0.05,
        key="font_scale",
        help="Multiplier for all font sizes (1.0 = default)",
    )

with ft_c2:
    img_scale = st.slider(
        "🖼️ Image Size ×", min_value=0.7, max_value=1.5, value=1.0, step=0.05,
        key="img_scale",
        help="Multiplier for image sizes (1.0 = default)",
    )

with ft_c3:
    title_override = st.text_input(
        "✏️ Title (override)",
        value="",
        placeholder="Leave blank = auto (Topic — Style)",
        key="title_override",
    )

with ft_c4:
    preview_problems = st.number_input(
        "🔢 Preview Problems", min_value=3, max_value=30,
        value=DEFAULT_PROBLEMS_PER_PAGE.get(grade, 10), step=1,
        key="preview_problems",
        help="Problems per page — applies to preview AND batch generate",
    )

# Build base settings for preview
preset = GRADE_PRESETS.get(grade, GRADE_PRESETS["K"])
layout = build_layout(layout_name, preset, font_scale=font_scale, img_scale=img_scale)

theme = dict(THEMES[theme_name])
theme["font_family"] = FONTS[font_name]
theme["title_size"] = preset["title_size"]

border_css = BORDERS[border_name].format(
    primary=theme["primary"], accent=theme["accent_bg"]
)

base_seed_str = f"{grade}|{topic}|{style_name}|{st.session_state.variant}"
base_seed = int(hashlib.md5(base_seed_str.encode()).hexdigest()[:8], 16)

title_final = title_override.strip() or f"{topic} — {style_name}"

common_meta_preview = {
    "title": title_final,
    "subtitle": f"Grade {grade} · US Common Core Math",
    "badge": f"Grade {grade}",
    "directions": generators.get_directions(topic),
    "show_student_info": True,
    "footer_text": (footer_text.strip() or "© Your Store · Personal & Classroom Use Only").replace('"', "'"),
}

# Render page 1 preview (worksheet + answer key) live
preview_sig_dict = {
    "grade": grade, "topic": topic, "style": style_name, "theme": theme_name,
    "font": font_name, "border": border_name, "layout": layout_name,
    "variant": st.session_state.variant,
    "font_scale": font_scale, "img_scale": img_scale,
    "title": title_final, "footer": footer_text,
    "n": int(preview_problems),
    "use_clipart": use_clipart, "clipart_count": len(selected_clipart_uris),
}
preview_sig = hashlib.md5(json.dumps(preview_sig_dict, sort_keys=True).encode()).hexdigest()

PREVIEW_SEED = int(hashlib.md5(f"{base_seed}|p0".encode()).hexdigest()[:8], 16)
image_pool = selected_clipart_uris if (use_clipart and selected_clipart_uris) else None

preview_probs = generators.generate(
    topic=topic, style=style_name, n=int(preview_problems), grade=grade,
    seed=PREVIEW_SEED, image_pool=image_pool,
)
preview_probs_dicts = [p.__dict__ for p in preview_probs]

meta_p1 = dict(common_meta_preview)
meta_p1["page_num"] = 1
meta_p1["total_pages"] = 1

with st.spinner("Rendering preview…"):
    ws_preview_pdf, ws_scale = fit_page_guaranteed(
        preview_probs_dicts, theme, layout, border_css, meta_p1, topic,
    )
    ak_preview_pdf, ak_scale = fit_ak_guaranteed(
        preview_probs_dicts, theme, layout, border_css, meta_p1, topic,
    )

if ws_preview_pdf is None:
    st.error(
        f"❌ Cannot fit {preview_problems} problems on 1 page even at 35% scale.\n\n"
        f"**Try:** reduce Preview Problems, or set Layout = 3 Columns, or Grade = Pre-K/K uses bigger sizes."
    )
else:
    preview_ws_hash = hashlib.md5(ws_preview_pdf).hexdigest()
    preview_ak_hash = hashlib.md5(ak_preview_pdf).hexdigest() if ak_preview_pdf else "n/a"

    pv_tab1, pv_tab2 = st.tabs([
        "👁️ Preview — Worksheet (Page 1)",
        "✍️ Preview — Answer Key (Page 1)",
    ])

    with pv_tab1:
        pngs = pdf_to_pngs_cached(preview_ws_hash, ws_preview_pdf, 110)
        st.image(pngs[0], use_container_width=True)
        st.caption(f"Auto-fit scale: **{ws_scale*100:.0f}%** · "
                   f"Font: {layout['font_size']}pt · Image: {layout['img_size']}px · "
                   f"Columns: {layout['columns']}")

    with pv_tab2:
        if ak_preview_pdf:
            pngs_ak = pdf_to_pngs_cached(preview_ak_hash, ak_preview_pdf, 110)
            st.image(pngs_ak[0], use_container_width=True)
            st.caption(f"Answer key overlay — answers shown in **red** · same layout as worksheet")
        else:
            st.warning("Answer key cannot fit at 35% — will auto-reduce problems during batch")

# ============================================================
# Step 3 — Batch Generate
# ============================================================
st.markdown("##### 📄 Step 3 — Generate Batch")

bg_c1, bg_c2, bg_c3 = st.columns([1.2, 1.8, 2.0])

with bg_c1:
    num_pages = st.number_input(
        "📄 Number of Pages (1–100)",
        min_value=1, max_value=100, value=3, step=1,
        key="num_pages",
    )

with bg_c2:
    ppp = st.number_input(
        "🔢 Problems / Page",
        min_value=3, max_value=30,
        value=int(preview_problems), step=1,
        key="problems_per_page",
        help="Same count on every page — set to match Preview Problems above",
    )

with bg_c3:
    st.write("")
    st.write("")
    generate_btn = st.button(
        "✨ Generate All Pages",
        type="primary",
        use_container_width=True,
        disabled=(ws_preview_pdf is None),
        key="generate_btn",
    )

# ============================================================
# Generate — batch with per-page guarantee
# ============================================================
if generate_btn and ws_preview_pdf is not None:
    total_pages = int(num_pages)
    pp = int(ppp)

    st.markdown("---")
    st.markdown(f"##### 🏭 Generating {total_pages} pages × {pp} problems each…")

    progress = st.progress(0, text="Starting…")

    # Try to generate with pp; if any page fails to fit, reduce pp and retry
    max_attempts = 4
    final_pp = pp
    pages_problems_final = None
    uniform_scale_ws = None

    for attempt in range(max_attempts):
        progress.progress(5, text=f"Attempt {attempt+1}: generating {total_pages} pages with {final_pp} problems each…")

        pages_problems = []
        for p_idx in range(total_pages):
            page_seed = int(hashlib.md5(f"{base_seed}|p{p_idx}".encode()).hexdigest()[:8], 16)
            probs = generators.generate(
                topic=topic, style=style_name, n=final_pp, grade=grade,
                seed=page_seed, image_pool=image_pool,
            )
            pages_problems.append([p.__dict__ for p in probs])

        # Find uniform scale that fits ALL pages
        best_scale = None
        all_fit = True
        for p_idx, probs_dicts in enumerate(pages_problems):
            progress.progress(
                10 + int((p_idx + 1) / total_pages * 30),
                text=f"Checking page {p_idx+1}/{total_pages}…",
            )
            meta_pg = dict(common_meta_preview)
            meta_pg["page_num"] = p_idx + 1
            meta_pg["total_pages"] = total_pages
            _, sc = fit_page_guaranteed(
                probs_dicts, theme, layout, border_css, meta_pg, topic,
            )
            if sc is None:
                all_fit = False
                break
            if best_scale is None or sc < best_scale:
                best_scale = sc

        if all_fit:
            pages_problems_final = pages_problems
            uniform_scale_ws = best_scale
            break

        final_pp -= 1
        if final_pp < 3:
            break

    if pages_problems_final is None:
        st.error(
            f"❌ Cannot fit {pp} problems on 1 page for {total_pages} pages even after reducing.\n\n"
            f"**Try:** reduce Problems/Page, or use 1 Column layout, or 3 Columns layout."
        )
    else:
        if final_pp < pp:
            st.warning(
                f"⚠️ **Auto-reduced** Problems/Page from **{pp}** → **{final_pp}** "
                f"to fit all {total_pages} pages at uniform scale **{uniform_scale_ws*100:.0f}%**"
            )

        # Render all pages at uniform scale
        ws_pdfs = []
        ak_pdfs = []
        author_name = store_name.strip() or "Worksheet Factory"

        for p_idx in range(total_pages):
            probs_dicts = pages_problems_final[p_idx]
            meta_pg = dict(common_meta_preview)
            meta_pg["page_num"] = p_idx + 1
            meta_pg["total_pages"] = total_pages

            progress.progress(
                40 + int((p_idx + 1) / total_pages * 55),
                text=f"Rendering page {p_idx+1}/{total_pages}…",
            )

            ws_ctx = make_scale_ctx(
                probs_dicts, theme, layout, border_css, meta_pg, uniform_scale_ws, topic,
            )
            ws_pdf_pg = render_single_pdf("worksheet.html", json.dumps(ws_ctx, ensure_ascii=False))
            # Safety net: if this page somehow overflowed at uniform_scale, fit it
            if pdf_page_count(ws_pdf_pg) > 1:
                ws_pdf_pg, _ = fit_page_guaranteed(
                    probs_dicts, theme, layout, border_css, meta_pg, topic,
                )
                if ws_pdf_pg is None:
                    st.error(f"❌ Page {p_idx+1} failed to fit — stopping.")
                    st.stop()
            ws_pdfs.append(ws_pdf_pg)

            ak_ctx = make_ak_ctx(
                probs_dicts, theme, layout, border_css, meta_pg, uniform_scale_ws, topic,
            )
            ak_pdf_pg = render_single_pdf("answer_key.html", json.dumps(ak_ctx, ensure_ascii=False))
            if pdf_page_count(ak_pdf_pg) > 1:
                ak_pdf_pg, _ = fit_ak_guaranteed(
                    probs_dicts, theme, layout, border_css, meta_pg, topic,
                )
                if ak_pdf_pg is None:
                    ak_pdf_pg = ws_pdf_pg  # fallback
            ak_pdfs.append(ak_pdf_pg)

        progress.progress(96, text="Merging PDFs…")

        worksheet_pdf = merge_pdfs(
            ws_pdfs,
            title=f"{title_final} — Grade {grade}",
            author=author_name,
            subject=f"US Common Core Math · Grade {grade} · {total_pages} pages",
        )
        answer_pdf = merge_pdfs(
            ak_pdfs,
            title=f"{title_final} — Answer Key — Grade {grade}",
            author=author_name,
            subject=f"Answer Key · Grade {grade} · {total_pages} pages",
        )

        progress.progress(100, text="Done!")

        st.session_state.last_result = {
            "worksheet_pdf": worksheet_pdf,
            "answer_pdf": answer_pdf,
            "actual_pages": pdf_page_count(worksheet_pdf),
            "ak_pages": pdf_page_count(answer_pdf),
            "n_per_page": final_pp,
            "total_problems": final_pp * total_pages,
            "scale_used": uniform_scale_ws,
            "settings": {
                "topic": topic, "style": style_name, "grade": grade,
                "num_pages": total_pages, "problems_per_page": final_pp,
                "font": font_name, "border": border_name, "theme": theme_name,
                "variant": st.session_state.variant,
                "title": title_final,
            },
        }

# ============================================================
# Result — Preview ALL pages + Downloads
# ============================================================
if "last_result" in st.session_state:
    res = st.session_state.last_result
    ap = res["actual_pages"]
    akp = res["ak_pages"]
    stt = res["settings"]

    st.markdown("---")
    st.markdown("##### 📋 Result — Preview ALL Pages")

    st.success(
        f"✅ **{ap}** page{'s' if ap > 1 else ''} × "
        f"**{stt['problems_per_page']}** problems = **{res['total_problems']}** total · "
        f"Scale **{res['scale_used']*100:.0f}%** · "
        f"Grade **{stt['grade']}** · Topic **{stt['topic']}** · Style **{stt['style']}** · "
        f"Answer key: **{akp}** page{'s' if akp > 1 else ''} (overlay style)"
    )

    tab1, tab2 = st.tabs([
        f"👁️ Worksheet — {ap} page{'s' if ap > 1 else ''}",
        f"✍️ Answer Key — {akp} page{'s' if akp > 1 else ''}",
    ])

    ws_hash = hashlib.md5(res["worksheet_pdf"]).hexdigest()
    ak_hash = hashlib.md5(res["answer_pdf"]).hexdigest()

    with tab1:
        if ap == 1:
            st.image(pdf_to_pngs_cached(ws_hash, res["worksheet_pdf"], 110)[0], use_container_width=True)
        else:
            dpi = 60 if ap > 24 else (75 if ap > 9 else 90)
            pngs = pdf_to_pngs_cached(ws_hash, res["worksheet_pdf"], dpi)
            for i in range(0, len(pngs), 3):
                row = st.columns(3)
                for j, col in enumerate(row):
                    if i + j < len(pngs):
                        with col:
                            st.image(pngs[i + j], caption=f"Page {i+j+1} of {ap}", use_container_width=True)

    with tab2:
        if akp == 1:
            st.image(pdf_to_pngs_cached(ak_hash, res["answer_pdf"], 110)[0], use_container_width=True)
        else:
            dpi = 60 if akp > 24 else (75 if akp > 9 else 90)
            pngs = pdf_to_pngs_cached(ak_hash, res["answer_pdf"], dpi)
            for i in range(0, len(pngs), 3):
                row = st.columns(3)
                for j, col in enumerate(row):
                    if i + j < len(pngs):
                        with col:
                            st.image(pngs[i + j], caption=f"Page {i+j+1} of {akp}", use_container_width=True)

    st.subheader("⬇️ Downloads")
    safe_topic = stt["topic"].lower().replace(" ", "_").replace("&", "and").replace("(", "").replace(")", "")
    safe_style = stt["style"].lower().replace(" ", "_").replace("(", "").replace(")", "").replace("/", "")
    safe_grade = stt["grade"].lower().replace("-", "").replace(" ", "")
    base = f"{safe_topic}_{safe_style}_{safe_grade}_v{stt['variant']:02d}"

    c1, c2, c3 = st.columns(3)
    with c1:
        st.download_button(
            f"📄 Worksheet PDF ({ap}p)",
            data=res["worksheet_pdf"],
            file_name=f"{base}_worksheet.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
    with c2:
        st.download_button(
            f"✍️ Answer Key ({akp}p)",
            data=res["answer_pdf"],
            file_name=f"{base}_answer_key.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
    with c3:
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
        f"Worksheet: {len(res['worksheet_pdf'])//1024} KB ({ap}p) · "
        f"Answer Key: {len(res['answer_pdf'])//1024} KB ({akp}p) · "
        f"Scale: {res['scale_used']:.2f}×"
    )
else:
    st.markdown("---")
    st.info(
        "👆 **Configure → Preview → ตรวจดู → กด ✨ Generate All Pages**\n\n"
        "- **Step 2 (Real-time):** ปรับ Font Size, Image Size, Title, Border → preview อัปเดตทันที\n"
        "- **Step 3 (Batch):** เลือก Pages 1–100 · Problems/Page → สร้างทีเดียวทั้งชุด\n"
        "- **Answer Key:** แสดงทับโจทย์ (สีแดง) เป็นหน้าเฉลยแยกต่างหาก จำนวนหน้าตรงกับ Worksheet"
    )
