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
SELECTION_MODES = ["All in Topic", "Pick 1", "Pick Multiple"]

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


def get_topic_subformats(topic: str) -> List[str]:
    fn = getattr(generators, "get_subformats", None)
    if callable(fn):
        return list(fn(topic))
    return ["Standard Horizontal", "Vertical Stack", "Missing Addend", "Mini Word Problems"]


def resolve_selected_subformats(topic: str, mode: str, single_pick: str, multi_pick: List[str]) -> List[str]:
    all_formats = get_topic_subformats(topic)
    if mode == "All in Topic":
        return all_formats
    if mode == "Pick 1":
        return [single_pick] if single_pick else [all_formats[0]]
    return list(multi_pick) if multi_pick else [all_formats[0]]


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
    sub_formats: Optional[List[str]] = None,
):
    sig = inspect.signature(generators.generate)
    kwargs = {"topic": topic, "n": n, "level": level, "use_visual": use_visual, "seed": seed}
    if "custom_images" in sig.parameters:
        kwargs["custom_images"] = custom_images
    if "blocked_sigs" in sig.parameters and blocked_sigs:
        kwargs["blocked_sigs"] = blocked_sigs
    if "sub_formats" in sig.parameters and sub_formats:
        kwargs["sub_formats"] = sub_formats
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


def _render_overlay_key_page(ws_pdf: bytes, pdata: Dict, key_index: int) -> "_pdfmod.Document":
    """สร้างหน้าเฉลยแบบเขียนทับบนใบงานต้นฉบับ โดยนับเลขหน้าเฉลยเริ่มที่ Page 1 เสมอ"""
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

    badge = _pdfmod.Rect(page.rect.width - 168, 26, page.rect.width - 36, 44)
    page.draw_rect(badge, color=(0.75, 0.08, 0.08), fill=(1.0, 0.92, 0.92), width=0.9)
    page.insert_text(
        (page.rect.width - 162, 38),
        f"ANSWER KEY · Page {key_index}",
        fontsize=8.5,
        color=(0.65, 0.04, 0.04),
    )
    return key_doc


def build_combined_overlay_pdf(pages_payload: List[Dict]) -> Tuple[bytes, List[bytes], List[bytes]]:
    """
    รวมใบงานและเฉลยเป็นไฟล์เดียวแบบแยกโซน:
    - หน้า 1 .. N: ใบงานทั้งหมด
    - หน้า N+1 .. 2N: เฉลยแบบเขียนทับ (ป้ายหน้าเฉลยเริ่มที่ Page 1 .. Page N)
    """
    out = _pdfmod.open()
    ws_pdfs: List[bytes] = []
    key_pdfs: List[bytes] = []

    for pdata in pages_payload:
        ws_pdf = render_single_page_pdf(json.dumps(pdata["ctx"], ensure_ascii=False))
        ws_pdfs.append(ws_pdf)
        out.insert_pdf(_pdfmod.open(stream=ws_pdf, filetype="pdf"))

    for idx, (pdata, ws_pdf) in enumerate(zip(pages_payload, ws_pdfs), start=1):
        key_doc = _render_overlay_key_page(ws_pdf=ws_pdf, pdata=pdata, key_index=idx)
        k_buf = io.BytesIO()
        key_doc.save(k_buf)
        key_pdfs.append(k_buf.getvalue())
        out.insert_pdf(key_doc)

    buf = io.BytesIO()
    out.save(buf)
    return buf.getvalue(), ws_pdfs, key_pdfs


def build_selected_pages_pdf(selected_labels: List[str], ws_pdfs: List[bytes], key_pdfs: List[bytes]) -> bytes:
    """คัดลอกเฉพาะหน้าที่เลือกจาก PDF ต้นฉบับโดยตรง — ขนาด 8.5×11 นิ้วเท่าเดิมทุกประการ"""
    out = _pdfmod.open()
    for label in selected_labels:
        if label.startswith("Worksheet Page "):
            idx = int(label.replace("Worksheet Page ", "").strip()) - 1
            if 0 <= idx < len(ws_pdfs):
                out.insert_pdf(_pdfmod.open(stream=ws_pdfs[idx], filetype="pdf"))
        elif label.startswith("Answer Key Page "):
            idx = int(label.replace("Answer Key Page ", "").strip()) - 1
            if 0 <= idx < len(key_pdfs):
                out.insert_pdf(_pdfmod.open(stream=key_pdfs[idx], filetype="pdf"))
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
st.session_state.setdefault("ws_pdfs", [])
st.session_state.setdefault("key_pdfs", [])
st.session_state.setdefault("showcase_pdf", None)

