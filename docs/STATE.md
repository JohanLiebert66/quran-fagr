# Project State — `quran-fagr`

> **Last Verified:** 2026-12-12 (Post Phases 1–4 completion on `feat/docs-fixes-and-ux`)  
> **Live Site:** https://johanliebert66.github.io/quran-fagr/  
> **Repository:** `JohanLiebert66/quran-fagr` (branch `main` → GitHub Actions deploys to `gh-pages`)

---

## 1. Deployment & CI Health

| Component | Status | Notes |
| :--- | :--- | :--- |
| Static Site Build (`python -m mkdocs build --strict`) | Passing | Clean strict build with zero errors or anchor warnings |
| Deploy Workflow (`.github/workflows/deploy.yml`) | Operational | Runs `validate_notes.py`, `link_fajr_to_verses.py`, all `build_*.py` scripts, and deploys `gh-pages`; ignores root/agent/doc paths |
| PR Note Validation (`.github/workflows/validate.yml`) | Operational | Runs `python scripts/validate_notes.py` on pull requests to `main` |
| Strict Note Validator (`python scripts/validate_notes.py --strict`) | Passing | **512 metadata lines** checked in `surahs/`: **0 errors**, **0 warnings** |
| Hadith Audit (`python scripts/validate_hadith.py --check-notes`) | Passing | Scans both `surahs/fajr/` and `surahs/verses/` (123 files checked, UTF-8 safe) |

---

## 2. Content & Corpora Inventory

### A. Hand-Authored Study Notes
- **Verse Reflections (`surahs/verses/`):** 114 surah files total
  - **50 files** populated (**49** with hand-written `##` ayah reflections totaling **135** sections, plus `001-الفاتحة.md` with auto-linked general Fajr benefits).
  - **64 files** are empty skeleton files (`# NNN — اسم` + HTML comment template, rendering `.empty-surah-notice` at build time).
  - All metadata links unified to `../verses/NNN-اسم.md` (0 legacy `../quran/` links remain in `verses/` and `fajr/`).
- **Fajr Circle Categories (`surahs/fajr/`):**
  - `أسئلة-وأجوبة.md`: **131** H2 entries (3,127 lines) — primary unabridged Q&A archive
  - `أسئلة-وأجوبة-مختصرة.md`: **103** H2 entries (1,050 lines) — excluded from automated index duplication (`build_khatmas`, `build_whatsnew`, `build_surah_index`, `build_tags_index`)
  - `سجل-الأسئلة.md`: **36** H2 session entries (379 lines)
  - `فوائد-لغوية.md`: **63** H2 entries (761 lines)
  - `فوائد-بلاغية.md`: **43** H2 entries (466 lines)
  - `قواعد-وتنبيهات-عامة.md`: **7** H2 entries (157 lines)
  - `أدعية-ختم-القرآن.md`: **5** H2 entries (141 lines)
  - `فوائد-فقهية.md`: **3** H2 entries (34 lines)
  - `تجويد.md`: **2** H2 entries (32 lines)

### B. Derived Index Pages (Verified Post Phase 1)
- `surahs/khatmas/`: 3 Khatmas (`001`: 90 notes, `002`: 181 notes, `003`: 95 notes), with `khatmas/.pages` auto-generated newest-first (`003` → `002` → `001`).
- `surahs/notes-by-surah.md`: 50 surahs, 370 deduplicated entries.
- `surahs/whats-new.md`: Latest 25 entries with surah names and multi-date sorting.
- `surahs/الملاحظات-حسب-الوسم.md`: 40 inline tags with quick-jump bar and `#anchor` links, exposed under the `الوسوم` nav tab alongside `معجم-الوسوم.md` (23 approved tags) and `مقارنة-التدبر.md` (3 multi-date repeated ayahs).

### C. Khatma Registry (`surahs/khatmas/index.md`)
| # | Name | Start | End | Status |
| :--- | :--- | :--- | :--- | :--- |
| 1 | ختمة الفجر — البداية | `2026-09-09` | `2026-10-13` | Completed |
| 2 | ختمة الفجر الثانية | `2026-10-15` | `2026-11-13` | Completed |
| 3 | ختمة الفجر الثالثة | `2026-11-14` | `—` | **Active (Current)** |

### D. Hidden Legacy Tabs & Offline Corpora
- `surahs/quran/` (116 `.md` files) and `surahs/quran2/` (115 `.md` files): intentionally excluded from `surahs/.pages`.
- Tracked Uthmani text: `obsidian-templates/data/quran-uthmani.json` (6,236 verses).
- Gitignored local corpora: `data/tafsir/` (`ibnkathir.json`, `tanweer.json`, `tabari.json`, `wasit.json`, `saadi.json`) and `data/hadith/` (`bukhari.json`, `muslim.json`).

---

## 3. Remaining Backlog

Phases 1–4 are complete (see [ROADMAP.md](ROADMAP.md) for the few optional future backlog items such as automatic Q&A digest generation from `verses/`, Vane local RAG integration, and Khatma PDF export).
