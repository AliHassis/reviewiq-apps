# -*- coding: utf-8 -*-
"""
exporter.py — ReviewIQ Apps Edition
تصدير التحليل إلى Excel (xlsxwriter) و PDF (fpdf2) مع دعم RTL عربي،
شعار/اسم التطبيق في الـ PDF، وأوراق إضافية للسمعة والردود المقترحة.
"""

import io
import os

import pandas as pd

FONT_PATH = os.path.join(os.path.dirname(__file__), "fonts", "Cairo-Regular.ttf")

# دعم تشكيل العربية و bidi (اختياري)
try:
    import arabic_reshaper
    from bidi.algorithm import get_display

    def _ar(text):
        try:
            return get_display(arabic_reshaper.reshape(str(text)))
        except Exception:
            return str(text)
except Exception:
    def _ar(text):
        return str(text)


# ----------------------------------------------------------------------------
# Excel
# ----------------------------------------------------------------------------
def export_excel(analysis, df=None, reputation=None, response_suggestions=None):
    """
    يرجع bytes لملف Excel.
    analysis: ناتج التحليل (complaints, praises, recommendations, summary, distribution)
    reputation: dict {score, details} (اختياري)
    response_suggestions: قائمة dicts {review, response, reason} (اختياري)
    """
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        wb = writer.book
        header_fmt = wb.add_format({"bold": True, "bg_color": "#1e293b",
                                    "font_color": "#ffffff", "border": 1})
        wrap_fmt = wb.add_format({"text_wrap": True, "valign": "top"})

        # ملخص
        summary_rows = [["Summary", analysis.get("summary", "")]]
        dist = analysis.get("distribution", {})
        for k, v in dist.items():
            summary_rows.append([f"Sentiment: {k}", v])
        df_summary = pd.DataFrame(summary_rows, columns=["Metric", "Value"])
        df_summary.to_excel(writer, sheet_name="Summary", index=False)
        _style_sheet(writer.sheets["Summary"], header_fmt, [30, 60])

        # الشكاوى
        df_comp = pd.DataFrame(analysis.get("complaints", []))
        if df_comp.empty:
            df_comp = pd.DataFrame(columns=["text", "count"])
        df_comp.to_excel(writer, sheet_name="Complaints", index=False)
        _style_sheet(writer.sheets["Complaints"], header_fmt, [40, 12])

        # الإشادات
        df_pra = pd.DataFrame(analysis.get("praises", []))
        if df_pra.empty:
            df_pra = pd.DataFrame(columns=["text", "count"])
        df_pra.to_excel(writer, sheet_name="Praises", index=False)
        _style_sheet(writer.sheets["Praises"], header_fmt, [40, 12])

        # التوصيات
        df_rec = pd.DataFrame({"Recommendation": analysis.get("recommendations", [])})
        df_rec.to_excel(writer, sheet_name="Recommendations", index=False)
        ws = writer.sheets["Recommendations"]
        ws.set_column(0, 0, 80, wrap_fmt)
        ws.write(0, 0, "Recommendation", header_fmt)

        # مؤشر السمعة (sheet إضافي)
        if reputation is not None:
            rep_rows = [["Reputation Score", reputation.get("score", "")]]
            for k, v in (reputation.get("details", {}) or {}).items():
                rep_rows.append([k, v])
            df_rep = pd.DataFrame(rep_rows, columns=["Metric", "Value"])
            df_rep.to_excel(writer, sheet_name="Reputation Score", index=False)
            _style_sheet(writer.sheets["Reputation Score"], header_fmt, [35, 25])

        # الردود المقترحة (sheet إضافي)
        if response_suggestions:
            df_resp = pd.DataFrame(response_suggestions)
            cols = [c for c in ["review", "reason", "response"] if c in df_resp.columns]
            df_resp = df_resp[cols] if cols else df_resp
            df_resp.to_excel(writer, sheet_name="Response Suggestions", index=False)
            ws = writer.sheets["Response Suggestions"]
            ws.set_column(0, 0, 50, wrap_fmt)
            ws.set_column(1, 1, 20, wrap_fmt)
            ws.set_column(2, 2, 50, wrap_fmt)
            for c, name in enumerate(df_resp.columns):
                ws.write(0, c, name, header_fmt)

        # البيانات الخام (عينة)
        if df is not None and not df.empty:
            df.head(200).to_excel(writer, sheet_name="Raw Data", index=False)

    output.seek(0)
    return output.getvalue()


