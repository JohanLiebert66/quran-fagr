# Architectural & Methodology Decision Log (`DECISIONS.md`)

A chronological record of durable architectural, workflow, and scholarly decisions made in `quran-fagr`.

---

## ADR-001 — Zero-Padded Per-Surah Markdown Over Google Docs Tabs
- **Date:** 2026-05-28
- **Status:** Accepted
- **Context:** The original `fagr.docx` export from Google Docs mixed category tabs and surah tabs with inconsistent naming (`"البقرة 2"`, `"3 ال عمران"`, `"القلم"`) and heading-level drift, making sorting and cross-surah aggregation brittle.
- **Decision:** Store each surah in its own Markdown file named `NNN-اسم.md` (zero-padded 3-digit surah number + hyphenated name). Keep `.docx` export optional via `scripts/combine.py` + Pandoc.
- **Consequences:** Files sort deterministically in Mushaf order; works natively in Obsidian, Git, and MkDocs.

## ADR-002 — MkDocs Material (RTL) + `awesome-pages` Static Site
- **Date:** 2026-05-29
- **Status:** Accepted
- **Context:** Needed a searchable, shareable, mobile-friendly Arabic RTL web portal with zero runtime backend, matching the Python-first stack.
- **Decision:** Use **MkDocs Material** (`language: ar`, `direction: rtl`) with `mkdocs-awesome-pages-plugin`, custom RTL CSS (`extra.css`), and a Python build hook (`scripts/hooks/note_types.py`) instead of a JS static generator (e.g., Quartz) or Obsidian-only publishing.
- **Consequences:** Clean static output in `site/`, full-text Arabic search, zero hosting cost on GitHub Pages.

## ADR-003 — Direct Markdown Authoring Over Excel (`fajr-notes.xlsx`)
- **Date:** 2026-05-29
- **Status:** Accepted
- **Context:** `scripts/build_notes.py` originally generated `surahs/fajr/*.md` from `fajr-notes.xlsx`, overwriting manual edits.
- **Decision:** Make direct Markdown editing in `surahs/fajr/*.md` and `surahs/verses/*.md` the primary authoring path, supported by Obsidian Templater (`obsidian-templates/`) and CLI helpers (`scripts/note.py`). Keep `build_notes.py` strictly optional and never run it in CI/automation.
- **Consequences:** Enables rich formatting, inline tags, blockquotes, and editing from any device via GitHub web UI. (`fajr-notes.xlsx` remains tracked as a legacy artifact pending cleanup.)

## ADR-004 — GitHub Actions Owns `gh-pages` Deployment
- **Date:** 2026-06-11
- **Status:** Accepted
- **Context:** Local `mkdocs gh-deploy` conflicted with remote `gh-pages` history, and multi-session `git add -A` risked sweeping uncommitted changes across concurrent sessions.
- **Decision:** `.github/workflows/deploy.yml` builds, refreshes derived indexes, and force-pushes `gh-pages` on every push to `main`. Local `mkdocs gh-deploy` and `git add -A` are prohibited; contributors stage explicit paths and push to `main`.
- **Consequences:** Mobile/web edits auto-deploy in ~2 minutes; `validate_notes.py` acts as a hard CI gate before publishing.

## ADR-005 — Hide AI-Generated Surah Tabs (`quran/`, `quran2/`) & Prioritize `verses/`
- **Date:** 2026-11 (consolidated in `da8c6b0`)
- **Status:** Accepted
- **Context:** `surahs/quran/` and `surahs/quran2/` hold 114 AI-generated surah overviews each, which distracted visitors from the live Fajr study circle's authentic, verified reflections.
- **Decision:** Remove `quran` and `quran2` from `surahs/.pages` top navigation and sidebar; redesign `surahs/index.md` as a quick-access dashboard pointing all surah pickers and indexes (`notes-by-surah.md`) directly to `surahs/verses/`.
- **Consequences:** Visitors see curated Fajr circle notes first. However, internal metadata links (`../quran/NNN-اسم.md`) still require refactoring in scripts (tracked in [ROADMAP.md](ROADMAP.md)).

## ADR-006 — Strict Ascending Ayah Order & "Augment, Don't Overwrite"
- **Date:** 2026-10 / 2026-11
- **Status:** Accepted
- **Context:** Inserting new verse reflections chronologically at the top of `surahs/verses/NNN-اسم.md` scrambled the Mushaf sequence, and revisiting an ayah in a later Khatma risked overwriting earlier notes.
- **Decision:** Enforce strict ascending numerical order by Ayah number in `surahs/verses/*.md` (checked by `validate_notes.py`). When an ayah is revisited, merge or add a `###` subheading and append the new date to the metadata line rather than deleting prior reflections.
- **Consequences:** Every surah page reads like a structured *mushaf* reflection commentary; chronological session tracking lives in `khatmas/` and `سجل-الأسئلة.md`.

