# Project Roadmap — Fixes, UX & Authoring Improvements (`ROADMAP.md`)

> **Baseline Audited:** 2026-12-12 (Phases 1–4 Completed 2026-12-12)  
> **Scope:** Prioritized plan to fix verified bugs, unify project documentation, simplify website navigation/UX, and make adding new *tadabbur* notes significantly faster.

---

## Phase 1 — Critical Bug Fixes & Broken Site Features (Completed)

### 1.1 Fix Broken Tag System & Expose Tag Index in Navigation
- **Root Cause:**
  1. `surahs/tags.md` (the visible `الوسوم` tab) uses `<!-- material/tags -->`, which only indexes YAML frontmatter `tags:` — so inline `#tags` across 512 notes never appear there.
  2. `scripts/hooks/note_types.py` links every inline `#tag` chip to `../الملاحظات-حسب-الوسم.md#وسم-...`, which is **omitted** from `surahs/.pages` (unreachable from top nav) alongside `معجم-الوسوم.md`.
  3. `scripts/build_tags_index.py` leaves raw `{: #anchor }` syntax inside link titles (e.g., `[آية 175 {: #175 }](verses/037-الصافات.md)`) and omits `#anchor` from the target URL, plus it skips HTML comment stripping (`<!-- ... -->`).
- **Action Items:**
  - [x] Fix `scripts/build_tags_index.py` to strip `<!-- ... -->`, clean `{: #id }` from titles, and append `#anchor` (or `#ayah`) to generated links.
  - [x] Unify `surahs/tags.md` or expose `الملاحظات-حسب-الوسم.md` and `معجم-الوسوم.md` directly in `surahs/.pages` so clicking `الوسوم` shows all tagged notes and the tag vocabulary.
- **Impact:** High | **Effort:** Low

### 1.2 Fix Multi-Date Metadata Parsing & Ayah Comparison Detection
- **Root Cause:**
  1. The *Augment, Don't Overwrite* rule appends new dates to existing metadata lines (`*2026-06-15 · 2026-11-22 · ...*`), but `build_khatmas.py`, `build_whatsnew.py`, `build_tags_index.py`, and `scripts/hooks/note_types.py` only parse the **first** date (`DATE_RE.search(...)`). Newer revisits vanish from the active Khatma and `whats-new.md`.
  2. `scripts/build_ayah_compare.py` assumes multiple `## آية N` headings for the same ayah, which conflicts with the single-heading Augment rule — resulting in `0` repeated ayahs detected in `surahs/مقارنة-التدبر.md`.
- **Action Items:**
  - [x] Update date parsing in `build_khatmas.py`, `build_whatsnew.py`, `build_tags_index.py`, and `note_types.py` to extract **all** `YYYY-MM-DD` dates in a metadata line (matching every relevant Khatma and using `max(dates)` for `whats-new.md`).
  - [x] Update `build_ayah_compare.py` to detect multi-date augmented ayah blocks (or `###` subsections / multiple dates).
- **Impact:** High | **Effort:** Medium

### 1.3 Fix `scripts/hooks/note_types.py` Chips & Timeline Separators
- **Root Cause:**
  1. On `surahs/verses/*.md`, ayahs are sorted numerically (`89`, `91`, `175`), not chronologically. `note_types.py` inserts `<div class="tl-sep">ختمة ...</div>` whenever adjacent ayahs belong to different Khatmas, producing scrambled/repeated Khatma dividers down a single surah page.
  2. `verses/` notes tagged `#سؤال` are forced to show the `تأمل` chip instead of `سؤال`.
  3. `surahs/fajr/قواعد-وتنبيهات-عامة.md` and `surahs/fajr/أدعية-ختم-القرآن.md` have no entry in `RULES`, so they receive no type chip or styled card bar.
- **Action Items:**
  - [x] Remove `<div class="tl-sep">` Khatma group dividers from `verses/` in `note_types.py` (keep the clean per-note `ختمة N` badge on each card).
  - [x] Respect `#سؤال` in `verses/` metadata lines so question-focused ayahs render with the `سؤال` chip.
  - [x] Add `قواعد-وتنبيهات-عامة` and `أدعية` rules to `note_types.py` `RULES`.
