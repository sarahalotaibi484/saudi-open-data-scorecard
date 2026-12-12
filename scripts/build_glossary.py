"""Build the business glossary workbook, CSV and Markdown summary.

Outputs
- data/reference/business_glossary.xlsx  (document info + column guide, business terms, indicators, lists)
- data/reference/business_glossary.csv   (same rows, machine-readable)
- docs/BUSINESS_GLOSSARY.md              (short index for GitHub)

All content comes from the public datasets, their portal metadata and this project's outputs.
Definitions are working definitions: the portal metadata defines no columns.
"""
import csv
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
OUT_XLSX = ROOT / "data" / "reference" / "business_glossary.xlsx"
OUT_CSV = ROOT / "data" / "reference" / "business_glossary.csv"
OUT_MD = ROOT / "docs" / "BUSINESS_GLOSSARY.md"

FONT = "Segoe UI"
GREEN, LIGHT, GREY, DARK = "006C35", "E9F5EE", "D9D9D9", "3A3838"
CLASS_LEVELS = ["عام (Public)", "مقيد (Restricted)", "سري (Secret)", "سري للغاية (Top Secret)"]
IMPACT_LEVELS = ["لا يوجد أثر", "منخفض", "متوسط", "عالي"]
YES_NO = ["نعم", "لا"]
PD_TYPES = ["بيانات شخصية", "بيانات شخصية حساسة", "لا يوجد"]

OWNER = "وزارة الصحة (الجهة الناشرة)"
NOT_PUBLISHED = "غير معلن"

# Columns, in the order of the register (header, key, width)
COLUMNS = [
    ("اسم المصطلح بالعربي (Term Name)", "ar", 22),
    ("اسم المصطلح بالإنجليزي (Term English Name)", "en", 24),
    ("الوصف بالعربي (Arabic Description)", "desc_ar", 40),
    ("الوصف بالإنجليزي (English Description)", "desc_en", 40),
    ("المرادفات (Synonyms)", "syn", 22),
    ("الاختصار أو الرمز (Abbreviation / Symbol)", "abbr", 14),
    ("سوء الفهم الشائع (Common Misconception)", "misc", 38),
    ("منطق العمل (Business Logic)", "logic", 42),
    ("مصدر المصطلح (Source)", "source", 30),
    ("مستوى الأثر (Impact Level)", "impact", 14),
    ("مستوى التصنيف (Classification Level)", "cls", 16),
    ("يحتوي بيانات شخصية؟ (Contains Personal Data?)", "pd", 14),
    ("نوع البيانات الشخصية (Personal Data Type)", "pd_type", 14),
    ("المجال الرئيسي (Domain)", "domain", 18),
    ("المجال الفرعي (Sub Domain)\nمجموعات البيانات", "sub", 20),
    ("مالك البيانات (Data Owner)", "owner", 20),
    ("اسم مختص بيانات الأعمال (Business Data Steward Name)", "steward", 18),
    ("البريد الإلكتروني لمختص بيانات الأعمال (Business Data Steward Email)", "steward_email", 20),
    ("اسم ممثل بيانات الأعمال (Business Data Executive Name)", "exec", 18),
    ("البريد الإلكتروني لممثل بيانات الأعمال (Business Data Executive Email)", "exec_email", 20),
]
INDICATOR_HEADERS = {
    "ar": "اسم المؤشر بالعربي (Indicator Name)",
    "en": "اسم المؤشر بالإنجليزي (Indicator English Name)",
    "logic": "آلية الاحتساب (Calculation)",
    "source": "مصدر المؤشر (Source)",
}

# Shared defaults: every dataset was assessed as Public (no identifiers, aggregated counts).
TERM_DEFAULTS = dict(abbr="-", impact="لا يوجد أثر", cls="عام (Public)", pd="لا", pd_type="لا يوجد", owner=OWNER,
                     steward=NOT_PUBLISHED, steward_email=NOT_PUBLISHED, exec=NOT_PUBLISHED, exec_email=NOT_PUBLISHED)

