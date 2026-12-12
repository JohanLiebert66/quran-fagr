# Technical Architecture — `quran-fagr`

## 1. System Overview

`quran-fagr` is a static, RTL Arabic documentation and study portal built with **MkDocs Material**, Python build/validation scripts, and GitHub Actions. Markdown files under `surahs/` serve as both the Obsidian vault content and the MkDocs `docs_dir`.

```mermaid
flowchart TD
    subgraph Authoring["1. Authoring & Verification"]
        U["Study Circle / Editor"] -->|"Markdown + Metadata"| V["surahs/verses/NNN-*.md"]
        U -->|"Markdown + Metadata"| F["surahs/fajr/*.md"]
        U -->|"Khatma Dates"| K["surahs/khatmas/index.md"]
        OT["obsidian-templates/ + quran-uthmani.json"] -.->|"Templater Insert"| V
        OT -.->|"Templater Insert"| F
        LOC["data/tafsir/*.json & data/hadith/*.json"] -.->|"tafsir_local.py / hadith_local.py"| U
    end

    subgraph Pipeline["2. Python Linking, Indexing & Validation"]
        F -->|"link_fajr_to_verses.py"| V
        V & F & K -->|"build_khatmas.py"| KP["surahs/khatmas/NNN-*.md"]
        V & F -->|"build_surah_index.py"| NS["surahs/notes-by-surah.md"]
        V & F -->|"build_whatsnew.py"| WN["surahs/whats-new.md"]
        V & F -->|"build_tags_index.py"| TI["surahs/الملاحظات-حسب-الوسم.md"]
        V -->|"build_ayah_compare.py"| AC["surahs/مقارنة-التدبر.md"]
        TV["scripts/tag_vocabulary.py"] -->|"build_tags_doc.py"| TD["surahs/معجم-الوسوم.md"]
        V & F & TV -->|"validate_notes.py"| VAL{"CI / Pre-Push Gate"}
    end

    subgraph Build["3. MkDocs Build & Runtime UI"]
        VAL -->|"Pass"| MK["mkdocs.yml + awesome-pages"]
        HOOK["scripts/hooks/note_types.py"] -->|"Type/Khatma chips + timeline + tag links"| MK
        ASSETS["extra.css + reading-mode.js + surah-nav.js"] --> MK
        MK -->|"gh-pages branch"| LIVE["https://johanliebert66.github.io/quran-fagr/"]
    end
```

---

## 2. Script Inventory (`scripts/`)

