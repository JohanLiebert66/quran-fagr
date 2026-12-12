# -*- coding: utf-8 -*-
"""
note_types.py — MkDocs hook لتنسيق الملاحظات وقت البناء، دون تعديل المصدر.

يفعل أربعة أمور:
  1) شارة نوع (chip) على كل سطر ملاحظة حسب موقع الصفحة (أو وسم #سؤال في الآيات):
        verses/*  → تأمل (أو سؤال عند #سؤال)   fajr/…لغوية → لغة
        fajr/…بلاغية → بلاغة                   fajr/…فقهية → فقه
        fajr/تجويد → تجويد                     fajr/أسئلة… → سؤال
        fajr/قواعد… → قاعدة                    fajr/أدعية… → دعاء
  2) شارات الختمة (مثل «ختمة ١» و«ختمة ٢») مستنتَجة من كل التواريخ في سطر الميتاداتا
     عبر سجل surahs/khatmas/index.md (نفس منطق build_khatmas).
  3) على صفحات الآيات (verses/) فقط:
     - شريط انتقال سريع للآيات المدارسة في أعلى الصفحة (`.ayah-jump-bar`)
     - لفّ كل ملاحظة في `<div class="tl-note">` دون فواصل ختمات مبعثرة
     - شريط تنقّل للسورة السابقة/التالية المتدارسة (`.surah-pager`)
     - تنبيه مهذّب للسور التي لم تُوثَّق فيها ملاحظات بعد (`.empty-surah-notice`)

يُسجَّل في mkdocs.yml تحت hooks:.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import unquote

# (مُطابِق جزئي في المسار) -> (نص الشارة، صنف اللون)
RULES: list[tuple[str, tuple[str, str]]] = [
    ("verses/", ("تأمل", "reflection")),
    ("أسئلة", ("سؤال", "question")),
    ("لغوية", ("لغة", "linguistic")),
    ("بلاغية", ("بلاغة", "linguistic")),
    ("فقهية", ("فقه", "research")),
    ("تجويد", ("تجويد", "research")),
    ("قواعد", ("قاعدة", "research")),
    ("أدعية", ("دعاء", "reflection")),
]

H1_RE = re.compile(r"^#\s+\S")
H2_RE = re.compile(r"^##\s+\S")
NOTE_LINE_RE = re.compile(r"^(\s*)(\*\s*\d{4}-\d{2}-\d{2}\b.*)$")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
TAG_RE = re.compile(r"#([^\s#·)\]*،,]+)")
QUESTION_TAG_RE = re.compile(r"(?:^|[\s·*])#سؤال(?=$|[\s·*،,)\]])")
ATTR_ID_RE = re.compile(r"\{:\s*#([^\s}]+)\s*\}")
AYAH_LABEL_RE = re.compile(r"^(آي[ا|ة|ات]*\s*\d+(?:\s*[-–—]\s*\d+)?)")
AYAH_NUM_RE = re.compile(r"آي[ا|ة|ات]*\s*(\d+)")
AYAH_HEAD_RANGE_RE = re.compile(r"^##\s+آي[ا|ة|ات]*\s+(\d+)(?:\s*[-–—]\s*(\d+))?\b(.*)$")
VERSE_REF_LINK_RE = re.compile(r"\[([^\]]*?:\s*(\d+))\]\((\.\./verses/(\d{3}-[^)#\s]+)\.md)\)")
_AR_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")

# صفحة فهرس الوسوم (في surahs/)؛ صفحات الملاحظات تحتها بمستوى واحد ⇒ "../"
TAGS_INDEX = "الملاحظات-حسب-الوسم.md"

_KHATMAS: list[dict] = []   # سجل الختمات، يُحمَّل مرّة في on_config
_khatma_for = None          # دالة المطابقة من khatmas_registry
_tag_anchor = None          # دالة مُعرِّف قسم الوسم من tag_vocabulary
_POPULATED_VERSES: list[tuple[int, str, str]] = []  # [(surah_num, filename, label), ...]
_POPULATED_BY_NAME: dict[str, int] = {}
_VERSE_ANCHORS: dict[str, list[tuple[int, int, str]]] = {}  # stem -> [(a1, a2, anchor), ...]
_DUA_PAGES: list[tuple[str, str]] = []  # [(filename, title), ...]
_DUA_BY_NAME: dict[str, int] = {}


def on_config(config):
    """يحمّل سجل الختمات وقائمة السور المتدارسة ومراسي الآيات مرّة واحدة عند بدء البناء."""
    global _KHATMAS, _khatma_for, _tag_anchor, _POPULATED_VERSES, _POPULATED_BY_NAME, _VERSE_ANCHORS, _DUA_PAGES, _DUA_BY_NAME
    scripts_dir = Path(__file__).resolve().parent.parent
    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))
    from khatmas_registry import parse_registry, khatma_for
    from surahs import BY_NUMBER
    from tag_vocabulary import tag_anchor

    _khatma_for = khatma_for
    _tag_anchor = tag_anchor
    docs_dir = Path(config["docs_dir"])
    _KHATMAS = parse_registry(docs_dir / "khatmas" / "index.md")

    pop: list[tuple[int, str, str]] = []
    anchors_map: dict[str, list[tuple[int, int, str]]] = {}
    verses_dir = docs_dir / "verses"
    if verses_dir.exists():
        for f in sorted(verses_dir.glob("*.md")):
            m = re.match(r"^(\d{3})-", f.name)
            if not m:
                continue
            sid = int(m.group(1))
            raw = f.read_text(encoding="utf-8")
            has_general = "<!-- fajr-general-start -->" in raw
            clean = re.sub(r"<!--.*?-->", "", raw, flags=re.DOTALL)
            clean = re.sub(r"```.*?```", "", clean, flags=re.DOTALL)
            file_anchors: list[tuple[int, int, str]] = []
            for ln in clean.splitlines():
                hm = AYAH_HEAD_RANGE_RE.match(ln)
                if hm:
                    a1 = int(hm.group(1))
                    a2 = int(hm.group(2)) if hm.group(2) else a1
                    id_m = ATTR_ID_RE.search(hm.group(3))
                    anch = id_m.group(1) if id_m else str(a1)
                    file_anchors.append((a1, a2, anch))
            if file_anchors:
                anchors_map[f.stem] = file_anchors
            has_h2 = bool(re.search(r"^##\s+\S", clean, re.MULTILINE))
            if has_h2 or has_general:
                sname = BY_NUMBER.get(sid, f.stem[4:])
                pop.append((sid, f.name, f"{sid:03d} — {sname}"))
    pop.sort(key=lambda x: x[0])
    _POPULATED_VERSES = pop
    _POPULATED_BY_NAME = {fname: idx for idx, (_, fname, _) in enumerate(pop)}
    _VERSE_ANCHORS = anchors_map

    duas: list[tuple[str, str]] = []
    duas_dir = docs_dir / "fajr" / "أدعية"
    if duas_dir.exists():
        for f in sorted(duas_dir.glob("[0-9][0-9]-*.md")):
            first_h1 = next(
                (ln[2:].strip() for ln in f.read_text(encoding="utf-8").splitlines() if ln.startswith("# ")),
                f.stem,
            )
            duas.append((f.name, first_h1))
    _DUA_PAGES = duas
    _DUA_BY_NAME = {fname: idx for idx, (fname, _) in enumerate(duas)}
    return config


def _classify(src_path: str) -> tuple[str, str] | None:
    p = src_path.replace("\\", "/")
    for needle, result in RULES:
        if needle in p:
            return result
    return None


def _ar(n: int | str) -> str:
    return str(n).translate(_AR_DIGITS)


def _dates_of(meta_text: str) -> list[date]:
    out: list[date] = []
    for y, mo, da in DATE_RE.findall(meta_text):
        try:
            d = date(int(y), int(mo), int(da))
            if d not in out:
                out.append(d)
        except ValueError:
            pass
    return out


def _linkify_tags(text: str) -> str:
    """يحوّل #الوسم داخل سطر الميتاداتا إلى رابط لقسمه في فهرس الوسوم."""
    if _tag_anchor is None:
        return text

    def repl(m: re.Match) -> str:
        tag = m.group(1)
        if tag.startswith("وسم"):          # قالب — لا نربطه
            return m.group(0)
        return f"[#{tag}](../{TAGS_INDEX}#{_tag_anchor(tag)})"

    return TAG_RE.sub(repl, text)


