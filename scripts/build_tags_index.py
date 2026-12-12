# -*- coding: utf-8 -*-
"""
build_tags_index.py — يولّد صفحة «الملاحظات حسب الوسم»: قسمٌ لكل وسمٍ مستعمَل
يسرد الملاحظات التي تحمله، مع رابط مباشر لكل ملاحظة (مع الـ anchor). مُعرِّف القسم
من tag_anchor ليطابقه رابط الشارة الذي يبنيه hook note_types.

التشغيل:
    python build_tags_index.py
"""
from __future__ import annotations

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
from surahs import BY_NUMBER
from tag_vocabulary import tag_anchor

PROJECT = ROOT.parent
SURAHS = PROJECT / "surahs"
NOTE_DIRS = [SURAHS / "verses", SURAHS / "fajr"]
OUT = SURAHS / "الملاحظات-حسب-الوسم.md"

EXCLUDED_FAJR = {
    "index.md",
    "أسئلة-وأجوبة-مختصرة.md",
    "سجل-الأسئلة.md",
    "أدعية-ختم-القرآن.md",
}

HEAD_RE = re.compile(r"^##\s+(.+?)\s*$")
META_RE = re.compile(r"^\s*\*\s*(\d{4}-\d{2}-\d{2}\b.*)\*\s*$")
TAG_RE = re.compile(r"#([^\s#·)\]*،,]+)")
DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
ATTR_ID_RE = re.compile(r"\{:\s*#([^\s}]+)\s*\}")
AYAH_RE = re.compile(r"آي[ا|ة|ات]*\s*(\d+)")
SURAH_NUM_RE = re.compile(r"^(\d{3})-")


def strip_frontmatter(text: str) -> str:
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            return text[end + 4:]
    return text


def _parse_dates(meta_line: str) -> list[date]:
    out: list[date] = []
    for y, mo, da in DATE_RE.findall(meta_line):
        try:
            d = date(int(y), int(mo), int(da))
            if d not in out:
                out.append(d)
        except ValueError:
            pass
    return out


def collect() -> dict[str, list[dict]]:
    """وسم -> [ {date, title, rel, anchor} ] لكل ملاحظة تحمله."""
    by_tag: dict[str, list[dict]] = {}
    for d in NOTE_DIRS:
        if not d.exists():
            continue
        is_verses = d.name == "verses"
        for page in sorted(d.glob("*.md")):
            if page.name == "index.md":
                continue
            if not is_verses and page.name in EXCLUDED_FAJR:
                continue

            raw_text = strip_frontmatter(page.read_text(encoding="utf-8"))
            text = re.sub(r"<!--.*?-->", "", raw_text, flags=re.DOTALL)
            lines = text.split("\n")
            rel = page.relative_to(SURAHS).as_posix()

            surah_name = ""
            if is_verses:
                sm = SURAH_NUM_RE.match(page.name)
                if sm:
                    surah_name = BY_NUMBER.get(int(sm.group(1)), "")

            in_fence = False
            cur_title: str | None = None
            cur_anchor = ""
            for line in lines:
                if re.match(r"^\s*(```|~~~)", line):
                    in_fence = not in_fence
                    continue
                if in_fence:
                    continue
                hm = HEAD_RE.match(line)
                if hm:
                    raw_head = hm.group(1).strip()
                    id_m = ATTR_ID_RE.search(raw_head)
                    clean_title = ATTR_ID_RE.sub("", raw_head).strip()

                    if is_verses:
                        am = AYAH_RE.search(clean_title)
                        cur_anchor = id_m.group(1) if id_m else (am.group(1) if am else "")
                        clean_display = clean_title.rstrip(":").strip()
                        if surah_name and clean_display.startswith("آي"):
                            cur_title = f"{surah_name} — {clean_display}"
                        else:
                            cur_title = f"{surah_name} — {clean_display}" if surah_name else clean_display
                    else:
                        cur_anchor = id_m.group(1) if id_m else ""
                        cur_title = clean_title
                    continue

                mm = META_RE.match(line)
                if not mm:
                    continue
                dates = _parse_dates(mm.group(1))
                if not dates:
                    continue
                dt = max(dates)
                tags = [t for t in TAG_RE.findall(mm.group(1)) if not t.startswith("وسم")]
                seen_tags: set[str] = set()
                for tag in tags:
                    if tag in seen_tags:
                        continue
                    seen_tags.add(tag)
                    by_tag.setdefault(tag, []).append({
                        "date": dt,
                        "title": cur_title or rel,
                        "rel": rel,
                        "anchor": cur_anchor,
                    })
    return by_tag


def main() -> None:
    by_tag = collect()
    lines = [
        "# الملاحظات حسب الوسم",
        "",
        "كل وسمٍ مستعمَل وتحته ملاحظاته مرتّبة من الأحدث إلى الأقدم. اضغط على أي وسم للانتقال مباشرةً لملاحظاته، أو راجع [معجم الوسوم](معجم-الوسوم.md).",
        "",
    ]
    if not by_tag:
        lines.append("*لا توجد ملاحظات موسومة بعد.*")
    else:
        sorted_tags = sorted(by_tag, key=lambda t: (-len(by_tag[t]), t))
        quick_links = " · ".join(
            f"[#{tag} ({len(by_tag[tag])})](#{tag_anchor(tag)})"
            for tag in sorted_tags
        )
        lines.append(f"**فهرس الوسوم السريع ({len(sorted_tags)}):** {quick_links}")
        lines.append("")
        lines.append("---")
        lines.append("")

        for tag in sorted_tags:
            notes = sorted(by_tag[tag], key=lambda n: n["date"], reverse=True)
            lines.append(f"## #{tag} {{#{tag_anchor(tag)}}}")
            lines.append("")
            for nt in notes:
                href = f"{nt['rel']}#{nt['anchor']}" if nt["anchor"] else nt["rel"]
                lines.append(f"- [{nt['title']}]({href}) · {nt['date'].isoformat()}")
            lines.append("")
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"✓ كُتب {OUT.relative_to(PROJECT).as_posix()} — {len(by_tag)} وسمًا.")


if __name__ == "__main__":
    main()
