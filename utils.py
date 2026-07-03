# -*- coding: utf-8 -*-
"""
utils.py — ReviewIQ Apps Edition
الترجمات (AR/EN)، كشف الأعمدة، الكلمات الحرجة، وقوائم الكلمات للتحليل الأساسي.
مخصص لمطوري التطبيقات وشركات البرمجيات.
"""

import re

# ----------------------------------------------------------------------------
# الكلمات الحرجة (تقييمات تحتاج رد فوري)
# ----------------------------------------------------------------------------
CRITICAL_WORDS_AR = [
    "تهنيق", "توقف", "تعطل", "اختراق", "بيانات", "خصوصية",
    "فيروس", "اشتراك", "خصم", "احتيال", "سرقة", "تجسس",
]

CRITICAL_WORDS_EN = [
    "crash", "freeze", "bug", "malware", "virus", "hack", "breach",
    "stolen", "fraud", "scam", "lag", "battery drain", "data loss",
    "not working", "broken", "corrupt", "delete", "lost data",
]

# ----------------------------------------------------------------------------
# كلمات التحليل الأساسي (إيجابي/سلبي) — مخصصة للتطبيقات
# ----------------------------------------------------------------------------
APP_NEGATIVE_KEYWORDS = {
    "ar": [
        "بطيء", "يتوقف", "ثقيل", "غالي", "معقد", "إعلانات", "تهنيق",
        "مشكلة", "سيء", "تعطل", "خطأ", "لا يعمل", "محبط", "صعب",
        "اشتراك", "خصم", "تعليق", "بطارية", "حجم", "مزعج",
    ],
    "en": [
        "slow", "crash", "heavy", "expensive", "confusing", "ads",
        "freeze", "bug", "lag", "broken", "error", "not working",
        "frustrating", "difficult", "subscription", "battery", "drain",
        "annoying", "glitch", "useless", "worst", "terrible",
    ],
}

APP_POSITIVE_KEYWORDS = {
    "ar": [
        "سريع", "سهل", "رائع", "ممتاز", "نظيف", "مفيد", "احترافي",
        "جميل", "بسيط", "مريح", "عملي", "سلس", "مستقر", "أنيق",
        "تحديث", "مميز", "أحببته", "يستحق", "ينصح",
    ],
    "en": [
        "fast", "easy", "great", "excellent", "clean", "useful",
        "professional", "beautiful", "simple", "smooth", "stable",
        "intuitive", "love", "amazing", "perfect", "helpful",
        "reliable", "recommend", "best", "awesome",
    ],
}