### A. Linking, Index Builders & Aggregation
| Script | Inputs | Outputs | Notes |
| :--- | :--- | :--- | :--- |
| `build_qa_digest.py` | `surahs/fajr/أسئلة-وأجوبة.md`, `scripts/qa_summaries.json`, `surahs/khatmas/index.md` | `surahs/fajr/أسئلة-وأجوبة-مختصرة.md`, `surahs/fajr/سجل-الأسئلة.md` | Single-source Q&A generator producing all brief cards & uniform session logs with verified range anchors |
| `link_fajr_to_verses.py` | `surahs/fajr/*.md` (excluding `index.md`, `سجل-الأسئلة.md`, `أسئلة-وأجوبة-مختصرة.md`, `أدعية-ختم-القرآن.md`) + `quran-uthmani.json` | Injects `<!-- fajr-links-start/end -->` and `<!-- fajr-general-start/end -->` into `surahs/verses/NNN-*.md` | Idempotent; creates `<!-- auto-verse-stub -->` sections in ascending order if an ayah lacks a verse note |
| `build_benefit_hubs.py` | `surahs/fajr/{فوائد-لغوية,فوائد-بلاغية,فوائد-فقهية}.md`, `benefit_taxonomy.py` | Injects `<!-- benefit-hub-start/end -->` into the 3 benefit files | Generates interactive `.benefit-branch-bar` filter buttons and collapsible topic-grouped index |
| `build_khatmas.py` | `surahs/khatmas/index.md`, `surahs/fajr/*.md`, `surahs/verses/*.md` | `surahs/khatmas/NNN-*.md`, `surahs/khatmas/.pages` | Groups by session date (descending) → surah (Mushaf order) → ayah (ascending); supports multi-date notes; excludes condensed/session duplicates; auto-generates `khatmas/.pages` newest-first |
| `build_surah_index.py` | `surahs/fajr/*.md`, `surahs/verses/*.md` | `surahs/notes-by-surah.md` | Reverse index per surah; accepts both `../verses/` and `../quran/` links; deduplicates and excludes condensed/session duplicates |
| `build_whatsnew.py` | `surahs/fajr/*.md`, `surahs/verses/*.md` | `surahs/whats-new.md` | Latest 25 `##` entries sorted by max metadata date; prefixes `verses/` entries with surah name |
| `build_tags_index.py` | `surahs/verses/*.md`, `surahs/fajr/*.md`, `surahs.py`, `tag_vocabulary.py` | `surahs/الملاحظات-حسب-الوسم.md` | Groups notes by `#tag` with quick-jump summary, surah names, clean titles, and `#anchor` links |
| `build_tags_doc.py` | `scripts/tag_vocabulary.py` | `surahs/معجم-الوسوم.md` | Documents approved tags grouped into موضوعية / لغوية / بحثية |
| `build_ayah_compare.py` | `surahs/verses/*.md`, `surahs/khatmas/index.md` | `surahs/مقارنة-التدبر.md` | Stacks ayahs revisited across dates/Khatmas (both multi-date augmented blocks and duplicate headings) |
| `build_home.py` | `surahs/verses/*.md`, `surahs/fajr/*.md`, `surahs/khatmas/index.md` | `surahs/index.md` (marker blocks), `surahs/assets/daily-pool.json` | Auto-updates live stats, populated-vs-empty surah picker, «تدبّر اليوم» daily pool, active Khatma button, recent surahs, and Khatma list |
| `rebuild.py` | All build & validation scripts | Derived pages + validation | Single-command orchestrator (`build_qa_digest.py` first, then link/hub/index/home builders + `--hadith`, `--build`, `--serve`) |
| `aggregate.py` | `surahs/quran/NNN-*.md` | `surahs/quran/_تجميع-بلاغة.md`, `surahs/quran/_تجميع-نحو.md` | Legacy aggregator for AI-generated surah files |

### B. Validation & Shared Registries
| Script | Responsibility | Key Dependencies |
| :--- | :--- | :--- |
| `validate_notes.py` | CI gate: validates dates (`YYYY-MM-DD`), relative links, surah ref consistency, ascending ayah order in `verses/`, ayah range (`AYAH_COUNTS`), tag typos, and `#فرع-...` taxonomy coverage on benefit files | `surahs.py`, `tag_vocabulary.py`, `benefit_taxonomy.py` (stdlib only for fast PR checks) |
| `validate_hadith.py` | Audits hadith quotes in text, single files, or across `surahs/fajr/` and `surahs/verses/` against local Sahihayn JSONs | `hadith_local.py` |
| `validate_quran.py` | Warning-only checker comparing `> "..."` Quran quotes in `surahs/` against `scripts/data/quran.json` | `scripts/data/quran.json` (auto-fetched from alquran.cloud if absent) |
| `khatmas_registry.py` | Shared parser (`parse_registry`, `khatma_for`) reading `surahs/khatmas/index.md` | Used by `build_khatmas.py`, `build_ayah_compare.py`, and `note_types.py` |
| `benefit_taxonomy.py` | Single source of truth for `#فرع-...` topic sub-categories on linguistic, rhetorical, and fiqh benefits + `suggest_branch()` | Used by `validate_notes.py`, `build_benefit_hubs.py`, `tag_vocabulary.py`, `add_note.py` |
| `tag_vocabulary.py` | Single source of truth for `VOCABULARY`, `APPROVED`, and `tag_anchor()` | Used by `validate_notes.py`, `build_tags_doc.py`, `build_tags_index.py`, `note_types.py` |
| `surahs.py` | Canonical list/map (`SURAHS`, `BY_NUMBER`) of all 114 surahs | Used across validators, builders, and `note.py` |
| `hooks/note_types.py` | MkDocs `on_config`, `on_page_markdown`, `on_post_build` hook | Injects type chips, multi-Khatma badges, direct `#ayah` link resolution, `.tl-note` wrappers, `.ayah-jump-bar`, `.surah-pager`, `.dua-pager`, AI disclaimers, and post-build Arabic search index normalization + priority boosting (`5.0` vs `0.25`) |

