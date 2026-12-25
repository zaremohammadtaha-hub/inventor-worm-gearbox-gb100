# GB-100 — گیربکس کرم‌چرخ‌دندهٔ زاویه‌راست (نسبت ۱۰:۱)

**گیربکس کرم‌چرخ‌دندهٔ یک‌مرحله‌ای (مفهومی) با چرخ‌دندهٔ مزدوج بازسازی‌شده از پوشش TCA، پوستهٔ دو تکه، ۱۹ قلم BOM، ۱۰ مجموعه نقشه و بستهٔ تحلیل دوام / روان‌کاری / آزمون مجازی.**

![گیربکس کرم‌چرخ‌دنده GB-100 — نمای ایزومتریک جلو](media/hero.png)

![Autodesk Inventor 2027](https://img.shields.io/badge/Autodesk%20Inventor-2027-FF6A00)
![Status](https://img.shields.io/badge/status-concept%20demonstrator%20%C2%B7%20not%20for%20manufacture-important)
![License](https://img.shields.io/badge/license-not%20specified-lightgrey)

[English](README.md) | [فارسی](README.fa.md)

---

## نگاه کلی

| | |
|---|---|
| **کد پروژه** | GB-100 (`Project 01 — Right-Angle Gearbox Housing`) |
| **نوع** | گیربکس کرم‌چرخ‌دندهٔ زاویه‌راست یک‌مرحله‌ای: کرم روی شفت ورودی، چرخ‌دندهٔ مزدوج روی شفت خروجی، پوستهٔ دو تکه + درپوش بالا، نگهدارنده‌های بلبرینگ، واشر، کاسه‌نمدها، شیم‌ها و سخت‌افزار استاندارد |
| **بازنگری** | **Rev C2** (۲۰۲۶-۱۲-۲۳) — چرخ‌دندهٔ مزدوج، اجرای مجدد اسمبلی/تداخل/FEA، اصلاح ردهٔ اعلامی، اعتبارسنجی دوام و آزمون مجازی |
| **نسبت** | **۱۰ : ۱** (دقیقاً 0.1000) |
| **ردهٔ اعلامی (Rev C2)** | **0.16 kW در 1400 rpm ← 8.73 N·m خروجی** (کاهش‌یافته از 0.21 kW) |
| **ابزار** | Autodesk Inventor Professional 2027 · واحدها: mm، N·m، kW، rpm |
| **وضعیت** | **CONCEPT / FUNCTIONAL DEMONSTRATOR — NOT FOR MANUFACTURE · آزمون فیزیکی انجام نشده** |
| **طراح** | Taha Zare |

---

## معرفی

این گیربکس یک درایو کرم‌چرخ‌دندهٔ زاویه‌راست است که حول یک **چرخ‌دندهٔ مزدوج واقعی** ساخته شده:

- **بازسازی چرخ‌دنده (Rev C2)** — فلنک مزدوج کرم ZA با روش پوشش (envelope) کرم محاسبه و سپس به‌صورت سالید بومی CAD بازسازی شد: لافت ۱۱ مقطعی، الگوی ۲۰ دندانه، **نازک‌سازی 0.285 mm در هر فلنک** (لقی کل 0.57 mm)، شعاع ریشه 17.65 mm و نوک 21.2 mm. حجم چرخ‌دنده 12.714 cm³ و جرم آن 0.1119 kg.
- **رفتار روتور** — رانش کامل ±180° با **تداخل صفر**؛ نسبت دقیق 0.1000؛ پنجرهٔ بدون تداخل فاز چرخ‌دنده **±0.81°** با مرکز 0.003°− (تقسیم متقارن لقی).
- **ساختار** — پوسته، درپوش بالا، نگهدارنده‌های بلبرینگ ورودی/خروجی، واشر، شفت‌های ورودی و خروجی، بلبرینگ‌های 6208، کاسه‌نمدها، شیم‌ها، خارها و پیچ‌ها. اسمبلی: **۴۵ رخداد، ۱۹ قلم BOM، ۹۷ قید ساختاری + ۲ محرک حرکتی = ۹۹ قید (۰ ناسالم)**، جرم **10.5176 kg**.
- **تحلیل** — تماس TCA و فشار هرتز، تنش FE کرم و چرخ‌دنده، رده‌بندی/خستگی، روان‌کاری و فیلم حرارتی، دمای فلاش، عمر حفره‌شدن (pitting) و حساسیت آزمون مجازی.

---

## مشخصات کلیدی

| پارامتر | مقدار |
|---|---|
| نسبت | ۱۰ : ۱ |
| ردهٔ اعلامی (Rev C2) | 0.16 kW در 1400 rpm ← 8.73 N·m |
| اسمبلی | ۴۵ رخداد · ۱۹ قلم BOM · ۹۹ قید (۹۷ + ۲ محرک) · ۰ ناسالم |
| جرم / تداخل | 10.5176 kg · تداخل صفر در رانش کامل ±180° |
| چرخ‌دندهٔ کرم | لافت ۱۱ مقطعی، ۲۰ دندانه، نازک‌سازی 0.285 mm هر فلنک (لقی کل 0.57 mm)، ریشه 17.65، نوک 21.2؛ حجم 12.714 cm³، جرم 0.1119 kg |
| درگیری | نسبت 0.1000 دقیق · پنجرهٔ لقی ±0.81° با مرکز 0.003°− |
| TCA | نسبت تماس 1.58 · خط تماس 11.8 تا 26.1 mm · شعاع معادل 0.8 تا 10.5 mm |
| فشار هرتز | 354 MPa در نقطهٔ گام در 0.21 kW · باند 386 تا 580 MPa · پیک موضعی انتهای ریشه 1.02 تا 1.14 GPa |
| تحویلی‌ها | ۱۰ مجموعه نقشه (IDW + PDF + PNG + dims JSON) · PDF بستهٔ ۱۰ صفحه‌ای · STEP اسمبلی ۴۵ قطعه‌ای · QA + ۸ گزارش تحلیل |

---

## خلاصهٔ صحت‌سنجی و تحلیل

- **اسمبلی و حرکت** — اجرای مجدد پس از بازسازی چرخ‌دنده در Rev C2: ۴۵ رخداد، ۹۹ قید، ۰ ناسالم، تداخل صفر در رانش کامل ±180°، نسبت دقیقاً 0.1000، پنجرهٔ لقی ±0.81°. به [`reports/analysis/Motion_Report.md`](reports/analysis/Motion_Report.md) و [`reports/analysis/Torque_Report.md`](reports/analysis/Torque_Report.md) مراجعه کنید.
- **تحلیل تماس (TCA)** — [`reports/analysis/TCA/TCA_Report.md`](reports/analysis/TCA/TCA_Report.md) همراه با نمودارهای خط تماس، نسبت تماس، فشار هرتز و مقایسهٔ CAD با پروفیل مزدوج، `tca_results.json` و `flank_coordinates.csv`.
- **تنش / FEA** — [`reports/analysis/FEA_Report.md`](reports/analysis/FEA_Report.md) · [`Stress_Report.md`](reports/analysis/Stress_Report.md) و پوشهٔ `Stress/` (اسکریپت‌های FE کرم و چرخ‌دنده، JSON نتایج، نمودارهای فون‌میزس پیک/رده).
- **رده‌بندی، خستگی و دوام** — [`Durability_Rating_Report.md`](reports/analysis/Durability_Rating_Report.md) · `rating_fatigue_results.json` · `calc_rating_fatigue.py` · نمودارهای S–N و عمر pitting.
- **روان‌کاری و حرارت** — [`Lubrication_Report.md`](reports/analysis/Lubrication_Report.md) · [`Lubrication_Thermal_Film_Report.md`](reports/analysis/Lubrication_Thermal_Film_Report.md) · `lubrication_results.json` · نمودارهای ضخامت فیلم / دمای فلاش / حرارتی.
- **آزمون‌های مجازی** — [`Virtual_Test_Report.md`](reports/analysis/Virtual_Test_Report.md) · `virtual_tests_results.json` · `calc_virtual_tests.py`.
- **QA** — [`reports/qa/QA_Report_RevC2.md`](reports/qa/QA_Report_RevC2.md) (ممیزی مستقل، فقط-خواندنی و مبتنی بر فایل: بازمحاسبهٔ هر عدد از روی فایل‌های دیسک — متن PDF، متادیتای PNG، هدر STEP، مانیفست SHA-256، اسکن باینری iProperty) و [`QA_Closure.md`](reports/qa/QA_Closure.md).

---

## وضعیت، محدودیت‌ها و موارد باز

> **CONCEPT / FUNCTIONAL DEMONSTRATOR — NOT FOR MANUFACTURE.** هیچ نمونهٔ فیزیکی ساخته یا آزمون نشده است؛ همهٔ نتایج تحلیلی، عددی (TCA/FE) یا مجازی هستند.

- **آزمون فیزیکی انجام نشده** — هیچ آزمون بار، راندمان، حرارتی، صدا، ارتعاش، لقی یا دوام روی میز آزمون وجود ندارد.
- **ردهٔ اعلامی کاهش یافت.** Rev C2 ردهٔ اعلامی را **0.16 kW** تعیین می‌کند؛ زمینهٔ هرتز TCA (نقطهٔ گام 354 MPa در 0.21 kW، باند 386 تا 580 MPa، پیک موضعی انتهای ریشه 1.02 تا 1.14 GPa) باید همراه با گزارش دوام/رده‌بندی پیش از هر تصمیم کاربردی خوانده شود.
- **برخی رندرها مقدم بر Rev C2 هستند** — فایل `media/renders/06_Gearbox_Working_Animation.gif` و استیل‌های برش کاری `07…09` هنوز چرخ‌دندهٔ **قبل از بازسازی** را نشان می‌دهند. رندرهای `01…05` نمای اسمبلی فعلی هستند.
- **گزارش طراحی Rev A منسوخ است** — [`docs/basis/Design_Report.md`](docs/basis/Design_Report.md) گزارش اصلی Rev A است؛ سند حاکم بر تغییرات [`docs/basis/RevC_Addendum.md`](docs/basis/RevC_Addendum.md) (Rev C ← C2: چرخ‌دندهٔ مزدوج، ردهٔ اصلاح‌شده، اعتبارسنجی دوام/آزمون مجازی) به‌همراه گزارش QA Rev C2 است.
- **روش QA** — ممیزی QA یک بازبینی مستقل **مبتنی بر فایل** است (بدون نشست زندهٔ Autodesk Inventor COM)؛ بازرسی مجدد زندهٔ مدل پس از انتشار تکرار نشده است.
- **آمادهٔ تولید نیست** — تلرانس‌ها، مواد/انطباق‌ها طبق نقشه، مقدار و خنک‌کاری روان‌کار، جزئیات آب‌بندی و نقشه‌های ساخت نیازمند بازبینی رسمی آزادسازی هستند؛ ساخت چرخ‌دنده (هاب/سنگ‌زنی چرخ‌دندهٔ مزدوج) از نظر فرایندی اعتبارسنجی نشده است.
- **اسکریپت‌های اتوماسیون** در `automation/` (۴۸ فایل Python + `gb_dims.json`) نسخه‌های مرجع برای چیدمان اولیهٔ نویسنده هستند و کیت بازسازی یک‌کلیکی نیستند.

---

## ساختار مخزن

```text
inventor-worm-gearbox-gb100/
├─ cad/                              مدل بومی Inventor
│  ├─ 01_Models/                     ۱۱ فایل .ipt (پوسته، درپوش، نگهدارنده‌ها، واشر، شفت‌ها، بلبرینگ‌ها…)
│  ├─ 02_Hardware/                   ۹ فایل .ipt (خار، شیم، کاسه‌نمد، پیچ‌ها)
│  ├─ 03_Assembly/                   00_Main_Assembly.iam، Exploded_Display.iam
│  └─ 04_Drawings/                   ۱۰ فایل .idw + ۱۰ مانیفست *.dims.json
├─ docs/                             DESIGN_SPEC.md، basis/ (Design_Report Rev A، RevC_Addendum،
│                                    Assumption_Register، BOM.csv، مانیفست تحویلی‌ها)
├─ drawings/                         ۱۰ PDF + ۱۰ PNG، 00_Main_Assembly_Drawing_s1/s2.png، Gearbox_Package.pdf
├─ exports/                          00_Main_Assembly.step
├─ media/                            hero.png، renders/ (۹ تصویر از جمله گیف انیمیشن)
├─ reports/
│  ├─ analysis/                      TCA/، Stress/، ۸ گزارش Markdown، JSON نتایج، نمودارها، اسکریپت‌های محاسبه
│  └─ qa/                            QA_Report_RevC2.md، QA_Closure.md
└─ automation/                       ۴۸ اسکریپت Python + gb_dims.json (نسخهٔ مرجع)
```

موارد مستثنی‌شده از انتشار: پوشهٔ موقت `work/`، `08_Reports/`، `progress.html/json`، `OldVersions/`، `*.bak`، `*.000N.*`، لاگ‌های بیلد و فایل‌های تکراری.

---

## تحویلی‌ها

| تحویلی | مسیر |
|---|---|
| بستهٔ نقشه‌ها (۱۰ مجموعه، PDF ۱۰ صفحه‌ای) | [`drawings/Gearbox_Package.pdf`](drawings/Gearbox_Package.pdf) |
| نقشهٔ اسمبلی اصلی (۲ شیت A2، ۱۹ قلم BOM، ۱۱ بعد کنترل‌شده) | [`drawings/00_Main_Assembly_Drawing.pdf`](drawings/00_Main_Assembly_Drawing.pdf) · [شیت ۱](drawings/00_Main_Assembly_Drawing_s1.png) · [شیت ۲](drawings/00_Main_Assembly_Drawing_s2.png) |
| نقشه‌های قطعات | پوسته `01`، درپوش بالا `02`، نگهدارنده‌ها `03`، واشر `04`، شفت‌ها `05a/05b`، چرخ‌دنده `08`، کاسه‌نمدها `09`، خار `HW16` — PDF + PNG در [`drawings/`](drawings) |
| STEP اسمبلی | [`exports/00_Main_Assembly.step`](exports/00_Main_Assembly.step) |
| مشخصات و مبانی طراحی | [`docs/DESIGN_SPEC.md`](docs/DESIGN_SPEC.md) · [`docs/basis/RevC_Addendum.md`](docs/basis/RevC_Addendum.md) · [`docs/basis/Design_Report.md`](docs/basis/Design_Report.md) · [`docs/basis/BOM.csv`](docs/basis/BOM.csv) · [`docs/basis/Assumption_Register.csv`](docs/basis/Assumption_Register.csv) |
| مانیفست تحویلی‌ها (چیدمان اولیه) | [`docs/basis/DELIVERABLES_MANIFEST_original_layout.md`](docs/basis/DELIVERABLES_MANIFEST_original_layout.md) همراه با پیشوند SHA-256 هر فایل |
| QA | [`reports/qa/QA_Report_RevC2.md`](reports/qa/QA_Report_RevC2.md) · [`reports/qa/QA_Closure.md`](reports/qa/QA_Closure.md) |
| گزارش‌های تحلیل | [`Durability_Rating_Report.md`](reports/analysis/Durability_Rating_Report.md) · [`FEA_Report.md`](reports/analysis/FEA_Report.md) · [`Stress_Report.md`](reports/analysis/Stress_Report.md) · [`Torque_Report.md`](reports/analysis/Torque_Report.md) · [`Motion_Report.md`](reports/analysis/Motion_Report.md) · [`Lubrication_Report.md`](reports/analysis/Lubrication_Report.md) · [`Lubrication_Thermal_Film_Report.md`](reports/analysis/Lubrication_Thermal_Film_Report.md) · [`Virtual_Test_Report.md`](reports/analysis/Virtual_Test_Report.md) · [`TCA/TCA_Report.md`](reports/analysis/TCA/TCA_Report.md) |
| رندرها | [`media/renders/`](media/renders) · [`media/hero.png`](media/hero.png) |
| اسکریپت‌های اتوماسیون | [`automation/`](automation) |

---

## باز کردن مدل در Autodesk Inventor

1. مخزن را Clone کنید (یا ZIP را دانلود و **کل پوشه** را استخراج کنید).
2. در Autodesk Inventor Professional 2027 فایل [`cad/03_Assembly/00_Main_Assembly.iam`](cad/03_Assembly/00_Main_Assembly.iam) را باز کنید. قطعات از `cad/01_Models/` و `cad/02_Hardware/` ارجاع می‌گیرند؛ اگر پیوندی حل نشد، `cad/` را به مسیرهای جست‌وجوی پروژه اضافه کنید یا یک‌بار در Resolve Link آن را معرفی کنید. نمای انفجاری: `cad/03_Assembly/Exploded_Display.iam`.
3. **ساختار پوشه‌های `cad/` را حفظ کنید.** نقشه‌ها در `cad/04_Drawings/` هستند.
4. در نسخه‌های قدیمی‌تر Inventor از [`exports/00_Main_Assembly.step`](exports/00_Main_Assembly.step) استفاده کنید (فقط هندسه).

---

## اسکریپت‌های اتوماسیون

پوشهٔ `automation/` شامل اسکریپت‌های Python/COM برای ساخت مدل Rev C2، اجرای بررسی‌ها و تولید تحلیل‌ها است (۴۸ فایل `.py` + `gb_dims.json`). این‌ها یک **نسخهٔ مرجع** هستند:

- برای Autodesk Inventor Professional 2027 + `win32com` و مسیرهای پروژهٔ اولیهٔ نویسنده نوشته شده‌اند؛ مسیرهای محلی پاک‌سازی شده‌اند (`<WORKSPACE>`، `<REPO_ROOT>`، `<USERPROFILE>`).
- مسیرهای خروجی از چیدمان اولیه پیروی می‌کنند (`01_Models/`، `04_Drawings/`، `06_Analysis/`، …)، نه ساختار `cad/ drawings/ reports/` این مخزن.
- همهٔ ماژول‌های کمکی مشترک در مخزن نیستند؛ اسکریپت‌های بیلد خروجی‌ها را بازنویسی می‌کنند — هرگز آن‌ها را روی تنها نسخهٔ خود اجرا نکنید.

---

## اعتبار و مجوز

- **طراحی، مدل‌سازی CAD، تحلیل و مستندسازی:** Taha Zare.
- **اتوماسیون:** اسکریپت‌های Python و Inventor COM (بخش `automation/`).
- **مجوز:** هنوز مجوزی برای این مخزن انتخاب نشده است. فایل `LICENSE` وجود ندارد؛ بنابراین به‌طور پیش‌فرض همهٔ حقوق محفوظ است. پیش از استفادهٔ مجدد یا توزیع، مجوز مناسب را اضافه کنید.