def _resolve_verse_links(text: str) -> str:
    """يربط [السورة:آية](../verses/NNN-سورة.md) مباشرةً بمرساة الآية #N إن وُجدت."""
    if not _VERSE_ANCHORS:
        return text

    def repl(m: re.Match) -> str:
        link_label = m.group(1)
        ayah = int(m.group(2))
        rel_path = m.group(3)
        stem = m.group(4)
        for a1, a2, anch in _VERSE_ANCHORS.get(stem, []):
            if a1 <= ayah <= a2:
                return f"[{link_label}]({rel_path}#{anch})"
        return m.group(0)

    return VERSE_REF_LINK_RE.sub(repl, text)


def _build_jump_bar(lines: list[str], h2_idx: list[int]) -> str | None:
    chips: list[str] = []
    for i in h2_idx:
        raw_head = lines[i][3:].strip()
        id_m = ATTR_ID_RE.search(raw_head)
        clean = ATTR_ID_RE.sub("", raw_head).strip().rstrip(":").strip()
        num_m = AYAH_NUM_RE.search(clean)
        anchor = id_m.group(1) if id_m else (num_m.group(1) if num_m else "")
        if not anchor:
            continue
        lbl_m = AYAH_LABEL_RE.match(clean)
        label = _ar(lbl_m.group(1)) if lbl_m else clean[:24]
        chips.append(
            f'<a class="ayah-jump-chip" href="#{anchor}" data-ayah="{anchor}" data-label="{label}">{label}</a>'
        )
    if not chips:
        return None
    return (
        '<div class="ayah-jump-bar" aria-label="الانتقال السريع والبحث داخل السورة">\n'
        '  <div class="ayah-jump-toolbar">\n'
        f'    <span class="ayah-jump-label">⚡ الآيات المدارسة ({_ar(len(chips))}):</span>\n'
        '    <input type="search" id="surah-ayah-search" class="surah-ayah-search" placeholder="🔍 رقم الآية أو كلمة داخل السورة..." autocomplete="off" aria-label="بحث داخل السورة">\n'
        '    <button type="button" id="surah-collapse-all" class="page-collapse-btn">طيّ كل الآيات</button>\n'
        '  </div>\n'
        '  <div class="ayah-jump-chips">\n'
        f'    {"".join(chips)}\n'
        '  </div>\n'
        '  <p id="surah-ayah-empty" class="surah-empty-msg" hidden>لا توجد آية مطابقة داخل هذه السورة.</p>\n'
        "</div>"
    )