TERMS = [
    dict(ar="المنطقة الصحية", en="Health Region",
         desc_ar="الوحدة الجغرافية التي تعتمدها وزارة الصحة في تنظيم الخدمات الصحية، وتُعرض البيانات على مستواها في جميع المجموعات، بواقع 20 منطقة صحية إضافة إلى صف الإجمالي.",
         desc_en="The geographic unit MoH uses to organise health services. All 8 datasets report one row per health region (20) plus a Total row.",
         syn="Health Region، المنطقة",
         misc="الخلط بين المناطق الصحية والمناطق الإدارية الـ 13؛ إذ تُعدّ بعض المدن والمحافظات مناطق صحية مستقلة، مثل جدة والطائف والأحساء والقريات.",
         logic="تُعرض القيم صفاً لكل منطقة صحية، ويتم الربط بين المجموعات عبر اسم المنطقة بعد توحيد تهجئته وفق جدول الأسماء البديلة.",
         source="منصة البيانات المفتوحة: عمود Health Region في المجموعات الثماني",
         domain="عام (مشترك)", sub="جميع المجموعات (A–D)"),
    dict(ar="منطقة الحدود الشمالية", en="Northern Borders",
         desc_ar="منطقة صحية واحدة تُكتب باسمين مختلفين؛ إذ يكتبها جدول السكان \"Northern\"، في حين تكتبها المجموعات السبع الأخرى \"Northern Borders\".",
         desc_en="One health region with two names: the population table writes \"Northern\", the other 7 datasets write \"Northern Borders\".",
         syn="Northern",
         misc="اعتبار \"Northern\" و\"Northern Borders\" منطقتين مختلفتين، مما يؤدي إلى سقوط المنطقة من حساب المعدلات عند الربط.",
         logic="تُوحَّد الأسماء عند الربط فقط عبر جدول الأسماء البديلة (6 تهجئات موثقة)، مع الإبقاء على الأسماء كما نُشرت.",
         source="مستخلص من الملفات: data/reference/region_aliases.csv",
         domain="عام (مشترك)", sub="جميع المجموعات (A–D)"),
    dict(ar="عدد السكان", en="Population",
         desc_ar="عدد سكان كل منطقة صحية لعام 2022، مصنفاً حسب الجنسية (سعودي، غير سعودي).",
         desc_en="Residents of each health region in 2022, by nationality (Saudi, Non-Saudi).",
         syn="Population، السكان",
         misc="افتراض توفر بيانات سكان لعامي 2023 و2024؛ إذ يُعدّ جدول 2022 الجدول السكاني الوحيد المتاح.",
         logic="يُستخدم مقاماً لجميع المعدلات لكل 100 ألف نسمة، بما في ذلك بيانات 2023 و2024، لذا تُعدّ تلك المعدلات تقريبية.",
         source="منصة البيانات المفتوحة: وصف مجموعة Population By Health Regions and Nationality 2022G",
         domain="السكان", sub="A Population 2022"),
    dict(ar="الجنسية", en="Nationality",
         desc_ar="تصنيف الأشخاص المحسوبين إلى سعوديين وغير سعوديين.",
         desc_en="Whether the person counted is a Saudi citizen or not.",
         syn="Saudi / Non-Saudi",
         misc="افتراض توحيد مسميات الأعمدة؛ إذ تُكتب \"Non Saudi\" في جدول السكان و\"Non-Saudi\" في بيانات الطوارئ، مع مسافة زائدة في ترويسة ملف XLSX للسكان.",
         logic="يتضمن جدول السكان عمودين (Saudi، Non Saudi)، في حين تتضمن مجموعة الطوارئ الأولى 4 أعمدة تجمع بين الجنسية والجنس.",
         source="منصة البيانات المفتوحة: ترويسات الأعمدة",
         domain="السكان / الطوارئ", sub="A Population 2022، C Emergency 2023 v1"),
    dict(ar="زيارة الطوارئ", en="Emergency Encounter",
         desc_ar="زيارة واحدة لقسم الطوارئ في أحد مستشفيات وزارة الصحة.",
         desc_en="One visit to the emergency department of an MoH hospital.",
         syn="Emergency visit، زيارات مراجعي الطوارئ", abbr="ER",
         misc="احتساب الزيارات على أنها عدد المرضى؛ إذ يُحتسب الشخص الواحد بعدد زياراته.",
         logic="تُجمع الزيارات حسب المنطقة الصحية؛ وقد بلغ إجماليها 14,338,219 زيارة في 2023، وبلغ المعدل في القريات 229,591.9 لكل 100 ألف نسمة، أي نحو 2.3 زيارة لكل ساكن.",
         source="منصة البيانات المفتوحة: وصف مجموعة زيارات مراجعي الطوارئ المرضية بمستشفيات وزارة الصحة",
         domain="الطوارئ", sub="C Emergency 2023 v1، C Emergency 2023 v2"),
    dict(ar="التخصص الجراحي", en="Surgical Specialty",
         desc_ar="التصنيف المستخدم في مجموعة الطوارئ الثانية، ويشمل 11 تخصصاً (مثل الجراحة العامة وجراحة العظام وجراحة المخ والأعصاب) إضافة إلى \"أخرى\" والإجمالي.",
         desc_en="The breakdown used in the second emergency dataset: 11 specialties (e.g. General Surgery, Orthopedics, Neurosurgery) plus Others and Total.",
         syn="Specialty",
         misc="الاعتماد على عنوان المجموعة ووصفها، اللذين يشيران إلى التصنيف حسب الجنس والجنسية، في حين أن الملفات مصنفة حسب التخصص الجراحي.",
         logic="يبلغ إجمالي المجموعة 641,870 زيارة مقابل 14,338,219 في المجموعة الأولى، مما يؤكد أنها جدول مختلف وليست نسخة مكررة.",
         source="مستخلص من الملفات (يتعارض مع البيانات الوصفية المنشورة)",
         domain="الطوارئ", sub="C Emergency 2023 v2"),
    dict(ar="وحدات الدم المجمعة", en="Collected Blood Units",
         desc_ar="عدد وحدات الدم التي جمعتها بنوك الدم بوزارة الصحة خلال العام.",
         desc_en="Units of blood collected by MoH blood banks in the year.",
         syn="No. of collected blood units",
         misc="اعتباره مماثلاً لعدد المتبرعين المنشور في 2024، مع أن المتبرع الواحد قد يتبرع بأكثر من وحدة.",
         logic="يظهر في بيانات 2023 فقط، وتم استبداله في 2024 بعمود \"No. of Blood Donors\".",
         source="منصة البيانات المفتوحة: ترويسة عمود بيانات بنوك الدم 2023",
         domain="بنوك الدم", sub="B Blood banks 2023"),
    dict(ar="المتبرعون بالدم", en="Blood Donors",
         desc_ar="عدد المتبرعين الذين تبرعوا بالدم لدى بنوك الدم بوزارة الصحة خلال العام.",
         desc_en="Number of donors who gave blood at MoH blood banks in the year.",
         syn="No. of Blood Donors",
         misc="مقارنته مباشرة بوحدات الدم المجمعة في 2023 لقياس التغير السنوي قبل تأكيد التعريف من الجهة الناشرة.",
         logic="يظهر في بيانات 2024 فقط؛ وتُعدّ مقارنته بعام 2023 غير موثوقة إلى حين تأكيد أن المؤشرين يقيسان الأمر ذاته.",
         source="منصة البيانات المفتوحة: ترويسة عمود بيانات بنوك الدم 2024",
         domain="بنوك الدم", sub="B Blood banks 2024"),
    dict(ar="وحدات الدم المنقولة", en="Transfused Blood Units",
         desc_ar="عدد وحدات الدم التي صُرفت للمرضى من بنوك الدم بوزارة الصحة خلال العام.",
         desc_en="Units of blood given to patients by MoH blood banks in the year.",
         syn="No. of transfused blood units",
         misc="قبول القيم الكسرية؛ إذ يُفترض أن يكون عدد الوحدات رقماً صحيحاً، في حين تظهر قيمة جدة لعام 2023 بمقدار 22,826.55.",
         logic="يتم التحقق من أن كل قيمة رقم صحيح؛ وتتضمن قيمة الإجمالي لعام 2023 (330,771.55) القيمة الكسرية لجدة.",
         source="منصة البيانات المفتوحة: ترويسة عمود بيانات بنوك الدم 2023 و2024",
         domain="بنوك الدم", sub="B Blood banks 2023، B Blood banks 2024"),
    dict(ar="الفحوصات", en="Blood Bank Investigations",
         desc_ar="الفحوصات المخبرية التي تجريها بنوك الدم؛ ولا تحدد الملفات نوعها، ويُرجَّح أنها تشمل فحص المتبرعين وتحديد فصائل الدم (افتراض يحتاج إلى تأكيد).",
         desc_en="Laboratory tests done by blood banks. The files don't say which tests; likely donor screening and blood typing (assumption, not confirmed).",
         syn="Total investigations، No. of  Investigations",
         misc="افتراض ثبات المؤشر بين السنتين رغم تغيّر اسمه، أو التعامل مع جميع قيمه على أنها أعداد فعلية.",
         logic="تساوي الفحوصات في 2023 عشرة أضعاف الوحدات المجمعة تماماً في 4 مناطق، وتتكرر قيمة جازان (369,550) في العامين، مما قد يشير إلى قيم تقديرية.",
         source="تعريف عمل مستخلص من ترويسات الأعمدة",
         domain="بنوك الدم", sub="B Blood banks 2023، B Blood banks 2024"),
    dict(ar="المرض المعدي الواجب الإبلاغ عنه", en="Notifiable Infectious Disease",
         desc_ar="مرض معدٍ يجب الإبلاغ عن حالاته للجهة الصحية المختصة عند اكتشافها.",
         desc_en="An infectious disease whose cases must be reported to the health authority when found.",
         syn="Reportable disease",
         misc="اعتبار مجموعات 2023 الثلاث جداول مستقلة؛ إذ تطابق المجموعة الثالثة المجموعة الأولى في جميع القيم.",
         logic="تغطي البيانات 31 مرضاً: 17 في المجموعة الأولى (مثل التهاب الكبد A–E وحمى الضنك) و14 في الثانية (مثل الحصبة والحمى المالطية).",
         source="منصة البيانات المفتوحة: وصف مجموعة الحالات المبلغ عنها من الأمراض المعدية الواجب الإبلاغ عنها",
         domain="الأمراض المعدية", sub="D Infectious 2023 p1–p3"),
    dict(ar="الحالة المبلغ عنها", en="Reported Case",
         desc_ar="حالة واحدة من مرض واجب الإبلاغ عنه تم الإبلاغ عنها خلال العام، وتُحتسب في المنطقة الصحية التي أُبلغ عنها فيها.",
         desc_en="One case of a notifiable disease reported in the year, counted in the health region where it was reported.",
         syn="Case، حالة",
         misc="جمع عمودي التهاب الكبد C (HCV-AB وHCV-PCR) باعتبارهما مرضين مختلفين، مع أنهما نوعان من الفحص وقد يتداخلان.",
         logic="تُعرض الحالات عموداً لكل مرض؛ ويوجد في المجموعة الثانية خلية فارغة واحدة (الدفتيريا، عسير) يمكن احتسابها صفراً من الإجمالي.",
         source="منصة البيانات المفتوحة: وصف مجموعة الحالات المبلغ عنها من الأمراض المعدية الواجب الإبلاغ عنها",
         domain="الأمراض المعدية", sub="D Infectious 2023 p1–p3"),
    dict(ar="الإجمالي", en="Total",
         desc_ar="يمثل صف \"Total\" الرقم الوطني ويساوي مجموع المناطق العشرين، ويساوي عمود \"Total\" مجموع أعمدة الصف.",
         desc_en="The Total row is the national figure (sum of the 20 regions); a Total column is the sum of the other columns in the row.",
         syn="National total، Grand total",
         misc="التعامل مع صف الإجمالي كمنطقة إضافية عند التحليل، مما يضاعف الأرقام.",
         logic="يتطابق الإجمالي مع مجموع أجزائه في الملفات الـ 16، غير أنه يُحتسب بصيغ Excel في 5 ملفات XLSX.",
         source="مستخلص من الملفات",
         domain="عام (مشترك)", sub="جميع المجموعات (A–D)"),
    dict(ar="الخلية الصغيرة", en="Small Cell",
         desc_ar="قيمة على مستوى المنطقة تتراوح بين 1 و4، وتُرصد وفق ممارسة شائعة في ضبط الإفصاح الإحصائي، ولا تُعدّ حداً نظامياً في نظام حماية البيانات الشخصية.",
         desc_en="A region-level count between 1 and 4. A common statistical disclosure-control screen, not a PDPL legal threshold.",
         syn="Low count",
         misc="اعتبار الخلية الصغيرة مخالفة؛ إذ تمثل خطراً محتملاً لإمكانية التعرّف على الأفراد عند دمجها بمعرفة محلية.",
         logic="تُرصد كل خلية قيمتها بين 1 و4 على مستوى المنطقة، مع احتساب المجموعة المكررة مرة واحدة.",
         source="مصطلح المشروع: ممارسة شائعة في ضبط الإفصاح الإحصائي",
         domain="حوكمة البيانات", sub="D Infectious 2023 p1، p2، C Emergency 2023 v2"),
]

