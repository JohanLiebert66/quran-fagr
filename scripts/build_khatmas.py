# -*- coding: utf-8 -*-
"""
build_khatmas.py — يُنشئ صفحة لكل ختمة في `surahs/khatmas/` تجمع الملاحظات
(من تدبر الآيات ومشاركات حلقة الفجر) مقسمة هيكلياً:
اليوم (الجلسة تنازلياً: الأحدث أولاً) -> السورة (بترتيب المصحف) -> الآيات تصاعدياً.
كما يُولِّد `surahs/khatmas/.pages` تلقائياً بترتيب تنازلي للختمات.

التشغيل:
    python build_khatmas.py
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from khatmas_registry import parse_registry, in_range
from surahs import BY_NUMBER

PROJECT = Path(__file__).resolve().parent.parent
SURAHS = PROJECT / "surahs"
KHATMAS = SURAHS / "khatmas"
REGISTRY = KHATMAS / "index.md"

NOTE_DIRS = [SURAHS / "fajr", SURAHS / "verses"]
EXCLUDED_FAJR = {
    "index.md",
    "أسئلة-وأجوبة-مختصرة.md",
    "سجل-الأسئلة.md",
}

DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
HEAD_RE = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)
H3_RE = re.compile(r"^###\s+(.+?)\s*$")
ATTR_ID_RE = re.compile(r"\{:\s*#([^\s}]+)\s*\}")
SURAH_LINK_RE = re.compile(r"\[([^:\]]+)(?::(\d+))?\]\((?:\.\./)?(?:verses|quran)/(\d{3})-[^)#]+\.md(?:#[^)]*)?\)")
AYAH_TITLE_RE = re.compile(r"آي[ا|ة|ات]*\s*(\d+)")


def slug(name: str) -> str:
    return name.strip().replace("/", "-").replace(" ", "-")


def _parse_dates(line: str) -> list[date]:
    out: list[date] = []
    for y, mo, da in DATE_RE.findall(line):
        try:
            d = date(int(y), int(mo), int(da))
            if d not in out:
                out.append(d)
        except ValueError:
            pass
    return sorted(out)


def _clean_snippet(raw: str, max_len: int = 135) -> str:
    """تنظيف المقتطف من رموز القوائم والعناوين وتنسيقات Markdown المبتورة."""
    s = raw.strip()
    s = ATTR_ID_RE.sub("", s)
    # إزالة بادئات القوائم المتكررة (- / * / • / 1. / >)
    s = re.sub(r"^(?:[-*•>]\s+|\d+[\.\)]\s+)+", "", s).strip()
    # إزالة تنسيقات التشديد والروابط لتفادي كسر السطر عند الاقتطاع
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"[*_`]+", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) <= max_len:
        return s
    cut = s[:max_len].rsplit(" ", 1)[0].strip()
    return (cut or s[:max_len]).rstrip("،؛:.- ") + "…"


def collect_notes() -> list[dict]:
    """يُعيد قائمة بالملاحظات متضمنة التاريخ، السورة، ورقم الآية."""
    out = []

    for d in NOTE_DIRS:
        if not d.exists():
            continue
        is_fajr = d.name == "fajr"
        for page in sorted(d.rglob("*.md")):
            if page.name == "index.md":
                continue
            if "أدعية" in page.relative_to(SURAHS).parts:
                continue
            if is_fajr and page.name in EXCLUDED_FAJR:
                continue
            try:
                text = page.read_text(encoding="utf-8")
            except Exception:
                continue
            text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
            text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
            if text.startswith("---"):
                end = text.find("\n---", 3)
                if end != -1:
                    text = text[end + 4:]
            heads = list(HEAD_RE.finditer(text))
            for i, h in enumerate(heads):
                section_start = h.end()
                section_end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
                section = text[section_start:section_end]
                lines = section.lstrip().split("\n", 12)
                dts: list[date] = []
                snippet = ""
                surah_num = 999
                surah_name = "مشاركات عامة"
                ayah_num = 0

                raw_head = h.group(1).strip()
                id_m = ATTR_ID_RE.search(raw_head)
                anchor = id_m.group(1) if id_m else ""
                clean_title = ATTR_ID_RE.sub("", raw_head).strip().rstrip(":").strip()

                for j, line in enumerate(lines[:6]):
                    stripped = line.strip()
                    if stripped.startswith("*") and stripped.endswith("*"):
                        parsed = _parse_dates(stripped)
                        if parsed:
                            dts = parsed
                            sm = SURAH_LINK_RE.search(stripped)
                            if sm:
                                surah_num = int(sm.group(3))
                                surah_name = BY_NUMBER.get(surah_num, sm.group(1).strip())
                                ayah_num = int(sm.group(2)) if sm.group(2) else 0

                            # في صفحات الآيات نفضّل عنوان H3 التوضيحي أولاً، وإلا أول سطر نثري نظيف
                            h3_cand = ""
                            prose_cand = ""
                            for k in range(j + 1, len(lines)):
                                cand = lines[k].strip()
                                if not cand or cand.startswith(">") or cand == "---":
                                    continue
                                h3m = H3_RE.match(cand)
                                if h3m:
                                    if not h3_cand:
                                        h3_cand = h3m.group(1).strip()
                                    continue
                                if not cand.startswith("#") and not prose_cand:
                                    prose_cand = cand
                                    break
                            chosen = h3_cand if (not is_fajr and h3_cand) else (prose_cand or h3_cand)
                            if chosen:
                                snippet = _clean_snippet(chosen)
                            break

                if not dts:
                    continue

                if surah_num == 999 and page.parent.name == "verses":
                    fn = page.stem
                    if fn[:3].isdigit():
                        surah_num = int(fn[:3])
                        surah_name = BY_NUMBER.get(surah_num, fn[4:])
                    am = AYAH_TITLE_RE.search(clean_title)
                    if am:
                        ayah_num = int(am.group(1))

                if not anchor and ayah_num and page.parent.name == "verses":
                    anchor = str(ayah_num)

                rel = page.relative_to(SURAHS).as_posix()
                label = page.relative_to(SURAHS).parts[0]
                label_ar = {"fajr": "مشاركات الفجر", "verses": "تدبر آية"}.get(label, label)
                for dt in dts:
                    out.append({
                        "date": dt,
                        "rel": rel,
                        "anchor": anchor,
                        "label": label_ar,
                        "title": clean_title,
                        "snippet": snippet,
                        "surah_num": surah_num,
                        "surah_name": surah_name,
                        "ayah_num": ayah_num,
                    })
    return out


def write_khatma_page(k: dict, notes: list[dict]) -> Path:
    fname = f"{k['number']:03d}-{slug(k['name'])}.md"
    path = KHATMAS / fname
    end_str = k["end"].isoformat() if k["end"] else "— (جارية)"
    duration = ((k["end"] or date.today()) - k["start"]).days + 1
    lines = [
        f"# {k['number']:03d} — {k['name']}",
        "",
        f"- **البدء:** {k['start'].isoformat()}",
        f"- **الانتهاء:** {end_str}",
        f"- **المدة:** {duration} يومًا",
        f"- **عدد الملاحظات:** {len(notes)}",
        "",
    ]
    if not notes:
        lines.append("## الملاحظات")
        lines.append("")
        lines.append("*لا توجد ملاحظات في هذه المدّة بعد.*")
    else:
        unique_dates = sorted(set(n["date"] for n in notes), reverse=True)
        for d in unique_dates:
            day_notes = [n for n in notes if n["date"] == d]
            lines.append(f"## 🗓 جلسة: {d.isoformat()}")
            lines.append("")

            surahs_in_day = sorted(
                list(set((n["surah_num"], n["surah_name"]) for n in day_notes)),
                key=lambda x: x[0]
            )

            for s_num, s_name in surahs_in_day:
                if s_num < 900:
                    lines.append(f"### سورة {s_name} ({s_num:03d})")
                else:
                    lines.append(f"### {s_name}")
                lines.append("")

                s_notes = sorted(
                    [n for n in day_notes if n["surah_num"] == s_num],
                    key=lambda x: (x["ayah_num"], x["title"])
                )

                for n in s_notes:
                    anchor_part = f"#{n['anchor']}" if n.get("anchor") else ""
                    link = f"../{n['rel']}{anchor_part}"
                    if n["snippet"]:
                        lines.append(
                            f"- **[{n['title']}]({link})** — *{n['label']}*"
                            f'<span class="khatma-snippet">{n["snippet"]}</span>'
                        )
                    else:
                        lines.append(f"- **[{n['title']}]({link})** — *{n['label']}*")
                lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def write_pages_nav(khatmas: list[dict]) -> None:
    lines = [
        "title: ختمات",
        "nav:",
        "  - index.md",
    ]
    for k in sorted(khatmas, key=lambda x: x["number"], reverse=True):
        lines.append(f"  - {k['number']:03d}-{slug(k['name'])}.md")
    (KHATMAS / ".pages").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    KHATMAS.mkdir(parents=True, exist_ok=True)
    khatmas = parse_registry(REGISTRY)
    if not khatmas:
        print("لا يوجد سجل ختمات بعد — أضف صفًّا للجدول في khatmas/index.md")
        return
    all_notes = collect_notes()
    kept = {"index.md"}
    for k in khatmas:
        matched = [n for n in all_notes if in_range(n["date"], k)]
        path = write_khatma_page(k, matched)
        kept.add(path.name)
        print(f"✓ {path.name} — {len(matched)} ملاحظة")
    for old in KHATMAS.glob("*.md"):
        if old.name not in kept:
            old.unlink()
            print(f"− حُذفت ختمة قديمة: {old.name}")
    write_pages_nav(khatmas)


if __name__ == "__main__":
    main()