- **Impact:** High | **Effort:** Low

### 1.4 Eliminate Index Duplication & Add Surah Names to `whats-new.md`
- **Root Cause:**
  1. `build_whatsnew.py`, `build_surah_index.py`, and `build_khatmas.py` index `أسئلة-وأجوبة-مختصرة.md` (and `سجل-الأسئلة.md` in `surah_index`/`whats-new`) alongside `أسئلة-وأجوبة.md` and `verses/`, inflating note counts and cluttering `whats-new.md` and `notes-by-surah.md` with duplicate links.
  2. `build_whatsnew.py` displays bare titles like `آية 175` for `verses/` entries without the surah name (users must hover the URL to tell which surah it belongs to).
- **Action Items:**
  - [x] Exclude `أسئلة-وأجوبة-مختصرة.md` from `build_whatsnew.py`, `build_surah_index.py`, and `build_khatmas.py` (and exclude `سجل-الأسئلة.md` from `build_surah_index.py` and `build_khatmas.py`).
  - [x] Prefix `verses/` entries in `build_whatsnew.py` with the surah name (e.g., `الصافات — آية 175`).
- **Impact:** High | **Effort:** Low

### 1.5 Resolve `../quran/` vs. `../verses/` Link Contradiction
- **Root Cause:** `quran/` is hidden from navigation, yet 663 metadata links point to `../quran/NNN-اسم.md` because regexes in `validate_notes.py`, `build_surah_index.py`, `build_khatmas.py`, and `link_fajr_to_verses.py` hardcode `quran/`, while `build_surah_index.py` line 137 instructs users to link `../verses/`.
- **Action Items:**
  - [x] Update `validate_notes.py`, `build_surah_index.py`, `build_khatmas.py`, and `link_fajr_to_verses.py` to accept both `../verses/` and `../quran/`, and update `note.py` + `obsidian-templates/` to emit `../verses/NNN-اسم.md`.
  - [x] Migrate existing metadata links in `verses/` and `fajr/` from `../quran/` → `../verses/` so clicking any surah ref in a note keeps the reader inside the curated `تدبر الآيات` tab.
- **Impact:** High | **Effort:** Medium

### 1.6 Fix Frontend Listener Leak & CI / Automation Hygiene
- **Root Cause:**
  1. `surahs/javascripts/surah-nav.js` binds a `change` listener to `#__drawer` on every `document$.subscribe` event under `navigation.instant`, leaking duplicate listeners across page transitions.
  2. `surahs/khatmas/.pages` must be edited manually whenever a new Khatma is added.
  3. `.github/workflows/deploy.yml` ignores `README.md`/`context.md`/`ideas.md`/`resources.md`, but not `AGENTS.md`, `docs/**`, `.agents/**`, or `obsidian-templates/**`, and does not run `link_fajr_to_verses.py`.
  4. `daily-update.ps1` has broken hardcoded user paths (`C:\Users\alane\...`), banned `git add -A`, and banned `mkdocs gh-deploy`.
  5. `scripts/validate_hadith.py --check-notes` only scans `surahs/fajr/` and skips `surahs/verses/`.
- **Action Items:**
  - [x] Guard `#__drawer` listener binding in `surah-nav.js` with `if (!drawer.dataset.qfBound)`.
  - [x] Make `scripts/build_khatmas.py` auto-regenerate `surahs/khatmas/.pages` (newest Khatma first).
  - [x] Update `.github/workflows/deploy.yml` `paths-ignore` (add `AGENTS.md`, `docs/**`, `.agents/**`, `obsidian-templates/**`) and run `link_fajr_to_verses.py` in `Refresh derived pages`.
  - [x] Remove obsolete `daily-update.ps1` (since all 114 AI surahs are complete and CI owns deploys).
  - [x] Extend `scripts/validate_hadith.py --check-notes` to audit `surahs/verses/` as well as `surahs/fajr/`.
- **Impact:** Medium | **Effort:** Low

---

## Phase 2 — Documentation Alignment & Repository Cleanup (Completed)