def _build_surah_pager(filename: str) -> str | None:
    idx = _POPULATED_BY_NAME.get(filename)
    if idx is None or len(_POPULATED_VERSES) < 2:
        return None
    prev_link = ""
    next_link = ""
    if idx > 0:
        _, p_file, p_label = _POPULATED_VERSES[idx - 1]
        prev_link = f'<span class="surah-pager-prev" markdown="1">[→ السورة السابقة: {p_label}]({p_file})</span>'
    if idx + 1 < len(_POPULATED_VERSES):
        _, n_file, n_label = _POPULATED_VERSES[idx + 1]
        next_link = f'<span class="surah-pager-next" markdown="1">[السورة التالية: {n_label} ←]({n_file})</span>'
    if not prev_link and not next_link:
        return None
    return f'\n---\n\n<div class="surah-pager" markdown="1">\n{prev_link}\n{next_link}\n</div>'


def _build_dua_pager(filename: str) -> str | None:
    idx = _DUA_BY_NAME.get(filename)
    if idx is None or not _DUA_PAGES:
        return None
    prev_link = '<span class="surah-pager-prev" markdown="1">[🏠 فهرس بنك الأدعية](index.md)</span>'
    next_link = '<span class="surah-pager-next" markdown="1">[🏠 فهرس بنك الأدعية](index.md)</span>'
    if idx > 0:
        p_file, p_title = _DUA_PAGES[idx - 1]
        prev_link = f'<span class="surah-pager-prev" markdown="1">[→ الباقة السابقة: {p_title}]({p_file})</span>'
    if idx + 1 < len(_DUA_PAGES):
        n_file, n_title = _DUA_PAGES[idx + 1]
        next_link = f'<span class="surah-pager-next" markdown="1">[الباقة التالية: {n_title} ←]({n_file})</span>'
    return (
        f'\n---\n\n<div class="surah-pager dua-pager" markdown="1">\n'
        f"{prev_link}\n"
        f'<span class="dua-pager-home" markdown="1">[🤲 فهرس الباقات](index.md)</span>\n'
        f"{next_link}\n"
        f"</div>"
    )


