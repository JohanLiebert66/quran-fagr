# -*- coding: utf-8 -*-
"""
note_types.py — MkDocs hook لتنسيق الملاحظات وقت البناء، دون تعديل المصدر.

يفعل ثلاثة أمور:
  1) شارة نوع (chip) على كل سطر ملاحظة حسب موقع الصفحة (أو وسم #سؤال في الآيات):
        verses/*  → تأمل (أو سؤال عند #سؤال)   fajr/…لغوية → لغة
        fajr/…بلاغية → بلاغة                   fajr/…فقهية → فقه
        fajr/تجويد → تجويد                     fajr/أسئلة… → سؤال
        fajr/قواعد… → قاعدة                    fajr/أدعية… → دعاء
  2) شارات الختمة (مثل «ختمة ١» و«ختمة ٢») مستنتَجة من كل التواريخ في سطر الميتاداتا
     عبر سجل surahs/khatmas/index.md (نفس منطق build_khatmas).
  3) على صفحات الآيات (verses/) فقط: يلفّ كل ملاحظة في <div class="tl-note">
     ليرسم extra.css خطًّا زمنيًا رأسيًا نظيفًا دون فواصل ختمات مبعثرة.

يُسجَّل في mkdocs.yml تحت hooks:.
"""
from __future__ import annotations

import re
import sys
from datetime import date
from pathlib import Path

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

H2_RE = re.compile(r"^##\s+\S")
NOTE_LINE_RE = re.compile(r"^(\s*)(\*\s*\d{4}-\d{2}-\d{2}\b.*)$")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
TAG_RE = re.compile(r"#([^\s#·)\]*،,]+)")
QUESTION_TAG_RE = re.compile(r"(?:^|[\s·*])#سؤال(?=$|[\s·*،,)\]])")
_AR_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")

# صفحة فهرس الوسوم (في surahs/)؛ صفحات الملاحظات تحتها بمستوى واحد ⇒ "../"
TAGS_INDEX = "الملاحظات-حسب-الوسم.md"

_KHATMAS: list[dict] = []   # سجل الختمات، يُحمَّل مرّة في on_config
_khatma_for = None          # دالة المطابقة من khatmas_registry
_tag_anchor = None          # دالة مُعرِّف قسم الوسم من tag_vocabulary


def on_config(config):
    """يحمّل سجل الختمات مرّة واحدة عند بدء البناء."""
    global _KHATMAS, _khatma_for, _tag_anchor
    scripts_dir = Path(__file__).resolve().parent.parent
    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))
    from khatmas_registry import parse_registry, khatma_for
    from tag_vocabulary import tag_anchor
    _khatma_for = khatma_for
    _tag_anchor = tag_anchor
    registry = Path(config["docs_dir"]) / "khatmas" / "index.md"
    _KHATMAS = parse_registry(registry)
    return config


def _classify(src_path: str) -> tuple[str, str] | None:
    p = src_path.replace("\\", "/")
    for needle, result in RULES:
        if needle in p:
            return result
    return None


def _ar(n: int) -> str:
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


def on_page_markdown(markdown: str, *, page, config, files) -> str:
    kind = _classify(page.file.src_path)
    if kind is None:
        return markdown
    default_label, default_css = kind
    is_verses = "verses/" in page.file.src_path.replace("\\", "/")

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
        lines[i] = f'{m.group(1)}{chip}{"".join(badges)}{_linkify_tags(body)}'

    if not is_verses:
        return "\n".join(lines)

    # صفحات الآيات: لفّ كل ملاحظة في .tl-note (دون فواصل ختمات لأن الترتيب رقمي بالآية)
    h2_idx = [i for i in range(n) if h2[i]]
    if not h2_idx:
        return "\n".join(lines)

    out: list[str] = list(lines[: h2_idx[0]])   # ما قبل أول عنوان ملاحظة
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
    return "\n".join(out)
