<div dir="rtl">

# 📱 ReviewIQ — نسخة تحليل تقييمات التطبيقات

**محلّل تقييمات ذكي مخصّص لمطوّري التطبيقات وشركات البرمجيات.**
يحوّل تقييمات مستخدمي تطبيقك على Google Play و App Store إلى رؤى عملية قابلة للتنفيذ.

> ReviewIQ — App Reviews Edition: A smart review analyzer for app developers and software companies that turns store reviews into actionable insights.

</div>

---

## ✨ المميزات | Features

- 📥 **استيراد التقييمات** من Google Play (CSV) و App Store (CSV) وملفات مخصّصة (CSV/Excel).
- 🏆 **مؤشر السمعة (Reputation Score)** من 0 إلى 100 يلخّص صحة تطبيقك في رقم واحد.
- 🗺️ **خريطة الكلمات المفتاحية (Keyword Sentiment Map)** — كل كلمة بلونها (أخضر = إيجابي، أحمر = سلبي).
- 📊 **مقارنة الفترات** (قبل/بعد تحديث) برسوم بيانية تفاعلية.
- 🤖 **اقتراح ردود بالذكاء الاصطناعي** على التقييمات الحرجة (يتطلب مفتاح Claude API).
- 🚨 **تنبيهات حرجة** لرصد التقييمات التي تحتاج رداً فورياً (انهيار، خصوصية، احتيال...).
- 🔢 **فلترة حسب إصدار التطبيق** لتحليل تقييمات نسخة معيّنة.
- 📄 **تصدير احترافي** إلى Excel و PDF مع شعار واسم التطبيق ودعم كامل للعربية (RTL).
- 🌙 **واجهة داكنة (Dark Theme)** ثنائية اللغة (عربي/إنجليزي).

---

## 🧱 المتطلبات | Requirements

- Python **3.10+**
- الحزم في `requirements.txt`

---

## 🚀 التثبيت والتشغيل | Installation & Run

```bash
# 1. استنساخ المشروع
git clone <repo-url>
cd reviewiq-apps

# 2. (اختياري) بيئة افتراضية
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. تثبيت الحزم
pip install -r requirements.txt

# 4. التشغيل
streamlit run app.py
```

ثم افتح المتصفح على `http://localhost:8501`.

### 🔑 مفتاح Claude API (اختياري)

لتفعيل التحليل المتقدم واقتراح الردود، أدخل مفتاح Claude API في الشريط الجانبي
(`st.text_input` من نوع `password`). بدون المفتاح يعمل التطبيق بالتحليل الأساسي
(VADER + TextBlob + استخراج كلمات مفتاحية).

الموديل المستخدم: `claude-sonnet-4-6`.

---

## 🧪 نسخة Demo

مجلد `demo/` يحتوي نسخة تجريبية مبسّطة (تحليل أساسي + مؤشر السمعة + خريطة الكلمات)
تُخفي الميزات المتقدمة (تصدير، ردود AI، الشعار) برسالة "متوفر في النسخة الكاملة".

```bash
cd demo
streamlit run app.py
```

---

## ☁️ النشر على Streamlit Cloud | Deploy

1. ارفع المشروع إلى مستودع GitHub.
2. اذهب إلى [share.streamlit.io](https://share.streamlit.io) وسجّل الدخول بحساب GitHub.
3. اختر المستودع والفرع، وحدّد `app.py` كملف رئيسي.
4. (اختياري) أضف `ANTHROPIC_API_KEY` في **Secrets** إن رغبت، أو اترك المستخدم يدخله من الواجهة.
5. اضغط **Deploy**.

---

## 📁 هيكل المشروع | Project Structure

```
reviewiq-apps/
├── app.py                      # الواجهة الرئيسية (3 صفحات)
├── analyzer.py                 # محرك التحليل (Claude + VADER/TextBlob)
├── exporter.py                 # تصدير Excel + PDF
├── utils.py                    # الترجمات، كشف الأعمدة، الكلمات الحرجة
├── scrapers/
│   ├── __init__.py
│   └── playstore_scraper.py    # قراءة CSV من Google Play
├── fonts/Cairo-Regular.ttf     # خط عربي للـ PDF
├── requirements.txt
├── README.md
└── demo/                       # النسخة التجريبية
    ├── app.py
    ├── analyzer.py
    ├── utils.py
    └── requirements.txt
```

---

## 📜 الترخيص | License

- الكود: **MIT License**.
- خط **Cairo**: مرخّص تحت [SIL Open Font License 1.1](https://scripts.sil.org/OFL) — © Google Fonts.

---

<div dir="rtl">

صُمّم بحب لمطوّري التطبيقات العرب ✦ بواسطة علي الهصيص.

</div>
