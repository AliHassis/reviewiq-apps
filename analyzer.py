# -*- coding: utf-8 -*-
"""
analyzer.py — ReviewIQ Apps Edition
محرك التحليل: Claude API (متقدم) + VADER/TextBlob (أساسي fallback)
بالإضافة إلى اقتراح الردود على التقييمات الحرجة وحساب مؤشر السمعة.
"""

import json
from collections import Counter
from datetime import datetime, timedelta

from utils import (
    APP_NEGATIVE_KEYWORDS,
    APP_POSITIVE_KEYWORDS,
    clean_text,
    detect_lang,
    find_critical_words,
)

MODEL_NAME = "claude-sonnet-4-6"

# تحميل كسول لمحركات المشاعر
try:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
    _VADER = SentimentIntensityAnalyzer()
except Exception:
    _VADER = None

try:
    from textblob import TextBlob
except Exception:
    TextBlob = None


# ----------------------------------------------------------------------------
# تصنيف المشاعر (أساسي)
# ----------------------------------------------------------------------------
def _sentiment_one(text, rating=None):
    """يرجع 'positive' / 'neutral' / 'negative' لنص واحد."""
    text = clean_text(text)
    # التقييم الرقمي له أولوية إن وُجد
    if rating is not None:
        try:
            r = float(rating)
            if r >= 4:
                return "positive"
            if r <= 2:
                return "negative"
            # 3 نجوم: نكمّل بالتحليل النصي
        except (ValueError, TypeError):
            pass

    if not text:
        return "neutral"

    lang = detect_lang(text)
    score = 0.0

    if lang == "en":
        if _VADER is not None:
            score = _VADER.polarity_scores(text)["compound"]
        elif TextBlob is not None:
            try:
                score = TextBlob(text).sentiment.polarity
            except Exception:
                score = 0.0
    else:
        # العربية: نعتمد على كلمات مفتاحية + TextBlob كاحتياط
        low = text.lower()
        pos = sum(1 for w in APP_POSITIVE_KEYWORDS["ar"] if w in low)
        neg = sum(1 for w in APP_NEGATIVE_KEYWORDS["ar"] if w in low)
        score = (pos - neg) * 0.3

    if score > 0.1:
        return "positive"
    if score < -0.1:
        return "negative"
    return "neutral"


def _extract_keywords(texts, keyword_map, top_n=10):
    """يستخرج الكلمات المفتاحية الأكثر تكراراً من القوائم المخصصة."""
    counter = Counter()
    joined = " ".join(clean_text(x).lower() for x in texts)
    for lang in ("ar", "en"):
        for kw in keyword_map.get(lang, []):
            c = joined.count(kw.lower())
            if c > 0:
                counter[kw] += c
    return [{"text": k, "count": v} for k, v in counter.most_common(top_n)]


def _build_recommendations(complaints, lang):
    """قواعد ثابتة لتوليد توصيات لفريق التطوير بناءً على الشكاوى."""
    recs = []
    comp_words = {c["text"].lower(): c["count"] for c in complaints}

    rules = {
        "ar": [
            (("crash", "تعطل", "يتوقف", "تهنيق", "freeze"),
             "إصلاح مشاكل الانهيار والتعليق أولوية قصوى للإصدار القادم."),
            (("slow", "lag", "بطيء", "ثقيل", "heavy"),
             "تحسين الأداء وسرعة الاستجابة لتقليل شكاوى البطء."),
            (("ads", "إعلانات", "اشتراك", "subscription", "غالي", "expensive"),
             "مراجعة نموذج الإعلانات/الاشتراكات لتحسين تجربة المستخدم."),
            (("battery", "بطارية", "drain"),
             "تحسين استهلاك البطارية في الخلفية."),
            (("confusing", "معقد", "صعب", "difficult"),
             "تبسيط الواجهة وتحسين سهولة الاستخدام (UX)."),
            (("bug", "error", "خطأ", "مشكلة", "broken", "لا يعمل"),
             "زيادة تغطية الاختبارات لمعالجة الأخطاء المتكررة."),
        ],
        "en": [
            (("crash", "تعطل", "يتوقف", "تهنيق", "freeze"),
             "Fixing crashes and freezes should be the top priority for the next release."),
            (("slow", "lag", "بطيء", "ثقيل", "heavy"),
             "Improve performance and responsiveness to reduce slowness complaints."),
            (("ads", "إعلانات", "اشتراك", "subscription", "غالي", "expensive"),
             "Review the ads/subscription model to improve user experience."),
            (("battery", "بطارية", "drain"),
             "Optimize background battery consumption."),
            (("confusing", "معقد", "صعب", "difficult"),
             "Simplify the UI and improve usability (UX)."),
            (("bug", "error", "خطأ", "مشكلة", "broken", "لا يعمل"),
             "Increase test coverage to address recurring bugs."),
        ],
    }

    for triggers, message in rules.get(lang, rules["en"]):
        if any(tw in comp_words for tw in triggers):
            recs.append(message)

    if not recs:
        recs.append(
            "حافظ على مستوى الجودة الحالي وراقب التقييمات الجديدة باستمرار."
            if lang == "ar"
            else "Maintain current quality level and keep monitoring new reviews."
        )
    return recs


