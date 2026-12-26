# من الصفر

مشاريع بالعربية الفصحى تعلّمك بناء التقنية التي تستخدمها كل يوم، من الصفر، بكود يعمل فعليًا.

الموقع: **https://marouane-benikkou.github.io/min-alsifr/**

المستودع: https://github.com/marouane-benikkou/min-alsifr — بقلم **مروان بن يكو** (MAROUANE BENIKKOU).

كل مشروع يبدأ من فكرة بسيطة (بايتات، ملف، socket) ويصل إلى نظام كبير يعمل: خادم HTTP، قاعدة بيانات، محرك بحث، git، لغة برمجة، وحتى خوارزمية إجماع Raft. بلا frameworks تتولى الخدمة عنك، وبلا سحر.

## لمن هذا المستودع

- لمن يتعلم البرمجة ويريد فهم ما يجري تحت المكتبات التي يستخدمها.
- لمن يستعد لمقابلة تقنية ويريد أن يعرف «كيف يعمل» لا «ماذا يفعل» فقط.
- لكل من يبني مواقع أو تطبيقات ويريد معرفة ما يحدث عندما يسقط الخادم، أو عندما يصبح الاستعلام بطيئًا.

لا تحتاج أن تكون خبيرًا. يكفي أن تعرف Python أساسيًا، ومعرفة بسيطة بالطرفية.

## المشاريع

| المستوى | المشروع | ما ستبنيه | الوقت |
| --- | --- | --- | --- |
| مبتدئ | [خادم HTTP من الصفر](https://marouane-benikkou.github.io/min-alsifr/projects/http-server/) | خادم يقرأ الطلبات ويكتب الاستجابات عبر TCP، بلا Flask ولا Express. | ساعتان |
| مبتدئ | [قاعدة بيانات مفتاح/قيمة](https://marouane-benikkou.github.io/min-alsifr/projects/key-value-store/) | تخزين يكتب كل عملية في ملف log، ويعيد قراءته بعد التوقف أو الانهيار. | ساعتان |
| مبتدئ | [مختصر روابط](https://marouane-benikkou.github.io/min-alsifr/projects/url-shortener/) | HTTP وتخزين وتوليد أكواد قصيرة، مع حساب كل نقرة. | ساعتان |
| متوسط | [دردشة بـWebSocket](https://marouane-benikkou.github.io/min-alsifr/projects/websocket-chat/) | handshake وframes بيديك، ودردشة تصل إلى كل متصل في اللحظة نفسها. | 3 ساعات |
| متوسط | [طابور مهام بـworkers](https://marouane-benikkou.github.io/min-alsifr/projects/job-queue/) | مهام تنتظر، وworkers تعمل، وإعادة محاولة بـbackoff، ومهام مؤجلة. | 3 ساعات |
| متوسط | [محرك بحث صغير](https://marouane-benikkou.github.io/min-alsifr/projects/search-engine/) | inverted index وTF-IDF وبحث دقيق على عبارة كاملة. | 4 ساعات |
| متوسط | [git مصغّر](https://marouane-benikkou.github.io/min-alsifr/projects/mini-git/) | objects بأسماء sha1، وtrees، وcommits، وcheckout يعيد النسخ القديمة. | 4 ساعات |
| متقدم | [لغة برمجة صغيرة](https://marouane-benikkou.github.io/min-alsifr/projects/interpreter/) | lexer وparser وAST وevaluator: لغة فيها دوال وclosures. | 5 ساعات |
| متقدم | [مشغّل كود غير موثوق](https://marouane-benikkou.github.io/min-alsifr/projects/sandbox-runner/) | نشغّل كود الآخرين بحدود على الCPU والذاكرة والوقت. | 3 ساعات |
| متقدم | [إجماع Raft](https://marouane-benikkou.github.io/min-alsifr/projects/raft-consensus/) | خمس عقد، وانتخاب قائد، وتكرار الlog، وcommit بالأغلبية. | 6 ساعات |

المشاريع مرتبة من الأسهل إلى الأصعب، وكل واحد يضيف على ما قبله. إن أردت البدء من الوسط، فراجع هل تقول الصفحة «يُبنى على» مشروعًا آخر، واقرأه قبله.

## بنية المستودع

```
.
├── index.html              # الصفحة الرئيسية: العنوان والجدول
├── projects/
│   ├── index.json          # بيانات المشاريع (وهي التي تحكم الجدول)
│   ├── http-server/
│   │   ├── index.html      # شرح المشروع خطوة بخطوة
│   │   └── code/           # الكود كامل + demo.py
│   └── ...
├── template/               # قالب لبدء مشروع جديد
├── assets/                 # style.css و app.js
├── scripts/check.mjs       # التحقق قبل أي مساهمة
├── CONTRIBUTING.md         # كيف تضيف مشروعًا
└── LICENSE                 # MIT
```

## كيف تشغّل مشروعًا

لكل مشروع مجلد `code/` وملف `demo.py` يشغّل كل شيء ويطبع النتيجة:

```bash
git clone https://github.com/marouane-benikkou/min-alsifr.git
cd min-alsifr/projects/http-server/code
python3 demo.py
```

تحتاج Python 3.8 أو أحدث. لا توجد dependencies، ولا `pip install`، ولا build step. ولمشاهدة الموقع محليًا:

```bash
python3 -m http.server 8000
# ثم افتح http://localhost:8000
```

## كيف تساهم

لديك مشروع يبني تقنية كبيرة من الصفر؟ أضفه. الخطوات كاملة في [CONTRIBUTING.md](CONTRIBUTING.md) وعلى الموقع: https://marouane-benikkou.github.io/min-alsifr/contribute.html. باختصار: انسخ `template/`، واملأ الصفحة، وضع الكود في `code/`، وأضف سطرًا في `projects/index.json`، ثم شغّل:

```bash
node scripts/check.mjs --fix
node scripts/check.mjs
```

يتأكد السكربت أن لكل مشروع الصفحة والكود والتمارين، وأن الجدول مطابق، ويجري فحصًا سريعًا على الأسرار.

## الرخصة

هذا المستودع تحت [رخصة MIT](LICENSE) — 2026، مروان بن يكو. يمكنك استخدامه وتعديله ونشره بشرط الحفاظ على نص الرخصة.
