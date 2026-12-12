# -*- coding: utf-8 -*-
"""
build_ayah_compare.py — يولّد صفحة «مقارنة التدبر عبر الختمات».

يفحص صفحات الآيات (surahs/verses/NNN-سورة.md)، ويُجمِّع الملاحظات حسب (السورة،
الآية) من عنوان «## آية N». كل آيةٍ تأمّلتَها أكثر من مرّة (إما بإضافة تاريخ جديد
على سطر الميتاداتا وفق قاعدة الإثراء، أو بقسم جديد) تظهر هنا مرتّبةً زمنيًّا
ومُعنوَنةً بختمتها — لمقارنة تطوّر الفهم بين الجلسات والختمات.

التشغيل:
    python build_ayah_compare.py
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
from khatmas_registry import parse_registry, khatma_for

PROJECT = ROOT.parent
SURAHS = PROJECT / "surahs"
VERSES = SURAHS / "verses"
REGISTRY = SURAHS / "khatmas" / "index.md"
OUT = SURAHS / "مقارنة-التدبر.md"

HEAD_RE = re.compile(r"^##\s+(.+?)\s*$")
H3_RE = re.compile(r"^###\s+(.+?)\s*$")
ATTR_ID_RE = re.compile(r"\{:\s*#([^\s}]+)\s*\}")
META_RE = re.compile(r"^\s*\*\s*(\d{4}-\d{2}-\d{2}\b.*)\*\s*$")
AYAH_RE = re.compile(r"آي[ا|ة|ات]*\s*(\d+)")
DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
_AR = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def ar(n: int) -> str:
    return str(n).translate(_AR)


def strip_fm(text: str) -> str:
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
    return sorted(out)


def collect() -> dict[tuple[int, int], list[dict]]:
    """(سورة، آية) -> [ {date, snippet, rel} ] مرتّبة."""
    out: dict[tuple[int, int], list[dict]] = {}
    if not VERSES.exists():
        return out
    for page in sorted(VERSES.glob("*.md")):
        if page.name == "index.md":
            continue
        sm = re.match(r"^(\d{3})-", page.name)
        if not sm:
            continue
        sid = int(sm.group(1))
        rel = page.relative_to(SURAHS).as_posix()
        raw = strip_fm(page.read_text(encoding="utf-8"))
        raw = re.sub(r"<!--.*?-->", "", raw, flags=re.DOTALL)
        lines = raw.split("\n")

        # Split into H2 sections ignoring code fences
        sections: list[tuple[int, str, list[str]]] = []
        in_fence = False
        cur_ayah: int | None = None
        cur_anchor = ""
        cur_lines: list[str] = []

        for line in lines:
            if FENCE_RE.match(line):
                in_fence = not in_fence
                if cur_ayah is not None:
                    cur_lines.append(line)
                continue
            if not in_fence:
                hm = HEAD_RE.match(line)
                if hm:
                    if cur_ayah is not None:
                        sections.append((cur_ayah, cur_anchor, cur_lines))
                    raw_head = hm.group(1).strip()
                    id_m = ATTR_ID_RE.search(raw_head)
                    am = AYAH_RE.search(raw_head)
                    cur_ayah = int(am.group(1)) if am else None
                    cur_anchor = id_m.group(1) if id_m else (str(cur_ayah) if cur_ayah else "")
                    cur_lines = []
                    continue
            if cur_ayah is not None:
                cur_lines.append(line)

        if cur_ayah is not None:
            sections.append((cur_ayah, cur_anchor, cur_lines))

        for ayah, anchor, sec_lines in sections:
            dts: list[date] = []
            h3_titles: list[str] = []
            first_prose = ""
            sec_fence = False
            for idx, ln in enumerate(sec_lines):
                if FENCE_RE.match(ln):
                    sec_fence = not sec_fence
                    continue
                if sec_fence:
                    continue
                if not dts:
                    mm = META_RE.match(ln)
                    if mm:
                        dts = _parse_dates(mm.group(1))
                        for cand_ln in sec_lines[idx + 1:]:
                            c = cand_ln.strip()
                            if c and not c.startswith((">", "#", "<!--")):
                                first_prose = c[:200]
                                break
                        continue
                h3m = H3_RE.match(ln)
                if h3m:
                    t = ATTR_ID_RE.sub("", h3m.group(1).strip()).strip()
                    if t:
                        h3_titles.append(t)

            if not dts:
                continue

            href = f"{rel}#{anchor}" if anchor else rel
            for idx, dt in enumerate(dts):
                snippet = h3_titles[idx] if idx < len(h3_titles) else (h3_titles[0] if h3_titles else first_prose)
                out.setdefault((sid, ayah), []).append(
                    {"date": dt, "snippet": snippet, "rel": href}
                )
    return out


def main() -> None:
    khatmas = parse_registry(REGISTRY)
    by_ayah = collect()
    repeated = {k: v for k, v in by_ayah.items() if len(v) >= 2}

    lines = [
        "# مقارنة التدبر عبر الختمات",
        "",
        "الآيات التي تكرّرت مدارستها في أكثر من جلسة أو ختمة، وتحت كلٍّ منها",
        "تأمّلاتها مرتّبةً زمنيًّا ومُعنوَنةً بختمتها — لتقارن تطوّر الفهم عبر الختمات.",
        "",
    ]
    if not repeated:
        lines += [
            "> لا توجد آيةٌ تكرّر تدبّرها بعد. عند إثراء آيةٍ سبق تدوينها بإضافة تاريخٍ",
            " جديد على سطر الميتاداتا (`*YYYY-MM-DD · YYYY-MM-DD · ...*`)، تظهر هنا تلقائيًّا.",
        ]
    else:
        for (sid, ayah) in sorted(repeated):
            notes = sorted(repeated[(sid, ayah)], key=lambda n: n["date"])
            name = BY_NUMBER.get(sid, str(sid))
            khset = {(khatma_for(n["date"], khatmas) or {}).get("number") for n in notes}
            multi = len([x for x in khset if x]) >= 2
            badge = "  ⟳ متعدّد الختمات" if multi else ""
            lines.append(f"## {name}:{ar(ayah)}{badge}")
            lines.append("")
            for n in notes:
                k = khatma_for(n["date"], khatmas)
                label = f"ختمة {ar(k['number'])} · {n['date'].isoformat()}" if k else n["date"].isoformat()
                snippet = n["snippet"] or "—"
                lines.append(f"- **{label}** — {snippet} [↗]({n['rel']})")
            lines.append("")

    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"✓ كُتب {OUT.relative_to(PROJECT).as_posix()} — {len(repeated)} آية متكرّرة.")


if __name__ == "__main__":
    main()