def _build_empty_notice(filename: str) -> str:
    edit_url = f"https://github.com/JohanLiebert66/quran-fagr/edit/main/surahs/verses/{filename}"
    return (
        '\n<div class="empty-surah-notice" markdown="1">\n\n'
        "### 📖 لم تُوثَّق تدبرات لهذه السورة بعد\n\n"
        "لم تُضَف ملاحظات أو تساؤلات لحلقة الفجر في هذه السورة حتى الآن.\n\n"
        f"- [🏠 العودة إلى الصفحة الرئيسية](../index.md)\n"
        f"- [📚 تصفح السور المتدارسة حالياً](../notes-by-surah.md)\n"
        f"- [✏️ إضافة أول تدبر عبر GitHub]({edit_url})\n\n"
        "</div>\n"
    )


def _inject_ai_disclaimer(markdown: str) -> str:
    banner = (
        '\n!!! warning "تنبيه منهجي — محتوى مولّد كلياً بالذكاء الاصطناعي"\n'
        '    هذا الشرح مولّد **كلياً بالذكاء الاصطناعي** للاستئناس بالنظرة الإجمالية للسورة، '
        'ولم يخضع كله للمدارسة التفصيلية في حلقة الفجر. لتدبرات الحلقة المحقّقة بالمراجع المعتمدة، '
        'راجع قسم **[تدبر الآيات](../verses/index.md)**.\n'
    )
    lines = markdown.split("\n")
    h1_pos = next((idx for idx, ln in enumerate(lines) if H1_RE.match(ln)), -1)
    if h1_pos >= 0:
        out = lines[: h1_pos + 1] + [banner] + lines[h1_pos + 1 :]
        return "\n".join(out)
    return banner.lstrip() + "\n" + markdown