IND_DEFAULTS = dict(TERM_DEFAULTS, owner="مؤشر مشتق في المشروع", steward="-", steward_email="-", exec="-", exec_email="-")
INDICATORS = [
    dict(ar="درجة الجودة الإجمالية", en="Overall Quality Score",
         desc_ar="متوسط درجات أبعاد الجودة الخمسة لكل مجموعة بيانات بأوزان متساوية، على مقياس من 0 إلى 100.",
         desc_en="Equal-weight average of the 5 quality-dimension scores for a dataset, on a 0-100 scale.",
         syn="Overall Score",
         misc="اعتبار الترتيب حكماً نهائياً؛ إذ ينتقل B 2024 من المرتبة الأولى إلى السابعة عند استبعاد بُعد الحداثة.",
         logic="متوسط درجات (الاكتمال، والصلاحية، والتفرد، والاتساق، والحداثة)، ودرجة كل بُعد متوسط قواعده. تراوحت النتائج بين 72.5 و85.6، بمتوسط 80.5.",
         source="مؤشر المشروع: notebooks/02_quality_scores.ipynb",
         domain="جودة البيانات", sub="جميع المجموعات (A–D)"),
    dict(ar="القواعد غير المستوفاة بالكامل", en="Rules Not Fully Passed",
         desc_ar="عدد نتائج قواعد الجودة المنطبقة التي لم تحقق الدرجة الكاملة.",
         desc_en="Number of applicable quality-rule results that did not score 100.",
         syn="-",
         misc="اعتبار كل قاعدة غير مستوفاة خللاً جوهرياً؛ إذ يكفي نقص بسيط لعدم استيفاء القاعدة بالكامل.",
         logic="عدد النتائج المنطبقة التي تقل درجتها عن 100: 46 من أصل 113 نتيجة منطبقة.",
         source="مؤشر المشروع: data/processed/scorecard_detail.csv",
         domain="جودة البيانات", sub="جميع المجموعات (A–D)"),
    dict(ar="المعدل لكل 100 ألف نسمة", en="Rate per 100,000",
         desc_ar="قيمة المؤشر منسوبة إلى عدد سكان المنطقة الصحية، لإتاحة المقارنة بين مناطق مختلفة الحجم.",
         desc_en="A measure divided by the region's population, so regions of different sizes can be compared.",
         syn="per 100k",
         misc="جمع المعدلات أو مقارنتها بين مؤشرات مختلفة؛ إذ يقتصر معناها على مجموعة بيانات واحدة ومؤشر واحد.",
         logic="القيمة ÷ عدد سكان المنطقة لعام 2022 × 100,000. مثال: المعدل الوطني لزيارات الطوارئ 44,562.9.",
         source="مؤشر المشروع: notebooks/04_anomalies.ipynb",
         domain="ذكاء الأعمال والتحليلات", sub="B، C، D"),
    dict(ar="مدة التأخر في النشر", en="Publication Lag",
         desc_ar="عدد الأيام بين نهاية الفترة التي تغطيها البيانات وتاريخ نشرها في المنصة.",
         desc_en="Days between the end of the period the data covers and the date it was published on the portal.",
         syn="Lag",
         misc="الخلط بينها وبين المدة منذ آخر تحديث، والتي تتغير بحسب تاريخ الاحتساب.",
         logic="تاريخ الإنشاء في المنصة − تاريخ نهاية فترة البيانات. تراوحت بين 260 يوماً (D p1) و621 يوماً (A)، وهي أساس درجة الحداثة.",
         source="مؤشر المشروع: البيانات الوصفية للمنصة (created، period_to)",
         domain="جودة البيانات", sub="جميع المجموعات (A–D)"),
    dict(ar="نسبة الخلايا الصغيرة", en="Small-Cell Share",
         desc_ar="نسبة الخلايا التي تتراوح قيمتها بين 1 و4 من إجمالي الخلايا على مستوى المناطق.",
         desc_en="Share of region-level cells with counts between 1 and 4.",
         syn="-",
         misc="اعتبار النسبة مؤشراً على مخالفة نظامية، في حين أنها مؤشر لخطر محتمل يستدعي المراجعة.",
         logic="عدد الخلايا الصغيرة ÷ إجمالي الخلايا على مستوى المناطق × 100 = 75 ÷ 1,160 = 6.5%، منها 32 خلية بقيمة 1.",
         source="مؤشر المشروع: notebooks/03_governance_pdpl.ipynb",
         domain="حوكمة البيانات", sub="D Infectious 2023 p1، p2، C Emergency 2023 v2"),
]

