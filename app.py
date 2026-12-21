import hashlib
import inspect
import io
import json
import math
from typing import Dict, List, Optional, Set, Tuple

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
env = Environment(loader=FileSystemLoader("templates"))


def get_grade_topics(grade: str) -> List[str]:
    gen_map = getattr(generators, "GRADE_TOPICS", None)
    if isinstance(gen_map, dict) and grade in gen_map:
        return list(gen_map[grade])
    return ["Addition", "Subtraction", "Multiplication", "Division", "Word Problems"]


def get_recommended_count(grade: str, topic: str) -> int:
    fn = getattr(generators, "recommended_problem_count", None)
    if callable(fn):
        return int(fn(grade, topic))
    return 12


def safe_generate_problems(
    topic: str,
    n: int,
    level: str,
    use_visual: bool,
    seed: int,
    custom_images: Optional[List[str]] = None,
    blocked_sigs: Optional[Set[Tuple[str, str]]] = None,
):
    sig = inspect.signature(generators.generate)
    kwargs = {"topic": topic, "n": n, "level": level, "use_visual": use_visual, "seed": seed}
    if "custom_images" in sig.parameters:
        kwargs["custom_images"] = custom_images
    if "blocked_sigs" in sig.parameters and blocked_sigs:
        kwargs["blocked_sigs"] = blocked_sigs
    return generators.generate(**kwargs)