# ----------------------------------------------------------------------------
# الترجمات AR / EN
# ----------------------------------------------------------------------------
TRANSLATIONS = {
    "ar": {
        # عام
        "app_title": "ReviewIQ — محلل تقييمات التطبيقات",
        "app_subtitle": "تحليل ذكي لتقييمات مستخدمي تطبيقك على المتاجر",
        "language": "اللغة",
        "settings": "الإعدادات",
        "api_key_label": "مفتاح Claude API (اختياري)",
        "api_key_help": "أدخل مفتاح Claude API لتفعيل التحليل المتقدم واقتراح الردود.",
        "nav_collect": "1. جمع التقييمات",
        "nav_analyze": "2. التحليل",
        "nav_report": "3. التقرير",
        "navigation": "التنقل",
        # جمع التقييمات
        "collect_title": "جمع التقييمات",
        "collect_desc": "اختر مصدر بيانات تقييمات تطبيقك.",
        "data_source": "مصدر البيانات",
        "src_playstore": "Google Play (CSV)",
        "src_appstore": "App Store (CSV)",
        "src_custom": "ملف مخصص (CSV/Excel)",
        "upload_file": "ارفع الملف",
        "playstore_hint": "صدّر تقييمات تطبيقك من Google Play Console كملف CSV (مثال: com.whatsapp).",
        "appstore_hint": "صدّر تقييمات تطبيقك من App Store Connect كملف CSV.",
        "custom_hint": "ارفع ملف CSV أو Excel يحتوي على أعمدة التقييمات والنصوص.",
        "load_data": "تحميل البيانات",
        "data_loaded": "تم تحميل {n} تقييم بنجاح.",
        "no_data": "لا توجد بيانات محمّلة بعد. ارفع ملفاً من صفحة جمع التقييمات.",
        "preview": "معاينة البيانات",
        "col_mapping": "تعيين الأعمدة",
        "col_text": "عمود نص التقييم",
        "col_rating": "عمود التقييم (النجوم)",
        "col_date": "عمود التاريخ",
        "col_version": "عمود الإصدار",
        "col_none": "— لا يوجد —",
        # التحليل
        "analyze_title": "تحليل التقييمات",
        "analyze_desc": "نظرة شاملة على أداء تطبيقك من وجهة نظر المستخدمين.",
        "run_analysis": "تشغيل التحليل",
        "analyzing": "جاري التحليل...",
        "reputation_score": "مؤشر السمعة",
        "total_reviews": "إجمالي التقييمات",
        "avg_rating": "متوسط التقييم",
        "negative_pct": "نسبة السلبي",
        "positive_pct": "نسبة الإيجابي",
        "top_bad_version": "أعلى إصدار بشكاوى",
        "sentiment_dist": "توزيع المشاعر",
        "positive": "إيجابي",
        "neutral": "محايد",
        "negative": "سلبي",
        "top_complaints": "أبرز الشكاوى",
        "top_praises": "أبرز الإشادات",
        "recommendations": "توصيات لفريق التطوير",
        "summary": "الملخص",
        "keyword_sentiment": "خريطة الكلمات المفتاحية",
        "keyword_sentiment_help": "الكلمات بالأخضر تظهر أكثر في التقييمات الإيجابية، والحمراء في السلبية.",
        "period_comparison": "مقارنة الفترات",
        "period_comparison_help": "قارن أداء تطبيقك بين فترتين (مثلاً قبل وبعد تحديث).",
        "period_a": "الفترة الأولى",
        "period_b": "الفترة الثانية",
        "period_from": "من",
        "period_to": "إلى",
        "compare": "قارن",
        "metric": "المؤشر",
        "response_suggestions": "اقتراح ردود (AI)",
        "response_suggestions_help": "ردود مقترحة على التقييمات الحرجة — متاح عند إدخال مفتاح Claude API.",
        "suggested_response": "الرد المقترح",
        "copy": "نسخ",
        "critical_reviews_urgent": "تقييمات تحتاج رد فوري",
        "critical_reason": "السبب",
        "version_filter": "فلتر حسب الإصدار",
        "all_versions": "كل الإصدارات",
        "count": "العدد",
        "no_critical": "لا توجد تقييمات حرجة. أداء جيد!",
        # التقرير
        "report_title": "إنشاء التقرير",
        "report_desc": "صدّر تحليلك كملف Excel أو PDF احترافي.",
        "app_name": "اسم التطبيق",
        "app_name_ph": "مثال: تطبيقي الرائع",
        "upload_logo": "شعار التطبيق (اختياري)",
        "export_excel": "تصدير Excel",
        "export_pdf": "تصدير PDF",
        "download_excel": "تحميل ملف Excel",
        "download_pdf": "تحميل ملف PDF",
        "generating": "جاري إنشاء التقرير...",
        "run_analysis_first": "شغّل التحليل أولاً من صفحة التحليل.",
        # عام أخرى
        "error_loading": "تعذّر تحميل الملف: {err}",
        "error_generic": "حدث خطأ: {err}",
        "powered_by": "مدعوم بتحليل Claude AI",
    },
    "en": {
        "app_title": "ReviewIQ — App Reviews Analyzer",
        "app_subtitle": "Smart analysis of your app's user reviews from the stores",
        "language": "Language",
        "settings": "Settings",
        "api_key_label": "Claude API Key (optional)",
        "api_key_help": "Enter a Claude API key to enable advanced analysis and response suggestions.",
        "nav_collect": "1. Collect Reviews",
        "nav_analyze": "2. Analysis",
        "nav_report": "3. Report",
        "navigation": "Navigation",
        "collect_title": "Collect Reviews",
        "collect_desc": "Choose the data source for your app reviews.",
        "data_source": "Data Source",
        "src_playstore": "Google Play (CSV)",
        "src_appstore": "App Store (CSV)",
        "src_custom": "Custom file (CSV/Excel)",
        "upload_file": "Upload file",
        "playstore_hint": "Export your app reviews from Google Play Console as CSV (e.g. com.whatsapp).",
        "appstore_hint": "Export your app reviews from App Store Connect as CSV.",
        "custom_hint": "Upload a CSV or Excel file containing review ratings and text columns.",
        "load_data": "Load data",
        "data_loaded": "Loaded {n} reviews successfully.",
        "no_data": "No data loaded yet. Upload a file from the Collect page.",
        "preview": "Data preview",
        "col_mapping": "Column mapping",
        "col_text": "Review text column",
        "col_rating": "Rating (stars) column",
        "col_date": "Date column",
        "col_version": "Version column",
        "col_none": "— none —",
        "analyze_title": "Reviews Analysis",
        "analyze_desc": "A complete view of your app's performance from the users' perspective.",
        "run_analysis": "Run analysis",
        "analyzing": "Analyzing...",
        "reputation_score": "Reputation Score",
        "total_reviews": "Total Reviews",
        "avg_rating": "Average Rating",
        "negative_pct": "Negative %",
        "positive_pct": "Positive %",
        "top_bad_version": "Top Complained Version",
        "sentiment_dist": "Sentiment Distribution",
        "positive": "Positive",
        "neutral": "Neutral",
        "negative": "Negative",
        "top_complaints": "Top Complaints",
        "top_praises": "Top Praises",
        "recommendations": "Recommendations for the dev team",
        "summary": "Summary",
        "keyword_sentiment": "Keyword Sentiment Map",
        "keyword_sentiment_help": "Green words appear more in positive reviews, red in negative ones.",
        "period_comparison": "Period Comparison",
        "period_comparison_help": "Compare your app's performance between two periods (e.g. before/after an update).",
        "period_a": "Period A",
        "period_b": "Period B",
        "period_from": "From",
        "period_to": "To",
        "compare": "Compare",
        "metric": "Metric",
        "response_suggestions": "Response Suggestions (AI)",
        "response_suggestions_help": "Suggested replies to critical reviews — available with a Claude API key.",
        "suggested_response": "Suggested response",
        "copy": "Copy",
        "critical_reviews_urgent": "Reviews Needing Urgent Response",
        "critical_reason": "Reason",
        "version_filter": "Filter by version",
        "all_versions": "All versions",
        "count": "Count",
        "no_critical": "No critical reviews. Good performance!",
        "report_title": "Generate Report",
        "report_desc": "Export your analysis as a professional Excel or PDF file.",
        "app_name": "App name",
        "app_name_ph": "e.g. My Awesome App",
        "upload_logo": "App logo (optional)",
        "export_excel": "Export Excel",
        "export_pdf": "Export PDF",
        "download_excel": "Download Excel file",
        "download_pdf": "Download PDF file",
        "generating": "Generating report...",
        "run_analysis_first": "Run the analysis first from the Analysis page.",
        "error_loading": "Failed to load file: {err}",
        "error_generic": "An error occurred: {err}",
        "powered_by": "Powered by Claude AI analysis",
    },
}


