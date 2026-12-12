# -*- coding: utf-8 -*-
"""
build_qa_digest.py — توحيد مصدر الأسئلة والأجوبة (`أسئلة-وأجوبة.md`) وتوليد:
  1) `surahs/fajr/أسئلة-وأجوبة-مختصرة.md` — بطاقات التلخيص الموجزة لكل الأسئلة الموثّقة
  2) `surahs/fajr/سجل-الأسئلة.md` — السجل الزمني للجلسات بأسلوب موحّد (يدعم `whatsapp_harvest.py`)

أولوية استخراج الخلاصة لكل سؤال:
  1) تعليق صريح داخل جسم السؤال في `أسئلة-وأجوبة.md`: `<!-- summary: ... -->`
  2) خلاصة محررة محفوظة في `scripts/qa_summaries.json` (بمفتاح `#slug`)
  3) استخلاص تلقائي ذكي من أول فقرة/جملتين جوهريتين في الجواب الكامل (<= 260 حرفاً)

الاستخدام:
    python scripts/build_qa_digest.py
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from khatmas_registry import khatma_for, parse_registry
from surahs import BY_NUMBER

PROJECT = ROOT.parent
SURAHS_DIR = PROJECT / "surahs"
FAJR_DIR = SURAHS_DIR / "fajr"
VERSES_DIR = SURAHS_DIR / "verses"
KHATMAS_REG = SURAHS_DIR / "khatmas" / "index.md"

QA_FULL = FAJR_DIR / "أسئلة-وأجوبة.md"
QA_BRIEF = FAJR_DIR / "أسئلة-وأجوبة-مختصرة.md"
QA_LOG = FAJR_DIR / "سجل-الأسئلة.md"
SUMMARIES_JSON = ROOT / "qa_summaries.json"

ATTR_ID_RE = re.compile(r"\{:\s*#([^\s}]+)\s*\}")
META_LINE_RE = re.compile(r"^\s*\*\s*(\d{4}-\d{2}-\d{2}\b.*)\*\s*$", re.MULTILINE)
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
SUMMARY_COMMENT_RE = re.compile(r"<!--\s*summary:\s*(.*?)\s*-->", re.DOTALL)
VERSE_LINK_RE = re.compile(
    r"\[([^\]]+?)\]\((\.\./(?:verses|quran)/(\d{3})-([^)#\s]+)\.md(?:#([^)]+))?)\)"
)
H2_RE = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)


def load_saved_summaries() -> dict[str, str]:
    if not SUMMARIES_JSON.exists():
        return {}
    try:
        data = json.loads(SUMMARIES_JSON.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


AYAH_RANGE_RE = re.compile(r"^##\s+آي[ا|ة|ات]*\s+(\d+)(?:\s*[-–—]\s*(\d+))?\b(.*)$")


def scan_verse_anchors() -> dict[str, list[tuple[int, int, str]]]:
    """يرجع خريطة stem -> قائمة (من_آية، إلى_آية، المرساة) لتفادي الروابط المكسورة وربط النطاقات."""
    anchors: dict[str, list[tuple[int, int, str]]] = {}
    if not VERSES_DIR.exists():
        return anchors
    for f in VERSES_DIR.glob("*.md"):
        if not re.match(r"^\d{3}-", f.name):
            continue
        raw = re.sub(r"<!--.*?-->", "", f.read_text(encoding="utf-8"), flags=re.DOTALL)
        ranges: list[tuple[int, int, str]] = []
        for ln in raw.splitlines():
            hm = AYAH_RANGE_RE.match(ln)
            if hm:
                a1 = int(hm.group(1))
                a2 = int(hm.group(2)) if hm.group(2) else a1
                idm = ATTR_ID_RE.search(hm.group(3))
                anch = idm.group(1) if idm else str(a1)
                ranges.append((a1, a2, anch))
        if ranges:
            anchors[f.stem] = ranges
    return anchors


def extract_first_quote(section_text: str) -> str:
    """يستخرج أول اقتباس آية قرآنية إن وُجد في بداية الإجابة."""
    lines = section_text.splitlines()
    for ln in lines[:12]:
        s = ln.strip()
        if s.startswith(">"):
            body = s.lstrip(">").strip()
            if body and not body.startswith("📜") and not body.startswith("🔗"):
                return body
    return ""


def clean_markdown_text(s: str) -> str:
    s = re.sub(r"<!--.*?-->", " ", s, flags=re.DOTALL)
    s = re.sub(r"```.*?```", " ", s, flags=re.DOTALL)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"[*_`~]+", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def auto_summarize(body_without_meta: str, limit: int = 260) -> str:
    """يستخلص خلاصة مركّزة نظيفة من أول فقرة/جملتين موضوعيتين في الإجابة."""
    # تجاهل العناوين الفرعية والاقتباسات والروابط المرجعية ومقدمة الترقيم الأولية
    candidate_lines: list[str] = []
    for ln in body_without_meta.splitlines():
        s = ln.strip()
        if not s or s == "---":
            continue
        if s.startswith("#") or s.startswith(">"):
            continue
        if s.startswith("📜 **تخريج") or "قراءة التفصيل" in s:
            continue
        # إزالة علامات القوائم والترقيم في أول السطر
        s = re.sub(r"^[-*•]\s+", "", s)
        s = re.sub(r"^\d+\.\s+", "", s)
        cleaned = clean_markdown_text(s)
        if not cleaned or len(cleaned) < 12:
            continue
        candidate_lines.append(cleaned)
        if len(" ".join(candidate_lines)) >= limit:
            break

    joined = " ".join(candidate_lines).strip()
    if not joined:
        return "تفصيل وتحقيق علمي موثّق بأقوال المفسرين والمراجع المعتمدة."

    if len(joined) <= limit:
        return joined

    # القصّ عند نهاية جملة أو مسافة قبل الحد
    cut = joined[:limit]
    for sep in ("؛ ", ". ", "، "):
        pos = cut.rfind(sep)
        if pos >= int(limit * 0.55):
            return cut[:pos].rstrip("،؛. ") + "."
    sp = cut.rfind(" ")
    if sp > int(limit * 0.6):
        return cut[:sp].rstrip("،؛. ") + "…"
    return cut.rstrip("،؛. ") + "…"


def resolve_verse_target(
    surah_num: int,
    surah_slug_tail: str,
    ayah_hint: str | None,
    verse_anchors: dict[str, list[tuple[int, int, str]]],
) -> tuple[str, str]:
    """يرجع (مسار الرابط النسبي نحو verses, تسمية السورة للعرض)."""
    sname = BY_NUMBER.get(surah_num, surah_slug_tail.replace("-", " "))
    stem = f"{surah_num:03d}-{sname.replace(' ', '-')}"
    if not (VERSES_DIR / f"{stem}.md").exists():
        stem = f"{surah_num:03d}-{surah_slug_tail}"

    base_rel = f"../verses/{stem}.md"
    if ayah_hint and ayah_hint.isdigit():
        anum = int(ayah_hint)
        for a1, a2, anch in verse_anchors.get(stem, []):
            if a1 <= anum <= a2:
                return f"{base_rel}#{anch}", sname
    return base_rel, sname


def parse_full_qa(
    saved_summaries: dict[str, str],
    verse_anchors: dict[str, list[tuple[int, int, str]]],
) -> list[dict]:
    text = QA_FULL.read_text(encoding="utf-8")
    heads = list(H2_RE.finditer(text))
    entries: list[dict] = []

    for idx, h in enumerate(heads):
        raw_head = h.group(1).strip()
        sec_end = heads[idx + 1].start() if idx + 1 < len(heads) else len(text)
        sec = text[h.end():sec_end]

        meta_m = META_LINE_RE.search(sec)
        if not meta_m:
            continue  # تجاهل العناوين الفرعية غير المؤرخة في آخر الملف التاريخي

        meta_raw = f"*{meta_m.group(1).strip()}*"
        dates = list(dict.fromkeys(DATE_RE.findall(meta_raw)))
        if not dates:
            continue

        id_m = ATTR_ID_RE.search(raw_head)
        slug = id_m.group(1) if id_m else ""
        title = ATTR_ID_RE.sub("", raw_head).strip()

        # استخراج رابط الآية/السورة من سطر الميتاداتا
        verse_refs: list[dict] = []
        for vm in VERSE_LINK_RE.finditer(meta_raw):
            label = vm.group(1).strip()
            sid = int(vm.group(3))
            tail = vm.group(4)
            ayah_m = re.search(r":\s*(\d+)", label)
            ayah_hint = vm.group(5) or (ayah_m.group(1) if ayah_m else None)
            target_url, sname = resolve_verse_target(sid, tail, ayah_hint, verse_anchors)
            verse_refs.append({
                "surah_num": sid,
                "surah_name": sname,
                "stem": f"{sid:03d}-{sname.replace(' ', '-')}",
                "ayah": ayah_hint,
                "target": target_url,
            })

        body_wo_meta = sec[:meta_m.start()] + sec[meta_m.end():]
        # إزالة فواصل --- من آخر القسم
        body_wo_meta = re.sub(r"\n---\s*$", "", body_wo_meta.strip())

        quote = extract_first_quote(body_wo_meta)

        sum_comment = SUMMARY_COMMENT_RE.search(sec)
        if sum_comment:
            summary = re.sub(r"\s+", " ", sum_comment.group(1)).strip()
        elif slug and slug in saved_summaries:
            summary = saved_summaries[slug]
        else:
            summary = auto_summarize(body_wo_meta)

        entries.append({
            "order": idx,
            "title": title,
            "slug": slug,
            "meta_line": meta_raw,
            "dates": dates,
            "latest_date": max(dates),
            "quote": quote,
            "summary": summary,
            "verse_refs": verse_refs,
        })

    return entries


def build_brief_file(entries: list[dict]) -> str:
    sorted_entries = sorted(entries, key=lambda e: (e["latest_date"], -e["order"]), reverse=True)
    lines: list[str] = [
        "# مختصر الأسئلة والأجوبة",
        "",
        "<!-- auto-generated by scripts/build_qa_digest.py — لا تحرّر هذا الملف يدوياً؛ أضف الأسئلة في أسئلة-وأجوبة.md -->",
        "",
        "ملخص تنفيذي وسريع لأبرز التساؤلات واللطائف البيانية التي تدارسناها في جلسات التدبر، بصياغات موجزة ونقاط مكثفة للمراجعة السريعة وبطاقات التلخيص، مع روابط مباشرة للانتقال إلى الشرح والتفسير المفصل بالكامل في صفحات الموقع.",
        "",
        "---",
        "",
    ]

    for e in sorted_entries:
        heading = f"## {e['title']}" + (f" {{: #{e['slug']} }}" if e["slug"] else "")
        lines.append(heading)
        lines.append(e["meta_line"])
        lines.append("")
        if e["quote"]:
            lines.append(f"> {e['quote']}")
            lines.append("")
        lines.append(f"- **الخلاصة:** {e['summary']}")
        full_link = f"أسئلة-وأجوبة.md#{e['slug']}" if e["slug"] else "أسئلة-وأجوبة.md"
        links = [f"[🔗 قراءة الشرح والتفسير المفصل بالكامل]({full_link})"]
        if e["verse_refs"]:
            vr = e["verse_refs"][0]
            links.append(f"[تدبر الآية في سورة {vr['surah_name']}]({vr['target']})")
        lines.append(f"- **الروابط:** {' — '.join(links)}")
        lines.append("")
        lines.append("---")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def build_session_log(entries: list[dict], khatmas: list[dict]) -> str:
    sessions: dict[str, list[dict]] = {}
    for e in entries:
        for d in e["dates"]:
            sessions.setdefault(d, []).append(e)

    lines: list[str] = [
        "# سجل أسئلة جلسات التدبر",
        "",
        "<!-- auto-generated by scripts/build_qa_digest.py — لا تحرّر هذا الملف يدوياً؛ يُولَّد تلقائياً من أسئلة-وأجوبة.md -->",
        "",
        "سجل تراكمي يُوثّق كافة الأسئلة والتساؤلات المطروحة في كل جلسة تدبر، مرتبة حسب التاريخ والسورة، مع خلاصة سريعة وروابط مباشرة للانتقال إلى الجواب المفصل وتدبر الآية في صفحات الموقع.",
        "",
        "> 💡 **خلاصات سريعة:** لتصفح بطاقات التلخيص مرتبة دون تجميع يومي، انظر [مختصر الأسئلة والأجوبة](أسئلة-وأجوبة-مختصرة.md).",
        "",
        "---",
        "",
    ]

    for dt_str in sorted(sessions.keys(), reverse=True):
        items = sessions[dt_str]
        # ترتيب الأسئلة داخل الجلسة بحسب أقدميتها أو رقم السورة
        items_sorted = sorted(items, key=lambda x: x["order"], reverse=True)

        # جمع السور الفريدة بالترتيب
        seen_surahs: dict[int, tuple[str, str]] = {}
        for it in items_sorted:
            for vr in it["verse_refs"]:
                sid = vr["surah_num"]
                if sid not in seen_surahs:
                    seen_surahs[sid] = (vr["surah_name"], f"../verses/{vr['stem']}.md")

        surah_names = [v[0] for v in seen_surahs.values()]
        if len(surah_names) == 0:
            surah_phrase = "تساؤلات عامة"
        elif len(surah_names) == 1:
            surah_phrase = f"سورة {surah_names[0]}"
        elif len(surah_names) == 2:
            surah_phrase = f"سورتا {surah_names[0]} و{surah_names[1]}"
        else:
            surah_phrase = "سور " + " و".join(surah_names)

        d_obj = date.fromisoformat(dt_str)
        k = khatma_for(d_obj, khatmas) if khatmas else None
        k_suffix = f" ({k['name']})" if k else ""

        lines.append(f"## جلسة: {dt_str} — {surah_phrase}{k_suffix} {{: #جلسة-{dt_str} }}")
        meta_parts = [dt_str, "#سؤال"]
        for sname, spath in seen_surahs.values():
            meta_parts.append(f"[{sname}]({spath})")
        lines.append(f"*{' · '.join(meta_parts)}*")
        lines.append("")

        for idx, it in enumerate(items_sorted, 1):
            lines.append(f"### {idx}. {it['title']}")
            if it["quote"]:
                lines.append(f"> {it['quote']}")
                lines.append("")
            lines.append(f"* **الخلاصة:** {it['summary']}")
            full_link = f"أسئلة-وأجوبة.md#{it['slug']}" if it["slug"] else "أسئلة-وأجوبة.md"
            ref_parts = [f"[🔗 الشرح المفصل]({full_link})"]
            if it["verse_refs"]:
                vr = it["verse_refs"][0]
                ref_parts.append(f"[📖 تدبر الآية في سورة {vr['surah_name']}]({vr['target']})")
            lines.append(f"* {' — '.join(ref_parts)}")
            lines.append("")

        lines.append("---")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def write_if_changed(path: Path, content: str) -> bool:
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    if old == content:
        return False
    path.write_text(content, encoding="utf-8")
    return True


def main() -> None:
    if not QA_FULL.exists():
        sys.exit(f"✗ لم يُعثر على الملف المصدر: {QA_FULL}")

    saved = load_saved_summaries()
    verse_anchors = scan_verse_anchors()
    khatmas = parse_registry(KHATMAS_REG)

    entries = parse_full_qa(saved, verse_anchors)
    brief_md = build_brief_file(entries)
    log_md = build_session_log(entries, khatmas)

    b_changed = write_if_changed(QA_BRIEF, brief_md)
    l_changed = write_if_changed(QA_LOG, log_md)

    print(
        f"✓ عالجتُ {len(entries)} سؤالاً من أسئلة-وأجوبة.md "
        f"({'حُدّث' if b_changed else 'محدّث'} المختصر، {'حُدّث' if l_changed else 'محدّث'} سجل الجلسات)."
    )


if __name__ == "__main__":
    main()
