"""
app.py — Worksheet Factory v21 (Fast preview, kid-scaled presets, ten-frame & clock ready)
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

THEMES = {
    "Classic Blue":  {"primary": "#2c5aa0", "accent_bg": "#e8f0fb", "text": "#1a1a1a"},
    "Forest Green":  {"primary": "#2e7d4f", "accent_bg": "#e8f5ec", "text": "#1a1a1a"},
    "Sunny Orange":  {"primary": "#d97706", "accent_bg": "#fff4e6", "text": "#1a1a1a"},
    "Berry Pink":    {"primary": "#be185d", "accent_bg": "#fce7f3", "text": "#1a1a1a"},
    "Royal Purple":  {"primary": "#6d28d9", "accent_bg": "#ede9fe", "text": "#1a1a1a"},
    "Black & White": {"primary": "#000000", "accent_bg": "#f4f4f4", "text": "#000000"},
}

FONTS = {
    "Comic Neue (Playful)":       "Comic Neue",
    "Fredoka (Bold Kids)":        "Fredoka",
    "Nunito (Clean)":             "Nunito",
    "Poppins (Modern)":           "Poppins",
    "Quicksand (Soft)":           "Quicksand",
    "Patrick Hand (Handwriting)": "Patrick Hand",
    "Schoolbell (Primary)":       "Schoolbell",
    "Baloo 2 (Friendly)":         "Baloo 2",
    "Arial (Plain)":              "Arial",
    "Georgia (Serif)":            "Georgia",
    "Courier New (Mono)":         "Courier New",
}

BORDERS = {
    "None":         "",
    "Simple Line":  "border: 2.5px solid {primary}; padding: 10px; border-radius: 6px;",
    "Double Line":  "border: 5px double {primary}; padding: 10px; border-radius: 6px;",
    "Dashed":       "border: 2.5px dashed {primary}; padding: 10px; border-radius: 6px;",
    "Dotted":       "border: 3px dotted {primary}; padding: 10px; border-radius: 6px;",
    "Rounded":      "border: 2.5px solid {primary}; border-radius: 14px; padding: 10px;",
    "Thick + Thin": "border: 4px solid {primary}; outline: 1.5px solid {primary}; outline-offset: 3px; padding: 12px;",
    "Kids Frame":   "border: 3.5px solid {primary}; border-radius: 12px; padding: 10px; background: {accent};",
}

# ขยายฟอนต์และรูปให้เหมาะกับช่วงวัยเด็กมากขึ้น
GRADE_PRESETS = {
    "Pre-K": {"font_size": 17.0, "title_size": 26, "img_size": 46, "columns": 2, "gap": 18, "row_gap": 14, "ak_columns": 2},
    "K":     {"font_size": 15.5, "title_size": 24, "img_size": 40, "columns": 2, "gap": 18, "row_gap": 13, "ak_columns": 2},
    "1":     {"font_size": 14.5, "title_size": 23, "img_size": 36, "columns": 2, "gap": 18, "row_gap": 12, "ak_columns": 3},
    "2":     {"font_size": 13.5, "title_size": 22, "img_size": 32, "columns": 2, "gap": 18, "row_gap": 11, "ak_columns": 3},
    "3":     {"font_size": 13.0, "title_size": 21, "img_size": 28, "columns": 2, "gap": 16, "row_gap": 10, "ak_columns": 3},
    "4":     {"font_size": 12.0, "title_size": 20, "img_size": 24, "columns": 3, "gap": 14, "row_gap": 9,  "ak_columns": 4},
    "5":     {"font_size": 11.5, "title_size": 20, "img_size": 22, "columns": 3, "gap": 14, "row_gap": 9,  "ak_columns": 4},
}

GRADE_MIN_SCALE = {
    "Pre-K": 0.78,
    "K":     0.72,
    "1":     0.68,
    "2":     0.64,
    "3":     0.60,
    "4":     0.56,
    "5":     0.54,
}

GRADE_MAX_SCALE = {
    "Pre-K": 1.30,
    "K":     1.30,
    "1":     1.25,
    "2":     1.25,
    "3":     1.25,
    "4":     1.25,
    "5":     1.25,
}

LAYOUTS = {
    "Auto (by Grade)":         {},
    "2 Columns (Recommended)": {"columns": 2, "gap": 18, "row_gap": 12, "visual_align": "left"},
    "3 Columns (Compact)":     {"columns": 3, "gap": 14, "row_gap": 9,  "visual_align": "left"},
    "1 Column (Spacious)":     {"columns": 1, "gap": 0,  "row_gap": 18, "visual_align": "center"},
}

DEFAULT_PROBLEMS_PER_PAGE = {
    "Pre-K": 6, "K": 8, "1": 10, "2": 10, "3": 12, "4": 15, "5": 15,
}

env = Environment(loader=FileSystemLoader("templates"))


def blank_to_box(text):
    if not text:
        return ""
    return re.sub(r'_{2,}', '<span class="answer-box-inline"></span>', text)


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
        im.thumbnail((220, 220), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="PNG", optimize=True)
        b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
        return f"data:image/png;base64,{b64}"
    except Exception:
        return None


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
        img_size = min(preset["img_size"], 26)

    layout["img_size"] = img_size
    return layout


def _compute_max_svg_height(columns: int, topic: str, scale: float) -> int:
    if topic == "Telling Time":
        base_h = 195 if columns == 1 else (148 if columns == 2 else 112)
    elif topic in ("Ten Frames", "Making 10"):
        base_h = 165 if columns == 1 else (126 if columns == 2 else 96)
    else:
        base_h = 155 if columns == 1 else (68 if columns == 2 else 56)
    return max(40, int(round(base_h * scale)))


def make_scale_ctx(problems_dicts, theme, layout_base, border_css, meta, scale, topic, font_scale=1.0, img_scale=1.0):
    has_visual = any(p.get("visual_html") or p.get("svg") for p in problems_dicts)
    n = len(problems_dicts)
    base_ws = 0
    if not has_visual:
        base_ws = 32 if n <= 12 else 14
    if topic == "Word Problems":
        base_ws = 40

    eff_font = layout_base["font_size"] * font_scale * scale
    eff_img = layout_base["img_size"] * img_scale * scale
    cols = layout_base["columns"]

    layout = dict(layout_base)
    layout["font_size"] = round(max(9.5, eff_font), 2)
    layout["img_size"] = max(16, int(round(eff_img)))
    layout["row_gap"] = max(5, int(round(layout_base["row_gap"] * scale)))
    layout["gap"] = max(10, int(round(layout_base.get("gap", 16) * scale))) if cols > 1 else 0
    layout["work_space"] = int(round(base_ws * scale))
    layout["max_svg_height"] = _compute_max_svg_height(cols, topic, scale)
    layout["show_visual"] = True

    th = dict(theme)
    th["title_size"] = round(max(14.0, theme["title_size"] * scale), 1)

    return {
        "problems": problems_dicts,
        "theme": th,
        "layout": layout,
        "border_css": border_css,
        "meta": meta,
    }


def prepare_ak_problems(problems_dicts):
    out = []
    for p in problems_dicts:
        p = dict(p)
        ans = str(p.get("answer", ""))
        q = p.get("question", "")
        if "___" in q or "__" in q:
            q = re.sub(r'_{2,}', f'<span class="answer-box-inline ak">{ans}</span>', q)
        p["question_ak"] = q

        vh = p.get("visual_html", "")
        if vh:
            vh = re.sub(
                r'<(div|span)\s+class="answer-box([^"]*)"([^>]*)>\s*</\1>',
                lambda m: f'<{m.group(1)} class="answer-box{m.group(2)} ak"{m.group(3)}>{ans}</{m.group(1)}>',
                vh,
            )
        p["visual_html_ak"] = vh
        out.append(p)
    return out


def make_ak_ctx(problems_dicts, theme, layout_base, border_css, meta, scale, topic, font_scale=1.0, img_scale=1.0):
    ak_probs = prepare_ak_problems(problems_dicts)
    has_visual = any(p.get("visual_html_ak") or p.get("visual_html") or p.get("svg") for p in ak_probs)
    n = len(ak_probs)
    base_ws = 0
    if not has_visual:
        base_ws = 32 if n <= 12 else 14
    if topic == "Word Problems":
        base_ws = 40

    eff_font = layout_base["font_size"] * font_scale * scale
    eff_img = layout_base["img_size"] * img_scale * scale
    cols = layout_base["columns"]

    layout = dict(layout_base)
    layout["font_size"] = round(max(9.5, eff_font), 2)
    layout["img_size"] = max(16, int(round(eff_img)))
    layout["row_gap"] = max(5, int(round(layout_base["row_gap"] * scale)))
    layout["gap"] = max(10, int(round(layout_base.get("gap", 16) * scale))) if cols > 1 else 0
    layout["work_space"] = int(round(base_ws * scale))
    layout["max_svg_height"] = _compute_max_svg_height(cols, topic, scale)
    layout["show_visual"] = True

    th = dict(theme)
    th["title_size"] = round(max(14.0, theme["title_size"] * scale), 1)

    return {
        "problems": ak_probs,
        "theme": th,
        "layout": layout,
        "border_css": border_css,
        "meta": meta,
    }


def _build_meta(title_final, grade, topic, footer_text, page_num, total_pages):
    footer_clean = (footer_text.strip() or "© Your Store · Personal & Classroom Use Only").replace('"', "'")
    return {
        "title": title_final,
        "subtitle": f"Grade {grade} · US Common Core Math",
        "badge": f"Grade {grade}",
        "directions": generators.get_directions(topic),
        "show_student_info": True,
        "footer_text": footer_clean,
        "footer_left": footer_clean,
        "footer_right": f"Page {page_num} of {total_pages}",
        "page_num": page_num,
        "total_pages": total_pages,
    }


@st.cache_data(show_spinner=False)
def compute_batch_plan(grade: str, topic: str, style: str,
                       pp_requested: int, total_pages: int, base_seed: int,
                       theme_name: str, font_name: str, border_name: str, layout_name: str,
                       font_scale: float, img_scale: float,
                       title_final: str, footer_text: str,
                       image_pool_json: str, fast_mode: bool = True):
    try:
        image_pool = json.loads(image_pool_json) if image_pool_json else None
    except Exception:
        image_pool = None

    preset = GRADE_PRESETS.get(grade, GRADE_PRESETS["K"])
    layout = build_layout(layout_name, preset)
    theme = dict(THEMES[theme_name])
    theme["font_family"] = FONTS[font_name]
    theme["title_size"] = preset["title_size"]
    border_css = BORDERS[border_name].format(primary=theme["primary"], accent=theme["accent_bg"])

    if fast_mode or total_pages == 1:
        sample_idx = [0]
    elif total_pages <= 2:
        sample_idx = [0, 1]
    else:
        sample_idx = [0, total_pages - 1]

    min_scale = GRADE_MIN_SCALE.get(grade, 0.60)
    max_scale = GRADE_MAX_SCALE.get(grade, 1.25)

    max_reduce = 2 if fast_mode else 4
    for try_pp in range(pp_requested, max(2, pp_requested - max_reduce), -1):
        if try_pp < 3:
            break

        samples = {}
        for p_idx in sample_idx:
            page_seed = int(hashlib.md5(f"{base_seed}|p{p_idx}".encode()).hexdigest()[:8], 16)
            probs = generators.generate(topic=topic, style=style, n=try_pp, grade=grade,
                                         seed=page_seed, image_pool=image_pool)
            samples[p_idx] = [p.__dict__ for p in probs]

        def fits_all(sc):
            for p_idx, probs_dicts in samples.items():
                meta = _build_meta(title_final, grade, topic, footer_text, p_idx + 1, total_pages)
                ctx = make_scale_ctx(probs_dicts, theme, layout, border_css, meta, sc, topic, font_scale, img_scale)
                pdf = render_single_pdf("worksheet.html", json.dumps(ctx, ensure_ascii=False))
                if pdf_page_count(pdf) != 1:
                    return False
            return True

        if fits_all(1.0):
            return try_pp, min(1.0, max_scale), True, None

        if not fits_all(min_scale):
            continue

        lo, hi = min_scale, 1.0
        best = min_scale
        iters = 2 if fast_mode else 3
        for _ in range(iters):
            mid = (lo + hi) / 2
            if fits_all(mid):
                best = mid
                lo = mid
            else:
                hi = mid

        return try_pp, round(best, 2), True, None

    return None, None, False, (
        f"❌ Cannot fit **{pp_requested}** problems/page even after reducing.\n\n"
        f"**Try:** set Layout = **3 Columns**, or **reduce Problems/Page**, or use higher Grade."
    )


# ============================================================
# UI
# ============================================================
st.title("📝 Worksheet Factory")
st.caption("Kid-friendly sizing · True 10-Frames · Fast preview · Non-overlapping columns")

st.markdown("##### ⚙️ Step 1 — Content & Style")

grades = generators.get_grades()
if "grade" not in st.session_state:
    st.session_state.grade = "K"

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

r2c1, r2c2, r2c3, r2c4 = st.columns([2, 2, 1.5, 1.5])
with r2c1:
    font_name = st.selectbox("🔤 Font", list(FONTS.keys()), key="font")
with r2c2:
    border_name = st.selectbox("🖼️ Border", list(BORDERS.keys()), key="border")
with r2c3:
    use_clipart = st.checkbox("🖼️ Use Clipart", value=False, key="use_clipart")
with r2c4:
    fast_preview = st.checkbox("⚡ Fast Preview", value=True, key="fast_preview")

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
    st.button("🎲 New Set", on_click=_bump_variant, width="stretch")
with v2:
    st.number_input("Set #", min_value=1, max_value=9999, step=1, key="variant")
with v3:
    st.caption(f"Set **#{st.session_state.variant}** — click 🎲 then ✨ Generate for fresh problems.")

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
                            st.image(im["download_url"], width="stretch", caption=im["name"])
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

st.markdown("##### 🎨 Step 2 — Fine-tune & Preview")

ft_c1, ft_c2, ft_c3, ft_c4, ft_c5 = st.columns([1.1, 1.1, 1.7, 1.1, 1.1])
with ft_c1:
    font_scale = st.slider("🔤 Font Size ×", 0.8, 1.4, 1.0, 0.05, key="font_scale")
with ft_c2:
    img_scale = st.slider("🖼️ Image Size ×", 0.8, 1.4, 1.0, 0.05, key="img_scale")
with ft_c3:
    title_override = st.text_input(
        "✏️ Title (override)", value="",
        placeholder="Leave blank = auto (Topic — Style)",
        key="title_override",
    )
with ft_c4:
    problems_per_page = st.number_input(
        "🔢 Problems / Page", min_value=3, max_value=30,
        value=DEFAULT_PROBLEMS_PER_PAGE.get(grade, 8), step=1,
        key="problems_per_page",
    )
with ft_c5:
    num_pages = st.number_input(
        "📄 Pages (1–100)", min_value=1, max_value=100, value=3, step=1,
        key="num_pages",
    )

preset = GRADE_PRESETS.get(grade, GRADE_PRESETS["K"])
layout = build_layout(layout_name, preset)

theme = dict(THEMES[theme_name])
theme["font_family"] = FONTS[font_name]
theme["title_size"] = preset["title_size"]

border_css = BORDERS[border_name].format(primary=theme["primary"], accent=theme["accent_bg"])

base_seed_str = f"{grade}|{topic}|{style_name}|{st.session_state.variant}"
base_seed = int(hashlib.md5(base_seed_str.encode()).hexdigest()[:8], 16)

title_final = title_override.strip() or f"{topic} — {style_name}"

image_pool = selected_clipart_uris if (use_clipart and selected_clipart_uris) else None
image_pool_json = json.dumps(image_pool, ensure_ascii=False) if image_pool else ""

with st.spinner("Computing optimal uniform scale…"):
    plan_pp, plan_scale, plan_ok, plan_err = compute_batch_plan(
        grade=grade,
        topic=topic,
        style=style_name,
        pp_requested=int(problems_per_page),
        total_pages=int(num_pages),
        base_seed=base_seed,
        theme_name=theme_name,
        font_name=font_name,
        border_name=border_name,
        layout_name=layout_name,
        font_scale=float(font_scale),
        img_scale=float(img_scale),
        title_final=title_final,
        footer_text=footer_text,
        image_pool_json=image_pool_json,
        fast_mode=bool(fast_preview),
    )

if not plan_ok:
    st.error(plan_err)
    st.stop()

page1_seed = int(hashlib.md5(f"{base_seed}|p0".encode()).hexdigest()[:8], 16)
page1_probs = generators.generate(
    topic=topic, style=style_name, n=plan_pp, grade=grade,
    seed=page1_seed, image_pool=image_pool,
)
page1_probs_dicts = [p.__dict__ for p in page1_probs]

meta_p1 = _build_meta(title_final, grade, topic, footer_text, 1, int(num_pages))

ws_ctx_p1 = make_scale_ctx(page1_probs_dicts, theme, layout, border_css, meta_p1, plan_scale, topic, font_scale, img_scale)
ws_preview_pdf = render_single_pdf("worksheet.html", json.dumps(ws_ctx_p1, ensure_ascii=False))

ak_ctx_p1 = make_ak_ctx(page1_probs_dicts, theme, layout, border_css, meta_p1, plan_scale, topic, font_scale, img_scale)
ak_preview_pdf = render_single_pdf("answer_key.html", json.dumps(ak_ctx_p1, ensure_ascii=False))

if plan_pp < int(problems_per_page):
    st.warning(
        f"⚠️ **Auto-reduced** Problems/Page: **{int(problems_per_page)}** → **{plan_pp}** "
        f"so that pages fit at uniform scale **{plan_scale*100:.0f}%**."
    )

font_actual = ws_ctx_p1["layout"]["font_size"]
img_actual = ws_ctx_p1["layout"]["img_size"]
st.info(
    f"🔒 **UNIFORM scale:** {plan_scale*100:.0f}% · "
    f"Font ≈ {font_actual:.1f}pt · Image ≈ {img_actual:.0f}px · "
    f"Problems: **{plan_pp}** × **{int(num_pages)}** pages = **{plan_pp * int(num_pages)}** total"
)

preview_ws_hash = hashlib.md5(ws_preview_pdf).hexdigest()
preview_ak_hash = hashlib.md5(ak_preview_pdf).hexdigest()
preview_dpi = 85 if fast_preview else 110

pv_tab1, pv_tab2 = st.tabs([
    "👁️ Preview — Worksheet (Page 1)",
    "✍️ Preview — Answer Key (Page 1)",
])

with pv_tab1:
    pngs = pdf_to_pngs_cached(preview_ws_hash, ws_preview_pdf, preview_dpi)
    st.image(pngs[0], width="stretch")

with pv_tab2:
    pngs_ak = pdf_to_pngs_cached(preview_ak_hash, ak_preview_pdf, preview_dpi)
    st.image(pngs_ak[0], width="stretch")

st.markdown("##### 📄 Step 3 — Generate All Pages")
generate_btn = st.button("✨ Generate All Pages", type="primary", width="stretch", key="generate_btn")

if generate_btn:
    total_pages = int(num_pages)
    pp = plan_pp
    target_scale = plan_scale

    progress = st.progress(0, text="Starting…")
    ws_pdfs, ak_pdfs, fallback_pages = [], [], []
    author_name = store_name.strip() or "Worksheet Factory"

    for p_idx in range(total_pages):
        meta_pg = _build_meta(title_final, grade, topic, footer_text, p_idx + 1, total_pages)
        progress.progress(int(p_idx / total_pages * 92), text=f"Page {p_idx+1}/{total_pages}…")

        page_seed = int(hashlib.md5(f"{base_seed}|p{p_idx}".encode()).hexdigest()[:8], 16)
        probs = generators.generate(
            topic=topic, style=style_name, n=pp, grade=grade,
            seed=page_seed, image_pool=image_pool,
        )
        probs_dicts = [p.__dict__ for p in probs]

        ws_ctx = make_scale_ctx(probs_dicts, theme, layout, border_css, meta_pg, target_scale, topic, font_scale, img_scale)
        ws_pdf = render_single_pdf("worksheet.html", json.dumps(ws_ctx, ensure_ascii=False))

        if pdf_page_count(ws_pdf) > 1:
            fallback_pages.append(p_idx + 1)
            for sc in [round(target_scale - 0.05 * i, 2) for i in range(1, 8) if target_scale - 0.05 * i >= 0.45]:
                ctx_try = make_scale_ctx(probs_dicts, theme, layout, border_css, meta_pg, sc, topic, font_scale, img_scale)
                pdf_try = render_single_pdf("worksheet.html", json.dumps(ctx_try, ensure_ascii=False))
                if pdf_page_count(pdf_try) == 1:
                    ws_pdf = pdf_try
                    break
        ws_pdfs.append(ws_pdf)

        ak_ctx = make_ak_ctx(probs_dicts, theme, layout, border_css, meta_pg, target_scale, topic, font_scale, img_scale)
        ak_pdf = render_single_pdf("answer_key.html", json.dumps(ak_ctx, ensure_ascii=False))
        if pdf_page_count(ak_pdf) > 1:
            for sc in [round(target_scale - 0.05 * i, 2) for i in range(1, 8) if target_scale - 0.05 * i >= 0.45]:
                ctx_try = make_ak_ctx(probs_dicts, theme, layout, border_css, meta_pg, sc, topic, font_scale, img_scale)
                pdf_try = render_single_pdf("answer_key.html", json.dumps(ctx_try, ensure_ascii=False))
                if pdf_page_count(pdf_try) == 1:
                    ak_pdf = pdf_try
                    break
            else:
                ak_pdf = ws_pdf
        ak_pdfs.append(ak_pdf)

    progress.progress(96, text="Merging PDFs…")
    worksheet_pdf = merge_pdfs(ws_pdfs, f"{title_final} — Grade {grade}", author_name, f"Grade {grade} · {total_pages} pages")
    answer_pdf = merge_pdfs(ak_pdfs, f"{title_final} — Answer Key — Grade {grade}", author_name, f"Answer Key · {total_pages} pages")
    combined_pdf = merge_pdfs([worksheet_pdf, answer_pdf], f"{title_final} — Grade {grade} (Worksheet + Answer Key)", author_name, f"Grade {grade} · {total_pages} pages + AK")
    progress.progress(100, text="Done!")

    st.session_state.last_result = {
        "worksheet_pdf": worksheet_pdf,
        "answer_pdf": answer_pdf,
        "combined_pdf": combined_pdf,
        "actual_pages": pdf_page_count(worksheet_pdf),
        "ak_pages": pdf_page_count(answer_pdf),
        "combined_pages": pdf_page_count(combined_pdf),
        "n_per_page": pp,
        "total_problems": pp * total_pages,
        "scale_used": target_scale,
        "fallback_pages": fallback_pages,
        "settings": {
            "topic": topic, "style": style_name, "grade": grade,
            "num_pages": total_pages, "problems_per_page": pp,
            "font": font_name, "border": border_name, "theme": theme_name,
            "variant": st.session_state.variant, "title": title_final,
        },
    }

if "last_result" in st.session_state:
    res = st.session_state.last_result
    ap, akp, cbp, stt, fb = res["actual_pages"], res["ak_pages"], res["combined_pages"], res["settings"], res.get("fallback_pages", [])
    st.markdown("---")
    st.markdown("##### 📋 Result — Preview ALL Pages")
    if not fb:
        st.success(f"✅ **{ap}** worksheet + **{akp}** answer key = **{cbp}** combined · Locked scale **{res['scale_used']*100:.0f}%**")
    else:
        st.info(f"**{ap}** worksheet + **{akp}** answer key = **{cbp}** combined · {len(fb)} page(s) used fallback")

    tab1, tab2, tab3 = st.tabs([f"👁️ Worksheet — {ap}p", f"✍️ Answer Key — {akp}p", f"📦 Combined — {cbp}p"])
    ws_hash = hashlib.md5(res["worksheet_pdf"]).hexdigest()
    ak_hash = hashlib.md5(res["answer_pdf"]).hexdigest()
    cb_hash = hashlib.md5(res["combined_pdf"]).hexdigest()

    def render_pages_grid(pdf_bytes, pdf_hash, total):
        if total == 1:
            st.image(pdf_to_pngs_cached(pdf_hash, pdf_bytes, 95)[0], width="stretch")
        else:
            dpi = 55 if total > 24 else (70 if total > 9 else 85)
            pngs = pdf_to_pngs_cached(pdf_hash, pdf_bytes, dpi)
            for i in range(0, len(pngs), 3):
                row = st.columns(3)
                for j, col in enumerate(row):
                    if i + j < len(pngs):
                        with col:
                            st.image(pngs[i + j], caption=f"Page {i+j+1} of {total}", width="stretch")

    with tab1:
        render_pages_grid(res["worksheet_pdf"], ws_hash, ap)
    with tab2:
        render_pages_grid(res["answer_pdf"], ak_hash, akp)
    with tab3:
        render_pages_grid(res["combined_pdf"], cb_hash, cbp)

    st.subheader("⬇️ Downloads")
    safe_topic = stt["topic"].lower().replace(" ", "_").replace("&", "and").replace("(", "").replace(")", "")
    safe_style = stt["style"].lower().replace(" ", "_").replace("(", "").replace(")", "").replace("/", "")
    safe_grade = stt["grade"].lower().replace("-", "").replace(" ", "")
    base = f"{safe_topic}_{safe_style}_{safe_grade}_v{stt['variant']:02d}"

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.download_button(f"📦 Combined ({cbp}p)", res["combined_pdf"], f"{base}_worksheet_and_key.pdf", "application/pdf", width="stretch")
    with c2:
        st.download_button(f"📄 Worksheet ({ap}p)", res["worksheet_pdf"], f"{base}_worksheet.pdf", "application/pdf", width="stretch")
    with c3:
        st.download_button(f"✍️ Answer Key ({akp}p)", res["answer_pdf"], f"{base}_answer_key.pdf", "application/pdf", width="stretch")
    with c4:
        zip_buf = io.BytesIO()
        with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr(f"{base}_worksheet.pdf", res["worksheet_pdf"])
            zf.writestr(f"{base}_answer_key.