COLUMN_GUIDE = [
    ("اسم المصطلح بالعربي", "الاسم العربي المعتمد للمصطلح، مأخوذاً من نصوص المنصة العربية حيثما وُجدت."),
    ("اسم المصطلح بالإنجليزي", "الاسم الإنجليزي كما يظهر في ترويسات الملفات أو عناوين المجموعات."),
    ("الوصف بالعربي / بالإنجليزي", "تعريف عمل موجز بالمعنى ذاته في اللغتين."),
    ("المرادفات", "أسماء بديلة تظهر في الملفات أو في الاستخدام الشائع، بما فيها أسماء الأعمدة القديمة."),
    ("الاختصار أو الرمز", "الاختصار المتداول إن وُجد، و\"-\" عند عدم وجوده."),
    ("سوء الفهم الشائع", "التفسير الخاطئ المحتمل للمصطلح، مستنداً إلى ما رُصد فعلياً في البيانات."),
    ("منطق العمل / آلية الاحتساب", "كيفية تطبيق المصطلح أو احتسابه، مع الأرقام المستخرجة من مخرجات المشروع."),
    ("مصدر المصطلح", "مصدر التعريف: وصف المجموعة في المنصة، أو ترويسات الملفات، أو مخرجات المشروع."),
    ("مستوى الأثر / مستوى التصنيف", "وفق تقييم المشروع لكل مجموعة بيانات: لا توجد معرّفات مباشرة والقيم مجمّعة، لذا التصنيف المقترح عام (Public)."),
    ("يحتوي بيانات شخصية؟ / نوعها", "جميع القيم أعداد مجمّعة حسب المنطقة، ولا تتضمن بيانات شخصية مباشرة."),
    ("المجال الرئيسي / الفرعي", "الموضوع (السكان، الطوارئ، بنوك الدم، الأمراض المعدية) ومجموعات البيانات التي يظهر فيها المصطلح."),
    ("مالك البيانات", "وزارة الصحة بصفتها الجهة الناشرة؛ أما المؤشرات فمشتقة في المشروع."),
    ("مختص / ممثل بيانات الأعمال", "غير معلن في المنصة، ويُستكمل من الجهة الناشرة عند اعتماد المعجم."),
]

