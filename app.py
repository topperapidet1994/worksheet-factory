import hashlib
import inspect
import io
import json
from typing import Dict, List, Optional

import streamlit as st
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML

try:
    import pymupdf as _pdfmod
except ImportError:
    import fitz as _pdfmod

import generators
from github_storage import GitHubStorage, url_to_data_uri

st.set_page_config(page_title="📝 Worksheet Factory", page_icon="📝", layout="wide")

FONT_OPTIONS = ["Nunito", "Comic Neue", "Fredoka"]
FRAME_OPTIONS = ["None", "Solid", "Dashed", "Double", "Rounded"]
BATCH_CHOICES = list(range(10, 101, 10))

THEMES = {
    "Classic Blue":  {"primary": "#2c5aa0", "accent_bg": "#e8f0fb", "text": "#1a1a1a"},
    "Forest Green":  {"primary": "#2e7d4f", "accent_bg": "#e8f5ec", "text": "#1a1a1a"},
    "Sunny Orange":  {"primary": "#d97706", "accent_bg": "#fff4e6", "text": "#1a1a1a"},
    "Berry Pink":    {"primary": "#be185d", "accent_bg": "#fce7f3", "text": "#1a1a1a"},
    "Royal Purple":  {"primary": "#6d28d9", "accent_bg": "#ede9fe", "text": "#1a1a1a"},
    "Comic Fun":     {"primary": "#e11d48", "accent_bg": "#fff1f2", "text": "#1a1a1a"},
    "Black & White": {"primary": "#000000", "accent_bg": "#f4f4f4", "text": "#000000"},
}

GRADES = ["Pre-K", "K", "1", "2", "3", "4", "5"]

FALLBACK_GRADE_TOPICS: Dict[str, List[str]] = {
    "Pre-K": ["Counting (1–5)", "Ten Frames (1–10)", "Shapes Recognition", "Visual Addition (Within 5)", "Visual Subtraction (Within 5)"],
    "K": ["Addition", "Subtraction", "Ten Frames & Counting", "Place Value", "Telling Time", "Shapes & Attributes", "Word Problems"],
    "1": ["Addition", "Subtraction", "Mixed Operations", "Place Value", "Telling Time", "Word Problems", "Fractions (Halves & Quarters)"],
    "2": ["Addition", "Subtraction", "Multiplication", "Mixed Operations", "Place Value", "Telling Time", "Fractions", "Word Problems"],
    "3": ["Multiplication", "Division", "Mixed Operations", "Fractions", "Place Value", "Telling Time", "Word Problems"],
    "4": ["Multiplication", "Division", "Mixed Operations", "Fractions", "Place Value", "Word Problems", "Telling Time"],
    "5": ["Mixed Operations", "Multiplication", "Division", "Fractions", "Place Value", "Word Problems"],
}

env = Environment(loader=FileSystemLoader("templates"))


def get_grade_topics(grade: str) -> List[str]:
    gen_map = getattr(generators, "GRADE_TOPICS", None)
    if isinstance(gen_map, dict) and grade in gen_map:
        return list(gen_map[grade])
    if grade in FALLBACK_GRADE_TOPICS:
        available = set(getattr(generators, "GENERATOR_MAP", {}).keys())
        filtered = [t for t in FALLBACK_GRADE_TOPICS[grade] if t in available]
        return filtered or list(available)
    return list(getattr(generators, "GENERATOR_MAP", {}).keys())


def get_recommended_count(grade: str, topic: str) -> int:
    fn = getattr(generators, "recommended_problem_count", None)
    if callable(fn):
        return int(fn(grade, topic))
    if grade in ("Pre-K", "K"):
        return 8
    if grade == "1":
        return 12
    return 16


def safe_generate_problems(
    topic: str,
    n: int,
    level: str,
    use_visual: bool,
    seed: int,
    custom_images: Optional[List[str]] = None,
):
    sig = inspect.signature(generators.generate)
    kwargs = {"topic": topic, "n": n, "level": level, "use_visual": use_visual, "seed": seed}
    if "custom_images" in sig.parameters:
        kwargs["custom_images"] = custom_images
    return generators.generate(**kwargs)