### C. Offline Scholarly Lookup & Data Downloaders
| Script | Purpose | Data Source |
| :--- | :--- | :--- |
| `search_local.py` | Unified SQLite FTS5 Arabic-normalized offline search (`--rebuild`, `--scope`, `--surah/--ayah` dossier) | Circle notes (`verses/` & `fajr/`), `quran-uthmani.json`, `data/hadith/`, `data/tafsir/` → `data/local_search.db` |
| `tafsir_local.py` | Fast offline lookup for `saadi`, `tabari`, `wasit`, `tanweer`, `ibnkathir`, `qurtubi`, `baghawi`; falls back to `fetch_tafsir.py` | `data/tafsir/<book>.json` |
| `fetch_tafsir.py` | Remote ayah tafsir fetcher via Quran.com API v4 | `api.quran.com` |
| `download_tafsirs.py` | Parallel downloader consolidating 114 surahs into `data/tafsir/<book>.json` | `spa5k/tafsir_api` |
| `hadith_local.py` | 3-tier Arabic normalized & stemmed search across Bukhari and Muslim + optional `ummahapi.com` enrichment | `data/hadith/{bukhari,muslim}.json` |
| `download_hadiths.py` | Downloads `ara-bukhari.min.json` and `ara-muslim.min.json` into `data/hadith/` | `fawazahmed0/hadith-api` |