with st.sidebar:
    st.header("⚙️ Settings")
    grade = st.selectbox("🎓 Grade (US)", GRADES, index=2)
    topics_for_grade = get_grade_topics(grade)
    topic = st.selectbox("📚 Topic", topics_for_grade)

    all_subformats = get_topic_subformats(topic)
    sub_mode = st.radio("🧩 Sub-Format Scope", SELECTION_MODES, index=0)
    single_sub = all_subformats[0]
    multi_sub = list(all_subformats)

    if sub_mode == "Pick 1":
        single_sub = st.selectbox("Choose 1 sub-format", all_subformats)
    elif sub_mode == "Pick Multiple":
        multi_sub = st.multiselect(
            "Choose multiple sub-formats",
            options=all_subformats,
            default=all_subformats[: min(3, len(all_subformats))],
        )

    active_subformats = resolve_selected_subformats(topic, sub_mode, single_sub, multi_sub)
    st.caption(f"Active ({len(active_subformats)}): " + ", ".join(active_subformats[:3]) + ("..." if len(active_subformats) > 3 else ""))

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
        st.session_state.ws_pdfs = []
        st.session_state.key_pdfs = []
        st.session_state.showcase_pdf = None


st.title("📝 Worksheet Factory")

top_a, top_b, top_c = st.columns([1.4, 1.4, 2.2])
with top_a:
    font_family = st.selectbox("🔤 Font", FONT_OPTIONS, index=0)
with top_b:
    frame_style = st.selectbox("🖼️ Frame", FRAME_OPTIONS, index=1)
with top_c:
    st.caption(f"8.5×11 in · Grade **{grade}** · **{topic}** · Mode: **{sub_mode}** · Variant **#{st.session_state.variant}**")

layout = compute_layout(grade, topic, int(n_problems), use_visual)
seed_val = int(hashlib.md5(f"{topic}|{grade}|{sub_mode}|{','.join(active_subformats)}|{st.session_state.variant}|{n_problems}".encode()).hexdigest()[:8], 16)
problems = safe_generate_problems(
    topic=topic,
    n=int(n_problems),
    level=grade,
    use_visual=use_visual,
    seed=seed_val,
    custom_images=selected_uris if selected_uris else None,
    sub_formats=active_subformats,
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
        "subtitle": f"Grade {grade} · US Curriculum Practice ({sub_mode})",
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
    st.caption(f"Worksheets: p.1–{pack_pages} · Answer Keys: p.1–{pack_pages} (PDF p.{pack_pages + 1}–{pack_pages * 2})")
    if st.button("🚀 Generate Combined PDF", type="primary", use_container_width=True):
        payload = []
        blocked_sigs: Set[Tuple[str, str]] = set()
        with st.spinner(f"Building {pack_pages} worksheet pages + overlaid answer pages..."):
            for i in range(pack_pages):
                p_seed = seed_val + (i * 7919)
                rotated_formats = active_subformats[i % len(active_subformats):] + active_subformats[: i % len(active_subformats)]
                p_list = safe_generate_problems(
                    topic=topic,
                    n=int(n_problems),
                    level=grade,
                    use_visual=use_visual,
                    seed=p_seed,
                    custom_images=selected_uris if selected_uris else None,
                    blocked_sigs=blocked_sigs if len(blocked_sigs) < 300 else None,
                    sub_formats=rotated_formats,
                )
                for pr in p_list:
                    blocked_sigs.add(generators.normalize_problem_signature(pr.question, pr.answer, pr.sub_format))

                p_ctx = dict(preview_ctx)
                p_ctx["problems"] = [x.__dict__ for x in p_list]
                p_ctx["page_num"] = i + 1
                payload.append({"ctx": p_ctx, "problems": p_ctx["problems"]})
            combined_bytes, ws_list, key_list = build_combined_overlay_pdf(payload)
            st.session_state.combined_pdf = combined_bytes
            st.session_state.ws_pdfs = ws_list
            st.session_state.key_pdfs = key_list
            st.session_state.showcase_pdf = None

    if st.session_state.combined_pdf:
        fname = f"{topic.lower().replace(' ', '_')}_g{grade}_{pack_pages}p_keys_p1-{pack_pages}.pdf"
        st.download_button(
            "⬇️ Download Combined PDF",
            data=st.session_state.combined_pdf,
            file_name=fname,
            mime="application/pdf",
            use_container_width=True,
        )

    st.divider()
    st.subheader("🌟 Export Best Pages (Showcase PDF)")
    if st.session_state.ws_pdfs:
        ws_labels = [f"Worksheet Page {i}" for i in range(1, len(st.session_state.ws_pdfs) + 1)]
        key_labels = [f"Answer Key Page {i}" for i in range(1, len(st.session_state.key_pdfs) + 1)]
        all_labels = ws_labels + key_labels
        default_pick = ws_labels[:1]

        selected_pages = st.multiselect(
            "Select pages to showcase (exact 8.5×11 in)",
            options=all_labels,
            default=default_pick,
        )
        if st.button("📤 Export Selected Pages PDF", use_container_width=True, disabled=not selected_pages):
            st.session_state.showcase_pdf = build_selected_pages_pdf(
                selected_pages,
                st.session_state.ws_pdfs,
                st.session_state.key_pdfs,
            )

        if st.session_state.showcase_pdf:
            sfname = f"{topic.lower().replace(' ', '_')}_g{grade}_showcase_{len(selected_pages)}p.pdf"
            st.download_button(
                "⬇️ Download Showcase PDF",
                data=st.session_state.showcase_pdf,
                file_name=sfname,
                mime="application/pdf",
                use_container_width=True,
            )
    else:
        st.caption("Generate a pack first to pick specific pages for your showcase PDF.")
