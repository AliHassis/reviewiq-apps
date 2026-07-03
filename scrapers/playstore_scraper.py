# -*- coding: utf-8 -*-
"""
playstore_scraper.py — ReviewIQ Apps Edition

في هذه النسخة المخصصة للتطبيقات، يُعامَل المصدر كـ CSV import فقط
(تقييمات مُصدّرة من Google Play Console) — بدون live scraping.
الدوال أدناه تقرأ ملف CSV وتوحّد أعمدته إلى مخطط موحّد.
"""

import io

import pandas as pd

# الأعمدة الشائعة في تصدير Google Play Console وما يقابلها
_PLAYSTORE_COLUMN_MAP = {
    "review text": "text",
    "review_text": "text",
    "reviewtext": "text",
    "content": "text",
    "review": "text",
    "body": "text",
    "star rating": "rating",
    "star_rating": "rating",
    "rating": "rating",
    "score": "rating",
    "review submit date and time": "date",
    "review_date": "date",
    "date": "date",
    "at": "date",
    "review last update date and time": "date",
    "app version name": "version",
    "app version code": "version",
    "app_version": "version",
    "version": "version",
    "reviewer language": "lang",
}


def load_playstore_csv(file_or_bytes, encoding="utf-8"):
    """
    يقرأ ملف CSV (مسار، file-like، أو bytes) ويرجع DataFrame خام.
    يجرّب عدة ترميزات شائعة في تصدير Google Play.
    """
    encodings = [encoding, "utf-16", "utf-8-sig", "latin-1"]
    last_err = None

    for enc in encodings:
        try:
            if isinstance(file_or_bytes, (bytes, bytearray)):
                buf = io.BytesIO(bytes(file_or_bytes))
                return pd.read_csv(buf, encoding=enc)
            # file-like قد يحتاج إعادة التموضع
            if hasattr(file_or_bytes, "seek"):
                file_or_bytes.seek(0)
            return pd.read_csv(file_or_bytes, encoding=enc)
        except Exception as e:  # noqa: BLE001
            last_err = e
            continue

    raise ValueError(f"تعذّر قراءة ملف CSV: {last_err}")


def normalize_playstore_df(df):
    """
    يوحّد أسماء أعمدة DataFrame إلى المخطط الموحّد:
    text, rating, date, version.
    الأعمدة غير المعروفة تبقى كما هي.
    """
    if df is None or df.empty:
        return df

    rename = {}
    for col in df.columns:
        key = str(col).strip().lower()
        if key in _PLAYSTORE_COLUMN_MAP:
            rename[col] = _PLAYSTORE_COLUMN_MAP[key]

    out = df.rename(columns=rename).copy()

    # إزالة الأعمدة المكررة بعد إعادة التسمية (نُبقي الأولى)
    out = out.loc[:, ~out.columns.duplicated()]
    return out
