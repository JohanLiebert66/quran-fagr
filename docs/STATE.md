# Project State — `quran-fagr`

> **Last Verified:** 2026-12-19 (Session 2026-12-18: At-Tur 52:12/24 & Al-Balad 90:11; closed Khatma 3 on `2026-12-18` & started Khatma 4 on `2026-12-19`)  
> **Live Site:** https://johanliebert66.github.io/quran-fagr/  
> **Repository:** `JohanLiebert66/quran-fagr` (branch `main` → GitHub Actions deploys to `gh-pages`)

---

## 1. Deployment & CI Health

| Component | Status | Notes |
| :--- | :--- | :--- |
| Static Site Build (`python -m mkdocs build --strict`) | Passing | Clean strict build with zero errors or anchor warnings |
| Deploy Workflow (`.github/workflows/deploy.yml`) | Operational | Runs `validate_notes.py --strict`, `build_qa_digest.py`, derived builders, `--strict` post-check, and `mkdocs gh-deploy --strict` |
| PR Note Validation (`.github/workflows/validate.yml`) | Operational | Runs `python scripts/validate_notes.py --strict` on pull requests to `main` |
| Strict Note Validator (`python scripts/validate_notes.py --strict`) | Passing | **563 metadata lines** checked in `surahs/`: **0 errors**, **0 warnings** (includes `#فرع-...` benefit taxonomy checks) |
| Hadith Audit (`python scripts/validate_hadith.py --check-notes`) | Passing | Scans both `surahs/fajr/` and `surahs/verses/` (123 files checked, UTF-8 safe) |
| Unified Local Search (`scripts/search_local.py`) | Operational | `data/local_search.db` (SQLite FTS5, gitignored): **52,913** normalized records (404 notes, 6,236 Quran, 15,152 Hadith, 31,121 Tafsir) |

---

## 2. Content & Corpora Inventory

### A. Hand-Authored Study Notes
- **Verse Reflections (`surahs/verses/`):** 114 surah files total
  - **51 files** populated (**50** with hand-written `##` ayah reflections totaling **139** sections, plus `001-الفاتحة.md` with auto-linked general Fajr benefits).
  - **63 files** are empty skeleton files (`# NNN — اسم` + HTML comment template, rendering `.empty-surah-notice` at build time).
  - All metadata links unified to `../verses/NNN-اسم.md` (0 legacy `../quran/` links remain in `verses/` and `fajr/`).
- **Fajr Circle Categories (`surahs/fajr/`):**
  - `أسئلة-وأجوبة.md`: **136** H2 entries (132 dated Q&As; canonical single source of truth)
  - `أسئلة-وأجوبة-مختصرة.md`: **132** auto-generated brief cards (`build_qa_digest.py` + `scripts/qa_summaries.json`, 100% synced with `أسئلة-وأجوبة.md`, excluded from index duplication)
  - `سجل-الأسئلة.md`: **42** auto-generated session logs across **132** Q&As (`build_qa_digest.py`, unified format feeding `whatsapp_harvest.py`)
  - `فوائد-لغوية.md`: **66** H2 entries (tagged across 4 `#فرع-...` sub-categories + interactive filter)
  - `فوائد-بلاغية.md`: **43** H2 entries (tagged across 4 `#فرع-...` sub-categories + interactive filter)
  - `قواعد-وتنبيهات-عامة.md`: **7** H2 entries (157 lines)
  - `أدعية/`: **5** pure-recitation Dua Bank collections (`01`..`05`, max 10 verified Quran/Sunnah duas each) + `index.md`
  - `أدعية-ختم-القرآن.md`: **5** H2 entries (141 lines, scholarly analysis)
  - `فوائد-فقهية.md`: **3** H2 entries (tagged across 3 `#فرع-...` sub-categories + interactive filter)
  - `تجويد.md`: **2** H2 entries (32 lines)

### B. Derived Index Pages (Verified Post Phase 1)
- `surahs/khatmas/`: 4 Khatmas (`001`: 90 notes, `002`: 181 notes, `003`: 108 notes, `004`: 0 notes), with `khatmas/.pages` auto-generated newest-first (`004` → `003` → `002` → `001`).
- `surahs/notes-by-surah.md`: 51 surahs, 382 deduplicated entries.
- `surahs/whats-new.md`: Latest 25 entries with surah names and multi-date sorting.
- `surahs/الملاحظات-حسب-الوسم.md`: 51 inline tags with quick-jump bar and `#anchor` links, exposed under the `الوسوم` nav tab alongside `معجم-الوسوم.md` (34 approved tags) and `مقارنة-التدبر.md` (4 multi-date repeated ayahs).

### C. Khatma Registry (`surahs/khatmas/index.md`)
| # | Name | Start | End | Status |
| :--- | :--- | :--- | :--- | :--- |
| 1 | ختمة الفجر — البداية | `2026-09-09` | `2026-10-13` | Completed |
| 2 | ختمة الفجر الثانية | `2026-10-15` | `2026-11-13` | Completed |
| 3 | ختمة الفجر الثالثة | `2026-11-14` | `2026-12-18` | Completed |
| 4 | ختمة الفجر الرابعة | `2026-12-19` | `—` | **Active (Current)** |

### D. AI-Generated Overview Tabs (End of Nav) & Offline Corpora
- `surahs/quran/` (117 `.md` files) and `surahs/quran2/` (115 `.md` files): restored at the end of `surahs/.pages` with `index.md` notices and automatic per-page AI-generated warning admonitions injected by `note_types.py`.
- Tracked Uthmani text: `obsidian-templates/data/quran-uthmani.json` (6,236 verses).
- Gitignored local corpora: `data/tafsir/` (`ibnkathir.json`, `tanweer.json`, `tabari.json`, `wasit.json`, `saadi.json`) and `data/hadith/` (`bukhari.json`, `muslim.json`).

---

- `surahs/assets/daily-pool.json`: **240** curated reflections powering the homepage «تدبّر اليوم» card (`build_home.py`).
- Site-wide PWA & Sharing (`manifest.webmanifest`, `sw.js`, `overrides/main.html`, `assets/og-card.png`, `assets/icons/icon-{192,512}.png`).
- Normalized Arabic `search_index.json` (6,336 docs; `boost: 5.0` for Circle notes vs. `0.25` for AI tabs + client filter pill).

## 3. Remaining Backlog

Phases 1–6 are complete and deployed workflows are strictly validated (`--strict`). Future optional ideas can be added to [ROADMAP.md](ROADMAP.md) if needed.