def compute_layout(grade: str, n_problems: int, use_visual: bool) -> Dict:
    if n_problems <= 8:
        cols = 1 if grade in ("Pre-K", "K") else 2
        font_size, row_gap, gap, max_svg = 13, 12, 16, 120
    elif n_problems <= 16:
        cols = 2
        font_size, row_gap, gap, max_svg = 11.5, 10, 14, 90
    else:
        cols = 3
        font_size, row_gap, gap, max_svg = 10, 8, 12, 70
    return {
        "columns": cols,
        "gap": gap,
        "row_gap": row_gap,
        "font_size": font_size,
        "show_visual": use_visual,
        "visual_align": "center" if cols == 1 else "left",
        "max_svg_height": max_svg,
    }


@st.cache_data(show_spinner=False)
def render_single_page_pdf(ctx_json: str) -> bytes:
    ctx = json.loads(ctx_json)
    html = env.get_template("worksheet.html").render(**ctx)
    return HTML(string=html, base_url=".").write_pdf()


def pdf_to_png(pdf_bytes: bytes, dpi: int = 120) -> bytes:
    doc = _pdfmod.open(stream=pdf_bytes, filetype="pdf")
    return doc[0].get_pixmap(dpi=dpi).tobytes("png")


def build_combined_overlay_pdf(pages_payload: List[Dict]) -> bytes:
    out = _pdfmod.open()
    for pdata in pages_payload:
        ws_pdf = render_single_page_pdf(json.dumps(pdata["ctx"], ensure_ascii=False))
        ws_doc = _pdfmod.open(stream=ws_pdf, filetype="pdf")
        out.insert_pdf(ws_doc)

        key_doc = _pdfmod.open(stream=ws_pdf, filetype="pdf")
        page = key_doc[0]
        problems = pdata["problems"]
        cols = pdata["ctx"]["layout"]["columns"]
        rect = page.rect
        grid_top = 155
        grid_bottom = rect.height - 65
        usable_h = max(grid_bottom - grid_top, 120)
        rows = max((len(problems) + cols - 1) // cols, 1)
        cell_w = (rect.width - 96) / cols
        cell_h = usable_h / rows

        for idx, pr in enumerate(problems):
            r = idx // cols
            c = idx % cols
            x = 58 + c * cell_w + cell_w - 86
            y = grid_top + r * cell_h + 24
            ans_txt = f"ANS: {pr['answer']}"
            box = _pdfmod.Rect(x, y - 12, x + 82, y + 6)
            page.draw_rect(box, color=(0.85, 0.1, 0.1), fill=(1, 0.96, 0.96), width=0.8)
            page.insert_text((x + 4, y), ans_txt, fontsize=8.5, color=(0.7, 0.05, 0.05))

        out.insert_pdf(key_doc)

    buf = io.BytesIO()
    out.save(buf)
    return buf.getvalue()


def get_github_storage() -> Optional[GitHubStorage]:
    try:
        gh_cfg = st.secrets.get("github", {})
    except Exception:
        gh_cfg = {}
    token = gh_cfg.get("token")
    repo = gh_cfg.get("repo")
    branch = gh_cfg.get("branch", "main")
    if token and repo:
        return GitHubStorage(token=token, repo=repo, branch=branch)
    return None


st.session_state.setdefault("variant", 1)
st.session_state.setdefault("combined_pdf", None)

with st.sidebar:
    st.header("⚙️ Settings")
    grade = st.selectbox("🎓 Grade (US)", GRADES, index=2)
    topics_for_grade = get_grade_topics(grade)
    topic = st.selectbox("📚 Topic", topics_for_grade)

    auto_count = st.checkbox("Auto problem count for age", value=True)
    rec_n = get_recommended_count(grade, topic)
    n_problems = rec_n if auto_count else st.number_input("🔢 Problems", min_value=4, max_value=30, value=rec_n)

    theme_name = st.selectbox("🎨 Theme", list(THEMES.keys()))
    use_visual = st.checkbox("🖼️ Use Visuals (SVG / Images)", value=True)

    st.divider()
    st.subheader("☁️ GitHub Image Library")
    storage = get_github_storage()
    selected_uris: List[str] = []

    if storage:
        cats = storage.list_categories()
        cat_choice = st.selectbox("Category", ["(None — SVG only)"] + cats + ["+ New Category"])
        if cat_choice == "+ New Category":
            new_cat = st.text_input("New category name", value="animals")
        else:
            new_cat = cat_choice

        uploaded_files = st.file_uploader(
            "Upload images to GitHub",
            type=["png", "jpg", "jpeg", "svg", "webp"],
            accept_multiple_files=True,
        )
        if uploaded_files and st.button("⬆️ Save to GitHub", use_container_width=True):
            target_cat = new_cat if new_cat not in ("(None — SVG only)", "+ New Category") else "general"
            for uf in uploaded_files:
                storage.upload_image(target_cat, uf.name, uf.getvalue())
            st.success(f"Uploaded {len(uploaded_files)} file(s) to {target_cat}")
            st.rerun()

        if cat_choice in cats:
            imgs = storage.list_images(cat_choice)
            picked = st.multiselect(
                "Pick images to include",
                options=[im["name"] for im in imgs],
                default=[im["name"] for im in imgs[:4]],
            )
            url_map = {im["name"]: im["download_url"] for im in imgs if im.get("download_url")}
            for name in picked:
                uri = url_to_data_uri(url_map[name])
                if uri:
                    selected_uris.append(uri)
    else:
        st.caption("Add `[github] token` & `repo` in `.streamlit/secrets.toml` to enable uploads.")

    st.divider()
    if st.button("🎲 New Variant (Preview)", use_container_width=True):
        st.session_state.variant += 1
        st.session_state.combined_pdf = None


st.title("📝 Worksheet Factory")

top_a, top_b, top_c = st.columns([1.4, 1.4, 2.2])
with top_a:
    font_family = st.selectbox("🔤 Font", FONT_OPTIONS, index=0)
with top_b:
    frame_style = st.selectbox("🖼️ Frame", FRAME_OPTIONS, index=1)
with top_c:
    st.caption(f"8.5×11 in · Grade **{grade}** · **{topic}** · Variant **#{st.session_state.variant}**")

layout = compute_layout(grade, int(n_problems), use_visual)
seed_val = int(hashlib.md5(f"{topic}|{grade}|{st.session_state.variant}|{n_problems}".encode()).hexdigest()[:8], 16)
problems = safe_generate_problems(
    topic=topic,
    n=int(n_problems),
    level=grade,
    use_visual=use_visual,
    seed=seed_val,
    custom_images=selected_uris if selected_uris else None,
)

theme_cfg = dict(THEMES[theme_name])
theme_cfg["font_family"] = font_family

preview_ctx = {
    "problems": [p.__dict__ for p in problems],
    "theme": theme_cfg,
    "layout": layout,
    "frame": frame_style,
    "page_num": 1,
    "meta": {
        "title": topic,
        "subtitle": f"Grade {grade} · US Curriculum Practice",
        "badge": f"Grade {grade}",
        "directions": "Solve each problem carefully. Write your answer on the blank.",
        "footer_left": "© Happy Paws Learning · Classroom Use Only",
        "footer_right": "8.5×11 in",
        "show_student_info": True,
    },
}

preview_pdf = render_single_page_pdf(json.dumps(preview_ctx, ensure_ascii=False))
preview_png = pdf_to_png(preview_pdf, dpi=130)

col_prev, col_pack = st.columns([2.2, 1])
with col_prev:
    st.subheader("👁️ Preview (1 Page Only — Exact PDF)")
    st.image(preview_png, use_container_width=True)

with col_pack:
    st.subheader("📦 Generate Pack (10–100 Pages)")
    pack_pages = st.selectbox("Pages count", BATCH_CHOICES, index=0)
    if st.button("🚀 Generate Combined PDF", type="primary", use_container_width=True):
        payload = []
        with st.spinner(f"Building {pack_pages} worksheet pages + overlaid answer pages..."):
            for i in range(pack_pages):
                p_seed = seed_val + (i * 7919)
                p_list = safe_generate_problems(
                    topic=topic,
                    n=int(n_problems),
                    level=grade,
                    use_visual=use_visual,
                    seed=p_seed,
                    custom_images=selected_uris if selected_uris else None,
                )
                p_ctx = dict(preview_ctx)
                p_ctx["problems"] = [x.__dict__ for x in p_list]
                p_ctx["page_num"] = i + 1
                payload.append({"ctx": p_ctx, "problems": p_ctx["problems"]})
            st.session_state.combined_pdf = build_combined_overlay_pdf(payload)

    if st.session_state.combined_pdf:
        fname = f"{topic.lower().replace(' ', '_')}_g{grade}_{pack_pages}p_with_overlay_keys.pdf"
        st.download_button(
            "⬇️ Download Combined PDF",
            data=st.session_state.combined_pdf,
            file_name=fname,
            mime="application/pdf",
            use_container_width=True,
        )