def _build_summary(total, dist, complaints, praises, lang):
    """جملة تلخيصية تلقائية."""
    pos = dist.get("positive", 0)
    neg = dist.get("negative", 0)
    pos_pct = round(100 * pos / total) if total else 0
    neg_pct = round(100 * neg / total) if total else 0
    top_complaint = complaints[0]["text"] if complaints else "-"
    top_praise = praises[0]["text"] if praises else "-"

    if lang == "ar":
        return (
            f"تم تحليل {total} تقييم. {pos_pct}% إيجابي و{neg_pct}% سلبي. "
            f"أبرز شكوى: «{top_complaint}»، وأبرز إشادة: «{top_praise}»."
        )
    return (
        f"Analyzed {total} reviews. {pos_pct}% positive and {neg_pct}% negative. "
        f"Top complaint: '{top_complaint}', top praise: '{top_praise}'."
    )


# ----------------------------------------------------------------------------
# التحليل الأساسي (بدون Claude API)
# ----------------------------------------------------------------------------
def analyze_basic(texts, ratings=None, lang="ar"):
    """
    تحليل أساسي يعتمد على VADER/TextBlob + استخراج كلمات مفتاحية.
    يرجع dict: sentiments, complaints, praises, recommendations, summary.
    """
    texts = list(texts)
    if ratings is None:
        ratings = [None] * len(texts)
    ratings = list(ratings)
    if len(ratings) < len(texts):
        ratings += [None] * (len(texts) - len(ratings))

    sentiments = [
        _sentiment_one(txt, ratings[i] if i < len(ratings) else None)
        for i, txt in enumerate(texts)
    ]
    dist = Counter(sentiments)

    neg_texts = [texts[i] for i, s in enumerate(sentiments) if s == "negative"]
    pos_texts = [texts[i] for i, s in enumerate(sentiments) if s == "positive"]

    complaints = _extract_keywords(neg_texts or texts, APP_NEGATIVE_KEYWORDS)
    praises = _extract_keywords(pos_texts or texts, APP_POSITIVE_KEYWORDS)

    recommendations = _build_recommendations(complaints, lang)
    summary = _build_summary(len(texts), dist, complaints, praises, lang)

    return {
        "sentiments": sentiments,
        "complaints": complaints,
        "praises": praises,
        "recommendations": recommendations,
        "summary": summary,
        "distribution": dict(dist),
    }


# ----------------------------------------------------------------------------
# التحليل المتقدم (Claude API)
# ----------------------------------------------------------------------------
def analyze_with_claude(texts, api_key, lang="ar", ratings=None):
    """
    تحليل متقدم باستخدام Claude. عند الفشل يرجع تلقائياً للتحليل الأساسي.
    """
    basic = analyze_basic(texts, ratings=ratings, lang=lang)
    if not api_key:
        return basic

    try:
        import anthropic
    except Exception:
        return basic

    sample = [clean_text(x, 500) for x in list(texts)[:200] if clean_text(x)]
    if not sample:
        return basic

    joined = "\n".join(f"- {s}" for s in sample)

    if lang == "ar":
        prompt = (
            "حلّل تقييمات هذا التطبيق من وجهة نظر فريق التطوير. "
            "ركّز على الشكاوى المتعلقة بـ: الأداء، الاستقرار، الواجهة، استهلاك البطارية، "
            "الحجم، الاشتراكات، الخصوصية. وعلى الإشادات المتعلقة بـ: السرعة، التصميم، "
            "سهولة الاستخدام، الميزات، التحديثات. "
            "أعطِ توصيات عملية موجهة لفريق التطوير.\n\n"
            f"التقييمات:\n{joined}\n\n"
            "أرجع JSON فقط بالشكل التالي:\n"
            '{"complaints":[{"text":"...","count":N}],'
            '"praises":[{"text":"...","count":N}],'
            '"recommendations":["..."],"summary":"..."}'
        )
    else:
        prompt = (
            "Analyze this app's reviews from a development team's perspective. "
            "Focus on complaints about: performance, stability, UI, battery drain, "
            "size, subscriptions, privacy. And praises about: speed, design, "
            "ease of use, features, updates. "
            "Give actionable recommendations for the dev team.\n\n"
            f"Reviews:\n{joined}\n\n"
            "Return ONLY JSON in this shape:\n"
            '{"complaints":[{"text":"...","count":N}],'
            '"praises":[{"text":"...","count":N}],'
            '"recommendations":["..."],"summary":"..."}'
        )

    try:
        client = anthropic.Anthropic(api_key=api_key)
        resp = client.messages.create(
            model=MODEL_NAME,
            max_tokens=1500,
            messages=[{"role": "user", "content": prompt}],
        )
        raw = resp.content[0].text.strip()
        # استخراج JSON
        start = raw.find("{")
        end = raw.rfind("}")
        if start != -1 and end != -1:
            data = json.loads(raw[start : end + 1])
            # ندمج المشاعر من التحليل الأساسي (Claude لا يرجّعها للأفراد)
            return {
                "sentiments": basic["sentiments"],
                "complaints": data.get("complaints", basic["complaints"]),
                "praises": data.get("praises", basic["praises"]),
                "recommendations": data.get("recommendations", basic["recommendations"]),
                "summary": data.get("summary", basic["summary"]),
                "distribution": basic["distribution"],
            }
    except Exception:
        return basic

    return basic


