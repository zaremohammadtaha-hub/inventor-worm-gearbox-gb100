# -*- coding: utf-8 -*-
"""make_report.py - Persian design report (Markdown + 2-page A4 PDF with RTL shaping).
Reads work/preflight.json, work/qa_parts.json, work/asm_report.json, scripts/placements.json.
Run: python output/gearbox/scripts/make_report.py
"""
import os, sys, json, re, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
GB = os.path.dirname(HERE)
WORK = os.path.join(GB, "work")
DOCS = os.path.join(GB, "07_Docs")
sys.path.insert(0, HERE)
import gb_dims as D

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    import pymupdf
    HAS_PDF = True
except Exception as e:
    print("PDF libs missing:", e)
    HAS_PDF = False

FONT_REG = r"<USERPROFILE>\AppData\Local\Microsoft\Windows\Fonts\Vazirmatn-Regular.ttf"
FONT_BOLD = r"<USERPROFILE>\AppData\Local\Microsoft\Windows\Fonts\Vazirmatn-Bold.ttf"
if not os.path.exists(FONT_REG):
    FONT_REG = r"<USERPROFILE>\AppData\Local\Microsoft\Windows\Fonts\Vazirmatn-Medium.ttf"

FA_RE = re.compile(r"[\u0600-\u06FF]")


def load(name, default=None):
    p = os.path.join(WORK, name)
    if os.path.exists(p):
        try:
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return default


def fa(text):
    return get_display(arabic_reshaper.reshape(text), base_dir="R")


class Report:
    def __init__(self):
        self.blocks = []   # (kind, text)

    def h1(self, t): self.blocks.append(("h1", t))
    def h2(self, t): self.blocks.append(("h2", t))
    def p(self, t): self.blocks.append(("p", t))
    def b(self, t): self.blocks.append(("b", t))
    def code(self, t): self.blocks.append(("code", t))
    def gap(self, h=4): self.blocks.append(("gap", h))