thin = Side(style="thin", color="BFBFBF")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
RIGHT = Alignment(horizontal="right", vertical="center", wrap_text=True)


def fill(color):
    return PatternFill("solid", fgColor=color)


def style(cell, size=10, bold=False, color="000000", bg=None, align=CENTER, border=True):
    cell.font = Font(name=FONT, size=size, bold=bold, color=color)
    cell.alignment = align
    if bg:
        cell.fill = fill(bg)
    if border:
        cell.border = BORDER


def row_height(values, widths):
    lines = 1
    for v, w in zip(values, widths):
        chars_per_line = max(w * 0.95, 8)
        lines = max(lines, -(-len(str(v)) // int(chars_per_line)))
    return max(35, 15.5 * lines + 10)


def register(ws, title, rows, defaults, header_overrides):
    ws.sheet_view.rightToLeft = True
    ws.sheet_view.showGridLines = False
    ws.sheet_view.zoomScale = 80
    ws.column_dimensions["A"].width = 3.8
    last = 1 + len(COLUMNS)
    split = 1 + 15  # B..P filled by business specialists, Q..U by the data management office

    ws.merge_cells(start_row=2, start_column=2, end_row=2, end_column=split)
    ws.merge_cells(start_row=2, start_column=split + 1, end_row=2, end_column=last)
    c = ws.cell(2, 2, f"{title}: يُعبأ من مختصي بيانات الأعمال")
    style(c, size=14, bold=True, color=GREEN, bg=LIGHT)
    c = ws.cell(2, split + 1, "يُعبأ من مكتب إدارة البيانات")
    style(c, size=14, bold=True, color="FFFFFF", bg=DARK)
    for col in range(3, last + 1):
        ws.cell(2, col).border = BORDER
    ws.row_dimensions[2].height = 37.5

    widths = []
    for i, (header, key, width) in enumerate(COLUMNS, start=2):
        c = ws.cell(3, i, header_overrides.get(key, header))
        style(c, bold=True, color="FFFFFF", bg=GREEN)
        ws.column_dimensions[c.column_letter].width = width
        widths.append(width)
    ws.row_dimensions[3].height = 69

    for r, item in enumerate(rows, start=4):
        data = dict(defaults, **item)
        values = [data[key] for _, key, _ in COLUMNS]
        for i, v in enumerate(values, start=2):
            c = ws.cell(r, i, v)
            key = COLUMNS[i - 2][1]
            style(c, bold=key == "ar", align=RIGHT if key in ("desc_ar", "misc", "logic") else
                  Alignment(horizontal="left", vertical="center", wrap_text=True) if key == "desc_en" else CENTER)
        ws.row_dimensions[r].height = row_height(values, widths)

    end = 3 + len(rows)
    ws.freeze_panes = "D4"
    ws.auto_filter.ref = f"B3:{ws.cell(3, last).column_letter}{end}"

    # Dropdowns, like the template: lists live on the LOV sheet
    col_of = {key: ws.cell(3, i).column_letter for i, (_, key, _) in enumerate(COLUMNS, start=2)}
    for key, rng in (("impact", "LOV!$B$2:$B$5"), ("cls", "LOV!$A$2:$A$5"), ("pd", "LOV!$C$2:$C$3"), ("pd_type", "LOV!$D$2:$D$4")):
        dv = DataValidation(type="list", formula1=f"={rng}", allow_blank=True)
        dv.add(f"{col_of[key]}4:{col_of[key]}{end + 50}")
        ws.add_data_validation(dv)

    # Impact colours (template: conditional formatting on the impact/classification cells)
    k, l = col_of["impact"], col_of["cls"]
    for level, color in zip(IMPACT_LEVELS, ["C6EFCE", "FFF2CC", "FCE4D6", "F8CBAD"]):
        ws.conditional_formatting.add(f"{k}4:{l}{end + 50}",
                                      FormulaRule(formula=[f'${k}4="{level}"'],
                                                  fill=PatternFill(fill_type="solid", bgColor=color, fgColor=color)))


def info_sheet(ws, n_terms, n_ind):
    ws.sheet_view.rightToLeft = True
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 3
    ws.column_dimensions["B"].width = 34
    ws.column_dimensions["C"].width = 95
    rows = [
        ("اسم الوثيقة (Document Name)", "سجل مصطلحات الأعمال وتصنيفها: بطاقة أداء جودة البيانات المفتوحة / Business Glossary and Classification: Saudi Open Data Quality Scorecard"),
        ("الهدف من الوثيقة (Document Purpose)", "توحيد فهم المصطلحات والمؤشرات المستخدمة في 8 مجموعات بيانات منشورة من وزارة الصحة على منصة البيانات المفتوحة، وتوثيق تعريفاتها ومنطق احتسابها وتصنيفها، بما يدعم التحليل الصحيح ويحدّ من سوء التفسير."),
        ("النطاق (Scope)", f"يشمل السجل {n_terms} مصطلح أعمال و{n_ind} مؤشرات، مستخلصة من البيانات العامة فقط."),
        ("مالك الوثيقة (Document Owner)", "مشروع بطاقة أداء جودة البيانات المفتوحة (مشروع شخصي)"),
        ("تصنيف الوثيقة (Document Classification)", "عام (Public)"),
        ("الإصدار (Version)", "مسودة، الإصدار 0.1"),
        ("تاريخ آخر تحديث (Last Updated Date)", "\u200f12 ديسمبر 2026"),
        ("حالة الاعتماد (Approval Status)", "غير معتمد: تعريفات عمل بانتظار تأكيد الجهة الناشرة، لعدم تضمّن البيانات الوصفية في المنصة تعريفاً لأي عمود."),
    ]
    r = 2
    for label, value in rows:
        style(ws.cell(r, 2, label), bold=True, color="FFFFFF", bg=GREEN)
        style(ws.cell(r, 3, value), bg=LIGHT if r % 2 else None, align=RIGHT)
        ws.row_dimensions[r].height = 34
        r += 1
    r += 1
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3)
    style(ws.cell(r, 2, "تعريف حقول السجل (Register Columns Description)"), size=11, bold=True, color="FFFFFF", bg=GREEN)
    ws.cell(r, 3).border = BORDER
    ws.row_dimensions[r].height = 28
    for label, desc in COLUMN_GUIDE:
        r += 1
        style(ws.cell(r, 2, label), bold=True, bg=GREY)
        style(ws.cell(r, 3, desc), align=RIGHT)
        ws.row_dimensions[r].height = 30


def lov_sheet(ws):
    for col, (head, values) in enumerate([("مستوى التصنيف", CLASS_LEVELS), ("مستوى الأثر", IMPACT_LEVELS),
                                          ("نعم/لا", YES_NO), ("نوع البيانات الشخصية", PD_TYPES)], start=1):
        ws.cell(1, col, head).font = Font(name=FONT, bold=True)
        for r, v in enumerate(values, start=2):
            ws.cell(r, col, v)
        ws.column_dimensions[ws.cell(1, col).column_letter].width = 24
    ws.sheet_state = "hidden"


def main():
    wb = Workbook()
    info_sheet(wb.active, len(TERMS), len(INDICATORS))
    wb.active.title = "01 الدليل الاسترشادي"
    register(wb.create_sheet("02 قاموس مصطلحات الأعمال"), "قاموس مصطلحات الأعمال", TERMS, TERM_DEFAULTS, {})
    register(wb.create_sheet("03 قاموس المؤشرات"), "قاموس المؤشرات", INDICATORS, IND_DEFAULTS, INDICATOR_HEADERS)
    lov_sheet(wb.create_sheet("LOV"))
    wb.active = 1
    OUT_XLSX.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT_XLSX)

    keys = [k for _, k, _ in COLUMNS]
    with open(OUT_CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["type"] + keys)
        for kind, rows, defaults in (("term", TERMS, TERM_DEFAULTS), ("indicator", INDICATORS, IND_DEFAULTS)):
            for item in rows:
                data = dict(defaults, **item)
                w.writerow([kind] + [data[k] for k in keys])
    write_markdown()
    print(f"{len(TERMS)} terms, {len(INDICATORS)} indicators -> {OUT_XLSX.name}, {OUT_CSV.name}, {OUT_MD.name}")


