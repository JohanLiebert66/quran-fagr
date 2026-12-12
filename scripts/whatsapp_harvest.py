# -*- coding: utf-8 -*-
"""
whatsapp_harvest.py — توليد رسائل «حصاد جلسة تدبر الفجر» لواتساب تلقائياً
من الجلسة الموثّقة في `surahs/fajr/سجل-الأسئلة.md` و`surahs/verses/*.md`.

الاستخدام:
    python scripts/whatsapp_harvest.py                 # آخر جلسة موثقة
    python scripts/whatsapp_harvest.py 2026-12-12      # جلسة بتاريخ محدد
    python scripts/whatsapp_harvest.py 2026-12-12 --mode short
    python scripts/whatsapp_harvest.py 2026-12-12 --mode detailed
"""
from __future__ import annotations

import argparse
import datetime
import re
import sys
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
SESSION_LOG = SURAHS_DIR / "fajr" / "سجل-الأسئلة.md"
BASE_URL = "https://johanliebert66.github.io/quran-fagr"

WEEKDAYS_AR = {
    0: "الإثنين",
    1: "الثلاثاء",
    2: "الأربعاء",
    3: "الخميس",
    4: "الجمعة",
    5: "السبت",
    6: "الأحد",
}

NUM_EMOJIS = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]
ATTR_ID_RE = re.compile(r"\{:\s*#([^\s}]+)\s*\}")
SESSION_HEAD_RE = re.compile(r"^##\s+جلسة:\s*(\d{4}-\d{2}-\d{2})\s*[—\-]?\s*(.+?)\s*$", re.MULTILINE)


def emoji_num(idx: int) -> str:
    if 1 <= idx <= len(NUM_EMOJIS):
        return NUM_EMOJIS[idx - 1]
    return f"{idx}."


def latest_session_date() -> str | None:
    if not SESSION_LOG.exists():
        return None
    m = SESSION_HEAD_RE.search(SESSION_LOG.read_text(encoding="utf-8"))
    return m.group(1) if m else None


def parse_session_log(target_date: str) -> tuple[str | None, list[dict]]:
    """يقرأ أسئلة الجلسة وروابطها المباشرة من سجل-الأسئلة.md إن وُجدت."""
    if not SESSION_LOG.exists():
        return None, []
    text = SESSION_LOG.read_text(encoding="utf-8")
    heads = list(SESSION_HEAD_RE.finditer(text))
    for i, h in enumerate(heads):
        if h.group(1) != target_date:
            continue
        sec_end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        sec = text[h.end():sec_end]
        header_desc = ATTR_ID_RE.sub("", h.group(2)).strip()

        items: list[dict] = []
        # 1) نمط H3 مرقّم (### 1. سؤال...)
        h3s = list(re.finditer(r"^###\s+(?:\d+\.\s*)?(.+?)\s*$", sec, re.MULTILINE))
        if h3s:
            for j, h3 in enumerate(h3s):
                title = ATTR_ID_RE.sub("", h3.group(1)).strip()
                sub_end = h3s[j + 1].start() if j + 1 < len(h3s) else len(sec)
                sub = sec[h3.end():sub_end]
                link_m = re.search(r"\(\.\./verses/([^)#\s]+\.md)(?:#([^)]+))?\)", sub)
                qa_m = re.search(r"\(أسئلة-وأجوبة\.md#([^)]+)\)", sub)
                bullets = [
                    re.sub(r"^\*\s+", "", ln.strip())
                    for ln in sub.splitlines()
                    if ln.strip().startswith("* ")
                    and "قراءة التفصيل" not in ln
                    and "الشرح المفصل" not in ln
                    and "verses/" not in ln
                ]
                url = ""
                if link_m:
                    stem = link_m.group(1)[:-3]
                    frag = f"#{link_m.group(2)}" if link_m.group(2) else ""
                    url = f"{BASE_URL}/verses/{stem}/{frag}"
                elif qa_m:
                    url = f"{BASE_URL}/fajr/أسئلة-وأجوبة/#{qa_m.group(1)}"
                items.append({"title": title, "bullets": bullets[:2], "url": url})
            return header_desc, items

        # 2) نمط القائمة المرقمة القديمة (- **سؤال N:** ...)
        for m in re.finditer(
            r"^\s*-\s*\*\*سؤال\s*\d+:\*\*\s*(.+?)\s*[—\-]+\s*\[.*?\]\(\.\./verses/([^)#\s]+\.md)#([^)]+)\)",
            sec,
            re.MULTILINE,
        ):
            stem = m.group(2)[:-3]
            items.append({
                "title": m.group(1).strip(),
                "bullets": [],
                "url": f"{BASE_URL}/verses/{stem}/#{m.group(3)}",
            })
        return header_desc, items
    return None, []


