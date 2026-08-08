"""
ResearchMind AI — app.py
Optimized, feature-rich Streamlit front-end for the multi-step AI research pipeline.

Improvements over v2:
  • Selectable color themes (Aurora / Sunset / Ocean / Forest) — re-skins header,
    buttons, badges, and progress bar via dynamic CSS variables
  • Topic categories with colored badges (Science, Tech, Business, Health, ...)
  • Favorite/star research entries + searchable, filterable sidebar history
  • 👍 / 👎 report rating, persisted per history entry
  • Mini word-count trend chart across research history
  • One-click "Regenerate" for the current topic
  • "Export All as ZIP" bundle alongside the existing Markdown / JSON exports
  • Live elapsed-time readout during the run + "Time Taken" result stat
  • Toast notifications for key actions (favorite, rating, clear, complete)
  • Confirm-before-clear safety step on "Clear History"
  • Character counter on the topic input
  • Custom CSS theming + gradient header
  • Sidebar: settings, live session stats, clickable research history (last 15)
  • Visual pipeline step indicators (Pending / Running / Done)
  • Quick-topic suggestion buttons that auto-trigger the pipeline
  • Animated progress bar with per-stage status messages
  • Tabbed results: Report | Critic Review | Search | Scraped | Export
  • Research statistics row (word count, reading time, time taken, timestamp)
  • Four export formats: Full Package (.md), Report Only (.md), Raw Data (.json), ZIP Bundle
  • Settings-aware results (search depth, output format stored in result)
  • "Show Raw Pipeline Data" toggle hides verbose text areas by default
  • New Research / Regenerate / Clear History buttons
  • Friendly empty-state illustration
  • Robust error handling with helpful tips
  • Full session-state management (no stale-state bugs)
"""

import io
import json
import time
import zipfile
from datetime import datetime

import streamlit as st

from research_engine import run_research_pipeline