def write_markdown():
    """Short GitHub-readable index of the workbook (the workbook is the full register)."""
    cell = lambda s: str(s).replace("|", "/").replace("\n", " ")
    lines = [
        "# Business glossary (سجل مصطلحات الأعمال)",
        "",
        "The full register is the Excel workbook [`data/reference/business_glossary.xlsx`](../data/reference/business_glossary.xlsx):",
        "a document-info and column-guide sheet, a business-terms register and an indicators register. Each row has the Arabic and English",
        "name and description, synonyms, common misconception, business logic, source, impact and classification level, personal-data",
        "flags, domain and data owner. The same rows are in [`business_glossary.csv`](../data/reference/business_glossary.csv).",
        "",
        "**Status: draft, version 0.1.** The portal metadata defines no columns, so these are working definitions taken from the dataset",
        "titles, the column headers and the project outputs, for the publisher to confirm. Built from public data only by",
        "[`scripts/build_glossary.py`](../scripts/build_glossary.py).",
        "",
        f"## Business terms ({len(TERMS)})",
        "",
        "| # | المصطلح | Term | الوصف | Common misconception (سوء الفهم الشائع) |",
        "|---|---|---|---|---|",
    ]
    for i, t in enumerate(TERMS, 1):
        lines.append(f"| {i} | {cell(t['ar'])} | {cell(t['en'])} | {cell(t['desc_ar'])} | {cell(t['misc'])} |")
    lines += ["", f"## Indicators ({len(INDICATORS)})", "",
              "| # | المؤشر | Indicator | آلية الاحتساب (Calculation) |", "|---|---|---|---|"]
    for i, t in enumerate(INDICATORS, 1):
        lines.append(f"| {i} | {cell(t['ar'])} | {cell(t['en'])} | {cell(t['logic'])} |")
    lines += ["", "All 8 datasets were assessed as **عام (Public)**: aggregated counts, no direct identifiers. Small cells (counts 1–4) are a",
              "possible disclosure risk, not a violation; the 1–4 screen is a common statistical practice, not a PDPL legal rule.", ""]
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