### D. Authoring Helpers & Legacy/Optional Utilities
| Script | Purpose | Status |
| :--- | :--- | :--- |
| `note.py` | CLI generator printing `*YYYY-MM-DD · #tags · [Surah:Ayah](../verses/NNN-name.md)*` | Active helper |
| `add_note.py` | Smart note inserter CLI (auto Uthmani lookup, ascending ayah order, Augment-Don't-Overwrite, `--dry-run`) | Active helper |
| `whatsapp_harvest.py` | Generates both ready-to-copy WhatsApp session harvest messages from `سجل-الأسئلة.md` / `verses/` | Active helper |
| `ask.py` | Sends a quick Arabic Markdown query to Gemini API (`ASK_MODEL`, default `gemini-2.5-flash-lite`) | Optional CLI helper |
| `contemplate.py` | Generates AI surah overviews into `surahs/quran/` using `scripts/prompt.md` and Gemini API | Complete (all 114 generated) |
| `auto_bold.py` | Post-processes `surahs/quran/*.md` to bold key Islamic terms outside blockquotes/headings | Legacy helper |
| `combine.py` | Merges `surahs/quran/NNN-*.md` into `_combined.md` for Pandoc `.docx` export | Optional export |
| `build_notes.py` | Legacy Excel (`fajr-notes.xlsx`) to `surahs/fajr/*.md` generator | Retired / optional (Excel input removed) |
| `scaffold_new_tab.py` | Idempotent one-off scaffolder for `quran2/` and 114 `verses/` skeletons | Completed one-off |

---

## 3. MkDocs & Frontend Layer

- **`mkdocs.yml` & `overrides/`:**
  - Theme: `material`, `custom_dir: overrides`, `language: ar`, `direction: rtl`, `font: false` (fonts loaded from Google Fonts in `extra.css`: `Noto Naskh Arabic`, `Cairo`, `Amiri`).
  - `overrides/main.html`: injects PWA `<link rel="manifest">`, Apple touch icons, and OpenGraph/Twitter social card metadata (`assets/og-card.png`).
  - Features enabled: `navigation.tabs`, `navigation.tabs.sticky`, `navigation.sections`, `navigation.top`, `navigation.instant`, `navigation.tracking`, `search.suggest`, `search.highlight`, `toc.follow`, `toc.integrate`, `content.code.copy`, `content.tooltips`.
  - Markdown extensions: `toc` (`permalink: "🔗"`, `toc_depth: 3`), `admonition`, `tables`, `attr_list`, `md_in_html`, and `pymdownx.*` (`betterem`, `mark`, `tilde`, `caret`, `keys`, `details`, `superfences`, `highlight`, `inlinehilite`).
  - Plugins: `search` (`lang: ar`), `awesome-pages`. (Unused `tags` plugin removed.)
  - Hook: `scripts/hooks/note_types.py`.
- **PWA Offline Assets:**
  - `surahs/manifest.webmanifest`, `surahs/sw.js` (caches core shell and all `أدعية/` pages for offline masjid recitation), and Pillow-generated icons (`surahs/assets/icons/icon-192.png`, `icon-512.png`, `assets/og-card.png`).
- **Navigation Control (`.pages`):**
  - `surahs/.pages` explicitly lists the visible top-level tabs (`index.md`, `verses`, `fajr`, `khatmas`, `whats-new.md`, `notes-by-surah.md`, `الوسوم` group, `المنهج-والمصادر.md`, followed at the end by `تدبر السور (ذكاء اصطناعي): quran` and `تدبر السور ٢ (ذكاء اصطناعي): quran2`).
  - `surahs/fajr/.pages` orders Fajr subpages including `أدعية` (with `surahs/fajr/أدعية/.pages` ordering the 5 pure-recitation collections); `surahs/khatmas/.pages` is auto-generated newest-first by `build_khatmas.py`; `surahs/verses/.pages`, `quran/.pages`, and `quran2/.pages` use `order: asc`.
- **Custom CSS & JS:**
  - `surahs/stylesheets/extra.css`: Arabic typography (`--qf-font-scale`), `.dua-bank`, `.dua-recite-bar`, `body.qf-dua-focus`, `.qf-search-filter-bar`, `.qf-bookmarks-modal`, `.daily-reflection-card`, `.benefit-branch-bar`, `.khatma-snippet`, `.qf-sidebar-toggle`, `.qf-toc-collapsed`, `.ayah-jump-bar`, `.tl-note.qf-ayah-collapsed`, and `.surah-chip[hidden]`.
  - `surahs/javascripts/reading-mode.js`: Floating `📖` + `أ+`/`أ-`, one-tap `نسخ الرابط`, in-page filter/collapse on long `/fajr/` pages, `.benefit-branch-btn` topic filtering, and collapsible ayahs + in-surah quick search (`setupVersePageControls`).
  - `surahs/javascripts/surah-nav.js`: Mobile TOC auto-expand, desktop click-active-item TOC collapse (`.qf-toc-collapsed`), desktop sidebar hide/show button (`.qf-sidebar-toggle`), and active-surah scroll-into-view.
  - `surahs/javascripts/surah-picker.js`: Normalized Arabic live search and `السور المتدارسة` vs. `كل السور` filter toggle on the homepage.
  - `surahs/javascripts/qf-enhancements.js`: PWA Service Worker registration, global search AI badge & Circle-only filter, interactive Dua recitation focus/progress, personal `localStorage` bookmarks (`🔖 محفوظاتي`), and «تدبّر اليوم» daily reflection loader/shuffler.

---

## 4. CI/CD Workflows (`.github/workflows/`)

- **`validate.yml` (on `pull_request` to `main`):**
  - Checks out repo, sets up Python 3.12, runs `python scripts/validate_notes.py --strict`.
- **`deploy.yml` (on `push` to `main`, ignoring root/agent/template docs and `logs/**`):**
  - Installs `scripts/requirements.txt`, runs `python scripts/validate_notes.py --strict`, refreshes derived pages (`build_qa_digest.py`, `link_fajr_to_verses.py`, `build_benefit_hubs.py`, `aggregate.py`, `build_surah_index.py`, `build_khatmas.py`, `build_whatsnew.py`, `build_tags_doc.py`, `build_tags_index.py`, `build_ayah_compare.py`, `build_home.py`), re-runs `validate_notes.py --strict`, and deploys via `python -m mkdocs gh-deploy --strict --force --no-history --remote-name origin`.
- **Issue Templates (`.github/ISSUE_TEMPLATE/`):**
  - `add-tadabbur.yml` (mobile-friendly Arabic reflection/question form), `report-correction.yml` (errata/corrections form), and `config.yml`.

---

## 5. Remaining Architectural Couplings

1. **Default ASCII `toc` Slugifier:** Because `mkdocs.yml` does not enable `slugify_unicode`, Arabic headings without explicit `{: #id }` attributes receive `_1`, `_2` anchors at build time; index scripts omit `#anchor` unless an explicit `{: #id }` (or Ayah number) is present.