def t(lang, key, **kwargs):
    """ترجمة مفتاح مع دعم التنسيق."""
    lang = lang if lang in TRANSLATIONS else "ar"
    text = TRANSLATIONS[lang].get(key, TRANSLATIONS["en"].get(key, key))
    if kwargs:
        try:
            text = text.format(**kwargs)
        except (KeyError, IndexError):
            pass
    return text


# ----------------------------------------------------------------------------
# كشف الأعمدة تلقائياً
# ----------------------------------------------------------------------------
_TEXT_HINTS = ["review", "text", "content", "comment", "body", "تقييم", "نص", "تعليق", "مراجعة"]
_RATING_HINTS = ["rating", "score", "star", "stars", "نجوم", "تقييم", "درجة"]
_DATE_HINTS = ["date", "time", "at", "تاريخ", "وقت"]
_VERSION_HINTS = ["version", "app_version", "appversion", "ver", "إصدار", "نسخة"]


def _find_column(columns, hints):
    """يبحث عن أول عمود يطابق أحد التلميحات."""
    cols_lower = {c: str(c).lower() for c in columns}
    for col, low in cols_lower.items():
        for h in hints:
            if h in low:
                return col
    return None


def detect_columns(columns):
    """يرجع dict باقتراحات الأعمدة: text, rating, date, version."""
    columns = list(columns)
    return {
        "text": _find_column(columns, _TEXT_HINTS),
        "rating": _find_column(columns, _RATING_HINTS),
        "date": _find_column(columns, _DATE_HINTS),
        "version": _find_column(columns, _VERSION_HINTS),
    }


# ----------------------------------------------------------------------------
# أدوات نصية
# ----------------------------------------------------------------------------
def detect_lang(text):
    """كشف بسيط للغة: عربي أم إنجليزي بناءً على وجود حروف عربية."""
    if not text:
        return "en"
    arabic = len(re.findall(r"[؀-ۿ]", str(text)))
    return "ar" if arabic > 0 else "en"


def find_critical_words(text, lang=None):
    """يرجع قائمة بالكلمات الحرجة الموجودة في النص."""
    if not text:
        return []
    low = str(text).lower()
    found = []
    words = CRITICAL_WORDS_AR + CRITICAL_WORDS_EN
    for w in words:
        if w.lower() in low:
            found.append(w)
    return found


def is_critical(text):
    """هل التقييم حرج (يحتوي كلمة حرجة)؟"""
    return len(find_critical_words(text)) > 0


def clean_text(text, max_len=2000):
    """تنظيف بسيط للنص: إزالة الفراغات الزائدة وتحديد الطول."""
    if text is None:
        return ""
    s = str(text).strip()
    s = re.sub(r"\s+", " ", s)
    return s[:max_len]