def _style_sheet(ws, header_fmt, widths):
    for i, w in enumerate(widths):
        ws.set_column(i, i, w)


# ----------------------------------------------------------------------------
# PDF
# ----------------------------------------------------------------------------
def export_pdf(analysis, lang="ar", reputation=None, app_name=None,
               logo_path=None, response_suggestions=None):
    """
    يرجع bytes لملف PDF.
    app_name + logo_path: يظهران في header الصفحة الأولى.
    """
    from fpdf import FPDF
    from fpdf.enums import XPos, YPos

    rtl = lang == "ar"

    pdf = FPDF()
    pdf.add_page()

    # تسجيل خط Cairo لدعم العربية
    has_font = False
    if os.path.exists(FONT_PATH):
        try:
            pdf.add_font("Cairo", "", FONT_PATH, uni=True)
            pdf.set_font("Cairo", size=12)
            has_font = True
        except Exception:
            has_font = False
    if not has_font:
        pdf.set_font("Helvetica", size=12)

    font_name = "Cairo" if has_font else "Helvetica"

    def line(text, size=12, bold_color=None, h=8):
        pdf.set_font(font_name, size=size)
        if bold_color:
            pdf.set_text_color(*bold_color)
        else:
            pdf.set_text_color(20, 20, 20)
        txt = _ar(text) if rtl else str(text)
        align = "R" if rtl else "L"
        # new_x=LMARGIN يضمن إعادة المؤشر لليسار حتى لا ينفد العرض الأفقي
        pdf.multi_cell(0, h, txt, align=align,
                       new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    # ===== Header: شعار + اسم التطبيق =====
    if logo_path and os.path.exists(logo_path):
        try:
            pdf.image(logo_path, x=10, y=8, w=22)
            pdf.set_xy(35, 12)
        except Exception:
            pass
    if app_name:
        pdf.set_font(font_name, size=18)
        pdf.set_text_color(59, 130, 246)
        pdf.cell(0, 12, _ar(app_name) if rtl else str(app_name),
                 align="R" if rtl else "L", ln=1)
    title = "تقرير تحليل تقييمات التطبيق" if rtl else "App Reviews Analysis Report"
    pdf.set_font(font_name, size=14)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(0, 10, _ar(title) if rtl else title, align="R" if rtl else "L", ln=1)
    pdf.ln(4)

    # ===== مؤشر السمعة =====
    if reputation is not None:
        score = reputation.get("score", "-")
        lbl = "مؤشر السمعة" if rtl else "Reputation Score"
        line(f"{lbl}: {score}/100", size=16, bold_color=(46, 204, 113), h=10)
        pdf.ln(2)

    # ===== الملخص =====
    line("الملخص" if rtl else "Summary", size=14, bold_color=(59, 130, 246))
    line(analysis.get("summary", ""), size=11)
    pdf.ln(2)

    # ===== الشكاوى =====
    line("أبرز الشكاوى" if rtl else "Top Complaints", size=14, bold_color=(231, 76, 60))
    for c in analysis.get("complaints", [])[:10]:
        line(f"- {c.get('text','')} ({c.get('count',0)})", size=11)
    pdf.ln(2)

    # ===== الإشادات =====
    line("أبرز الإشادات" if rtl else "Top Praises", size=14, bold_color=(46, 204, 113))
    for p in analysis.get("praises", [])[:10]:
        line(f"- {p.get('text','')} ({p.get('count',0)})", size=11)
    pdf.ln(2)

    # ===== التوصيات =====
    line("توصيات لفريق التطوير" if rtl else "Recommendations", size=14,
         bold_color=(59, 130, 246))
    for r in analysis.get("recommendations", []):
        line(f"- {r}", size=11)

    # ===== الردود المقترحة =====
    if response_suggestions:
        pdf.add_page()
        line("الردود المقترحة" if rtl else "Suggested Responses", size=14,
             bold_color=(59, 130, 246))
        for item in response_suggestions[:30]:
            line(("التقييم: " if rtl else "Review: ") + item.get("review", ""), size=10)
            line(("الرد: " if rtl else "Reply: ") + item.get("response", ""),
                 size=10, bold_color=(46, 204, 113))
            pdf.ln(1)

    out = pdf.output(dest="S")
    if isinstance(out, str):
        return out.encode("latin-1")
    return bytes(out)
