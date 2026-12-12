# Resources — `quran-fagr`

## MkDocs Material
- **URL**: https://squidfunk.github.io/mkdocs-material/
- **Type**: Static site generator / theme
- **Cost**: #cost/free
- **Format**: #format/python #format/webapp
- **Projects**: #project/quran-fagr
- **Status**: #status/in-use
- **Notes**: Core publishing engine (`docs_dir: surahs`) with RTL Arabic support, `awesome-pages`, `tags`, `search` (`lang: ar`), and custom build hook (`scripts/hooks/note_types.py`).

## GitHub Pages & GitHub Actions
- **Type**: Hosting / CI-CD
- **Cost**: #cost/free
- **Projects**: #project/quran-fagr
- **Status**: #status/in-use
- **Notes**: `.github/workflows/validate.yml` checks PRs; `.github/workflows/deploy.yml` validates notes, refreshes derived pages, and deploys to `gh-pages` on push to `main`.

## Obsidian + Templater
- **Type**: Markdown editor & template plugin
- **Cost**: #cost/free
- **Projects**: #project/quran-fagr
- **Status**: #status/in-use
- **Notes**: Desktop/mobile vault rooted at the repo; `obsidian-templates/` provides offline Uthmani ayah lookup (`quran-uthmani.json`) and note scaffolding.

## Offline Tafsir & Hadith Corpora (`spa5k/tafsir_api`, `fawazahmed0/hadith-api`, `alquran.cloud`, `api.quran.com`)
- **Type**: Scholarly datasets / APIs
- **Cost**: #cost/free
- **Format**: #format/json #format/python
- **Projects**: #project/quran-fagr
- **Status**: #status/in-use
- **Notes**: Downloaded locally (gitignored under `data/tafsir/`, `data/hadith/`, `scripts/data/`) for instant offline verification via `scripts/tafsir_local.py`, `scripts/hadith_local.py`, `scripts/validate_hadith.py`, and `scripts/validate_quran.py`.

## Gemini API (`google-genai` Python SDK)
- **URL**: https://aistudio.google.com/apikey
- **Type**: API / library
- **Cost**: #cost/freemium
- **Format**: #format/api #format/python
- **Projects**: #project/quran-fagr
- **Status**: #status/optional
- **Notes**: Used by optional CLI helper `scripts/ask.py` and the completed 114-surah batch generator `scripts/contemplate.py`.

## Pandoc
- **URL**: https://pandoc.org
- **Type**: CLI tool
- **Cost**: #cost/free
- **Projects**: #project/quran-fagr
- **Status**: #status/optional
- **Notes**: Optional `.docx` export from `scripts/combine.py` (`pandoc _combined.md -o quran-fagr.docx`).