def compute_layout(grade: str, topic: str, n_problems: int, use_visual: bool) -> Dict:
    typo_fn = getattr(generators, "grade_typography", None)
    typo = typo_fn(grade) if callable(typo_fn) else {"base_pt": 12.0, "header_pt": 19.0, "svg_scale": 1.0}

    t = topic.lower()
    has_tall_visual = use_visual and any(
        k in t for k in ("time", "fraction", "shape", "ten frames", "counting", "more or less")
    )

    if has_tall_visual:
        cols = 2 if n_problems <= 12 else 3
    elif grade in ("Pre-K", "K") and n_problems <= 6:
        cols = 2
    elif n_problems <= 12:
        cols = 2
    else:
        cols = 3

    rows = max(1, math.ceil(n_problems / cols))
    grid_h = 615.0
    row_gap = 6 if rows >= 5 else 8
    gap = 8 if cols == 3 else 12
    cell_h = (grid_h - row_gap * max(rows - 1, 0)) / rows

    age_pt = float(typo["base_pt"])
    cap_pt = 9.8 if cell_h < 95 else (11.2 if cell_h < 130 else 17.5)
    font_size = round(min(age_pt, cap_pt), 1)

    svg_scale = float(typo.get("svg_scale", 1.0))
    base_svg = max(44, int(cell_h - (font_size * 2.4 + 14)))
    max_svg = max(44, min(int(cell_h - 32), int(base_svg * svg_scale)))

    return {
        "columns": cols,
        "rows": rows,
        "gap": gap,
        "row_gap": row_gap,
        "font_size": font_size,
        "header_pt": float(typo["header_pt"]),
        "show_visual": use_visual,
        "visual_align": "center" if (cols == 1 or has_tall_visual) else "left",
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


def _render_overlay_key_page(ws_pdf: bytes, pdata: Dict, total_worksheets: int, key_index: int) -> "_pdfmod.Document":
    """สร้างหน้าเฉลยแบบเขียนทับบนใบงานต้นฉบับ พร้อมระบุเลขหน้าต่อท้ายใบงาน (เช่น 21)"""
    key_doc = _pdfmod.open(stream=ws_pdf, filetype="pdf")
    page = key_doc[0]
    problems = pdata["problems"]
    layout = pdata["ctx"]["layout"]
    cols = max(1, int(layout["columns"]))
    rows = max(1, int(layout.get("rows", math.ceil(max(len(problems), 1) / cols))))

    margin_x = 36.0
    gap_x = float(layout.get("gap", 10))
    gap_y = float(layout.get("row_gap", 8))
    grid_left = margin_x
    grid_right = page.rect.width - margin_x
    grid_top = 148.0
    grid_bottom = page.rect.height - 54.0

    cell_w = (grid_right - gap_x * (cols - 1) - grid_left) / cols
    cell_h = (grid_bottom - gap_y * (rows - 1) - grid_top) / rows

    for idx, pr in enumerate(problems):
        r = idx // cols
        c = idx % cols
        if r >= rows:
            break
        cx = grid_left + c * (cell_w + gap_x)
        cy = grid_top + r * (cell_h + gap_y)
        box_w = min(84.0, max(56.0, cell_w * 0.35))
        box_h = 15.0
        x0 = cx + cell_w - box_w - 4.0
        y0 = cy + 3.0
        rect = _pdfmod.Rect(x0, y0, x0 + box_w, y0 + box_h)
        page.draw_rect(rect, color=(0.82, 0.1, 0.1), fill=(1.0, 0.96, 0.96), width=0.7)
        ans_txt = str(pr.get("answer", ""))[:12]
        page.insert_text((x0 + 3.5, y0 + 11.0), f"ANS: {ans_txt}", fontsize=7.5, color=(0.68, 0.05, 0.05))

    # ป้ายกำกับมุมขวาบนและเลขหน้าของโซนเฉลย (เริ่มที่ total_worksheets + 1)
    key_page_num = total_worksheets + key_index
    badge = _pdfmod.Rect(page.rect.width - 172, 26, page.rect.width - 36, 44)
    page.draw_rect(badge, color=(0.75, 0.08, 0.08), fill=(1.0, 0.92, 0.92), width=0.9)
    page.insert_text(
        (page.rect.width - 166, 38),
        f"ANSWER KEY · Page {key_page_num}",
        fontsize=8.5,
        color=(0.65, 0.04, 0.04),
    )
    return key_doc


def build_combined_overlay_pdf(pages_payload: List[Dict]) -> bytes:
    """
    รวมใบงานและเฉลยเป็นไฟล์เดียวแบบแยกโซน:
    - หน้า 1 .. N: ใบงานทั้งหมด
    - หน้า N+1 .. 2N: เฉลยแบบเขียนทับบนใบงาน (เรียงตามลำดับหน้า 1..N)
    """
    out = _pdfmod.open()
    rendered_worksheets: List[bytes] = []

    # 1) สร้างและแทรกหน้าใบงานทั้งหมดก่อน (หน้า 1 .. N)
    for pdata in pages_payload:
        ws_pdf = render_single_page_pdf(json.dumps(pdata["ctx"], ensure_ascii=False))
        rendered_worksheets.append(ws_pdf)
        ws_doc = _pdfmod.open(stream=ws_pdf, filetype="pdf")
        out.insert_pdf(ws_doc)

    # 2) ต่อด้วยหน้าเฉลยแบบเขียนทับทั้งหมด (เริ่มที่หน้า N+1)
    total_worksheets = len(pages_payload)
    for idx, (pdata, ws_pdf) in enumerate(zip(pages_payload, rendered_worksheets), start=1):
        key_doc = _render_overlay_key_page(
            ws_pdf=ws_pdf,
            pdata=pdata,
            total_worksheets=total_worksheets,
            key_index=idx,
        )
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
    n_problems = rec_n if auto_count else st.number_input("🔢 Problems", min_value=4, max_value=24, value=min(rec_n, 24))

    theme_name = st.selectbox("🎨 Theme", list(THEMES.keys()))
    use_visual = st.checkbox("🖼️ Use Visuals (SVG / Images)", value=True)

    st.divider()
    st.subheader("☁️ GitHub Image Library")
    storage = get_github_storage()
    selected_uris: List[str] = []

    if storage:
        cats = storage.list_categories()
        cat_choice = st.selectbox("Category", ["(None — SVG only)"] + cats + ["+ New Category"])
        new_cat = st.text_input("New category name", value="animals") if cat_choice == "+ New Category" else cat_choice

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

layout = compute_layout(grade, topic, int(n_problems), use_visual)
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
    st.caption(f"Worksheets: p.1–{pack_pages} · Overlay Answer Keys: p.{pack_pages + 1}–{pack_pages * 2}")
    if st.button("🚀 Generate Combined PDF", type="primary", use_container_width=True):
        payload = []
        blocked_sigs: Set[Tuple[str, str]] = set()
        with st.spinner(f"Building {pack_pages} worksheet pages + overlaid answer pages starting at p.{pack_pages + 1}..."):
            for i in range(pack_pages):
                p_seed = seed_val + (i * 7919)
                p_list = safe_generate_problems(
                    topic=topic,
                    n=int(n_problems),
                    level=grade,
                    use_visual=use_visual,
                    seed=p_seed,
                    custom_images=selected_uris if selected_uris else None,
                    blocked_sigs=blocked_sigs if len(blocked_sigs) < 300 else None,
                )
                for pr in p_list:
                    blocked_sigs.add(generators.normalize_problem_signature(pr.question, pr.answer))

                p_ctx = dict(preview_ctx)
                p_ctx["problems"] = [x.__dict__ for x in p_list]
                p_ctx["page_num"] = i + 1
                payload.append({"ctx": p_ctx, "problems": p_ctx["problems"]})
            st.session_state.combined_pdf = build_combined_overlay_pdf(payload)

    if st.session_state.combined_pdf:
        fname = f"{topic.lower().replace(' ', '_')}_g{grade}_{pack_pages}p_keys_from_p{pack_pages + 1}.pdf"
        st.download_button(
            "⬇️ Download Combined PDF",
            data=st.session_state.combined_pdf,
            file_name=fname,
            mime="application/pdf",
            use_container_width=True,
        )