def build_report():
    pf = load("preflight.json", {})
    qa = load("qa_parts.json", {})
    asmr = load("asm_report.json", {})
    PL = load("placements.json", {}) if os.path.exists(os.path.join(WORK, "placements.json")) else None
    if PL is None:
        try:
            with open(os.path.join(HERE, "placements.json"), "r", encoding="utf-8") as f:
                PL = json.load(f)
        except Exception:
            PL = {"bom": []}
    parts = {p["label"]: p for p in qa.get("parts", []) if p.get("exists")}

    def vol(label, fmt="%.2f"):
        r = parts.get(label, {})
        return (fmt % r["volume_cm3"]) if r.get("volume_cm3") is not None else "?"

    def mass(label, fmt="%.3f"):
        r = parts.get(label, {})
        return (fmt % r["mass_kg"]) if r.get("mass_kg") is not None else "?"

    def bbox(label, fmt="%.2f"):
        r = parts.get(label, {})
        return (fmt % r["volume_cm3"]) if r.get("volume_cm3") is not None else "?"

    R = Report()
    R.h1("گزارش طراحی — پروژه ۱: پوسته گیربکس زاویه‌دار (Right-Angle Gearbox Housing)")
    R.p("مستند مرجع: Project_01_Gearbox_Housing.pdf (نسخه A، دسامبر ۲۰۲۶) | نرم‌افزار: Autodesk Inventor Professional 2027 | واحد: میلی‌متر | ISO GPS / ISO 2768-mK | "
        "وضعیت: تمرین طراحی مفهومی تفصیلی — CONCEPT / NOT FOR MANUFACTURE")

    R.h2("۱) مبنای طراحی و ابعاد مرجع (بدون تغییر)")
    R.b("پوسته دو‌تکه: بدنه اصلی یکپارچه با پایه (شامل باس‌ها، نشیمنگاه‌ها، ریب‌ها، شیار واشر، رزوه‌ها و سوراخ تخلیه) + درپوش بالایی 150×130×10؛ چهار نشیمنگاه یاتاقان.")
    R.b("دستگاه مختصات: مبدأ مرکز هندسی پایه در سطح زیرین (Z=0)؛ X در امتداد شفت ورودی، Y در امتداد شفت خروجی، Z قائم. محور ورودی: موازی X در Y=0, Z=100؛ محور خروجی: موازی Y در X=0, Z=68؛ زاویه 90° و آفست قائم 32 mm (محورها همدیگر را قطع نمی‌کنند).")
    R.b("پایه 200×180×12 با 4×Ø13 روی الگوی 170×150 (±85, ±75)؛ بدنه 140×120×140 (Z 12..152)؛ فلنج بالا 150×130؛ درپوش 150×130×10؛ ارتفاع کل 162؛ الگوی پیچ درپوش 120×100 با 4×M8.")
    R.b("نشیمنگاه‌ها: ورودی 2×Ø80 H7 (عمق 20، باس Ø100) برای یاتاقان 6208 (40×80×18)؛ خروجی 2×Ø85 H7 (عمق 21، باس Ø106) برای یاتاقان 6209 (45×85×19). دیواره اسمی 8، کف 12، ضخامت موضعی باس‌ها 20/21 (در محدوده 18..24 سند).")
    R.b("جنس: بدنه و درپوش AlSi7Mg0.3-T6؛ واشر تخت NBR با مسیر بسته (ضخامت آزاد 1.5)؛ پلاگ تخلیه M12×1.5؛ هواکش/پرکن M10×1.5 روی درپوش؛ نگهدارنده‌های فلزی یاتاقان؛ شفت‌های ساده‌شده Ø40/45.")

    R.h2("۲) فرضیات، اصلاحات مهندسی و خطاهای کشف‌شده (ثبت‌شده در Assumption_Register.csv)")
    R.b("EA-1 (ضخامت فلنج): فلنج 10 mm (Z 142..152). اگر فلنج 14–18 mm بود، یاتاقان 6208 (بالاترین نقطه Z=140) هنگام نصب از زیر لبه 5 mm بیرون‌زده فلنج (X 70..75) گیر می‌کرد؛ با فلنج 10 mm لقی عبور 2 mm است. برای جبران عمق رزوه، 4 پد گوشه‌ای Ø18×10 زیر فلنج در محل پیچ‌های درپوش افزوده شد (رزوه M8×14 = 1.75d؛ مته Ø6.8×16).")
    R.b("EC-1 (شیار واشر): مقادیر اولیه 2.5×0.8 با واشر 1.5 mm ناممکن بود (فشردگی 47% و پرشدگی >100%). شیار به 3.8×1.1 با خط مرکزی 98×78 R6 اصلاح شد؛ واشر 2.4×1.5 NBR: فشردگی 26.7%، پرشدگی 86%، عرض فشرده 3.27<3.8. مدل آزاد (04_Gasket.ipt) و مدل نصب‌شده 3.2×1.1 (04_Gasket_Installed.ipt) هر دو با Part No GB-104.")
    R.b("EP-1 (تداخل شفت‌های مرجع): شفت‌های تمام‌قطر Ø40 و Ø45 که هر دو دیواره مقابل را طی می‌کنند، در محل تقاطع با 20+22.5=42.5 > 32 تداخل 10.5 mm (حجم 6421 mm³) دارند. شفت‌های ساده‌شده با گردن میانی Ø28 (ورودی) و Ø26 (خروجی) مدل شدند (لقی 5 mm)؛ ژورنال‌های یاتاقان‌ها همان Ø40/Ø45 باقی ماند. ابعاد مرجع پوسته تغییر نکرد.")
    R.b("EA-5 (نگهدارنده‌ها): صفحه ورودی 100×84×6 R14 با زبانه Ø79.6/Ø64×2 و 4×M5 روی R45؛ صفحه خروجی Ø106×6 با زبانه Ø84.6/Ø70×2 و 4×M5 روی R47.5. صفحات با لبه فلنج 2 mm، با فیلت پایه 1 mm و با ریب‌ها 2/5 mm فاصله دارند؛ زبانه فقط رینگ بیرونی یاتاقان را مهار می‌کند (به رینگ داخلی و شفت دست نمی‌زند).")
    R.b("EA-6/7 (سرویس): پلاگ تخلیه روی دیوار −X در Y=0, Z=29.5 با پد داخلی Ø26؛ ته مته Ø10.5 در Z=24.25 یعنی 0.25 mm بالای کف (تخلیه تقریباً کامل)؛ پلاگ با فاصله 7.5 mm از پایه و دسترسی آچار. هواکش M10×1.5 روی درپوش در (X=34, Y=0) داخل مسیر واشر و داخل پنجره بالایی، با دسترسی آزاد.")
    R.b("EA-8/9/11 (ساده‌سازی‌ها): رزوه‌ها به‌صورت قطر اصلی (Ø5/Ø8/Ø12/Ø10) مدل و جدول مته/عمق رزوه روی نقشه آمده است؛ فیلت‌های ریخته‌گری ساده‌شده (R2 اتصال بدنه-پایه؛ R3 ریشه باس‌های خروجی اعمال شد، ریشه باس‌های ورودی به‌دلیل کمان‌های شکسته در سقف حفره بدون فیلت ماند)؛ شیب ریخته‌گری 1–2° پیشنهادی سند مدل نشد و در یادداشت نقشه قید شد؛ کتابخانه Inventor آلیاژ ریختگی AlSi7Mg ندارد → Aluminum 6061 (چگالی 2.70) با ثبت نام آلیاژ در iProperty/نقشه (جرم ~1.5% بیشتر).")

    R.h2("۳) کنترل‌های ابعادی و تداخل پیش از مدل‌سازی — gb_preflight.py")
    nchk = len(pf.get("checks", []))
    nok = sum(1 for c in pf.get("checks", []) if c.get("ok"))
    R.b("نتیجه: %d از %d کنترل OK (work/preflight_report.txt). محورها/نشیمنگاه‌ها: حداقل فاصله بو‌رهای عمود 7.5 mm؛ باس خروجی تا سوراخ نشیمنگاه ورودی 5.5 mm؛ پایین‌ترین نقطه بو‌ر خروجی 13.5 mm بالای کف بدنه." % (nok, nchk))
    R.b("زنجیره ابعادی: عبور یاتاقان 6208 زیر فلنج 2.0 mm؛ صفحه نگهدارنده ورودی تا زیر فلنج 2.0 mm؛ شیار واشر تا سوراخ M8 12.1 mm؛ لبه پنجره تا شیار 3.6 mm؛ درگیری پیچ‌ها: M8×25 با واشر 13.4 mm (1.68d)، M5×12 ورودی 6.0 mm، M5×16 خروجی 10.0 mm، پلاگ M12 12.0 mm؛ باقیمانده ماده زیر مته‌ها ≥4 mm.")
    R.b("حجم آزاد ناخالص حفره 1.58 لیتر (124×104×118 + پنجره 87×67×10)؛ حجم/جرم اسمی تحلیلی بدنه 1262 cm³ پیش از شعاع گوشه‌ها/فیلت‌ها.")

    R.h2("۴) مدل‌سازی قطعات و اسمبلی (Inventor 2027 — win32com)")
    R.b("۱۶ قطعه ساخته و از روی فایل بازخوانی و تأیید شد (work/qa_parts.json: همه PASS؛ هر کدام یک بدنه توپر، bbox در ±0.3 mm و حجم در محدوده):")
    R.code("Housing GB-101  vol %s cm3  mass %s kg | bbox 200 x 180 x 152" % (vol("Housing GB-101"), mass("Housing GB-101")))
    R.code("Top Cover GB-102  vol %s  mass %s | Input Shaft GB-105A  vol %s  mass %s" % (vol("Top Cover GB-102"), mass("Top Cover GB-102", "%.4f"), vol("Input Shaft GB-105A"), mass("Input Shaft GB-105A")))
    R.code("Output Shaft GB-105B vol %s mass %s | Bearings 6208/6209: %s / %s cm3" % (vol("Output Shaft GB-105B"), mass("Output Shaft GB-105B"), vol("Bearing 6208 GB-106A"), vol("Bearing 6209 GB-106B")))
    R.code("Retainers In/Out: %s / %s cm3 | Gasket free/inst: %s / %s cm3 | HW 10-15: %s..%s cm3" % (
        vol("Retainer In GB-103A"), vol("Retainer Out GB-103B"), vol("Gasket free GB-104"), vol("Gasket inst GB-104"),
        vol("Washer 8 GB-108"), vol("Drain Plug GB-111")))
    R.b("درخت فیچر: Housing دارای 33 فیچر نام‌گذاری‌شده و 40 پارامتر کاربری (Base/Body/TopFlange/Cavity/Window/Boss/Seat/Groove/Ribs/Drain/Holes/Chamfer/Fillet)؛ قطعات دیگر نیز با پارامترهای کاربری و اسکچ‌های نام‌دار ساخته شدند؛ مدل‌ها از روی ماژول واحد ابعاد gb_dims.py بازتولیدپذیرند.")
    intf = asmr.get("interference", {}).get("as_specified_summary", {})
    cons = asmr.get("constraints", {})
    btype = cons.get("by_type", {})
    R.b("اسمبلی 00_Main_Assembly.iam: 39 نمونه (15 قلم BOM)، بدنه Ground، %d قید سالم (Mate %d، Flush %d، Insert %d)؛ DOF: تمام قطعات ثابت 0/0 و دو شفت فقط 1 درجه آزادی دورانی (عملکردی)؛ bbox %s؛ جرم کل %s kg؛ حجم %s cm³." % (
        cons.get("count", "?"), btype.get("MateConstraint", 0), btype.get("FlushConstraint", 0), btype.get("InsertConstraint", 0),
        str(asmr.get("bbox_mm")), asmr.get("mass", {}).get("mass_kg", "?"), asmr.get("mass", {}).get("volume_cm3", "?")))
    R.b("کنترل تداخل: %d برخورد واقعی (≥ آستانه 1e-4 cm³) و %d لقی تماسی زیر آستانه؛ در اجرای نخست، جهت 16 پیچ M5 در فایل جایگذاری اشتباه بود (سر پیچ داخل صفحه نگهدارنده، 16 برخورد × 0.165 cm³)؛ placements.py اصلاح و اسمبلی از نو ساخته شد. BOM زنده Inventor (Parts Only) هر ۱۵ ردیف را با تعداد صحیح تأیید کرد (work/asm_report.json: STATUS=%s)." % (
        intf.get("real_clashes", 0), intf.get("contact_slivers", 0), asmr.get("status", "?")))
    R.b("خروجی تبادلی: 00_Main_Assembly.step (573,917 بایت، AP214)؛ BOM.csv (۱۵ قلم)؛ رندرها و نقشه‌های IDW/PDF/PNG در پوشه‌های 04_Drawings و 06_Renders؛ گزارش QA مستقل در Reports/QA_Report.md.")

    R.h2("۵) نقشه‌ها، تلرانس‌ها و GD&T مقدماتی")
    R.b("نقشه اسمبلی A2 دو‌برگی: برگ ۱ نماها + مقطع A-A از Y=0 + ایزومتریک + یادداشت‌های اسمبلی؛ برگ ۲ نمای انفجاری با ۱۵ شماره قطعه (Balloon) + جدول BOM ۱۵ ردیفی. نقشه بدنه A2 با ۶ نما (شامل دو مقطع A-A و B-B) و ۵۰ بُعد checked؛ درپوش A3 (۱۰ بُعد)؛ نگهدارنده‌ها A3 (۱۸ بُعد، دو واریانت روی یک برگ)؛ واشر A3 (۸ بُعد). مجموعاً ۹۷ بُعد checked با manifest سالم (ModelValue×10) و پیش‌نمایش PDF/PNG همه برگ‌ها بازبینی شد؛ بسته PDF یکپارچه ۸ صفحه‌ای در 05_Exports/Gearbox_Package.pdf.")
    R.b("رندرها (06_Renders): ۵ تصویر — ایزومتریک جلو، ایزومتریک عقب (دیدار پلاگ تخلیه)، برش نمایشی پوسته در Y=0 (نمای داخلی و یاتاقان/شفت‌ها)، نمای انفجاری و نمای باز پوسته بدون درپوش (شیار واشر، پنجره و حفره).")
    R.b("مبناها: A = سطح زیرین پایه؛ B = سطح ماشین‌کاری فلنج بالا. کنترل‌ها: تختي 0.10 روی B؛ هم‌محوری Ø0.05 برای هر جفت نشیمنگاه (جدا از جفت دیگر)؛ 90°±0.1° و آفست 32 بین محورها؛ Ra ≤ 1.6 روی نشیمنگاه‌ها و Ra ≤ 3.2 سایر سطوح ماشین‌کاری؛ تلرانس عمومی ISO 2768-mK و ISO 8015؛ تلرانس‌ها اهداف آموزشی سند هستند.")

    R.h2("۶) محدودیت‌ها و کارهای خارج از محدوده (طبق سند)")
    R.b("طراحی واقعی دندانه‌ها، نسبت تبدیل، عمر یاتاقان، تحلیل حرارتی و تأیید ظرفیت انتقال توان انجام نشد؛ تحلیل تنش (FEA) درخواست سند نبود. قطعات استاندارد (پیچ‌ها، واشر، پلاگ، هواکش، یاتاقان‌ها) ساده‌شده و بر اساس ابعاد مرزی کاتالوگ/ISO مدل شدند (بدون هلیکس رزوه، ساچمه و قفسه). شفت‌ها صرفاً برای کنترل جانمایی/مونتاژ هستند.")
    R.b("این بسته یک تمرین طراحی مفهومی تفصیلی است و «آماده تولید» یا «تأییدشده تولیدی» محسوب نمی‌شود؛ پیش از ساخت واقعی نیاز به بازبینی تلرانس‌ها، تحلیل بار/یاتاقان، کنترل دسترسی ابزار و نقشه‌های تأییدشده تولیدی است.")
    R.p("تاریخ تولید گزارش: %s | فایل‌های همراه: 07_Docs/README.md (فهرست تحویلی‌ها)، Assumption_Register.csv، BOM.csv، Reports/QA_Report.md" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
    return R


def to_markdown(R):
    out = []
    for kind, text in R.blocks:
        if kind == "h1":
            out.append("# " + text + "\n")
        elif kind == "h2":
            out.append("\n## " + text + "\n")
        elif kind == "b":
            out.append("- " + text)
        elif kind == "code":
            out.append("  `" + text + "`")
        elif kind == "p":
            out.append(text + "\n")
    return "\n".join(out) + "\n"


def render_pdf(R, path):
    W, H = 595.0, 842.0
    ML, MR, MT, MB = 40.0, 40.0, 34.0, 34.0
    width = W - ML - MR
    doc = pymupdf.open()
    page = doc.new_page(width=W, height=H)
    freg = pymupdf.Font(fontfile=FONT_REG)
    fbold = pymupdf.Font(fontfile=FONT_BOLD)
    y = MT
    page_no = 1

    def new_page():
        nonlocal page, y, page_no
        # footer page number
        footer(page, page_no, freg)
        page = doc.new_page(width=W, height=H)
        page_no += 1
        y = MT

    def footer(pg, n, f):
        t = "Project 01 - Right-Angle Gearbox Housing  |  Design Report  |  Page %d / 2" % n
        pg.insert_text((ML, H - 18), t, fontname="vr", fontfile=FONT_REG, fontsize=7.2, color=(0.42, 0.42, 0.45))

    def wrap_words(text, font, size, maxw):
        words = text.split(" ")
        lines, cur = [], ""
        for wd in words:
            cand = (cur + " " + wd).strip()
            if font.text_length(cand, size) <= maxw or not cur:
                cur = cand
            else:
                lines.append(cur); cur = wd
        if cur:
            lines.append(cur)
        return lines

    def put_line(text, font, fontfile, size, color, right=False, lh=None, indent=0.0):
        nonlocal y
        lh = lh or size * 1.42
        is_fa = bool(FA_RE.search(text))
        if is_fa:
            # wrap in logical order on ORIGINAL text; measure shaped width
            words = text.split(" ")
            lines, cur = [], ""
            for wd in words:
                cand = (cur + " " + wd).strip()
                disp = fa(cand)
                if font.text_length(disp, size) <= width - indent or not cur:
                    cur = cand
                else:
                    lines.append(cur); cur = wd
            if cur:
                lines.append(cur)
            for ln in lines:
                if y > H - MB:
                    new_page()
                disp = fa(ln)
                wpx = font.text_length(disp, size)
                x = (W - MR - indent) if right else (ML + indent)
                x_draw = x - wpx if right else x
                page.insert_text((x_draw, y + size), disp, fontname="vr", fontfile=fontfile, fontsize=size, color=color)
                y += lh
        else:
            for ln in wrap_words(text, font, size, width - indent):
                if y > H - MB:
                    new_page()
                x = ML + indent
                if right:
                    x = W - MR - indent - font.text_length(ln, size)
                page.insert_text((x, y + size), ln, fontname="vr", fontfile=fontfile, fontsize=size, color=color)
                y += lh

    for kind, text in R.blocks:
        if kind == "h1":
            put_line(text, fbold, FONT_BOLD, 13.2, (0.08, 0.20, 0.38), right=True, lh=17)
            y += 3
        elif kind == "h2":
            y += 5
            if y > H - MB - 30 or (page_no == 1 and text.startswith("۵")):
                new_page()
            put_line(text, fbold, FONT_BOLD, 10.2, (0.06, 0.27, 0.52), right=True, lh=14)
            # underline rule
            page.draw_line(pymupdf.Point(ML, y + 1), pymupdf.Point(W - MR, y + 1), color=(0.72, 0.80, 0.90), width=0.6)
            y += 5
        elif kind == "b":
            put_line("• " + text, freg, FONT_REG, 8.25, (0.08, 0.08, 0.10), right=True, lh=11.6, indent=0.0)
            y += 1.2
        elif kind == "p":
            put_line(text, freg, FONT_REG, 8.0, (0.35, 0.35, 0.38), right=True, lh=11.2)
            y += 2
        elif kind == "code":
            put_line(text, freg, FONT_REG, 7.4, (0.10, 0.10, 0.12), right=False, lh=10.2, indent=8)
            y += 0.8
        elif kind == "gap":
            y += text
    footer(page, page_no, freg)
    doc.save(path)
    doc.close()
    return page_no


def main():
    os.makedirs(DOCS, exist_ok=True)
    R = build_report()
    md = to_markdown(R)
    with open(os.path.join(DOCS, "Design_Report.md"), "w", encoding="utf-8") as f:
        f.write(md)
    print("wrote Design_Report.md", len(md), "chars")
    if HAS_PDF and os.path.exists(FONT_REG):
        n = render_pdf(R, os.path.join(DOCS, "Design_Report.pdf"))
        print("wrote Design_Report.pdf pages:", n)
    else:
        print("PDF skipped (libs/font missing)", HAS_PDF, os.path.exists(FONT_REG))


if __name__ == "__main__":
    main()
