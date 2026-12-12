---
name: site-build-and-verify
description: "مسار إعادة بناء الفهارس والروابط وفحص الملاحظات والأحاديث وبناء MkDocs الصارم في مشروع quran-fagr"
---

# مهارة إعادة البناء والتحقق الشامل (`site-build-and-verify`)

تُستخدم هذه المهارة بعد أي تعديل على ملاحظات الموقع، السكربتات، الخطافات (`hooks`)، أو ملفات التنقل، وقبل اعتماد أي عملية نشر.

---

## الأمر الموحّد الموصى به (PowerShell 5.1)

```powershell
python scripts/rebuild.py --hadith --build
```

## التسلسل التفصيلي للبناء والفحص (الذي ينفّذه `rebuild.py` بالترتيب)

```powershell
# 1. توحيد سجل الجلسات والمختصر، وربط الفجر بالآيات، وتحديث الفروع الموضوعية
python scripts/build_qa_digest.py
python scripts/link_fajr_to_verses.py
python scripts/build_benefit_hubs.py

# 2. توليد جميع الصفحات المشتقة والفهارس والصفحة الرئيسية
python scripts/build_khatmas.py
python scripts/build_surah_index.py
python scripts/build_whatsnew.py
python scripts/build_tags_index.py
python scripts/build_tags_doc.py
python scripts/build_ayah_compare.py
python scripts/build_home.py

# 3. التحقق الصارم من الميتاداتا والروابط والترتيب الرقمي للآيات
python scripts/validate_notes.py --strict

# 4. فحص وتخريج الأحاديث النبوية المقتبسة في الملاحظات
python scripts/validate_hadith.py --check-notes

# 5. التحقق من بناء الموقع الثابت بالكامل دون أخطاء أو تحذيرات
python -m mkdocs build --strict
```

## فحوصات اختيارية عند تعديل نصوص السور أو الآيات
- فحص اقتباسات الآيات القرآنية: `python scripts/validate_quran.py --include-fajr`
- معاينة الموقع محلياً: `mkdocs serve` (على `http://127.0.0.1:8000`)

## ملاحظات مهمة
- عند تعديل `surahs/quran/*.md`، شغّل أيضاً `python scripts/aggregate.py`.
- بعد إكمال أي مرحلة من [`docs/ROADMAP.md`](../../../docs/ROADMAP.md)، حدّث حالة المهام في `ROADMAP.md` و[`docs/STATE.md`](../../../docs/STATE.md).
- لا تشغّل `mkdocs gh-deploy` محلياً أبداً؛ GitHub Actions يتولى النشر إلى `gh-pages` عند الدفع إلى `main`.