def on_page_markdown(markdown: str, *, page, config, files) -> str:
    norm_path = page.file.src_path.replace("\\", "/")
    if norm_path.startswith(("quran/", "quran2/")) and not norm_path.endswith("/index.md"):
        return _inject_ai_disclaimer(markdown)
    kind = _classify(norm_path)
    if kind is None:
        return markdown
    default_label, default_css = kind
    is_verses = "verses/" in norm_path
    filename = Path(norm_path).name
    is_verses_surah = is_verses and bool(re.match(r"^\d{3}-", filename))

    lines = markdown.split("\n")
    n = len(lines)

    # تمييز الأسطر مع تجاهل كتل الكود وتعليقات HTML
    h2 = [False] * n
    meta = [False] * n
    in_fence = in_comment = False
    for i, line in enumerate(lines):
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if "<!--" in line:
            in_comment = True
        if in_comment:
            if "-->" in line:
                in_comment = False
            continue
        if H2_RE.match(line):
            h2[i] = True
        elif NOTE_LINE_RE.match(line):
            meta[i] = True

    # حقن الشارة (+ شارات الختمات) على أسطر الميتاداتا، وحفظ صنف اللون لكل سطر
    meta_css: dict[int, str] = {}
    for i in range(n):
        if not meta[i]:
            continue
        m = NOTE_LINE_RE.match(lines[i])
        body = m.group(2)

        if is_verses and QUESTION_TAG_RE.search(body):
            label, css = ("سؤال", "question")
        else:
            label, css = (default_label, default_css)
        meta_css[i] = css
        chip = f'<span class="note-type note-type--{css}">{label}</span>'

        badges: list[str] = []
        seen_k: set[int] = set()
        if _khatma_for:
            for d in _dates_of(body):
                k = _khatma_for(d, _KHATMAS)
                if k and k["number"] not in seen_k:
                    seen_k.add(k["number"])
                    badges.append(
                        f'<span class="note-type note-type--khatma">ختمة {_ar(k["number"])}</span>'
                    )
        lines[i] = f'{m.group(1)}{chip}{"".join(badges)}{_resolve_verse_links(_linkify_tags(body))}'

    if not is_verses:
        result = "\n".join(lines)
        if norm_path.startswith("fajr/أدعية/") and filename in _DUA_BY_NAME:
            dua_pager = _build_dua_pager(filename)
            if dua_pager:
                result += dua_pager
        return result

    h2_idx = [i for i in range(n) if h2[i]]
    if not h2_idx:
        out_empty = list(lines)
        if is_verses_surah:
            if filename in _POPULATED_BY_NAME:
                pager = _build_surah_pager(filename)
                if pager:
                    out_empty.append(pager)
            else:
                out_empty.append(_build_empty_notice(filename))
        return "\n".join(out_empty)

    # صفحات الآيات المتدارسة: شريط القفز السريع للآيات + لفّ كل ملاحظة في .tl-note + تنقّل السور
    preamble = list(lines[: h2_idx[0]])
    if is_verses_surah:
        jump_bar = _build_jump_bar(lines, h2_idx)
        if jump_bar:
            h1_pos = next((idx for idx, ln in enumerate(preamble) if H1_RE.match(ln)), -1)
            insert_at = h1_pos + 1 if h1_pos >= 0 else 0
            preamble = preamble[:insert_at] + ["", jump_bar, ""] + preamble[insert_at:]

    out: list[str] = preamble
    for s, start in enumerate(h2_idx):
        end = h2_idx[s + 1] if s + 1 < len(h2_idx) else n
        section = lines[start:end]

        meta_idx = next((j for j in range(start, end) if meta[j]), None)
        if meta_idx is None:
            out.extend(section)          # قسم بلا ملاحظة — اتركه كما هو
            continue

        sec_css = meta_css.get(meta_idx, default_css)
        out.append(f'<div class="tl-note tl-note--{sec_css}" markdown="1">')
        out.append("")
        out.extend(section)
        out.append("")
        out.append("</div>")

    if is_verses_surah:
        pager = _build_surah_pager(filename)
        if pager:
            out.append(pager)
    return "\n".join(out)


_AR_DIAC_RE = re.compile(r"[\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_AR_TOKEN_RE = re.compile(r"[\u0600-\u06FF0-9٠-٩]{2,}")
_AR_NORM_TRANS = str.maketrans({
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
    "ة": "ه", "ى": "ي",
    "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4",
    "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9",
})


def _norm_variants_for_doc(title: str, text: str) -> str:
    plain = _HTML_TAG_RE.sub(" ", f"{title} {text}")
    raw_tokens = set(_AR_TOKEN_RE.findall(plain))
    variants: list[str] = []
    seen = set(raw_tokens)
    for tok in raw_tokens:
        v1 = _AR_DIAC_RE.sub("", tok)
        v2 = v1.translate(_AR_NORM_TRANS)
        for cand in (v1, v2):
            if cand and len(cand) >= 2 and cand not in seen:
                seen.add(cand)
                variants.append(cand)
    return " ".join(variants)


def _doc_boost(location: str) -> float:
    loc = unquote(location or "")
    if loc.startswith(("quran/", "quran2/")):
        return 0.25
    if loc.startswith("fajr/"):
        if "أسئلة-وأجوبة-مختصرة" in loc:
            return 1.5
        return 5.0
    if loc.startswith("verses/"):
        return 5.0
    if loc.startswith("khatmas/"):
        return 2.0
    return 2.0


def on_post_build(config) -> None:
    """تطبيع فهرس البحث العربي وتقديم نتائج الحلقة على صفحات الذكاء الاصطناعي."""
    idx_path = Path(config["site_dir"]) / "search" / "search_index.json"
    if not idx_path.exists():
        return
    try:
        data = json.loads(idx_path.read_text(encoding="utf-8"))
    except Exception:
        return

    docs = data.get("docs")
    if not isinstance(docs, list):
        return

    for doc in docs:
        loc = doc.get("location", "")
        doc["boost"] = _doc_boost(loc)
        variants = _norm_variants_for_doc(doc.get("title", ""), doc.get("text", ""))
        if variants:
            doc["text"] = f'{doc.get("text", "")} <span class="qf-norm-idx" hidden>{variants}</span>'

    idx_path.write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
