# Quran Fagr — تدبر القرآن (مشروع فجر)

An Arabic RTL Quran contemplation and study-circle archive (**تدبر القرآن — مشروع فجر**) built with **MkDocs Material**, Python indexing/validation scripts, and GitHub Actions.

- **Live Site:** https://johanliebert66.github.io/quran-fagr/
- **Canonical Operating Guide (AI- & Tool-Agnostic):** [`AGENTS.md`](AGENTS.md)
- **Project Continuity Docs:** [`docs/STATE.md`](docs/STATE.md) · [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) · [`docs/DECISIONS.md`](docs/DECISIONS.md) · [`docs/CONTRIBUTING_NOTES.md`](docs/CONTRIBUTING_NOTES.md) · [`docs/ROADMAP.md`](docs/ROADMAP.md)

---

## Key Features

- **Verse-by-Verse Tadabbur (`surahs/verses/`):** 114 surah files organized in strict ascending Mushaf Ayah order with Uthmani quotes, Khatma badges, type chips (`تأمل` / `سؤال`), and auto-injected bidirectional links to Fajr circle benefits (`scripts/link_fajr_to_verses.py`).
- **Fajr Circle Archive (`surahs/fajr/`):** Full unabridged Q&As (`أسئلة-وأجوبة.md`), per-session digest (`سجل-الأسئلة.md`), linguistic/rhetorical/fiqh/tajweed notes, general methodological rules (`قواعد-وتنبيهات-عامة.md`), and completion supplications.
- **Khatma & Index Automation:** Automatic Khatma cycle tracking (`surahs/khatmas/`), `whats-new.md`, `notes-by-surah.md`, `الملاحظات-حسب-الوسم.md`, `معجم-الوسوم.md`, and `مقارنة-التدبر.md`.
- **Offline Scholarly Verification:** Local Uthmani Quran text (`obsidian-templates/data/quran-uthmani.json`) plus local Tafsir & Hadith verification scripts (`scripts/tafsir_local.py`, `scripts/hadith_local.py`, `scripts/validate_hadith.py`).
- **Strict CI Validation & Auto-Deploy:** Pull requests run `scripts/validate_notes.py`; pushes to `main` validate, refresh derived pages, and deploy to `gh-pages` via `.github/workflows/deploy.yml`.

---

## Site Navigation

```text
الرئيسية                 ← بوابة تفاعلية سريعة (لوحة تحكم + محدد فوري للسور)
تدبر الآيات              ← مدارسة الآيات بالتسلسل المصحفي (#تدبر / #سؤال)
مشاركات حلقة الفجر       ← سجل الأسئلة، الأسئلة والأجوبة، الفوائد اللغوية/البلاغية/الفقهية، القواعد، التجويد، الأدعية
ختمات                    ← سجل الختمات (الختمة الجارية في الصدارة)
الجديد                   ← آخر 25 تحديثاً مرتبة زمنياً
فهرس حسب السورة          ← فهرس شامل يربط السور بملاحظاتها
الوسوم                   ← الملاحظات حسب الوسم + معجم الوسوم + مقارنة التدبر
المنهج والمصادر          ← الرؤية العلمية والمراجع المعتمدة
```

> **Note on hidden legacy tabs:** `surahs/quran/` and `surahs/quran2/` hold the completed 114-surah AI-generated overviews (`contemplate.py` rollout complete). Both are intentionally excluded from primary navigation (`surahs/.pages`) so visitors focus on the study circle's verified reflections. The legacy `daily-update.ps1` and `fajr-notes.xlsx` artifacts have been retired.

---

## Quick Setup & Commands

```powershell
# Install dependencies (or use environment.yml via conda)
pip install -r scripts/requirements.txt

# Optional: download offline Tafsir & Hadith JSON corpora (into gitignored data/)
python scripts/download_tafsirs.py
python scripts/download_hadiths.py

# Local preview
mkdocs serve                      # http://127.0.0.1:8000
```

### Adding Notes & Rebuilding Locally
See [`docs/CONTRIBUTING_NOTES.md`](docs/CONTRIBUTING_NOTES.md) for templates and Obsidian Templater instructions (`obsidian-templates/`).

```powershell
# Generate a metadata line
python scripts/note.py 37 175 لغة بلاغة

# Rebuild all derived pages & validate strictly
python scripts/link_fajr_to_verses.py
python scripts/build_khatmas.py
python scripts/build_surah_index.py
python scripts/build_whatsnew.py
python scripts/build_tags_index.py
python scripts/build_tags_doc.py
python scripts/build_ayah_compare.py
python scripts/validate_notes.py --strict
python scripts/validate_hadith.py --check-notes
python -m mkdocs build --strict
```

### Publishing
- **Never** run `git add -A` or `mkdocs gh-deploy` locally.
- Stage specific modified files and push to `main` — GitHub Actions handles `gh-pages` deployment automatically.
