# -*- coding: utf-8 -*-
"""
app.py — ReviewIQ Apps Edition
واجهة Streamlit مخصصة لمطوري التطبيقات وشركات البرمجيات.
3 صفحات: جمع التقييمات → التحليل → التقرير.
"""

import io
from datetime import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from analyzer import (
    analyze_basic,
    analyze_with_claude,
    compute_recency_bonus,
    compute_reputation_score,
    generate_response_suggestions,
    reputation_color,
)
from exporter import export_excel, export_pdf
from scrapers.playstore_scraper import load_playstore_csv, normalize_playstore_df
from utils import (
    APP_NEGATIVE_KEYWORDS,
    APP_POSITIVE_KEYWORDS,
    clean_text,
    detect_columns,
    find_critical_words,
    is_critical,
    t,
)

st.set_page_config(page_title="ReviewIQ — Apps", page_icon="📱", layout="wide")

# ----------------------------------------------------------------------------
# CSS — RTL + Dark Theme (لا يُعدَّل)
# ----------------------------------------------------------------------------
CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700&display=swap');

/* ===== الخط والاتجاه ===== */
html, body, [class="css"] { font-family: 'Cairo' !important; }
.main .block-container { direction: rtl; }

/* ===== الشريط الجانبي ===== */
[data-testid="stSidebar"] > div { direction: rtl; }
[data-testid="stSidebar"] { background-color: #1e293b; }
[data-testid="stSidebar"] * { color: #e2e8f0 !important; }
[data-testid="stSidebar"] .stRadio label { color: #cbd5e1 !important; }

/* ===== إخفاء عناصر Streamlit ===== */
[data-testid="stAppDeployButton"] { display: none; }
#MainMenu, footer { visibility: hidden; }
header { background-color: transparent !important; }

/* ===== الـ Slider ===== */
[data-testid="stSlider"] { direction: ltr; }

/* ===== زر فتح الـ Sidebar ===== */
[data-testid="collapsedControl"] {
    position: fixed !important; top: 15px !important; left: 15px !important;
    display: flex !important; visibility: visible !important; opacity: 1 !important;
    z-index: 999999 !important; background-color: #1e293b !important;
    border: 1px solid #334155 !important; border-radius: 8px !important;
}

/* ===== Dark Theme ===== */
.stApp { background-color: #0e1117; color: #fafafa; }
.stMetric {
    background-color: #1e293b !important;
    padding: 15px !important;
    border-radius: 10px !important;
    border: 1px solid #334155 !important;
}

/* ===== حقول الإدخال ===== */
.stTextInput input {
    background-color: #1e293b !important;
    color: #f1f5f9 !important;
    border: 1px solid #475569 !important;
    border-radius: 8px !important;
}
.stSelectbox div[data-baseweb="select"] {
    background-color: #1e293b !important;
    color: #f1f5f9 !important;
    border: 1px solid #475569 !important;
}
.stTextArea textarea {
    background-color: #1e293b !important;
    color: #f1f5f9 !important;
    border: 1px solid #475569 !important;
}

/* ===== Radio Buttons ===== */
[data-testid="stRadio"] input:checked + div {
    accent-color: #3b82f6 !important;
}
[data-testid="stRadio"] label {
    color: #cbd5e1 !important;
}

/* ===== File Uploader ===== */
[data-testid="stFileUploader"] {
    background-color: #1e293b !important;
    border: 1px dashed #475569 !important;
    border-radius: 8px !important;
}
[data-testid="stFileUploader"] * { color: #e2e8f0 !important; }

/* ===== الأزرار ===== */
.stButton button {
    background-color: #3b82f6 !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 8px !important;
    font-family: 'Cairo' !important;
}
.stButton button:hover {
    background-color: #2563eb !important;
}

/* ===== الجداول ===== */
[data-testid="stDataFrame"] { border: 1px solid #334155 !important; }

/* ===== Tabs ===== */
[data-testid="stTabs"] button {
    color: #94a3b8 !important;
    font-family: 'Cairo' !important;
}
[data-testid="stTabs"] button[aria-selected="true"] {
    color: #3b82f6 !important;
    border-bottom-color: #3b82f6 !important;
}

/* ===== Expander ===== */
[data-testid="stExpander"] {
    background-color: #1e293b !important;
    border: 1px solid #334155 !important;
    border-radius: 8px !important;
}
[data-testid="stExpander"] * { color: #e2e8f0 !important; }
</style>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# session_state defaults
# ----------------------------------------------------------------------------
def _init_state():
    defaults = {
        "lang": "ar",
        "api_key": "",
        "df": None,
        "cols": {},
        "analysis": None,
        "reputation": None,
        "response_suggestions": None,
        "app_name": "",
        "logo_bytes": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


_init_state()


# ----------------------------------------------------------------------------
# أدوات مساعدة
# ----------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def _read_file(file_bytes, name):
    """قراءة ملف مرفوع (CSV/Excel) إلى DataFrame."""
    lname = name.lower()
    if lname.endswith((".xlsx", ".xls")):
        return pd.read_excel(io.BytesIO(file_bytes))
    df = load_playstore_csv(file_bytes)
    return normalize_playstore_df(df)


def _get_series(df, cols, key):
    col = cols.get(key)
    if col and col in df.columns:
        return df[col]
    return None


def _parse_dates(series):
    if series is None:
        return None
    try:
        return pd.to_datetime(series, errors="coerce")
    except Exception:
        return None


def kpi_card(label, value, color="#3b82f6", sub=""):
    html = f"""
    <div style="background:#1e293b;border:1px solid #334155;border-radius:12px;
                padding:18px;text-align:center;">
      <div style="color:#94a3b8;font-size:13px;margin-bottom:6px;">{label}</div>
      <div style="color:{color};font-size:30px;font-weight:700;">{value}</div>
      <div style="color:#64748b;font-size:12px;">{sub}</div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# Sidebar
# ----------------------------------------------------------------------------
def sidebar():
    with st.sidebar:
        st.markdown("## 📱 ReviewIQ")
        lang = st.radio(
            t(st.session_state.lang, "language"),
            options=["ar", "en"],
            format_func=lambda x: "العربية" if x == "ar" else "English",
            index=0 if st.session_state.lang == "ar" else 1,
            horizontal=True,
        )
        st.session_state.lang = lang
        lng = lang

        st.markdown("---")
        st.markdown(f"### {t(lng, 'settings')}")
        st.session_state.api_key = st.text_input(
            t(lng, "api_key_label"),
            value=st.session_state.api_key,
            type="password",
            help=t(lng, "api_key_help"),
        )

        st.markdown("---")
        page = st.radio(
            t(lng, "navigation"),
            options=["collect", "analyze", "report"],
            format_func=lambda x: {
                "collect": t(lng, "nav_collect"),
                "analyze": t(lng, "nav_analyze"),
                "report": t(lng, "nav_report"),
            }[x],
        )
        st.markdown("---")
        st.caption(t(lng, "powered_by"))
    return page


# ----------------------------------------------------------------------------
# صفحة 1: جمع التقييمات
# ----------------------------------------------------------------------------
def page_collect():
    lng = st.session_state.lang
    st.title("📥 " + t(lng, "collect_title"))
    st.write(t(lng, "collect_desc"))

    source = st.radio(
        t(lng, "data_source"),
        options=["playstore", "appstore", "custom"],
        format_func=lambda x: {
            "playstore": t(lng, "src_playstore"),
            "appstore": t(lng, "src_appstore"),
            "custom": t(lng, "src_custom"),
        }[x],
        horizontal=True,
    )

    hint = {
        "playstore": t(lng, "playstore_hint"),
        "appstore": t(lng, "appstore_hint"),
        "custom": t(lng, "custom_hint"),
    }[source]
    st.info(hint)

    types = ["csv"] if source in ("playstore", "appstore") else ["csv", "xlsx", "xls"]
    uploaded = st.file_uploader(t(lng, "upload_file"), type=types)

    if uploaded is not None:
        try:
            df = _read_file(uploaded.getvalue(), uploaded.name)
            df = df.head(5000)  # حد أعلى للأمان
            st.session_state.df = df
            st.session_state.cols = detect_columns(df.columns)
            st.session_state.analysis = None  # إعادة تعيين عند تغيير البيانات
            st.success(t(lng, "data_loaded", n=len(df)))
        except Exception as e:  # noqa: BLE001
            st.error(t(lng, "error_loading", err=str(e)))

    df = st.session_state.df
    if df is not None and not df.empty:
        st.markdown(f"#### {t(lng, 'preview')}")
        st.dataframe(df.head(200), use_container_width=True)

        st.markdown(f"#### {t(lng, 'col_mapping')}")
        cols = list(df.columns)
        none_lbl = t(lng, "col_none")
        opts = [none_lbl] + [str(c) for c in cols]
        cur = st.session_state.cols

        def _idx(key):
            v = cur.get(key)
            return opts.index(str(v)) if v is not None and str(v) in opts else 0

        c1, c2 = st.columns(2)
        with c1:
            text_col = st.selectbox(t(lng, "col_text"), opts, index=_idx("text"))
            rating_col = st.selectbox(t(lng, "col_rating"), opts, index=_idx("rating"))
        with c2:
            date_col = st.selectbox(t(lng, "col_date"), opts, index=_idx("date"))
            version_col = st.selectbox(t(lng, "col_version"), opts, index=_idx("version"))

        st.session_state.cols = {
            "text": None if text_col == none_lbl else text_col,
            "rating": None if rating_col == none_lbl else rating_col,
            "date": None if date_col == none_lbl else date_col,
            "version": None if version_col == none_lbl else version_col,
        }


# ----------------------------------------------------------------------------
# صفحة 2: التحليل
# ----------------------------------------------------------------------------
def page_analyze():
    lng = st.session_state.lang
    st.title("📊 " + t(lng, "analyze_title"))
    st.write(t(lng, "analyze_desc"))

    df = st.session_state.df
    if df is None or df.empty:
        st.warning(t(lng, "no_data"))
        return

    cols = st.session_state.cols
    text_series = _get_series(df, cols, "text")
    if text_series is None:
        st.warning(t(lng, "no_data"))
        return

    # ===== فلتر حسب الإصدار =====
    version_series = _get_series(df, cols, "version")
    work_df = df
    if version_series is not None:
        versions = ["__all__"] + sorted(
            [str(v) for v in version_series.dropna().unique()][:100]
        )
        sel = st.selectbox(
            t(lng, "version_filter"),
            versions,
            format_func=lambda x: t(lng, "all_versions") if x == "__all__" else x,
        )
        if sel != "__all__":
            work_df = df[version_series.astype(str) == sel]

    texts = [clean_text(x) for x in _get_series(work_df, cols, "text").fillna("")]
    rating_series = _get_series(work_df, cols, "rating")
    ratings = list(pd.to_numeric(rating_series, errors="coerce")) if rating_series is not None else [None] * len(texts)
    date_series = _parse_dates(_get_series(work_df, cols, "date"))

    if st.button("▶️ " + t(lng, "run_analysis"), type="primary"):
        with st.spinner(t(lng, "analyzing")):
            api_key = st.session_state.api_key.strip()
            if api_key:
                analysis = analyze_with_claude(texts, api_key, lang=lng, ratings=ratings)
            else:
                analysis = analyze_basic(texts, ratings=ratings, lang=lng)
            st.session_state.analysis = analysis

            # حساب مؤشر السمعة
            avg_rating = float(pd.Series(ratings).dropna().mean()) if any(r is not None for r in ratings) else _rating_from_sentiment(analysis)
            dist = analysis.get("distribution", {})
            total = max(1, len(texts))
            positive_pct = dist.get("positive", 0) / total
            has_crit = any(is_critical(x) for x in texts)
            dates_list = list(date_series) if date_series is not None else [None] * len(texts)
            dates_list = [d.to_pydatetime() if isinstance(d, pd.Timestamp) and not pd.isna(d) else None for d in dates_list]
            rec_bonus = compute_recency_bonus(dates_list, ratings, avg_rating)
            score = compute_reputation_score(avg_rating, positive_pct, has_crit, rec_bonus)
            st.session_state.reputation = {
                "score": score,
                "details": {
                    "avg_rating": round(avg_rating, 2),
                    "positive_pct": round(positive_pct * 100, 1),
                    "has_critical": has_crit,
                    "recency_bonus": rec_bonus,
                },
            }

            # اقتراح الردود (لو API key موجود)
            if api_key:
                crit_reviews = [x for x in texts if is_critical(x)]
                st.session_state.response_suggestions = generate_response_suggestions(
                    crit_reviews, api_key, lang=lng
                )
            else:
                st.session_state.response_suggestions = None

    analysis = st.session_state.analysis
    if analysis is None:
        return

    # ===== بطاقات KPI =====
    _render_kpis(lng, texts, ratings, version_series, work_df, cols, analysis)

    st.markdown("---")

    # ===== توزيع المشاعر =====
    _render_sentiment_dist(lng, analysis)

    # ===== خريطة الكلمات المفتاحية =====
    _render_keyword_map(lng, texts, ratings, analysis)

    # ===== الشكاوى والإشادات والتوصيات =====
    _render_lists(lng, analysis)

    # ===== مقارنة الفترات =====
    if date_series is not None:
        _render_period_comparison(lng, work_df, cols, date_series)

    # ===== التنبيهات الحرجة =====
    _render_critical(lng, texts)

    # ===== اقتراح الردود =====
    _render_response_suggestions(lng)


def _rating_from_sentiment(analysis):
    dist = analysis.get("distribution", {})
    total = sum(dist.values()) or 1
    # تقدير متوسط تقييم من المشاعر
    score = (dist.get("positive", 0) * 5 + dist.get("neutral", 0) * 3 + dist.get("negative", 0) * 1) / total
    return score


def _render_kpis(lng, texts, ratings, version_series, work_df, cols, analysis):
    rep = st.session_state.reputation or {}
    score = rep.get("score", 0)
    color = reputation_color(score)

    total = len(texts)
    valid_ratings = [r for r in ratings if r is not None and not pd.isna(r)]
    avg = round(sum(valid_ratings) / len(valid_ratings), 2) if valid_ratings else "-"
    dist = analysis.get("distribution", {})
    neg_pct = round(100 * dist.get("negative", 0) / max(1, total))

    # أعلى إصدار بشكاوى
    top_bad_ver = "-"
    vseries = _get_series(work_df, cols, "version")
    if vseries is not None:
        neg_mask = [is_critical(x) or _is_negative(x, r) for x, r in zip(
            [clean_text(t) for t in _get_series(work_df, cols, "text").fillna("")],
            list(pd.to_numeric(_get_series(work_df, cols, "rating"), errors="coerce")) if _get_series(work_df, cols, "rating") is not None else [None] * len(work_df),
        )]
        try:
            bad_versions = pd.Series(vseries.astype(str).values)[pd.Series(neg_mask).values]
            if len(bad_versions) > 0:
                top_bad_ver = bad_versions.value_counts().idxmax()
        except Exception:
            top_bad_ver = "-"

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        kpi_card(t(lng, "reputation_score"), f"{score}", color, "/100")
    with c2:
        kpi_card(t(lng, "total_reviews"), f"{total}", "#3b82f6")
    with c3:
        kpi_card(t(lng, "avg_rating"), f"{avg}", "#f1c40f", "/5")
    with c4:
        kpi_card(t(lng, "negative_pct"), f"{neg_pct}%", "#e74c3c")
    with c5:
        kpi_card(t(lng, "top_bad_version"), f"{top_bad_ver}", "#95a5a6")


def _is_negative(text, rating):
    if rating is not None and not pd.isna(rating):
        try:
            return float(rating) <= 2
        except (ValueError, TypeError):
            pass
    low = str(text).lower()
    return any(w in low for w in APP_NEGATIVE_KEYWORDS["ar"] + APP_NEGATIVE_KEYWORDS["en"])


def _render_sentiment_dist(lng, analysis):
    st.markdown(f"### {t(lng, 'sentiment_dist')}")
    dist = analysis.get("distribution", {})
    labels = [t(lng, "positive"), t(lng, "neutral"), t(lng, "negative")]
    values = [dist.get("positive", 0), dist.get("neutral", 0), dist.get("negative", 0)]
    colors = ["#2ecc71", "#3b82f6", "#e74c3c"]
    fig = go.Figure(data=[go.Pie(labels=labels, values=values, marker=dict(colors=colors), hole=0.45)])
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e2e8f0"), height=320, margin=dict(t=10, b=10, l=10, r=10),
    )
    st.plotly_chart(fig, use_container_width=True)


def _render_keyword_map(lng, texts, ratings, analysis):
    st.markdown(f"### {t(lng, 'keyword_sentiment')}")
    st.caption(t(lng, "keyword_sentiment_help"))

    # حساب لون كل كلمة: تظهر أكثر في إيجابي (أخضر) أم سلبي (أحمر)
    pos_texts, neg_texts = [], []
    for txt, r in zip(texts, ratings):
        if _is_negative(txt, r):
            neg_texts.append(txt.lower())
        else:
            pos_texts.append(txt.lower())
    pos_joined = " ".join(pos_texts)
    neg_joined = " ".join(neg_texts)

    keywords = {}
    all_kw = (analysis.get("complaints", []) + analysis.get("praises", []))
    for item in all_kw:
        kw = item.get("text", "")
        if not kw:
            continue
        pc = pos_joined.count(kw.lower())
        nc = neg_joined.count(kw.lower())
        keywords[kw] = (pc, nc)

    if not keywords:
        st.info(t(lng, "no_critical"))
        return

    fig, ax = plt.subplots(figsize=(9, max(2.5, len(keywords) * 0.35)))
    fig.patch.set_facecolor("#0e1117")
    ax.set_facecolor("#0e1117")
    y = 0
    for kw, (pc, nc) in sorted(keywords.items(), key=lambda kv: -(kv[1][0] + kv[1][1])):
        if pc > nc:
            color = "#2ecc71"
        elif nc > pc:
            color = "#e74c3c"
        else:
            color = "#95a5a6"
        total = pc + nc
        ax.barh(y, total, color=color, edgecolor="none")
        ax.text(total + 0.2, y, kw, va="center", color="#e2e8f0", fontsize=11)
        y += 1
    ax.set_yticks([])
    ax.set_xlabel("count", color="#94a3b8")
    ax.tick_params(colors="#94a3b8")
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.invert_yaxis()
    st.pyplot(fig)
    plt.close(fig)


def _render_lists(lng, analysis):
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"### 🔴 {t(lng, 'top_complaints')}")
        comp = analysis.get("complaints", [])
        if comp:
            st.dataframe(pd.DataFrame(comp).rename(
                columns={"text": t(lng, "metric"), "count": t(lng, "count")}),
                use_container_width=True, hide_index=True)
        else:
            st.caption("-")
    with c2:
        st.markdown(f"### 🟢 {t(lng, 'top_praises')}")
        pra = analysis.get("praises", [])
        if pra:
            st.dataframe(pd.DataFrame(pra).rename(
                columns={"text": t(lng, "metric"), "count": t(lng, "count")}),
                use_container_width=True, hide_index=True)
        else:
            st.caption("-")

    st.markdown(f"### 💡 {t(lng, 'recommendations')}")
    for r in analysis.get("recommendations", []):
        st.markdown(f"- {r}")

    st.markdown(f"### 📝 {t(lng, 'summary')}")
    st.info(analysis.get("summary", ""))


def _render_period_comparison(lng, work_df, cols, date_series):
    st.markdown("---")
    st.markdown(f"### {t(lng, 'period_comparison')}")
    st.caption(t(lng, "period_comparison_help"))

    valid_dates = date_series.dropna()
    if valid_dates.empty:
        st.caption("-")
        return
    dmin = valid_dates.min().date()
    dmax = valid_dates.max().date()

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"**{t(lng, 'period_a')}**")
        a_from = st.date_input(t(lng, "period_from"), value=dmin, key="a_from", min_value=dmin, max_value=dmax)
        a_to = st.date_input(t(lng, "period_to"), value=dmin, key="a_to", min_value=dmin, max_value=dmax)
    with c2:
        st.markdown(f"**{t(lng, 'period_b')}**")
        b_from = st.date_input(t(lng, "period_from"), value=dmax, key="b_from", min_value=dmin, max_value=dmax)
        b_to = st.date_input(t(lng, "period_to"), value=dmax, key="b_to", min_value=dmin, max_value=dmax)

    if st.button("🔀 " + t(lng, "compare")):
        text_col = cols.get("text")
        rating_col = cols.get("rating")
        wd = work_df.copy()
        wd["_d"] = date_series.values

        def _stats(d1, d2):
            mask = (wd["_d"].dt.date >= d1) & (wd["_d"].dt.date <= d2)
            sub = wd[mask]
            n = len(sub)
            if n == 0:
                return {"n": 0, "avg": 0, "pos": 0, "neg": 0}
            rts = pd.to_numeric(sub[rating_col], errors="coerce") if rating_col else pd.Series([], dtype=float)
            avg = round(rts.mean(), 2) if not rts.empty else 0
            txts = [clean_text(x) for x in sub[text_col].fillna("")] if text_col else []
            res = analyze_basic(txts, ratings=list(rts), lang=lng)
            dist = res.get("distribution", {})
            pos = round(100 * dist.get("positive", 0) / max(1, n))
            neg = round(100 * dist.get("negative", 0) / max(1, n))
            return {"n": n, "avg": avg, "pos": pos, "neg": neg}

        sa = _stats(a_from, a_to)
        sb = _stats(b_from, b_to)

        metrics = [t(lng, "total_reviews"), t(lng, "avg_rating"), t(lng, "positive_pct"), t(lng, "negative_pct")]
        va = [sa["n"], sa["avg"], sa["pos"], sa["neg"]]
        vb = [sb["n"], sb["avg"], sb["pos"], sb["neg"]]

        fig = go.Figure()
        fig.add_trace(go.Bar(name=t(lng, "period_a"), x=metrics, y=va, marker_color="#3b82f6"))
        fig.add_trace(go.Bar(name=t(lng, "period_b"), x=metrics, y=vb, marker_color="#2ecc71"))
        fig.update_layout(
            barmode="group", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#e2e8f0"), height=380, margin=dict(t=20, b=20),
        )
        st.plotly_chart(fig, use_container_width=True)


def _render_critical(lng, texts):
    st.markdown("---")
    st.markdown(
        f"<div style='background:#7f1d1d;border:1px solid #b91c1c;border-radius:10px;"
        f"padding:14px;'><h3 style='color:#fee2e2;margin:0;'>🚨 "
        f"{t(lng, 'critical_reviews_urgent')}</h3></div>",
        unsafe_allow_html=True,
    )
    found = False
    for txt in texts[:500]:
        words = find_critical_words(txt)
        if words:
            found = True
            reason = "، ".join(words) if lng == "ar" else ", ".join(words)
            with st.expander(txt[:90] + ("..." if len(txt) > 90 else "")):
                st.write(txt)
                st.markdown(f"**{t(lng, 'critical_reason')}:** `{reason}`")
    if not found:
        st.success(t(lng, "no_critical"))


def _render_response_suggestions(lng):
    suggestions = st.session_state.response_suggestions
    st.markdown("---")
    st.markdown(f"### 🤖 {t(lng, 'response_suggestions')}")
    st.caption(t(lng, "response_suggestions_help"))

    if not st.session_state.api_key.strip():
        st.info(t(lng, "response_suggestions_help"))
        return
    if not suggestions:
        st.success(t(lng, "no_critical"))
        return

    for i, item in enumerate(suggestions):
        with st.expander(f"💬 {item.get('review', '')[:80]}"):
            st.markdown(f"**{t(lng, 'critical_reason')}:** `{item.get('reason','')}`")
            st.markdown(f"**{t(lng, 'suggested_response')}:**")
            st.text_area(
                t(lng, "suggested_response"),
                value=item.get("response", ""),
                key=f"resp_{i}",
                label_visibility="collapsed",
            )


# ----------------------------------------------------------------------------
# صفحة 3: التقرير
# ----------------------------------------------------------------------------
def page_report():
    lng = st.session_state.lang
    st.title("📄 " + t(lng, "report_title"))
    st.write(t(lng, "report_desc"))

    if st.session_state.analysis is None:
        st.warning(t(lng, "run_analysis_first"))
        return

    c1, c2 = st.columns(2)
    with c1:
        st.session_state.app_name = st.text_input(
            t(lng, "app_name"),
            value=st.session_state.app_name,
            placeholder=t(lng, "app_name_ph"),
        )
    with c2:
        logo = st.file_uploader(t(lng, "upload_logo"), type=["png", "jpg", "jpeg"])
        if logo is not None:
            st.session_state.logo_bytes = logo.getvalue()
            st.image(logo, width=120)

    analysis = st.session_state.analysis
    reputation = st.session_state.reputation
    suggestions = st.session_state.response_suggestions

    cc1, cc2 = st.columns(2)

    with cc1:
        if st.button("📊 " + t(lng, "export_excel"), type="primary"):
            with st.spinner(t(lng, "generating")):
                try:
                    data = export_excel(
                        analysis, df=st.session_state.df,
                        reputation=reputation, response_suggestions=suggestions,
                    )
                    st.download_button(
                        t(lng, "download_excel"), data=data,
                        file_name="reviewiq_report.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    )
                except Exception as e:  # noqa: BLE001
                    st.error(t(lng, "error_generic", err=str(e)))

    with cc2:
        if st.button("📄 " + t(lng, "export_pdf"), type="primary"):
            with st.spinner(t(lng, "generating")):
                try:
                    logo_path = None
                    if st.session_state.logo_bytes:
                        logo_path = "/tmp/_reviewiq_logo.png"
                        with open(logo_path, "wb") as f:
                            f.write(st.session_state.logo_bytes)
                    data = export_pdf(
                        analysis, lang=lng, reputation=reputation,
                        app_name=st.session_state.app_name or None,
                        logo_path=logo_path, response_suggestions=suggestions,
                    )
                    st.download_button(
                        t(lng, "download_pdf"), data=data,
                        file_name="reviewiq_report.pdf", mime="application/pdf",
                    )
                except Exception as e:  # noqa: BLE001
                    st.error(t(lng, "error_generic", err=str(e)))


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
def main():
    page = sidebar()
    if page == "collect":
        page_collect()
    elif page == "analyze":
        page_analyze()
    else:
        page_report()


if __name__ == "__main__":
    main()