- [x] **Sync Agent Skills & Rules:** Refactored `.agents/skills/` into modular repeating-workflow skills (`quran-fagr-notes`, `end-of-session-ship`, `start-new-khatma`, `site-build-and-verify`) and aligned `.agents/rules/quran-notes-rules.md` with `AGENTS.md`.
- [x] **Fix Outdated Guides:** Updated `README.md`, `context.md`, `resources.md`, and `obsidian-templates/README.md` (fixed ascending numerical order instructions for `verses/`).
- [x] **Upgrade Obsidian Template:** Updated `obsidian-templates/verse-note.md` to emit `## آية ${a}: {: #${a} }` and `../verses/`.
- [x] **Neutralize Vendor Branding on Public Site:** Replaced `Google Antigravity / Gemini` in `surahs/المنهج-والمصادر.md` (line 54) with vendor-neutral phrasing (`نماذج وتقنيات الذكاء الاصطناعي اللغوية`).
- [x] **Clean Legacy Files:** Removed retired `fajr-notes.xlsx`.

---

## Phase 3 — Website Navigation & Reader UX Improvements (Completed)

### 3.1 Smart Homepage Surah Grid & Auto-Updated Dashboard (High Impact)
- **Problem:** `surahs/index.md` currently renders 114 identical surah chips (`001 الفاتحة` … `114 الناس`), even though **64 surah files are empty skeletons** and only **50 surahs** have actual notes. Visitors click into empty pages and hit a dead end; additionally, the active Khatma button and "أبرز السور المتدارسة مؤخراً" list in `surahs/index.md` were hardcoded.
- **Implemented:**
  - [x] `scripts/build_home.py` auto-updates homepage stats, populated surah counts (`002 البقرة ٢١`), active Khatma button, recent surahs, and Khatma list using marker blocks in `surahs/index.md`.
  - [x] Filter toggle defaults to populated surahs (**السور المتدارسة (٥٠)**) with a 1-click switch to **كل السور (١١٤)**.

### 3.2 Instant Type-to-Filter Surah Search
- **Implemented:**
  - [x] Replaced the native `<select>` dropdown with an instant Arabic type-ahead input (`surahs/javascripts/surah-picker.js`) normalizing `أ/إ/آ/ٱ → ا`, `ة → ه`, `ى → ي`, Arabic-Indic digits, and diacritics across all 114 surahs with `Enter` jump support.

### 3.3 In-Page Ayah Jump Bar & Prev/Next Surah Navigation
- **Implemented:**
  - [x] `scripts/hooks/note_types.py` injects `.ayah-jump-bar` chips at the top of populated `verses/` pages and `.surah-pager` prev/next links skipping empty skeletons.
  - [x] Empty skeleton pages render `.empty-surah-notice` with links back to homepage, studied surahs index, and direct GitHub edit URL.

### 3.4 Simplify Q&A Navigation & Mobile Performance
- **Implemented:**
  - [x] `surahs/javascripts/reading-mode.js` injects `.page-filter-bar` on long `/fajr/` pages (`>= 8` H2s) with normalized Arabic live filtering and collapse/expand toggles (`طيّ الشروحات` / click-on-heading).

### 3.5 Reading Mode & One-Tap WhatsApp/Link Sharing
- **Implemented:**
  - [x] Added `أ+` / `أ-` font-size controls (`--qf-font-scale`, persisted in `localStorage`) inside `.reading-controls`.
  - [x] Added one-tap `نسخ الرابط` buttons next to `h2[id]` note headings on `verses/` and `fajr/` pages.

---

## Phase 4 — Streamlined Tadabbur Authoring Workflow (Completed)

### 4.1 Single-Command Rebuild & Validate Wrapper (`scripts/rebuild.py`)
- [x] Added `scripts/rebuild.py` running `link_fajr_to_verses.py` → all `build_*.py` scripts → `build_home.py` → `validate_notes.py --strict` (plus `--hadith`, `--build`, `--serve`).

### 4.2 Smart Note Inserter CLI (`scripts/add_note.py`)
- [x] Added `scripts/add_note.py` supporting `--target verses|fajr`, auto Uthmani verse lookup from `quran-uthmani.json`, **Augment, Don't Overwrite** collision handling, strict ascending numerical ayah order, metadata merging, and `--dry-run`.

