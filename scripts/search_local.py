# -*- coding: utf-8 -*-
"""
search_local.py — محرك البحث المحلي الموحد (SQLite FTS5) للتدبر الحي
يفهرس 4 مصادر محلية في قاعدة بيانات سريعة (`data/local_search.db` المستبعدة من Git):
  1) أرشيف ملاحظات حلقة الفجر (`surahs/verses/` + `surahs/fajr/`) — يظهر أولاً لتنبيه الحلقة لما سبق مدارسته
  2) القرآن الكريم بالرسم العثماني (`obsidian-templates/data/quran-uthmani.json`)
  3) صحيحا البخاري ومسلم (`data/hadith/`)
  4) كتب التفسير المحلية (`data/tafsir/`: السعدي، الطبري، الوسيط، ابن كثير، التحرير والتنوير)

الاستخدام:
    python scripts/search_local.py --rebuild                  # بناء/تحديث الفهرس المحلي
    python scripts/search_local.py "ابراهيم سقيم"             # بحث موحد (ملاحظات الحلقة أولاً)
    python scripts/search_local.py "سقيم" --scope notes       # حصر البحث في ملاحظات الحلقة
    python scripts/search_local.py --surah 37 --ayah 89       # ملف الآية الشامل للجلسة الحية
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
import time
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from surahs import BY_NUMBER

PROJECT = ROOT.parent
SURAHS_DIR = PROJECT / "surahs"
VERSES_DIR = SURAHS_DIR / "verses"
FAJR_DIR = SURAHS_DIR / "fajr"
QURAN_JSON = PROJECT / "obsidian-templates" / "data" / "quran-uthmani.json"
TAFSIR_DIR = PROJECT / "data" / "tafsir"
HADITH_DIR = PROJECT / "data" / "hadith"
DB_PATH = PROJECT / "data" / "local_search.db"

TASHKEEL_RE = re.compile(r"[\u064B-\u065F\u0670\u06D6-\u06ED\u0640\ufeff]")
PUNCT_RE = re.compile(r"[^\w\s\u0600-\u06FF]+")
ATTR_ID_RE = re.compile(r"\{:\s*#([^\s}]+)\s*\}")
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
VERSE_META_LINK_RE = re.compile(r"\(\.\./(?:verses|quran)/(\d{3})-[^)#\s]+\.md(?:#([^)]+))?\)")

NORM_TRANS = str.maketrans({
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
    "ة": "ه", "ى": "ي",
    "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4",
    "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9",
})

NAME_TO_NUM = {name.strip().replace(" ", "-"): num for num, name in BY_NUMBER.items()}
BOOK_TITLES = {
    "saadi": "تفسير السعدي",
    "tabari": "تفسير الطبري",
    "wasit": "التفسير الوسيط لطنطاوي",
    "ibnkathir": "تفسير ابن كثير",
    "tanweer": "التحرير والتنوير لابن عاشور",
    "qurtubi": "تفسير القرطبي",
    "baghawi": "تفسير البغوي",
}
SKIP_FAJR = {"index.md", "أسئلة-وأجوبة-مختصرة.md", "سجل-الأسئلة.md"}


def normalize_arabic(text: str) -> str:
    if not text:
        return ""
    s = TASHKEEL_RE.sub("", text)
    s = s.translate(NORM_TRANS)
    s = PUNCT_RE.sub(" ", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip().lower()


def clean_excerpt(text: str, limit: int = 240) -> str:
    s = re.sub(r"<!--.*?-->", " ", text, flags=re.DOTALL)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"[*_`>#]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) <= limit:
        return s
    sp = s[:limit].rfind(" ")
    return (s[:sp] if sp > 120 else s[:limit]).rstrip("،؛. ") + "…"


def collect_notes() -> list[tuple]:
    """يجمع H2 notes من verses/ وfajr/ بصيغة صفوف لإدراجها في SQLite."""
    rows: list[tuple] = []

    # 1) surahs/verses/NNN-سورة.md
    for f in sorted(VERSES_DIR.glob("[0-9][0-9][0-9]-*.md")):
        sid = int(f.name[:3])
        sname = BY_NUMBER.get(sid, f.stem[4:])
        raw = re.sub(r"<!--.*?-->", "", f.read_text(encoding="utf-8"), flags=re.DOTALL)
        heads = list(re.finditer(r"^##\s+(.+)$", raw, re.MULTILINE))
        for i, h in enumerate(heads):
            sec = raw[h.end():(heads[i + 1].start() if i + 1 < len(heads) else len(raw))]
            hd = h.group(1).strip()
            idm = ATTR_ID_RE.search(hd)
            clean_hd = ATTR_ID_RE.sub("", hd).strip().rstrip(":")
            am = re.search(r"آي[ا|ة|ات]*\s*(\d+)", clean_hd)
            ayah = int(am.group(1)) if am else None
            anch = idm.group(1) if idm else (str(ayah) if ayah else "")
            sa_key = f"{sid}:{ayah}" if ayah else ""
            dates = DATE_RE.findall(sec)
            dt = max(dates) if dates else ""
            title = f"{sname} — {clean_hd}"
            rel = f"surahs/verses/{f.name}" + (f"#{anch}" if anch else "")
            excerpt = clean_excerpt(sec)
            rows.append((
                "notes",
                rel,
                sa_key,
                dt,
                title,
                excerpt,
                normalize_arabic(title),
                normalize_arabic(sec),
            ))

    # 2) surahs/fajr/*.md + أدعية/*.md
    for f in sorted(FAJR_DIR.rglob("*.md")):
        if f.name in SKIP_FAJR:
            continue
        raw = re.sub(r"<!--.*?-->", "", f.read_text(encoding="utf-8"), flags=re.DOTALL)
        heads = list(re.finditer(r"^##\s+(.+)$", raw, re.MULTILINE))
        for i, h in enumerate(heads):
            sec = raw[h.end():(heads[i + 1].start() if i + 1 < len(heads) else len(raw))]
            hd = h.group(1).strip()
            idm = ATTR_ID_RE.search(hd)
            title = ATTR_ID_RE.sub("", hd).strip()
            anch = idm.group(1) if idm else ""
            sa_key = ""
            m_ref = re.search(r"\[([^\]]+?:\s*(\d+))\]\(\.\./(?:verses|quran)/(\d{3})-", sec)
            if m_ref:
                sa_key = f"{int(m_ref.group(3))}:{int(m_ref.group(2))}"
            dates = DATE_RE.findall(sec)
            dt = max(dates) if dates else ""
            rel = f.relative_to(PROJECT).as_posix() + (f"#{anch}" if anch else "")
            excerpt = clean_excerpt(sec)
            rows.append((
                "notes",
                rel,
                sa_key,
                dt,
                title,
                excerpt,
                normalize_arabic(title),
                normalize_arabic(sec),
            ))
    return rows


def collect_quran() -> list[tuple]:
    if not QURAN_JSON.exists():
        return []
    data = json.loads(QURAN_JSON.read_text(encoding="utf-8"))
    rows: list[tuple] = []
    for key, text in data.items():
        if ":" not in key:
            continue
        s_str, a_str = key.split(":", 1)
        sid = int(s_str)
        sname = BY_NUMBER.get(sid, s_str)
        title = f"[{sname}: {a_str}] ({key})"
        clean_t = text.lstrip("\ufeff").strip()
        rows.append((
            "quran",
            f"quran-uthmani:{key}",
            key,
            "",
            title,
            clean_t,
            normalize_arabic(title),
            normalize_arabic(clean_t),
        ))
    return rows


def collect_hadith() -> list[tuple]:
    rows: list[tuple] = []
    if not HADITH_DIR.exists():
        return rows
    labels = {"bukhari": "صحيح البخاري", "muslim": "صحيح مسلم"}
    for col in ("bukhari", "muslim"):
        fp = HADITH_DIR / f"{col}.json"
        if not fp.exists():
            continue
        items = json.loads(fp.read_text(encoding="utf-8"))
        for it in items:
            txt = it.get("text", "")
            num = it.get("hadithnumber", "")
            title = f"{labels[col]} — رقم {num}"
            rows.append((
                "hadith",
                f"{col}:{num}",
                "",
                "",
                title,
                clean_excerpt(txt, 320),
                normalize_arabic(title),
                normalize_arabic(txt),
            ))
    return rows


def collect_tafsir() -> list[tuple]:
    rows: list[tuple] = []
    if not TAFSIR_DIR.exists():
        return rows
    for fp in sorted(TAFSIR_DIR.glob("*.json")):
        book = fp.stem
        btitle = BOOK_TITLES.get(book, book)
        data = json.loads(fp.read_text(encoding="utf-8"))
        for key, txt in data.items():
            if ":" not in key or not txt:
                continue
            s_str, a_str = key.split(":", 1)
            sname = BY_NUMBER.get(int(s_str), s_str) if s_str.isdigit() else s_str
            title = f"{btitle} — [{sname}: {a_str}]"
            rows.append((
                "tafsir",
                f"{book}:{key}",
                key,
                "",
                title,
                clean_excerpt(txt, 300),
                normalize_arabic(title),
                normalize_arabic(txt),
            ))
    return rows


def build_db() -> None:
    t0 = time.time()
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp_db = DB_PATH.with_suffix(".db.tmp")
    if tmp_db.exists():
        tmp_db.unlink()

    conn = sqlite3.connect(tmp_db)
    cur = conn.cursor()
    cur.execute("PRAGMA journal_mode = OFF;")
    cur.execute("PRAGMA synchronous = OFF;")
    cur.execute(
        """
        CREATE TABLE docs (
            id INTEGER PRIMARY KEY,
            scope TEXT NOT NULL,
            source TEXT NOT NULL,
            surah_ayah TEXT,
            date TEXT,
            title TEXT NOT NULL,
            excerpt TEXT NOT NULL
        );
        """
    )
    cur.execute(
        """
        CREATE VIRTUAL TABLE docs_fts USING fts5(
            title_norm,
            body_norm,
            content='',
            tokenize='unicode61'
        );
        """
    )

    loaders = [
        ("notes", collect_notes),
        ("quran", collect_quran),
        ("hadith", collect_hadith),
        ("tafsir", collect_tafsir),
    ]
    counts: dict[str, int] = {}
    doc_id = 1
    for scope, fn in loaders:
        items = fn()
        counts[scope] = len(items)
        doc_batch = []
        fts_batch = []
        for sc, src, sa, dt, title, excerpt, tnorm, bnorm in items:
            doc_batch.append((doc_id, sc, src, sa, dt, title, excerpt))
            fts_batch.append((doc_id, tnorm, bnorm))
            doc_id += 1
        cur.executemany(
            "INSERT INTO docs(id, scope, source, surah_ayah, date, title, excerpt) VALUES (?,?,?,?,?,?,?)",
            doc_batch,
        )
        cur.executemany(
            "INSERT INTO docs_fts(rowid, title_norm, body_norm) VALUES (?,?,?)",
            fts_batch,
        )
    cur.execute("CREATE INDEX idx_docs_scope_sa ON docs(scope, surah_ayah);")
    conn.commit()
    conn.close()

    if DB_PATH.exists():
        DB_PATH.unlink()
    tmp_db.rename(DB_PATH)
    elapsed = time.time() - t0
    total = sum(counts.values())
    print(
        f"✓ بُني الفهرس المحلي الموحد ({DB_PATH.relative_to(PROJECT)}) في {elapsed:.2f} ث: "
        f"{total} سجل (ملاحظات: {counts['notes']}، قرآن: {counts['quran']}، "
        f"حديث: {counts['hadith']}، تفسير: {counts['tafsir']})."
    )


def ensure_db() -> sqlite3.Connection:
    if not DB_PATH.exists():
        build_db()
    return sqlite3.connect(DB_PATH)


def search_query(query: str, scope: str, limit: int) -> None:
    conn = ensure_db()
    norm_q = normalize_arabic(query)
    tokens = [t for t in norm_q.split() if len(t) >= 2]
    if not tokens:
        sys.exit("✗ أدخل كلمة بحث عربية من حرفين على الأقل.")
    fts_expr = " AND ".join(f'"{t}"*' for t in tokens)

    scopes = ["notes", "quran", "hadith", "tafsir"] if scope == "all" else [scope]
    scope_headers = {
        "notes": "🌅 ملاحظات الحلقة الموثقة (أولوية أولى)",
        "quran": "📖 القرآن الكريم (الرسم العثماني)",
        "hadith": "📜 صحيحا البخاري ومسلم",
        "tafsir": "📚 التفاسير المحلية",
    }

    total_hits = 0
    for sc in scopes:
        rows = conn.execute(
            """
            SELECT d.source, d.surah_ayah, d.date, d.title, d.excerpt
            FROM docs_fts f
            JOIN docs d ON d.id = f.rowid
            WHERE docs_fts MATCH ? AND d.scope = ?
            ORDER BY bm25(docs_fts, 4.0, 1.0)
            LIMIT ?
            """,
            (fts_expr, sc, limit),
        ).fetchall()
        if not rows:
            continue
        total_hits += len(rows)
        print("=" * 70)
        print(f"{scope_headers[sc]} — ({len(rows)} نتائج)")
        print("=" * 70)
        for src, sa, dt, title, excerpt in rows:
            meta_bits = [b for b in (dt, sa, src) if b]
            print(f"• {title}")
            print(f"  [{' | '.join(meta_bits)}]")
            print(f"  {excerpt}\n")
    conn.close()
    if total_hits == 0:
        print(f"لا توجد نتائج مطابقة لـ «{query}» ضمن النطاق ({scope}).")


def lookup_ayah_dossier(surah: int, ayah: int) -> None:
    conn = ensure_db()
    sa = f"{surah}:{ayah}"
    sname = BY_NUMBER.get(surah, str(surah))
    print("=" * 70)
    print(f"📖 ملف الآية الشامل للجلسة الحية: سورة {sname} [{sa}]")
    print("=" * 70)

    q_row = conn.execute(
        "SELECT excerpt FROM docs WHERE scope='quran' AND surah_ayah=?",
        (sa,),
    ).fetchone()
    if q_row:
        print(f"\n﴿{q_row[0]}﴾\n")

    notes = conn.execute(
        "SELECT source, date, title, excerpt FROM docs WHERE scope='notes' AND surah_ayah=? ORDER BY date DESC",
        (sa,),
    ).fetchall()
    print(f"--- 🌅 ما سبقت مدارسته في الحلقة ({len(notes)}) ---")
    if notes:
        for src, dt, title, excerpt in notes:
            print(f"• {title} ({dt or 'بلا تاريخ'}) -> {src}")
            print(f"  {excerpt}\n")
    else:
        print("• لم تُوثَّق ملاحظات سابقة لهذه الآية بعد.\n")

    tafsirs = conn.execute(
        "SELECT source, title, excerpt FROM docs WHERE scope='tafsir' AND surah_ayah=?",
        (sa,),
    ).fetchall()
    conn.close()

    order = {"saadi": 0, "tabari": 1, "wasit": 2, "ibnkathir": 3, "tanweer": 4}
    tafsirs.sort(key=lambda r: order.get(r[0].split(":")[0], 9))
    print(f"--- 📚 ملخص التفاسير المحلية ({len(tafsirs)}) ---")
    for _, title, excerpt in tafsirs:
        print(f"• {title}: {excerpt}\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="محرك البحث المحلي الموحد لمشروع قرآن فجر (SQLite FTS5).")
    parser.add_argument("query", nargs="?", help="عبارة البحث")
    parser.add_argument("--rebuild", action="store_true", help="إعادة بناء الفهرس المحلي من الصفر")
    parser.add_argument("--scope", choices=["all", "notes", "quran", "hadith", "tafsir"], default="all")
    parser.add_argument("--limit", type=int, default=5, help="الحد الأقصى للنتائج في كل نطاق")
    parser.add_argument("--surah", type=int, help="رقم السورة لعرض ملف الآية الشامل")
    parser.add_argument("--ayah", type=int, help="رقم الآية مع --surah")
    args = parser.parse_args()

    if args.rebuild:
        build_db()
        if not args.query and not (args.surah and args.ayah):
            return

    if args.surah and args.ayah:
        lookup_ayah_dossier(args.surah, args.ayah)
        return

    if args.query:
        search_query(args.query, args.scope, args.limit)
        return

    parser.print_help()


if __name__ == "__main__":
    main()