# ----------------------------------------------------------------------------
# اقتراح الردود على التقييمات الحرجة
# ----------------------------------------------------------------------------
def generate_response_suggestions(reviews, api_key, lang="ar"):
    """
    reviews: قائمة نصوص تقييمات حرجة.
    يرجع: قائمة dicts {review, response, reason}.
    تتطلب مفتاح Claude API صالحاً.
    """
    out = []
    critical = []
    for r in reviews:
        words = find_critical_words(r)
        if words:
            critical.append((clean_text(r, 600), words))

    if not critical or not api_key:
        return out

    try:
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)
    except Exception:
        # رد قالبي احتياطي بدون API
        for text, words in critical:
            out.append({
                "review": text,
                "response": _fallback_response(lang),
                "reason": "، ".join(words),
            })
        return out

    for text, words in critical[:30]:
        if lang == "ar":
            prompt = (
                "أنت مسؤول دعم في فريق تطوير تطبيق. اكتب رداً رسمياً ومتعاطفاً "
                "(جملتان كحد أقصى) على هذا التقييم السلبي. الرد يجب أن يعتذر، "
                "ويطمئن المستخدم أن الفريق التقني يعمل على الحل. "
                f"التقييم: «{text}»\nأرجع نص الرد فقط دون مقدمات."
            )
        else:
            prompt = (
                "You are a support lead in an app dev team. Write a formal, "
                "empathetic reply (max two sentences) to this negative review. "
                "Apologize and reassure the user that the technical team is "
                f"working on it.\nReview: '{text}'\nReturn ONLY the reply text."
            )
        try:
            resp = client.messages.create(
                model=MODEL_NAME,
                max_tokens=300,
                messages=[{"role": "user", "content": prompt}],
            )
            reply = resp.content[0].text.strip()
        except Exception:
            reply = _fallback_response(lang)

        out.append({
            "review": text,
            "response": reply,
            "reason": "، ".join(words) if lang == "ar" else ", ".join(words),
        })

    return out


def _fallback_response(lang):
    if lang == "ar":
        return (
            "نعتذر عن هذه التجربة، فريقنا التقني يعمل على حل المشكلة في أقرب "
            "تحديث. نقدّر صبرك وملاحظتك القيّمة."
        )
    return (
        "We apologize for this experience. Our technical team is working on a "
        "fix in an upcoming update. We appreciate your patience and valuable feedback."
    )


# ----------------------------------------------------------------------------
# مؤشر السمعة (Reputation Score)
# ----------------------------------------------------------------------------
def compute_reputation_score(avg_rating, positive_pct, has_critical, recency_bonus):
    """
    الحساب:
    (avg_rating/5 × 40) + (positive_pct × 35) + (no_critical × 15) + (recency_bonus × 10)
    - positive_pct: نسبة بين 0 و1
    - has_critical: bool — وجود تقييمات حرجة
    - recency_bonus: 1 إذا تحسّن المتوسط في آخر 30 يوم، وإلا 0
    """
    try:
        avg_rating = float(avg_rating or 0)
    except (ValueError, TypeError):
        avg_rating = 0.0
    positive_pct = max(0.0, min(1.0, float(positive_pct or 0)))
    no_critical = 0 if has_critical else 1
    recency_bonus = 1 if recency_bonus else 0

    score = (
        (avg_rating / 5.0) * 40
        + positive_pct * 35
        + no_critical * 15
        + recency_bonus * 10
    )
    return round(max(0, min(100, score)))


def compute_recency_bonus(dates, ratings, overall_avg, window_days=30):
    """
    يرجع 1 إذا كان متوسط تقييمات آخر window_days أعلى من المتوسط العام.
    dates: قائمة كائنات تاريخ (datetime) أو None.
    """
    try:
        recent_ratings = []
        now = max((d for d in dates if d is not None), default=None)
        if now is None:
            return 0
        if not isinstance(now, datetime):
            return 0
        cutoff = now - timedelta(days=window_days)
        for d, r in zip(dates, ratings):
            if d is not None and isinstance(d, datetime) and d >= cutoff and r is not None:
                recent_ratings.append(float(r))
        if not recent_ratings:
            return 0
        recent_avg = sum(recent_ratings) / len(recent_ratings)
        return 1 if recent_avg > float(overall_avg or 0) else 0
    except Exception:
        return 0


def reputation_color(score):
    """لون البطاقة بناءً على المؤشر."""
    if score > 70:
        return "#2ecc71"  # أخضر
    if score >= 40:
        return "#f1c40f"  # أصفر
    return "#e74c3c"      # أحمر
