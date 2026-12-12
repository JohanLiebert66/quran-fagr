---
name: end-of-session-ship
description: "مسار عمل ختام جلسة التدبر (Batch Processing & Shipping): التحقق المحلي، التوثيق في verses/ وfajr/، بناء الفهارس، الفحص الصارم، الدفع إلى main، وتوليد رسالة الواتساب"
---

# مهارة إغلاق وتوثيق ونشر جلسة التدبر (`end-of-session-ship`)

تُفعَّل هذه المهارة فور إشارة المستخدم إلى انتهاء جلسة التدبر («انتهت الجلسة» / «وثّق ملاحظات الجلسة») لتنفيذ المعالجة المجمعة (Batch) مرة واحدة بدقة كاملة.

---

## قائمة التحقق التنفيذية (بالترتيب)

### 1. الفرز والتحقق العلمي المحلي (Offline First)
- فرز حصيلة الجلسة حسب مصفوفة التصنيف في [`AGENTS.md`](../../../AGENTS.md) وتطبيق قاعدة الدمج/الفصل (دمج الاستيضاحات الفرعية للمسألة الواحدة؛ فصل القضايا المستقلة).
- استخراج كل نص آية حرفياً بالرسم العثماني من `obsidian-templates/data/quran-uthmani.json`.
- التحقق من نصوص التفاسير والأحاديث وما سبق مدارسته في الحلقة محلياً قبل الصياغة:
  ```powershell
  python scripts/search_local.py --surah <surah> --ayah <ayah>
  python scripts/tafsir_local.py <surah> <ayah> -b saadi
  python scripts/tafsir_local.py <surah> <ayah> -b tabari
  python scripts/tafsir_local.py <surah> <ayah> -b wasit
  python scripts/hadith_local.py "جزء من نص الحديث"
  ```
- توليد أسطر الميتاداتا عبر `python scripts/note.py <surah> <ayah> <tags...>` (أو الإدراج الذكي المباشر عبر `python scripts/add_note.py`).

### 2. فحص التكرار وتحديث الملفات المصدرية
- **`surahs/verses/NNN-اسم-السورة.md` (يفضّل عبر `scripts/add_note.py`):**
  - افحص وجود الآية مسبقاً: إن وُجدت طبّق **«الإثراء دون التبديل»** (أضف التاريخ الجديد لسطر الميتاداتا وأثْرِ الشرح دون حذف القديم).
  - إن كانت آية جديدة: أدرجها في **موضعها العددي التصاعدي الصارم** بين آيات السورة مع مرساة صريحة `## آية N {: #N }`.
- **`surahs/fajr/أسئلة-وأجوبة.md` والفروع الموضوعية (`فوائد-لغوية.md`، `فوائد-بلاغية.md`، `فوائد-فقهية.md`، `تجويد.md`):**
  - أضف الملاحظات الكاملة غير المختصرة في **أعلى الملف** (الأحدث أولاً) مع مرساة صريحة `{: #slug }` ووسم `#فرع-...` الإلزامي لملفات الفوائد. (اختيارياً في `أسئلة-وأجوبة.md`: يمكنك وضع `<!-- summary: خلاصة موجزة... -->` لتخصيص بطاقة المختصر والسجل).
- **`surahs/fajr/قواعد-وتنبيهات-عامة.md`:**
  - إن تطرقت الجلسة لقاعدة منهجية أو ضابط تفسيري كلي، وثّقه هنا بالتوازي مع رابط للآية.
- **`surahs/fajr/سجل-الأسئلة.md` و`surahs/fajr/أسئلة-وأجوبة-مختصرة.md`:**
  - يتولّد الملفان **تلقائياً** عبر `scripts/build_qa_digest.py` من `أسئلة-وأجوبة.md` دون حاجة لتحريرهما يدوياً!

### 3. إعادة بناء الفهارس والفحص الصارم (قبل أي Commit)
نفّذ الأمر الموحّد التالي في PowerShell 5.1:
```powershell
python scripts/rebuild.py --hadith --build
```
- يشغّل الأمر بالترتيب: `build_qa_digest.py` ← `link_fajr_to_verses.py` ← `build_benefit_hubs.py` ← `build_khatmas.py` ← `build_surah_index.py` ← `build_whatsnew.py` ← `build_tags_index.py` ← `build_tags_doc.py` ← `build_ayah_compare.py` ← `build_home.py` ← `validate_notes.py --strict` ← `validate_hadith.py --check-notes` ← `python -m mkdocs build --strict`.
- (اختيارياً بعد الحفظ: حدّث فهرس البحث المحلي بـ `python scripts/search_local.py --rebuild`).
- **شرط النجاح:** خروج الأمر برمز `0` دون أي أخطاء أو تحذيرات.

### 4. تحديث الوثائق المستمرة (عند تغير الإحصائيات)
- حدّث [docs/STATE.md](../../../docs/STATE.md) إذا أُضيفت سور جديدة لأول مرة أو تغيرت الختمة الجارية أو الأعداد الكلية بشكل ملحوظ.

### 5. النشر عبر Git (تحديد المسارات بدقة)
- **ممنوع** استخدام `git add -A` أو `git add .` أو تشغيل `mkdocs gh-deploy` محلياً.
- استعرض `git status -s` ثم أضف الملفات المحددة فقط وادفع إلى `main`:
```powershell
git add surahs/verses/... surahs/fajr/... surahs/khatmas/... surahs/index.md surahs/notes-by-surah.md surahs/whats-new.md surahs/الملاحظات-حسب-الوسم.md surahs/معجم-الوسوم.md surahs/مقارنة-التدبر.md
git commit -m "notes: session YYYY-MM-DD (<surahs summary>)"
git push origin main
```

### 6. إخراج رسائل حصاد الجلسة لـ WhatsApp
بعد الدفع الناجح، شغّل `python scripts/whatsapp_harvest.py YYYY-MM-DD` (أو راجع القالبين في [`AGENTS.md`](../../../AGENTS.md) القسم 6) لعرض الخيارين جاهزَين للنسخ المباشر:
1. **الخيار أ (المختصر ذو الرابط الواحد الجامع):** يوجّه إلى `https://johanliebert66.github.io/quran-fagr/fajr/سجل-الأسئلة/#جلسة-YYYY-MM-DD`.
2. **الخيار ب (التفصيلي):** يضمّن 2–3 نقاط مركزة لكل سؤال مع رابط الآية المباشر `https://johanliebert66.github.io/quran-fagr/verses/NNN-اسم-السورة/#رقم-الآية` متبوعاً برابط سجل الجلسة الجامع.
