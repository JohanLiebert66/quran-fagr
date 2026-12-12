---
name: start-new-khatma
description: "إجراء بدء ختمة جديدة في quran-fagr: إغلاق الختمة السابقة، تحديث سجل الختمات، تحديث الصفحة الرئيسية ووثائق الحالة، ثم البناء والفحص والدفع"
---

# مهارة بدء ختمة جديدة (`start-new-khatma`)

تُفعَّل هذه المهارة عندما يبدأ المستخدم ختمة جديدة للقرآن الكريم في حلقة الفجر أو يطلب تحديث حالة الختمة الجارية.

---

## الخطوات التنفيذية

### 1. تحديث سجل الختمات (`surahs/khatmas/index.md`)
1. في الصف الخاص بالختمة السابقة، استبدل العلامة `—` في عمود **الانتهاء** بتاريخ انتهائها (`YYYY-MM-DD`).
2. أضف صفاً جديداً للختمة الجديدة برقمها المتسلسل، اسمها، تاريخ بدايتها (`YYYY-MM-DD`)، وعلامة `—` في عمود الانتهاء:
   ```markdown
   | 4 | ختمة الفجر الرابعة | YYYY-MM-DD | — |
   ```

### 2. توليد صفحات الختمات وتحديث الصفحة الرئيسية تلقائياً
```powershell
python scripts/rebuild.py --build
```
- يُحدّث `build_khatmas.py` ملف `surahs/khatmas/00N-اسم-الختمة.md` و`surahs/khatmas/.pages` (الأحدث أولاً).
- يُحدّث `build_home.py` تلقائياً زرّ «الختمة الجارية» وقائمة سجل الختمات في `surahs/index.md`.

### 3. تحديث وثيقة الحالة
- حدّث جدول الختمات في [`docs/STATE.md`](../../../docs/STATE.md) ثم تحقّق من سلامة البناء (`rebuild.py --build` أعلاه).

### 5. الحفظ والنشر
```powershell
git add surahs/khatmas/ surahs/index.md docs/STATE.md
git commit -m "khatma: start khatma <N>"
git push origin main
```
