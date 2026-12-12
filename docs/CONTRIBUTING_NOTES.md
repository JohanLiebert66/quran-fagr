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
  - `فوائد-لغوية.md` (`#لغة`, `#مفردات`, plus mandatory `#فرع-...` from `scripts/benefit_taxonomy.py`)
  - `فوائد-بلاغية.md` (`#بلاغة`, plus mandatory `#فرع-...` from `scripts/benefit_taxonomy.py`)
  - `فوائد-فقهية.md` (`#فقه`, plus mandatory `#فرع-...` from `scripts/benefit_taxonomy.py`)
  - `أسئلة-وأجوبة.md` (`#سؤال`, `#تفسير`, `#عقيدة`) — keep answers full and unabridged
  - `قواعد-وتنبيهات-عامة.md` (`#أصول`, `#تفسير`, `#منهج`)
  - `تجويد.md` (`#تجويد`)
  - `أدعية/0N-*.md` (pure-recitation Duas Bank — no metadata line, max 10 verified duas, follow `.agents/skills/duas-bank-manager/SKILL.md`)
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

1. **Smart CLI Inserter (Fastest for Local/Agent Use):**
   - Run `python scripts/add_note.py` (interactive or with flags like `--surah 37 --ayah 92 --tags "لغة تدبر" --title "..." --body "..."`). Automatically fetches exact Uthmani text, enforces ascending ayah order, and augments existing ayahs without overwriting.
2. **Obsidian + Templater (Desktop):**
   - Open the vault root (`quran-fagr/`).
   - Open target file in `surahs/verses/` or `surahs/fajr/`, place cursor in the right position, and insert `verse-note` or `fajr-note` from `obsidian-templates/` (note: for `verses/`, place the cursor in numerical ayah order, *not* blindly at the top).
3. **GitHub Web Editor or Mobile Issue Forms (Any Browser/Phone):**
   - Open the file in `JohanLiebert66/quran-fagr`, click Edit (`✏️`), paste the formatted block, and commit to `main`; or submit via `.github/ISSUE_TEMPLATE/` (`اضافة فائدة أو سؤال تدبري` / `استدراك وتصويب علمي`). GitHub Actions validates and deploys within ~2 minutes.

---

## 4. Rebuild, Validate & Publish (Local Workflow)

```powershell
# 1. Link Fajr insights, refresh all derived indexes + homepage, and run strict validation + MkDocs build
python scripts/rebuild.py --hadith --build

# 2. Stage ONLY the specific files you changed (never `git add -A`) and push to main
git add surahs/verses/... surahs/fajr/... surahs/index.md surahs/notes-by-surah.md surahs/whats-new.md surahs/khatmas/... surahs/الملاحظات-حسب-الوسم.md surahs/مقارنة-التدبر.md
git commit -m "notes: <description>"
git push origin main
```

> **Never** run `mkdocs gh-deploy` locally — GitHub Actions handles `gh-pages` deployment automatically on push to `main`.
