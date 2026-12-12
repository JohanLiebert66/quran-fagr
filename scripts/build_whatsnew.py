# -*- coding: utf-8 -*-
"""
build_whatsnew.py — يُنشئ صفحة "الجديد" تعرض آخر التحديثات بترتيب زمني تنازلي.

يجمع:
- إدخالات تدبر الآيات (`## ... ` + سطر `*YYYY-MM-DD ...*`) مع إضافة اسم السورة
- إدخالات مشاركات حلقة الفجر (نفس الصيغة، باستثناء المكررات المختصرة)

ويعرض آخر 25 تحديثًا (باستخدام أحدث تاريخ على سطر الميتاداتا).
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

PROJECT = ROOT.parent
SURAHS = PROJECT / "surahs"
NOTE_DIRS = [SURAHS / "fajr", SURAHS / "verses"]
OUT = SURAHS / "whats-new.md"
LIMIT = 25

EXCLUDED_FAJR = {
    "index.md",
    "أسئلة-وأجوبة-مختصرة.md",
}

DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
HEAD_RE = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)
SURAH_NUM_RE = re.compile(r"^(\d{3})-")


def _parse_dates(line: str) -> list[date]:
    out: list[date] = []
    for y, mo, da in DATE_RE.findall(line):
        try:
            out.append(date(int(y), int(mo), int(da)))
        except ValueError:
            pass
    return out


def collect() -> list[dict]:
    items = []

    for d_dir in NOTE_DIRS:
        if not d_dir.exists():
            continue
        is_verses = d_dir.name == "verses"
        for page in sorted(d_dir.rglob("*.md")):
            if page.name == "index.md":
                continue
            if "أدعية" in page.relative_to(SURAHS).parts:
                continue
            if not is_verses and page.name in EXCLUDED_FAJR:
                continue

            surah_name = ""
            if is_verses:
                sm = SURAH_NUM_RE.match(page.name)
                if sm:
                    surah_name = BY_NUMBER.get(int(sm.group(1)), "")

            text = page.read_text(encoding="utf-8")
            text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
            text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
            heads = list(HEAD_RE.finditer(text))
            for i, h in enumerate(heads):
                raw_head = h.group(1).strip()
                id_m = re.search(r"\{:\s*#([^\s}]+)\s*\}", raw_head)
                anchor = id_m.group(1) if id_m else ""
                clean_title = re.sub(r"\{:\s*#([^\s}]+)\s*\}", "", raw_head).strip()

                seg_end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
                segment = text[h.end():seg_end]
                lines = [ln for ln in segment.split("\n")[:8] if ln.strip()]
                for line in lines[:5]:
                    stripped = line.strip()
                    if stripped.startswith("*") and stripped.endswith("*"):
                        dates = _parse_dates(stripped)
                        if dates:
                            latest = max(dates)
                            label = "تدبر آية" if is_verses else "مشاركات الفجر"

                            ayah_m = re.search(r"آي[ا|ة|ات]*\s*(\d+)", clean_title)
                            if not anchor and ayah_m and is_verses:
                                anchor = ayah_m.group(1)

                            display_title = clean_title.rstrip(":").strip()
                            if is_verses and surah_name:
                                display_title = f"{surah_name} — {display_title}"

                            rel = page.relative_to(SURAHS).as_posix()
                            rel_with_anchor = f"{rel}#{anchor}" if anchor else rel
                            items.append({
                                "date": latest,
                                "title": display_title,
                                "rel": rel_with_anchor,
                                "label": label,
                            })
                            break
    return items


def main() -> None:
    items = collect()
    items.sort(key=lambda x: x["date"], reverse=True)
    items = items[:LIMIT]

    lines = [
        "# الجديد",
        "",
        f"آخر {LIMIT} تحديث على الموقع، مرتَّبة من الأحدث إلى الأقدم.",
        "",
    ]
    if not items:
        lines.append("*لا توجد تحديثات بعد.*")
    else:
        for it in items:
            lines.append(f"- **{it['date'].isoformat()}** · *{it['label']}* — [{it['title']}]({it['rel']})")

    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"✓ {OUT.name} — {len(items)} عنصر")


if __name__ == "__main__":
    main()