### 4.3 WhatsApp Harvest Generator & Single-Source Q&A
- [x] Added `scripts/whatsapp_harvest.py [YYYY-MM-DD]` to emit both ready-to-copy WhatsApp harvest templates directly from documented notes in `سجل-الأسئلة.md` and `verses/*.md`.
- [x] Auto-generated `سجل-الأسئلة.md` and `أسئلة-وأجوبة-مختصرة.md` directly from canonical `أسئلة-وأجوبة.md` + `scripts/qa_summaries.json` (`scripts/build_qa_digest.py`).

### 4.4 Mobile-Friendly Circle Contribution Form (GitHub Issue Template)
- [x] Added `.github/ISSUE_TEMPLATE/config.yml`, `.github/ISSUE_TEMPLATE/add-tadabbur.yml`, and `.github/ISSUE_TEMPLATE/report-correction.yml`, linked from `surahs/index.md`.

---

## Phase 5 — Post-Review UX, AI Disclaimers, Taxonomy & Duas Bank (Completed)

- [x] **Direct Ayah Anchor Resolution:** `note_types.py` rewrites `[السورة:آية](../verses/NNN-سورة.md)` metadata links to `../verses/NNN-سورة.md#آية` at build time whenever the ayah heading exists.
- [x] **AI Overview Tabs with Disclaimers:** Restored `quran/` and `quran2/` at the end of `surahs/.pages` with `index.md` notices and automatic per-page AI warning banners.
- [x] **Collapsible Sidebar, Active TOC & Ayah Controls:** Added desktop sidebar toggle (`.qf-sidebar-toggle`), click-active-item TOC collapse (`.qf-toc-collapsed`), collapsible ayahs, and in-surah quick search (`#surah-ayah-search`).
- [x] **Benefit Sub-Category Taxonomy:** Added `scripts/benefit_taxonomy.py`, `scripts/build_benefit_hubs.py`, `validate_notes.py` `#فرع-...` enforcement, `add_note.py` auto-suggestion, and interactive `.benefit-branch-bar` filters across `فوائد-لغوية.md`, `فوائد-بلاغية.md`, and `فوائد-فقهية.md`.
- [x] **Pure-Recitation Duas Bank (`surahs/fajr/أدعية/`):** Created 5 themed collections (max 10 verified Quran/Sunnah duas each, zero filler, Prophetic opening/closing etiquette) + `.agents/skills/duas-bank-manager/SKILL.md`.

---

## Phase 6 — Search Normalization, Offline PWA, OpenGraph, Duas Focus, Bookmarks & Local FTS5 (Completed 2026-12-12)

- [x] **Global Arabic Search Normalization & AI Separation:** `note_types.py` `on_post_build` boosts Circle notes (`5.0`) above AI tabs (`0.25`) and appends diacritic/hamza-normalized tokens; `qf-enhancements.js` tags AI results and adds a `مشاركات الحلقة فقط` toggle.
- [x] **Offline PWA + Branded Icons + OpenGraph Previews:** Added `surahs/manifest.webmanifest`, `surahs/sw.js` (pre-caching Duas Bank & shell), `overrides/main.html`, and Pillow-generated icons + `og-card.png`.
- [x] **Duas Bank Recitation Mode & Auto-Pager:** Added `وضع تلاوة الدعاء` focus view + 10-item progress counter + build-time prev/index/next collection pager.
- [x] **Personal Bookmarks & «تدبّر اليوم» Card:** Added `localStorage` bookmarks (`🔖 محفوظاتي`) and daily shuffled reflection pool (`surahs/assets/daily-pool.json`, 240 items) on homepage.
- [x] **Strict CI & Cleanup:** Enabled `--strict` in `.github/workflows/deploy.yml` and `validate.yml`, added `build_qa_digest.py` to CI/pipeline, and removed unused `tags` plugin from `mkdocs.yml`.
- [x] **Unified Local Search CLI (`scripts/search_local.py`):** SQLite FTS5 index over Circle notes, Uthmani Quran, Sahihayn, and Tafsirs (52,913 records, Circle notes ranked first + `--surah/--ayah` dossier).
- [x] *Explicitly Skipped by User Preference:* Inline audio recitation links per ayah, visual 30-Juz progress rings, and PDF Khatma booklet export (deferred to keep site simple and lightweight).