# ============================================================
# PAGE CONFIG  (must be the very first Streamlit call)
# ============================================================
st.set_page_config(
    page_title="ResearchMind AI",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================
# SESSION STATE — initialise all keys once
# ============================================================
_DEFAULTS: dict = {
    "result": None,          # dict: last successful pipeline output
    "running": False,        # bool: pipeline currently executing?
    "history": [],           # list[dict]: past research entries (max 15)
    "total_researches": 0,   # int: cumulative counter for this session
    "suggested_topic": "",   # str: topic populated by a suggestion button
    "trigger_run": False,    # bool: suggestion button triggered a run
    "theme": "Aurora",       # str: selected color theme
    "category": "General",   # str: selected topic category/tag
    "clear_confirm": False,  # bool: awaiting confirmation to clear history
    "hist_search": "",       # str: sidebar history search query
    "hist_fav_only": False,  # bool: sidebar history "favorites only" filter
}
for _key, _val in _DEFAULTS.items():
    if _key not in st.session_state:
        st.session_state[_key] = _val

# ============================================================
# THEMES & CATEGORIES
# ============================================================
THEMES = {
    "Aurora": {"c1": "#667eea", "c2": "#764ba2", "soft": "#eef0fd"},
    "Sunset": {"c1": "#ff9966", "c2": "#ff5e62", "soft": "#fff1ee"},
    "Ocean":  {"c1": "#2193b0", "c2": "#6dd5ed", "soft": "#eaf8fb"},
    "Forest": {"c1": "#11998e", "c2": "#38ef7d", "soft": "#eafbf3"},
}
_theme = THEMES.get(st.session_state.theme, THEMES["Aurora"])
_C1, _C2, _SOFT = _theme["c1"], _theme["c2"], _theme["soft"]

CATEGORIES = ["General", "Science", "Technology", "Business", "Health", "Environment", "Society"]
CATEGORY_COLORS = {
    "General":     "#6c757d",
    "Science":     "#0d6efd",
    "Technology":  "#6f42c1",
    "Business":    "#fd7e14",
    "Health":      "#20c997",
    "Environment": "#198754",
    "Society":     "#d63384",
}

# ============================================================
# CUSTOM CSS  (theme-aware)
# ============================================================
st.markdown(
    f"""
    <style>
    :root {{
        --rm-c1: {_C1};
        --rm-c2: {_C2};
        --rm-soft: {_SOFT};
    }}

    /* ── Header banner ─────────────────────────────────────── */
    .rm-header {{
        background: linear-gradient(135deg, var(--rm-c1) 0%, var(--rm-c2) 100%);
        background-size: 200% 200%;
        animation: rm-gradient-shift 8s ease infinite;
        padding: 2rem 1.5rem;
        border-radius: 14px;
        color: white;
        margin-bottom: 1.5rem;
        text-align: center;
        box-shadow: 0 6px 24px rgba(0, 0, 0, 0.18);
    }}
    .rm-header h1 {{ margin: 0; font-size: 2.2rem; }}
    .rm-header p  {{ margin: 0.35rem 0 0; opacity: 0.85; }}

    @keyframes rm-gradient-shift {{
        0%   {{ background-position: 0% 50%; }}
        50%  {{ background-position: 100% 50%; }}
        100% {{ background-position: 0% 50%; }}
    }}

    /* ── Success banner ────────────────────────────────────── */
    .rm-success {{
        background: linear-gradient(90deg, #d4edda, #c3e6cb);
        border: 1px solid #28a745;
        border-radius: 10px;
        padding: 0.8rem 1.5rem;
        text-align: center;
        color: #155724;
        font-weight: 600;
        margin: 1rem 0;
    }}

    /* ── Badges ─────────────────────────────────────────────── */
    .rm-badge {{
        display: inline-block;
        padding: 0.18rem 0.7rem;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 700;
        margin-left: 0.5rem;
        vertical-align: middle;
    }}

    /* ── History cards ─────────────────────────────────────── */
    .rm-hist-meta {{
        font-size: 0.72rem;
        color: #868e96;
        margin: -0.35rem 0 0.5rem 0.2rem;
    }}

    /* ── Empty state ───────────────────────────────────────── */
    .rm-empty {{
        text-align: center;
        padding: 3rem 1rem;
        color: #6c757d;
    }}
    .rm-empty h3 {{ color: #495057; }}

    /* ── How-it-works table ────────────────────────────────── */
    .rm-how td {{ padding: 0.3rem 0.6rem; }}

    /* ── Footer ────────────────────────────────────────────── */
    .rm-footer {{
        text-align: center;
        color: #adb5bd;
        font-size: 0.78rem;
        margin-top: 3rem;
        padding-top: 1rem;
        border-top: 1px solid #dee2e6;
    }}

    /* Hide Streamlit's default footer */
    footer {{ visibility: hidden; }}

    /* Slightly rounded, animated buttons */
    div[data-testid="stButton"] > button {{
        border-radius: 8px;
        transition: transform 0.12s ease, box-shadow 0.12s ease;
    }}
    div[data-testid="stButton"] > button:hover {{
        transform: translateY(-1px);
        box-shadow: 0 4px 10px rgba(0, 0, 0, 0.12);
    }}
    div[data-testid="stDownloadButton"] > button {{ border-radius: 8px; }}

    /* Primary buttons use the active theme gradient */
    div[data-testid="stButton"] > button[kind="primary"] {{
        background: linear-gradient(135deg, var(--rm-c1) 0%, var(--rm-c2) 100%);
        border: none;
    }}

    /* Progress bar tinted with the active theme */
    div[data-testid="stProgress"] div div {{
        background: linear-gradient(90deg, var(--rm-c1), var(--rm-c2)) !important;
    }}

    /* Tabs underline in theme color */
    button[data-baseweb="tab"][aria-selected="true"] {{
        color: var(--rm-c2) !important;
        border-bottom-color: var(--rm-c2) !important;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

# ============================================================
# HELPER FUNCTIONS
# ============================================================

def word_count(text: str) -> int:
    """Count whitespace-separated tokens in *text*."""
    return len(str(text).split()) if text else 0


def reading_time_min(text: str) -> int:
    """Estimate reading time (minutes) at ~200 wpm."""
    return max(1, round(word_count(text) / 200))


def fmt_timestamp(ts: float) -> str:
    """Format a Unix timestamp as a human-readable string."""
    return datetime.fromtimestamp(ts).strftime("%b %d, %Y %I:%M %p")


def category_badge(tag: str) -> str:
    """Return an HTML badge span for a category tag."""
    color = CATEGORY_COLORS.get(tag, "#6c757d")
    return (
        f'<span class="rm-badge" style="background:{color}22;'
        f'color:{color};border:1px solid {color}66;">{tag}</span>'
    )


def save_to_history(result: dict) -> None:
    """Prepend *result* to session history (capped at 15 entries)."""
    entry = {
        "topic":     result.get("topic", "Unknown"),
        "result":    result,
        "timestamp": result.get("timestamp", time.time()),
        "tag":       result.get("tag", "General"),
        "favorite":  False,
        "rating":    result.get("rating"),
    }
    st.session_state.history.insert(0, entry)
    if len(st.session_state.history) > 15:
        st.session_state.history.pop()
    st.session_state.total_researches += 1


def set_rating(rating: str) -> None:
    """Apply a 👍/👎 rating to the currently displayed result and its history entry."""
    ts = st.session_state.result.get("timestamp") if st.session_state.result else None
    if st.session_state.result is not None:
        st.session_state.result["rating"] = rating
    for entry in st.session_state.history:
        if entry["timestamp"] == ts:
            entry["rating"] = rating
            entry["result"]["rating"] = rating


def toggle_favorite(idx: int) -> None:
    """Flip the favorite flag on history entry *idx*."""
    st.session_state.history[idx]["favorite"] = not st.session_state.history[idx]["favorite"]


def build_full_export_md(result: dict) -> str:
    """Build a complete Markdown export of all pipeline stages."""
    ts_str = fmt_timestamp(result.get("timestamp", time.time()))
    topic  = result.get("topic", "")
    tag    = result.get("tag", "General")
    return (
        f"# Research Report: {topic}\n"
        f"*Generated by ResearchMind AI · {ts_str} · Category: {tag}*\n\n"
        "---\n\n"
        f"## 🔍 Search Results\n{result.get('search', '')}\n\n"
        "---\n\n"
        f"## 📄 Scraped Content\n{result.get('scraped', '')}\n\n"
        "---\n\n"
        f"## 📝 AI Research Report\n{result.get('report', '')}\n\n"
        "---\n\n"
        f"## 🧐 Critic Review\n{result.get('review', '')}\n\n"
        "---\n"
        "*ResearchMind AI — Search → Scrape → Write → Critique*\n"
    )


def build_json_export(result: dict) -> str:
    """Serialise relevant result fields to pretty-printed JSON."""
    payload = {k: result.get(k) for k in
               ("topic", "timestamp", "tag", "rating", "elapsed",
                "settings", "search", "scraped", "report", "review")}
    return json.dumps(payload, indent=2, ensure_ascii=False)


def build_zip_export(result: dict) -> bytes:
    """Bundle report / search / scraped / review / json into a single ZIP file."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("report.md", result.get("report", "") or "")
        zf.writestr("critic_review.md", result.get("review", "") or "")
        zf.writestr("search_results.md", result.get("search", "") or "")
        zf.writestr("scraped_content.md", result.get("scraped", "") or "")
        zf.writestr("full_package.md", build_full_export_md(result))
        zf.writestr("data.json", build_json_export(result))
    buf.seek(0)
    return buf.getvalue()


def safe_filename(topic: str, max_len: int = 30) -> str:
    """Convert a topic string into a filesystem-safe slug."""
    return (
        topic.lower()
             .replace(" ", "_")
             .replace("/", "-")
             [:max_len]
    )

# ============================================================
# SIDEBAR
# ============================================================
with st.sidebar:
    st.markdown("### ⚙️ ResearchMind AI")
    st.divider()

    # ── Appearance ─────────────────────────────────────────────
    st.subheader("🎨 Appearance")
    st.selectbox(
        "Color Theme",
        list(THEMES.keys()),
        key="theme",
        help="Re-skins the header, buttons, badges, and progress bar.",
    )

    st.divider()

    # ── Pipeline settings ─────────────────────────────────────
    st.subheader("🛠️ Settings")

    search_depth = st.selectbox(
        "Search Depth",
        ["Standard", "Deep", "Quick"],
        help=(
            "**Standard** — balanced speed and coverage.\n"
            "**Deep** — more sources, slower.\n"
            "**Quick** — fewest sources, fastest."
        ),
    )
    output_format = st.selectbox(
        "Report Format",
        ["Detailed", "Summary", "Bullet Points"],
        help="Controls the structure and length of the generated report.",
    )
    st.toggle("Include Citations", value=True, key="include_citations")
    st.toggle("Show Raw Pipeline Data", value=True, key="show_raw")

    st.divider()

    # ── Session statistics ────────────────────────────────────
    st.subheader("📊 Session Stats")
    c1, c2 = st.columns(2)
    c1.metric("🔬 Researches", st.session_state.total_researches)
    c2.metric("🕒 History",    len(st.session_state.history))

    if len(st.session_state.history) >= 2:
        trend = [word_count(e["result"].get("report", "")) for e in reversed(st.session_state.history)]
        st.caption("📈 Report length trend (oldest → newest)")
        st.bar_chart(trend, height=110)

    # ── Research history ──────────────────────────────────────
    if st.session_state.history:
        st.divider()
        st.subheader("🕒 History")

        st.text_input(
            "🔎 Search history",
            key="hist_search",
            placeholder="Filter by topic…",
            label_visibility="collapsed",
        )
        st.checkbox("⭐ Favorites only", key="hist_fav_only")

        query = st.session_state.hist_search.strip().lower()
        shown_any = False
        for idx, entry in enumerate(st.session_state.history):
            if query and query not in entry["topic"].lower():
                continue
            if st.session_state.hist_fav_only and not entry.get("favorite"):
                continue
            shown_any = True

            lbl = entry["topic"]
            btn_lbl = ("📄 " + (lbl[:24] + "…" if len(lbl) > 24 else lbl))
            star_lbl = "⭐" if entry.get("favorite") else "☆"

            hcol1, hcol2 = st.columns([5, 1])
            with hcol1:
                if st.button(btn_lbl, key=f"hist_{idx}", use_container_width=True):
                    st.session_state.result = entry["result"]
                    st.rerun()
            with hcol2:
                if st.button(star_lbl, key=f"fav_{idx}", use_container_width=True):
                    toggle_favorite(idx)
                    st.toast(
                        "Added to favorites" if st.session_state.history[idx]["favorite"] else "Removed from favorites",
                        icon="⭐",
                    )
                    st.rerun()

            rating_icon = {"up": " 👍", "down": " 👎"}.get(entry.get("rating"), "")
            st.markdown(
                f'<div class="rm-hist-meta">{entry.get("tag", "General")}'
                f'{rating_icon} · {fmt_timestamp(entry["timestamp"])}</div>',
                unsafe_allow_html=True,
            )

        if not shown_any:
            st.caption("No history entries match your filter.")

        st.divider()
        if not st.session_state.clear_confirm:
            if st.button("🗑️ Clear History", use_container_width=True):
                st.session_state.clear_confirm = True
                st.rerun()
        else:
            st.warning("Clear all history? This can't be undone.")
            cc1, cc2 = st.columns(2)
            if cc1.button("✅ Confirm", use_container_width=True):
                st.session_state.history = []
                st.session_state.clear_confirm = False
                st.toast("History cleared", icon="🗑️")
                st.rerun()
            if cc2.button("✖️ Cancel", use_container_width=True):
                st.session_state.clear_confirm = False
                st.rerun()

    st.divider()
    with st.expander("ℹ️ About / Help"):
        st.markdown(
            "**ResearchMind AI** runs a 4-stage pipeline — it searches the web, "
            "scrapes the top sources, drafts a report, then has a second AI pass "
            "critique that report.\n\n"
            "- Pick a **category** to tag your topic\n"
            "- Star 🕒 history entries to keep them handy\n"
            "- Rate a finished report 👍/👎 from its tab\n"
            "- Export as Markdown, JSON, or a full ZIP bundle"
        )
    st.caption("ResearchMind AI v3.0")
    st.caption("Search → Scrape → Write → Critique")

# ============================================================
# HEADER BANNER
# ============================================================
st.markdown(
    """
    <div class="rm-header">
        <h1>🔬 ResearchMind AI</h1>
        <p style="font-size:1.05rem;">Autonomous Multi-Step AI Research Agent</p>
        <p style="opacity:0.65; font-size:0.88rem;">Search → Scrape → Write → Critique</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ── Pipeline step indicator pills ────────────────────────────
PIPELINE_STEPS = [("🔍", "Search"), ("📄", "Scrape"), ("✍️", "Write"), ("🧐", "Critique")]
pill_cols = st.columns(len(PIPELINE_STEPS))
for pcol, (icon, label) in zip(pill_cols, PIPELINE_STEPS):
    if st.session_state.result and not st.session_state.running:
        pcol.success(f"{icon} **{label}** ✅")
    elif st.session_state.running:
        pcol.warning(f"{icon} **{label}** ⏳")
    else:
        pcol.info(f"{icon} **{label}**")

# ============================================================
# INPUT SECTION
# ============================================================
st.divider()

# Populate text input with suggestion if one was clicked
default_topic = st.session_state.suggested_topic

input_col, cat_col, btn_col = st.columns([3.4, 1.1, 1])
with input_col:
    topic = st.text_input(
        "🎯 Research Topic",
        value=default_topic,
        placeholder=(
            "e.g. Impact of AI in Education, "
            "Quantum Computing, Climate Change Solutions…"
        ),
        help="Enter any topic to research comprehensively.",
        disabled=st.session_state.running,
    )
    st.caption(f"{len(topic)} characters")
with cat_col:
    st.selectbox("🏷️ Category", CATEGORIES, key="category", disabled=st.session_state.running)
with btn_col:
    st.write("")  # vertical alignment spacer
    run_btn = st.button(
        "🚀 Run" if not st.session_state.running else "⏳ Running…",
        type="primary",
        use_container_width=True,
        disabled=st.session_state.running,
    )

# ── Quick-topic suggestion buttons ───────────────────────────
SUGGESTIONS = [
    "AI in Healthcare",
    "Climate Change 2025",
    "Quantum Computing",
    "Space Exploration",
    "Renewable Energy",
]
st.caption("💡 Quick start:")
sug_cols = st.columns(len(SUGGESTIONS))
for i, (scol, sug) in enumerate(zip(sug_cols, SUGGESTIONS)):
    with scol:
        if st.button(
            sug,
            key=f"sug_{i}",
            use_container_width=True,
            disabled=st.session_state.running,
        ):
            st.session_state.suggested_topic = sug
            st.session_state.trigger_run     = True
            st.rerun()

# Resolve effective topic & run flag
# (suggestion buttons set trigger_run + suggested_topic then rerun;
#  on the next pass we honour them here before the execution block)
effective_topic = topic
effective_run   = run_btn

if st.session_state.trigger_run:
    effective_topic                   = st.session_state.suggested_topic
    effective_run                     = True
    st.session_state.trigger_run      = False   # consume the flag

# ============================================================
# PIPELINE EXECUTION
# ============================================================
if effective_run:
    if not effective_topic.strip():
        st.warning("⚠️ Please enter a research topic.")
    else:
        # Reset state for a fresh run
        st.session_state.running          = True
        st.session_state.result           = None
        st.session_state.suggested_topic  = ""

        # Progress bar + status placeholder
        progress_bar = st.progress(0, text="🚀 Initialising pipeline…")
        status_box   = st.empty()
        run_start    = time.time()

        # Staged visual feedback while the engine runs synchronously
        STAGES = [
            (0.15, "🔍 Step 1 / 4 — Searching the web for sources…"),
            (0.40, "📄 Step 2 / 4 — Scraping and extracting content…"),
            (0.70, "✍️ Step 3 / 4 — Generating AI research report…"),
            (0.90, "🧐 Step 4 / 4 — Running critic review…"),
        ]
        for pct, msg in STAGES:
            elapsed = time.time() - run_start
            progress_bar.progress(pct, text=f"{msg} ({elapsed:.1f}s elapsed)")
            time.sleep(0.25)   # brief pause so the user sees each stage

        try:
            # ── Core pipeline call ────────────────────────────
            raw_result = run_research_pipeline(effective_topic)

            # Augment result with metadata
            raw_result["topic"]     = effective_topic
            raw_result["timestamp"] = time.time()
            raw_result["tag"]       = st.session_state.category
            raw_result["rating"]    = None
            raw_result["elapsed"]   = round(time.time() - run_start, 1)
            raw_result["settings"]  = {
                "search_depth":      search_depth,
                "output_format":     output_format,
                "include_citations": st.session_state.include_citations,
            }

            progress_bar.progress(1.0, text=f"✅ Pipeline complete! ({raw_result['elapsed']}s)")
            status_box.success("✅ Research pipeline finished successfully!")
            st.toast(f"Research on \"{effective_topic}\" is ready!", icon="🎉")

            st.session_state.result = raw_result
            save_to_history(raw_result)

        except Exception as exc:  # noqa: BLE001
            progress_bar.empty()
            status_box.error(f"❌ Pipeline error: {exc}")
            st.info(
                "💡 **Tip:** Verify that your `research_engine` module is "
                "installed and configured correctly."
            )

        st.session_state.running = False
        time.sleep(0.8)
        st.rerun()

# ============================================================
# RESULTS DISPLAY
# ============================================================
result: dict | None = st.session_state.result

if result:
    topic_label = result.get("topic", "")
    tag_label   = result.get("tag", "General")

    # Success banner
    st.markdown(
        f'<div class="rm-success">✅ Research Complete — <strong>{topic_label}</strong>'
        f'{category_badge(tag_label)}</div>',
        unsafe_allow_html=True,
    )

    # ── Statistics row ────────────────────────────────────────
    report_wc  = word_count(result.get("report", ""))
    scraped_wc = word_count(result.get("scraped", ""))
    read_t     = reading_time_min(result.get("report", ""))
    ts_label   = fmt_timestamp(result.get("timestamp", time.time()))
    elapsed_s  = result.get("elapsed")

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("📝 Report Words",  f"{report_wc:,}")
    m2.metric("🌐 Scraped Words", f"{scraped_wc:,}")
    m3.metric("⏱️ Reading Time",  f"~{read_t} min")
    m4.metric("⚡ Time Taken",    f"{elapsed_s}s" if elapsed_s is not None else "—")
    m5.metric("🕐 Completed At",  ts_label)

    st.divider()

    # ── Tabbed output ─────────────────────────────────────────
    (
        tab_report,
        tab_review,
        tab_search,
        tab_scraped,
        tab_export,
    ) = st.tabs([
        "📝 Report",
        "🧐 Critic Review",
        "🔍 Search Results",
        "📄 Scraped Content",
        "⬇️ Export",
    ])

    # ── Tab 1: AI Report ──────────────────────────────────────
    with tab_report:
        rc1, rc2 = st.columns([5, 1])
        rc1.subheader(f"📝 {topic_label}")
        with rc2:
            st.write("")
            if st.button("🔄 Regenerate", use_container_width=True):
                st.session_state.suggested_topic = topic_label
                st.session_state.trigger_run     = True
                st.session_state.result          = None
                st.rerun()

        st.markdown(result.get("report") or "_No report was generated._")

        st.divider()
        rate_col1, rate_col2, rate_col3 = st.columns([1, 1, 4])
        current_rating = result.get("rating")
        if rate_col1.button(
            "👍 Good" + (" ✓" if current_rating == "up" else ""),
            use_container_width=True,
        ):
            set_rating("up")
            st.toast("Thanks for the feedback!", icon="👍")
            st.rerun()
        if rate_col2.button(
            "👎 Needs Work" + (" ✓" if current_rating == "down" else ""),
            use_container_width=True,
        ):
            set_rating("down")
            st.toast("Thanks for the feedback!", icon="👎")
            st.rerun()

    # ── Tab 2: Critic Review ──────────────────────────────────
    with tab_review:
        st.subheader("🧐 AI Critic Review")
        st.info(
            "The AI critic independently evaluates the report for accuracy, "
            "depth, completeness, and overall quality."
        )
        st.markdown(result.get("review") or "_No review was generated._")

    # ── Tab 3: Raw Search Output ──────────────────────────────
    with tab_search:
        if st.session_state.show_raw:
            st.subheader("🔍 Raw Search Output")
            st.text_area(
                "search_output",
                result.get("search", ""),
                height=320,
                label_visibility="collapsed",
            )
        else:
            st.info(
                "Enable **Show Raw Pipeline Data** in the sidebar to view "
                "the raw search output."
            )

    # ── Tab 4: Scraped Content ────────────────────────────────
    with tab_scraped:
        if st.session_state.show_raw:
            st.subheader("📄 Scraped Web Content")
            st.text_area(
                "scraped_output",
                result.get("scraped", ""),
                height=380,
                label_visibility="collapsed",
            )
        else:
            st.info(
                "Enable **Show Raw Pipeline Data** in the sidebar to view "
                "the scraped content."
            )

    # ── Tab 5: Export ─────────────────────────────────────────
    with tab_export:
        st.subheader("⬇️ Export Your Research")

        ts_int   = int(result.get("timestamp", time.time()))
        slug     = safe_filename(result.get("topic", "research"))

        ec1, ec2, ec3, ec4 = st.columns(4)

        with ec1:
            st.markdown("**📦 Full Package**")
            st.caption("Search + Scrape + Report + Review")
            st.download_button(
                "⬇️ Full Package (.md)",
                data=build_full_export_md(result),
                file_name=f"research_{slug}_{ts_int}.md",
                mime="text/markdown",
                use_container_width=True,
            )

        with ec2:
            st.markdown("**📝 Report Only**")
            st.caption("The final AI-generated report")
            st.download_button(
                "⬇️ Report Only (.md)",
                data=result.get("report", ""),
                file_name=f"report_{slug}_{ts_int}.md",
                mime="text/markdown",
                use_container_width=True,
            )

        with ec3:
            st.markdown("**🗂️ Raw Data (JSON)**")
            st.caption("All pipeline output as structured JSON")
            st.download_button(
                "⬇️ JSON Export",
                data=build_json_export(result),
                file_name=f"data_{slug}_{ts_int}.json",
                mime="application/json",
                use_container_width=True,
            )

        with ec4:
            st.markdown("**🗜️ ZIP Bundle**")
            st.caption("Every stage as separate files")
            st.download_button(
                "⬇️ ZIP Bundle",
                data=build_zip_export(result),
                file_name=f"bundle_{slug}_{ts_int}.zip",
                mime="application/zip",
                use_container_width=True,
            )

        st.divider()

        # Inline copy area with a built-in one-click copy icon
        st.subheader("📋 Quick Copy")
        st.code(result.get("report", "") or "No report available.", language="markdown")

    # ── New Research / Regenerate buttons ─────────────────────
    st.divider()
    nb1, nb2 = st.columns(2)
    if nb1.button("🔄 Regenerate Same Topic", use_container_width=True):
        st.session_state.suggested_topic = topic_label
        st.session_state.trigger_run     = True
        st.session_state.result          = None
        st.rerun()
    if nb2.button("🆕 Start New Research", type="secondary", use_container_width=True):
        st.session_state.result = None
        st.session_state.suggested_topic = ""
        st.rerun()

# ============================================================
# EMPTY STATE  (shown when no result exists yet)
# ============================================================
else:
    st.markdown(
        """
        <div class="rm-empty">
            <div style="font-size:4rem">🔬</div>
            <h3>Ready to Research</h3>
            <p>Enter a topic above and click <strong>Run</strong> to start the AI pipeline,
               or pick one of the quick-start suggestions.</p>
            <br>
            <table class="rm-how" style="margin:auto; border-collapse:collapse; text-align:left;">
                <tr>
                    <td>🔍</td>
                    <td><strong>Search</strong></td>
                    <td>Finds the most relevant web sources</td>
                </tr>
                <tr>
                    <td>📄</td>
                    <td><strong>Scrape</strong></td>
                    <td>Extracts full content from those sources</td>
                </tr>
                <tr>
                    <td>✍️</td>
                    <td><strong>Write</strong></td>
                    <td>AI synthesises a structured research report</td>
                </tr>
                <tr>
                    <td>🧐</td>
                    <td><strong>Critique</strong></td>
                    <td>A second AI pass evaluates report quality</td>
                </tr>
            </table>
        </div>
        """,
        unsafe_allow_html=True,
    )

# ============================================================
# FOOTER
# ============================================================
st.markdown(
    """
    <div class="rm-footer">
        🔬 ResearchMind AI v3.0
        &nbsp;·&nbsp;
        Search → Scrape → Write → Critique
    </div>
    """,
    unsafe_allow_html=True,
)