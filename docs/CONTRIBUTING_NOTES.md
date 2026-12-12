# Contributing Tadabbur Notes (`CONTRIBUTING_NOTES.md`)

A practical guide for adding verse reflections (*تدبر الآيات*) and Fajr study-circle notes (*مشاركات حلقة الفجر*) cleanly using any editor, Obsidian, GitHub Web UI, or AI assistant.

---

## 1. Before You Write (Verification Checklist)

1. **Quranic Text:** Copy exact Uthmani script from `obsidian-templates/data/quran-uthmani.json` — never type or recall verses from memory.
2. **Tafsir & Vocabulary:** Verify meanings against the core triad (Al-Sa'di, Al-Tabari, Al-Wasit) and lexicons (Al-Raghib's *Al-Mufradat*, *Maqayis al-Lughah*, *Lisan al-Arab*):
   ```powershell
   python scripts/tafsir_local.py <surah> <ayah> -b saadi
   python scripts/tafsir_local.py <surah> <ayah> -b tabari
   python scripts/tafsir_local.py <surah> <ayah> -b wasit
   ```
3. **Hadith Verification:** Verify every hadith quote in Bukhari/Muslim before citing:
   ```powershell
   python scripts/hadith_local.py "جزء من متن الحديث"
   ```

---

## 2. Note Formats & Templates

### A. Verse Reflection (`surahs/verses/NNN-اسم-السورة.md`)
- **Placement:** **Strict ascending numerical order** by Ayah number (e.g., `آية 50` must sit *above* `آية 60`).
- **Existing Ayah:** If `## آية N` already exists, **do not replace it** — enrich it (merge or add a `###` subsection) and append today's date to the metadata line (`*2026-10-01 · 2026-12-12 · ...*`).
- **Template:**
  ```markdown
  ## آية 255 {: #255 }
  > "ٱللَّهُ لَآ إِلَٰهَ إِلَّا هُوَ ٱلْحَىُّ ٱلْقَيُّومُ"

  *2026-12-12 · #تدبر · #توحيد · [البقرة:255](../verses/002-البقرة.md)*

  ### عنوان الفائدة أو السؤال
  نص التأمل والتحقيق...
  ```

### B. Fajr Category Note (`surahs/fajr/<category>.md`)
- **Placement:** Reverse chronological (**newest at the top** of the file, right below the intro/header).
- **Target Files:**
  - `فوائد-لغوية.md` (`#لغة`, `#مفردات`)
  - `فوائد-بلاغية.md` (`#بلاغة`)
  - `أسئلة-وأجوبة.md` (`#سؤال`, `#تفسير`, `#عقيدة`) — keep answers full and unabridged
  - `فوائد-فقهية.md` (`#فقه`)
  - `قواعد-وتنبيهات-عامة.md` (`#منهج`, `#قواعد`)
  - `تجويد.md` (`#تجويد`)
- **Template:**
  ```markdown
  ## عنوان الفائدة {: #slug-anchor }
  *2026-12-12 · #لغة · #مفردات · متعلّقة بـ [المائدة:42](../verses/005-المائدة.md)*

  نص الفائدة...
  ```

### C. Metadata Line Rules (Strict)
- Must begin and end with `*`.
- Date format: `YYYY-MM-DD` (automatically assigns the note to the active Khatma in `surahs/khatmas/index.md`).
- Separator: **strictly** ` · ` (space + middle dot + space).
- Hyphenate multi-word tags (`#أسباب-النزول`). Prefer approved tags from `scripts/tag_vocabulary.py`.
- Generate via CLI: `python scripts/note.py <surah> <ayah> <tags...>` (outputs `../verses/NNN-اسم.md`).
- Always include an explicit anchor (`{: #N }` or `{: #slug }`) on every `##` heading so generated index links jump directly to the section.

---

## 3. Authoring Channels

1. **Obsidian + Templater (Desktop):**
   - Open the vault root (`quran-fagr/`).
   - Open target file in `surahs/verses/` or `surahs/fajr/`, place cursor in the right position, and insert `verse-note` or `fajr-note` from `obsidian-templates/` (note: for `verses/`, place the cursor in numerical ayah order, *not* blindly at the top).
2. **Local Editor / CLI:**
   - Edit Markdown directly, run `python scripts/note.py ...` for metadata, then run the rebuild & validation sequence below.
3. **GitHub Web Editor (Mobile / Any Browser):**
   - Open the file in `JohanLiebert66/quran-fagr`, click Edit (`✏️`), paste the formatted block, and commit to `main`. GitHub Actions validates and deploys within ~2 minutes.

---

## 4. Rebuild, Validate & Publish (Local Workflow)

```powershell
# 1. Link Fajr insights back into surahs/verses/ and refresh all derived indexes
python scripts/link_fajr_to_verses.py
python scripts/build_khatmas.py
python scripts/build_surah_index.py
python scripts/build_whatsnew.py
python scripts/build_tags_index.py
python scripts/build_tags_doc.py
python scripts/build_ayah_compare.py

# 2. Run strict validation (must pass with 0 errors and 0 warnings)
python scripts/validate_notes.py --strict

# 3. Optional: check MkDocs build
python -m mkdocs build --strict

# 4. Stage ONLY the specific files you changed (never `git add -A`) and push to main
git add surahs/verses/... surahs/fajr/... surahs/notes-by-surah.md surahs/whats-new.md surahs/khatmas/... surahs/الملاحظات-حسب-الوسم.md surahs/مقارنة-التدبر.md
git commit -m "notes: <description>"
git push origin main
```

> **Never** run `mkdocs gh-deploy` locally — GitHub Actions handles `gh-pages` deployment automatically on push to `main`.
