# Project Roadmap — Fixes, UX & Authoring Improvements (`ROADMAP.md`)

> **Baseline Audited:** 2026-12-12 (Phases 1 & 2 Completed 2026-12-12)  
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

## Phase 3 — Website Navigation & Reader UX Improvements

### 3.1 Smart Homepage Surah Grid & Auto-Updated Dashboard (High Impact)
- **Problem:** `surahs/index.md` currently renders 114 identical surah chips (`001 الفاتحة` … `114 الناس`), even though **65 surah files are empty skeletons** and only **49 surahs** have actual notes. Visitors click into empty pages and hit a dead end; additionally, the "🟢 الختمة الثالثة الجارية" button and "أبرز السور المتدارسة مؤخراً" list in `surahs/index.md` are hardcoded.
- **Proposed Improvement:**
  - [ ] Generate homepage stats/grid via a build script (`scripts/build_home_stats.py` or marker-based update in `surahs/index.md`):
    - Display note count badges on populated surahs (e.g., `002 البقرة · ١٣`).
    - Visually distinguish populated surahs from empty ones, with a one-click filter toggle (**"عرض السور المتدارسة فقط (٤٩)"** vs. **"كل السور (١١٤)"**).
    - Auto-update the active Khatma button and "Recently Studied Surahs" list from `khatmas/index.md` and `whats-new.md`.

### 3.2 Instant Type-to-Filter Surah Search
- **Problem:** Scrolling a 114-item native `<select>` dropdown in `surahs/index.md` is slow on mobile.
- **Proposed Improvement:**
  - [ ] Replace or enhance `#quick-surah-picker` with an instant Arabic type-ahead input (`surah-picker.js`) that normalizes `أ/إ/آ → ا`, `ة → ه`, `ى → ي`, strips diacritics, and matches by surah number or partial Arabic name (e.g., typing `بقره` or `37` jumps immediately).

### 3.3 In-Page Ayah Jump Bar & Prev/Next Surah Navigation
- **Problem:** Long surah pages (`002-البقرة.md`, `006-الأنعام.md`) require scrolling or opening the mobile TOC drawer to see which ayahs are covered.
- **Proposed Improvement:**
  - [ ] At the top of each populated `surahs/verses/NNN-*.md` (via `note_types.py` hook at build time, without modifying source Markdown), render compact clickable ayah jump chips (`آية ٢` · `آية ١٩` · `آية ٤٠` …) and Prev/Next links skipping empty skeletons to the nearest populated surah.
  - [ ] On empty skeleton pages, show a clean message indicating no notes have been added yet plus links to edit on GitHub or browse populated surahs.

### 3.4 Simplify Q&A Navigation & Mobile Performance
- **Problem:** Visitors see three overlapping Q&A pages (`سجل-الأسئلة.md`, `أسئلة-وأجوبة.md` at 3,127 lines, and `أسئلة-وأجوبة-مختصرة.md` which is out of date). Long flat Markdown pages are heavy to scroll on mobile.
- **Proposed Improvement:**
  - [ ] Make `سجل-الأسئلة.md` the crisp chronological feed by session, and `أسئلة-وأجوبة.md` collapsible (`??? note` details blocks or grouped/paginated by Khatma) or clearly positioned as the full searchable archive; archive or auto-sync `أسئلة-وأجوبة-مختصرة.md` so it never drifts silently.

### 3.5 Reading Mode & One-Tap WhatsApp/Link Sharing
- **Proposed Improvement:**
  - [ ] Add `A-` / `A+` font-size controls inside `reading-mode.js` (persisted in `localStorage`).
  - [ ] Add a lightweight "📋 نسخ رابط الآية" button next to ayah headings so study circle participants on phones can copy clean shareable URLs in one tap without hunting for the small `🔗` permalink.

---

## Phase 4 — Streamlined Tadabbur Authoring Workflow

### 4.1 Single-Command Rebuild & Validate Wrapper (`scripts/rebuild.py`)
- **Problem:** Contributors currently have to run 7 separate Python commands in sequence after every session.
- **Proposed Improvement:**
  - [ ] Add `scripts/rebuild.py` that runs `link_fajr_to_verses.py` → all `build_*.py` scripts → `validate_notes.py --strict` (with an optional `--serve` or `--build` flag for MkDocs).

### 4.2 Smart Note Inserter CLI (`scripts/add_note.py`)
- **Problem:** Adding a single verse note requires looking up the Uthmani text in `quran-uthmani.json`, finding the exact numerical insertion slot in `surahs/verses/NNN-اسم.md`, checking for existing ayah collisions, generating the `{: #N }` anchor, and formatting the metadata line.
- **Proposed Improvement:**
  - [ ] Create `scripts/add_note.py` (interactive or flag-driven):
    - Accepts `--surah`, `--ayah`, `--tags`, `--title`, `--body-file` (or stdin).
    - Automatically pulls exact Uthmani verse text from `obsidian-templates/data/quran-uthmani.json`.
    - Automatically detects if `## آية N` already exists (enforcing **Augment, Don't Overwrite** by appending today's date to the metadata line and adding a `###` subsection).
    - Inserts new ayahs in **strict ascending numerical order** with `{: #N }`.

### 4.3 Single-Source-of-Truth Q&A & Auto-Generated WhatsApp Harvest
- **Problem:** Right now, a single session's Q&A is manually written across up to **four** places (`surahs/verses/NNN-*.md`, `surahs/fajr/أسئلة-وأجوبة.md`, `surahs/fajr/أسئلة-وأجوبة-مختصرة.md`, and `surahs/fajr/سجل-الأسئلة.md`), plus manual WhatsApp formatting.
- **Proposed Improvement:**
  - [ ] Designate `surahs/verses/` (and topic files in `surahs/fajr/`) as the single authored source; optionally mark Q&A blocks or short summary bullets in a structured comment/call-out so a generator script (`scripts/build_qa_digest.py`) can auto-populate `سجل-الأسئلة.md` and `أسئلة-وأجوبة-مختصرة.md`.
  - [ ] Add `scripts/whatsapp_harvest.py [YYYY-MM-DD]` to emit both ready-to-copy WhatsApp harvest templates directly from a date's documented notes.

### 4.4 Mobile-Friendly Circle Contribution Form (GitHub Issue Template)
- **Proposed Improvement:**
  - [ ] Add `.github/ISSUE_TEMPLATE/add-tadabbur.yml` and `.github/ISSUE_TEMPLATE/report-correction.yml` (linking directly from `surahs/المنهج-والمصادر.md` and `surahs/index.md`) so circle members can submit a question, reflection, or correction via a simple form without writing raw Markdown.

---

## Phase 5 — Future Enhancements (Backlog)

- [ ] **Local Grounded Search / RAG (`Vane` Integration):** Execute or adapt the engineering plan in [docs/plans/vane-search-integration.md](plans/vane-search-integration.md) for local semantic search over `data/tafsir/` and `data/hadith/`.
- [ ] **Khatma Print / PDF Digest:** Optional export script turning any completed Khatma (`surahs/khatmas/NNN-*.md`) into a formatted Arabic PDF booklet.