def collect_verses_for_date(target_date: str) -> tuple[list[str], list[dict]]:
    """يجمع الآيات المدارسة في تاريخ محدد من surahs/verses/*.md كبديل أو مكمّل."""
    surah_names: list[str] = []
    items: list[dict] = []
    for f in sorted(VERSES_DIR.glob("*.md")):
        sm = re.match(r"^(\d{3})-", f.name)
        if not sm:
            continue
        sid = int(sm.group(1))
        sname = BY_NUMBER.get(sid, f.stem[4:])
        raw = re.sub(r"<!--.*?-->", "", f.read_text(encoding="utf-8"), flags=re.DOTALL)
        heads = list(re.finditer(r"^##\s+(.+?)\s*$", raw, re.MULTILINE))
        for i, h in enumerate(heads):
            sec_end = heads[i + 1].start() if i + 1 < len(heads) else len(raw)
            sec = raw[h.end():sec_end]
            meta_m = re.search(r"^\s*\*\s*(\d{4}-\d{2}-\d{2}\b.*)\*\s*$", sec, re.MULTILINE)
            if not meta_m or target_date not in meta_m.group(1):
                continue
            if sname not in surah_names:
                surah_names.append(sname)
            raw_head = h.group(1).strip()
            id_m = ATTR_ID_RE.search(raw_head)
            ayah_m = re.search(r"آي[ا|ة|ات]*\s*(\d+)", raw_head)
            anchor = id_m.group(1) if id_m else (ayah_m.group(1) if ayah_m else "")
            h3_m = re.search(r"^###\s+(.+?)\s*$", sec, re.MULTILINE)
            title = ATTR_ID_RE.sub("", h3_m.group(1)).strip() if h3_m else ATTR_ID_RE.sub("", raw_head).strip().rstrip(":")
            url = f"{BASE_URL}/verses/{f.stem}/#{anchor}" if anchor else f"{BASE_URL}/verses/{f.stem}/"
            items.append({"title": f"{title} ({sname})", "bullets": [], "url": url})
    return surah_names, items


def format_short(dt_str: str, weekday: str, surah_title: str, items: list[dict]) -> str:
    lines = [
        "🌿 *حصاد جلسة تدبر الفجر المباركة* 🌿",
        f"🗓️ *{weekday} {dt_str}*",
        f"📖 *مدارسة: {surah_title}*",
        "",
        "تدارسنا في حلقة اليوم عدداً من التساؤلات واللطائف القرآنية:",
    ]
    for idx, it in enumerate(items, 1):
        lines.append(f"{emoji_num(idx)} *{it['title']}*")
    lines += [
        "",
        "🌐 لقراءة جميع الأسئلة وإجاباتها مجمّعة في مكان واحد:",
        f"{BASE_URL}/fajr/سجل-الأسئلة/#جلسة-{dt_str}",
    ]
    return "\n".join(lines)


def format_detailed(dt_str: str, weekday: str, surah_title: str, items: list[dict]) -> str:
    lines = [
        "🌿 *حصاد جلسة تدبر الفجر المباركة* 🌿",
        f"🗓️ *{weekday} {dt_str}*",
        f"📖 *مدارسة: {surah_title}*",
        "",
        "تدارسنا في حلقة اليوم أبرز التساؤلات واللطائف البيانية من غرر التدبر القرآني:",
        "",
    ]
    for idx, it in enumerate(items, 1):
        lines.append(f"{emoji_num(idx)} *{it['title']}*")
        for b in it.get("bullets", []):
            clean_b = re.sub(r"\*\*", "*", b)
            if len(clean_b) > 220:
                sp = clean_b[:220].rfind(" ")
                clean_b = (clean_b[:sp] if sp > 120 else clean_b[:220]).rstrip("،؛. ") + "…"
            lines.append(f"• {clean_b}")
        if it.get("url"):
            lines.append(f"🔗 {it['url']}")
        lines.append("")
    lines += [
        "---",
        "🌐 تصفح جميع أسئلة الجلسة وإجاباتها مجمّعة في رابط واحد:",
        f"{BASE_URL}/fajr/سجل-الأسئلة/#جلسة-{dt_str}",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="توليد رسائل حصاد جلسة تدبر الفجر لواتساب.")
    parser.add_argument("date", nargs="?", help="تاريخ الجلسة YYYY-MM-DD (الافتراضي: أحدث جلسة)")
    parser.add_argument("--mode", choices=["short", "detailed", "both"], default="both")
    parser.add_argument("--out", type=Path, help="حفظ الرسالة في ملف نصي اختياري")
    args = parser.parse_args()

    dt_str = args.date or latest_session_date()
    if not dt_str:
        sys.exit("✗ لم يُعثر على جلسات موثقة في سجل-الأسئلة.md.")
    dt = datetime.date.fromisoformat(dt_str)
    weekday = WEEKDAYS_AR[dt.weekday()]

    header_desc, log_items = parse_session_log(dt_str)
    verse_surahs, verse_items = collect_verses_for_date(dt_str)

    items = log_items if log_items else verse_items
    if not items:
        sys.exit(f"✗ لا توجد ملاحظات أو جلسات مسجلة بتاريخ {dt_str}.")

    surah_title = header_desc or ("، ".join(verse_surahs) if verse_surahs else "تدبر القرآن")

    blocks: list[str] = []
    if args.mode in ("short", "both"):
        blocks.append("=== الخيار أ — الرسالة المختصرة (رابط واحد جامع) ===\n\n" + format_short(dt_str, weekday, surah_title, items))
    if args.mode in ("detailed", "both"):
        blocks.append("=== الخيار ب — الرسالة التفصيلية (بروابط الآيات المباشرة) ===\n\n" + format_detailed(dt_str, weekday, surah_title, items))

    output = "\n\n" + ("\n\n" + "=" * 55 + "\n\n").join(blocks) + "\n"
    if args.out:
        args.out.write_text(output.lstrip(), encoding="utf-8")
        print(f"✓ تم حفظ رسالة الواتساب في: {args.out}")
    else:
        print(output.lstrip())


if __name__ == "__main__":
    main()