## ADR-007 — Grounded Scholarly Hierarchy & Local Offline Corpora
- **Date:** 2026-10 / 2026-11
- **Status:** Accepted
- **Context:** Relying purely on LLM memory risks misquoting Quranic verses, attributing weak/fabricated hadiths, or paraphrasing tafsirs inaccurately.
- **Decision:** Mandate a strict verification hierarchy: (1) explicit Quran & verified Sunnah (Bukhari/Muslim), (2) Companions & Tabi'un, (3) Al-Sa'di, Al-Tabari, and Al-Wasit (plus classical lexicons like Al-Raghib's *Al-Mufradat*). Provide local offline JSON corpora (`obsidian-templates/data/quran-uthmani.json`, `data/tafsir/*.json`, `data/hadith/*.json`) queried via `scripts/tafsir_local.py` and `scripts/hadith_local.py` / `scripts/validate_hadith.py`.
- **Consequences:** Near-zero hallucination risk when contributors follow the verification workflow; fast offline lookup during session documentation.

## ADR-008 — Unabridged Q&A Archive, Session Log & Automated Verse Back-Linking
- **Date:** 2026-11 / 2026-12
- **Status:** Accepted
- **Context:** Condensing Q&As lost valuable scholarly detail, while long multi-link WhatsApp recaps were noisy to share and `fajr/` insights were hard to discover from `verses/` pages.
- **Decision:**
  1. Keep `surahs/fajr/أسئلة-وأجوبة.md` completely unabridged by default (with optional separate summary files).
  2. Maintain a per-session digest (`surahs/fajr/سجل-الأسئلة.md` with `#جلسة-YYYY-MM-DD`) to enable a single shareable WhatsApp link per session.
  3. Run `scripts/link_fajr_to_verses.py` to automatically inject bidirectional Fajr links (`<!-- fajr-links-start/end -->`) into `surahs/verses/*.md`.
- **Consequences:** Readers on any verse page immediately see related linguistic, rhetorical, fiqhi, and Q&A entries from `fajr/`, though maintaining manual synchronization across `verses/`, `أسئلة-وأجوبة.md`, `أسئلة-وأجوبة-مختصرة.md`, and `سجل-الأسئلة.md` currently creates authoring overhead (addressed in [ROADMAP.md](ROADMAP.md) Phase 4).

## ADR-009 — Unified `../verses/` Metadata Links, Inline Tag Navigation & Modular Workflow Skills
- **Date:** 2026-12-12
- **Status:** Accepted
- **Context:** After hiding `quran/` and `quran2/`, metadata links still pointed to `../quran/`, `الوسوم` pointed to an empty frontmatter tags page instead of the 40 inline tags, multi-date augmented notes were partially dropped by builders, and repeating operational workflows lived in a single monolithic skill file.
- **Decision:**
  1. Migrate all `verses/` and `fajr/` surah references to `../verses/NNN-اسم.md` while keeping build/validation regexes compatible with both `../verses/` and `../quran/`.
  2. Wire `الملاحظات-حسب-الوسم.md`, `معجم-الوسوم.md`, and `مقارنة-التدبر.md` into the `الوسوم` navigation tab, and parse all metadata dates across builders and `note_types.py` (without `.tl-sep` dividers on numerically ordered `verses/` pages).
  3. Decompose repeating project workflows into modular skills under `.agents/skills/` (`quran-fagr-notes`, `end-of-session-ship`, `start-new-khatma`, `site-build-and-verify`) and retire obsolete `daily-update.ps1` and `fajr-notes.xlsx`.
- **Consequences:** Navigation stays inside curated study-circle content, inline tags and multi-date revisits work end-to-end, and any agent/contributor can invoke focused checklists for recurring operations.

## ADR-010 — Auto-Generated Smart Homepage, Build-Time Ayah Navigation & Authoring CLI Suite
- **Date:** 2026-12-12
- **Status:** Accepted
- **Context:** Manually maintaining homepage surah stats/Khatma buttons caused drift, 64 empty skeleton surahs diluted the 50 populated surahs, long `fajr/` pages were heavy to browse on mobile, and adding/rebuilding notes required chaining 8+ commands manually.
- **Decision:**
  1. Generate homepage stats, populated-vs-empty surah picker, recent surahs, and Khatma lists deterministically via `scripts/build_home.py` + `surahs/javascripts/surah-picker.js` (defaulting to populated surahs with live search across all 114).
  2. Inject build-time ayah jump bars, prev/next populated-surah pagers, and empty-surah notices via `scripts/hooks/note_types.py` without polluting source Markdown, and enhance `reading-mode.js` with `أ+`/`أ-` font scaling, one-tap anchor copy, and in-page Q&A search/collapse.
  3. Provide `scripts/rebuild.py`, `scripts/add_note.py`, `scripts/whatsapp_harvest.py`, and `.github/ISSUE_TEMPLATE/` forms to streamline daily authoring and mobile community contributions.
- **Consequences:** Zero homepage drift, instant mobile/desktop navigation, and one-command authoring/rebuild workflows.

## ADR-011 — Re-Expose AI Surah Tabs with Disclaimers, Benefit Sub-Category Taxonomy & Pure Duas Bank
- **Date:** 2026-12-12
- **Status:** Accepted
- **Context:** Users requested keeping the 114-surah AI overviews (`quran/`, `quran2/`) accessible at the end of navigation clearly labeled as AI-generated, organizing large benefit pages (`فوائد-لغوية`, `فوائد-بلاغية`, `فوائد-فقهية`) into enforced topic sub-categories, adding a dedicated pure-recitation Duas Bank (`surahs/fajr/أدعية/`) free of commentary/filler, and fixing live preview UX issues (direct `#ayah` links from metadata, collapsible sidebar/ayahs, Khatma snippet formatting, and homepage card indentation).
- **Decision:**
  1. Restore `quran/` and `quran2/` at the end of `surahs/.pages` with automatic per-page AI warning banners injected by `note_types.py`.
  2. Define `scripts/benefit_taxonomy.py` as the single source of truth for `#فرع-...` branch tags, enforced by `validate_notes.py --strict`, auto-suggested by `add_note.py`, and surfaced via `build_benefit_hubs.py` interactive filters.
  3. Create `surahs/fajr/أدعية/` with 5 pure-recitation collections (max 10 verified Quran/Sunnah duas each, Prophetic opening/closing etiquette) governed by `.agents/skills/duas-bank-manager/SKILL.md`.
  4. Resolve metadata `[Surah:Ayah]` links directly to `#ayah` anchors at build time in `note_types.py`, add collapsible sidebar/active-TOC/ayah controls + in-surah search, and clean Khatma snippet rendering.
- **Consequences:** Every benefit is formally categorized and validated, readers can pray directly from pure Dua collections or jump directly to any ayah from Q&A pages, and AI-generated overviews remain clearly distinguished from verified study-circle notes.

## ADR-012 — Single-Source Q&A Digest, Normalized Search, Offline PWA, OpenGraph & SQLite FTS5
- **Date:** 2026-12-12
- **Status:** Accepted
- **Context:** Auditing `أسئلة-وأجوبة-مختصرة.md` and `سجل-الأسئلة.md` showed manual maintenance drift (49 Q&As missing from the brief file, stopped at `2026-12-04`; 4 dates missing from the session log and inconsistent formats breaking `whatsapp_harvest.py`). Additionally, global site search needed Arabic diacritic/hamza normalization and separation between study-circle notes and AI overview tabs, mobile Fajr readers needed offline PWA access (especially for the Duas Bank) + personal bookmarks, WhatsApp links needed OpenGraph previews, and live study sessions needed unified offline lookup across prior Circle notes + Quran + Hadith + Tafsir.
- **Decision:**
  1. Promote `surahs/fajr/أسئلة-وأجوبة.md` (with optional `<!-- summary: ... -->` comments and preserved summaries in `scripts/qa_summaries.json`) to the single Q&A source, and auto-generate both `أسئلة-وأجوبة-مختصرة.md` and `سجل-الأسئلة.md` via `scripts/build_qa_digest.py`.
  2. Normalize `search_index.json` in `note_types.py` `on_post_build` (`boost: 5.0` for Circle notes vs. `0.25` for AI tabs + diacritic/hamza variants) paired with a client-side `مشاركات الحلقة فقط` toggle, keeping site-wide search zero-backend.
  3. Add zero-backend PWA offline support (`manifest.webmanifest`, `sw.js`), OpenGraph previews (`overrides/main.html`, `assets/og-card.png`), Duas recitation mode + pager, `localStorage` personal bookmarks (`🔖 محفوظاتي`), and the homepage «تدبّر اليوم» daily pool (`assets/daily-pool.json`).
  4. Tighten CI (`--strict` in `validate.yml` and `deploy.yml`, remove unused `tags` plugin) and provide `scripts/search_local.py` (SQLite FTS5 over Circle notes, Uthmani Quran, Sahihayn, and Tafsirs).
- **Consequences:** 100% synchronization across all Q&A views and WhatsApp harvest templates, zero-miss Arabic search ranking verified Circle notes first, offline mobile usability, and sub-second unified research during live circles.
