# -*- coding: utf-8 -*-
"""
build_home.py — يُحدّث لوحة الصفحة الرئيسية (`surahs/index.md`) تلقائياً:
  1) زر الختمة الجارية (الأحدث) في شريط الإجراءات السريعة
  2) شريط الإحصائيات + محدد البحث الفوري للسور + شبكة الـ 114 سورة مع تمييز السور المتدارسة وعدد مواضعها
  3) قائمة «أبرز السور المتدارسة مؤخراً» (أحدث 5 سور بحسب تواريخ الملاحظات)
  4) قائمة «سجل الختمات» مرتبة من الأحدث للأقدم

يُعدّل فقط المناطق المحصورة بوسوم `<!-- home-*-start --> ... <!-- home-*-end -->`.
التشغيل:
    python scripts/build_home.py
"""
from __future__ import annotations

import html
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
from khatmas_registry import parse_registry
from surahs import BY_NUMBER, SURAHS

PROJECT = ROOT.parent
SURAHS_DIR = PROJECT / "surahs"
VERSES_DIR = SURAHS_DIR / "verses"
KHATMAS_REG = SURAHS_DIR / "khatmas" / "index.md"
HOME_MD = SURAHS_DIR / "index.md"
DAILY_POOL_JSON = SURAHS_DIR / "assets" / "daily-pool.json"

ATTR_ID_RE = re.compile(r"\{:\s*#([^\s}]+)\s*\}")
META_RE = re.compile(r"^\s*\*\s*(\d{4}-\d{2}-\d{2}\b.*)\*\s*$", re.MULTILINE)

DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
HEAD_RE = re.compile(r"^##\s+\S", re.MULTILINE)
_AR = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def ar(n: int) -> str:
    return str(n).translate(_AR)


def slug(name: str) -> str:
    return name.strip().replace("/", "-").replace(" ", "-")


def scan_verses() -> list[dict]:
    """يجمع إحصائيات كل سورة من الـ 114 في surahs/verses/."""
    stats: list[dict] = []
    for num, name in SURAHS:
        s_slug = f"{num:03d}-{slug(name)}"
        path = VERSES_DIR / f"{s_slug}.md"
        ayah_count = 0
        has_general = False
        general_count = 0
        latest: date | None = None

        if path.exists():
            raw = path.read_text(encoding="utf-8")
            has_general = "<!-- fajr-general-start -->" in raw
            if has_general:
                m_gen = re.search(
                    r"<!-- fajr-general-start -->(.*?)<!-- fajr-general-end -->",
                    raw,
                    re.DOTALL,
                )
                if m_gen:
                    general_count = len(re.findall(r"^\*\s+\[", m_gen.group(1), re.MULTILINE))

            clean = re.sub(r"<!--.*?-->", "", raw, flags=re.DOTALL)
            clean = re.sub(r"```.*?```", "", clean, flags=re.DOTALL)
            ayah_count = len(HEAD_RE.findall(clean))

            for line in clean.splitlines():
                st = line.strip()
                if st.startswith("*") and st.endswith("*"):
                    for y, mo, da in DATE_RE.findall(st):
                        try:
                            d = date(int(y), int(mo), int(da))
                            if latest is None or d > latest:
                                latest = d
                        except ValueError:
                            pass

        populated = ayah_count > 0 or has_general
        display_count = ayah_count if ayah_count > 0 else general_count
        stats.append({
            "num": num,
            "name": name,
            "slug": s_slug,
            "ayah_count": ayah_count,
            "display_count": display_count,
            "populated": populated,
            "latest": latest,
        })
    return stats


def replace_block(text: str, marker: str, body: str) -> str:
    pattern = re.compile(
        rf"(^[ \t]*<!-- {marker}-start -->).*?(^[ \t]*<!-- {marker}-end -->)",
        re.DOTALL | re.MULTILINE,
    )
    if not pattern.search(text):
        raise ValueError(f"لم يُعثر على الوسم <!-- {marker}-start/end --> في {HOME_MD.name}")
    return pattern.sub(rf"\1\n{body}\n\2", text, count=1)


def build_quick_khatma(khatmas: list[dict]) -> str:
    if not khatmas:
        return "[📅 **سجل الختمات**](khatmas/index.md){ .md-button .md-button--primary }"
    active = next((k for k in reversed(khatmas) if k["end"] is None), khatmas[-1])
    fname = f"{active['number']:03d}-{slug(active['name'])}.md"
    return f"[🟢 **{active['name']} (الجارية)**](khatmas/{fname}){{ .md-button .md-button--primary }}"


def build_surah_picker(stats: list[dict], khatmas: list[dict]) -> str:
    pop_count = sum(1 for s in stats if s["populated"])
    total_ayahs = sum(s["ayah_count"] for s in stats)
    k_count = len(khatmas)

    chips: list[str] = []
    for s in stats:
        cls = "surah-chip surah-chip--populated" if s["populated"] else "surah-chip surah-chip--empty"
        pop_flag = "1" if s["populated"] else "0"
        badge = f' <span class="surah-count">{ar(s["display_count"])}</span>' if s["display_count"] > 0 else ""
        chips.append(
            f'      <a class="{cls}" href="verses/{s["slug"]}/" '
            f'data-populated="{pop_flag}" data-num="{s["num"]}" data-name="{s["name"]}">'
            f'<span class="surah-label">{s["num"]:03d} {s["name"]}</span>{badge}</a>'
        )

    lines = [
        '<div class="surah-picker-box">',
        '  <div class="surah-picker-header">',
        '    <div class="surah-picker-title">⚡ انتقال فوري لأي سورة في تدبر الآيات</div>',
        '    <div class="home-stats-bar">',
        f'      <span class="home-stat-pill">📖 {ar(pop_count)} سورة متدارسة</span>',
        f'      <span class="home-stat-pill">✨ {ar(total_ayahs)} موضع تدبر</span>',
        f'      <span class="home-stat-pill">🗓️ {ar(k_count)} ختمات</span>',
        '    </div>',
        '  </div>',
        '  <div class="surah-picker-controls">',
        '    <input type="search" id="surah-search-input" class="surah-search-input" placeholder="🔍 اكتب اسم السورة أو رقمها (مثل: البقرة، الصافات، 37)..." autocomplete="off" aria-label="البحث عن سورة">',
        '    <div class="surah-filter-tabs" role="tablist" aria-label="تصفية السور">',
        f'      <button type="button" class="surah-filter-btn is-active" data-filter="populated">السور المتدارسة ({ar(pop_count)})</button>',
        '      <button type="button" class="surah-filter-btn" data-filter="all">كل السور (١١٤)</button>',
        '    </div>',
        '  </div>',
        '  <div class="surah-grid" id="home-surah-grid" data-mode="populated">',
        *chips,
        '  </div>',
        '  <p id="surah-no-results" class="surah-empty-msg" hidden>لا توجد سورة مطابقة للبحث. جرّب كتابة الاسم دون تشكيل أو برقم السورة.</p>',
        '</div>',
    ]
    return "\n".join(lines)


def build_recent_surahs(stats: list[dict]) -> str:
    dated = [s for s in stats if s["latest"] is not None]
    dated.sort(key=lambda s: (s["latest"], -s["num"]), reverse=True)
    top = dated[:5]
    if not top:
        return "    - [002 — البقرة](verses/002-البقرة.md)"
    lines = []
    for s in top:
        cnt = f" — {ar(s['display_count'])} مواضع" if s["display_count"] > 1 else (
            f" — موضع واحد" if s["display_count"] == 1 else ""
        )
        lines.append(
            f"    - [{s['num']:03d} — {s['name']}](verses/{s['slug']}.md) *({s['latest'].isoformat()}{cnt})*"
        )
    return "\n".join(lines)


def build_khatmas_list(khatmas: list[dict]) -> str:
    if not khatmas:
        return "    - [سجل الختمات](khatmas/index.md)"
    lines = []
    for k in sorted(khatmas, key=lambda x: x["number"], reverse=True):
        fname = f"{k['number']:03d}-{slug(k['name'])}.md"
        if k["end"] is None:
            lines.append(f"    - [🟢 **{k['name']} (الجارية)**](khatmas/{fname})")
        else:
            lines.append(f"    - [{k['name']}](khatmas/{fname})")
    return "\n".join(lines)


def _clean_md_excerpt(raw: str, limit: int = 220) -> str:
    txt = re.sub(r"<!--.*?-->", " ", raw, flags=re.DOTALL)
    txt = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", txt)
    txt = re.sub(r"[*_`~]+", "", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    if len(txt) <= limit:
        return txt
    cut = txt[:limit]
    sp = cut.rfind(" ")
    if sp > int(limit * 0.55):
        cut = cut[:sp]
    return cut.rstrip("،؛. ") + "…"


def _extract_reflection_fields(sec: str) -> tuple[str, str]:
    quote = ""
    parts: list[str] = []
    for ln in sec.splitlines():
        s = ln.strip()
        if not s or s == "---" or META_RE.match(s):
            continue
        if s.startswith(">"):
            q = s.lstrip(">").strip()
            if not quote and q and not q.startswith(("📜", "🔗")):
                quote = q
            continue
        if s.startswith("#") or s.startswith("📜") or "الروابط:" in s:
            continue
        s = re.sub(r"^[-*•]\s+", "", s)
        s = re.sub(r"^\d+\.\s+", "", s)
        c = _clean_md_excerpt(s, limit=260)
        if len(c) >= 14:
            parts.append(c)
        if len(" ".join(parts)) >= 220:
            break
    return _clean_md_excerpt(quote, 180) if quote else "", _clean_md_excerpt(" ".join(parts), 220)


def build_daily_pool() -> list[dict]:
    """يجمع عينات تدبرية موثقة لبطاقة «تدبر اليوم» على الرئيسية ويكتب assets/daily-pool.json."""
    pool: list[dict] = []

    # 1) تدبرات الآيات
    for f in sorted(VERSES_DIR.glob("[0-9][0-9][0-9]-*.md")):
        sid = int(f.name[:3])
        sname = BY_NUMBER.get(sid, f.stem[4:])
        raw = re.sub(r"<!--.*?-->", "", f.read_text(encoding="utf-8"), flags=re.DOTALL)
        heads = list(re.finditer(r"^##\s+(.+)$", raw, re.MULTILINE))
        for idx, h in enumerate(heads):
            sec = raw[h.end():(heads[idx + 1].start() if idx + 1 < len(heads) else len(raw))]
            mm = META_RE.search(sec)
            if not mm:
                continue
            dates = DATE_RE.findall(mm.group(1))
            dt = "-".join(max(dates)) if dates else ""
            hd = h.group(1).strip()
            idm = ATTR_ID_RE.search(hd)
            clean_hd = ATTR_ID_RE.sub("", hd).strip().rstrip(":")
            am = re.search(r"آي[ا|ة|ات]*\s*(\d+)", clean_hd)
            anch = idm.group(1) if idm else (am.group(1) if am else "")
            quote, excerpt = _extract_reflection_fields(sec)
            if not excerpt:
                continue
            h3m = re.search(r"^###\s+(.+)$", sec, re.MULTILINE)
            subtitle = ATTR_ID_RE.sub("", h3m.group(1)).strip() if h3m else ""
            title = f"{sname} — {clean_hd}" + (f": {subtitle}" if subtitle else "")
            pool.append({
                "title": title,
                "quote": quote,
                "excerpt": excerpt,
                "url": f"verses/{f.stem}/#{anch}" if anch else f"verses/{f.stem}/",
                "kind": "تدبر آية",
                "date": dt,
            })

    # 2) فوائد لغوية وبلاغية + مختصر الأسئلة (مع ربط كامل بالشرح الأصلي)
    fajr_sources = [
        (SURAHS_DIR / "fajr" / "فوائد-لغوية.md", "فوائد-لغوية", "فائدة لغوية"),
        (SURAHS_DIR / "fajr" / "فوائد-بلاغية.md", "فوائد-بلاغية", "فائدة بلاغية"),
        (SURAHS_DIR / "fajr" / "أسئلة-وأجوبة-مختصرة.md", "أسئلة-وأجوبة", "سؤال وجواب"),
    ]
    for path, target_stem, kind in fajr_sources:
        if not path.exists():
            continue
        raw = re.sub(r"<!--.*?-->", "", path.read_text(encoding="utf-8"), flags=re.DOTALL)
        heads = list(re.finditer(r"^##\s+(.+)$", raw, re.MULTILINE))
        for idx, h in enumerate(heads):
            sec = raw[h.end():(heads[idx + 1].start() if idx + 1 < len(heads) else len(raw))]
            mm = META_RE.search(sec)
            if not mm:
                continue
            dates = DATE_RE.findall(mm.group(1))
            dt = "-".join(max(dates)) if dates else ""
            hd = h.group(1).strip()
            idm = ATTR_ID_RE.search(hd)
            anch = idm.group(1) if idm else ""
            title = ATTR_ID_RE.sub("", hd).strip()
            quote, excerpt = _extract_reflection_fields(sec)
            if not excerpt:
                continue
            pool.append({
                "title": title,
                "quote": quote,
                "excerpt": excerpt,
                "url": f"fajr/{target_stem}/#{anch}" if anch else f"fajr/{target_stem}/",
                "kind": kind,
                "date": dt,
            })

    pool.sort(key=lambda x: x["date"], reverse=True)
    pool = pool[:240]
    DAILY_POOL_JSON.parent.mkdir(parents=True, exist_ok=True)
    new_json = json.dumps(pool, ensure_ascii=False, separators=(",", ":"))
    old_json = DAILY_POOL_JSON.read_text(encoding="utf-8") if DAILY_POOL_JSON.exists() else ""
    if old_json != new_json:
        DAILY_POOL_JSON.write_text(new_json, encoding="utf-8")
    return pool


def build_daily_reflection_card(pool: list[dict]) -> str:
    sample = pool[0] if pool else {
        "title": "تدبر القرآن — مشروع فجر",
        "quote": "",
        "excerpt": "تصفح تدبرات الآيات وفوائد حلقة الفجر الموثّقة بأمهات كتب التفسير.",
        "url": "verses/",
        "kind": "تدبر يومي",
        "date": "",
    }
    esc = html.escape
    quote_html = f'\n  <blockquote class="daily-reflection-quote">{esc(sample["quote"])}</blockquote>' if sample.get("quote") else ""
    return "\n".join([
        '<div class="daily-reflection-card" id="daily-reflection-card">',
        '  <div class="daily-reflection-head">',
        '    <span class="daily-reflection-badge">🌟 تدبّر اليوم (من أرشيف الختمات)</span>',
        f'    <span class="daily-reflection-kind" id="daily-kind">{esc(sample["kind"])}</span>',
        '    <button type="button" id="daily-shuffle-btn" class="daily-shuffle-btn">↻ وقفة أخرى</button>',
        '  </div>',
        f'  <h3 class="daily-reflection-title" id="daily-title"><a href="{esc(sample["url"])}">{esc(sample["title"])}</a></h3>{quote_html}',
        f'  <p class="daily-reflection-excerpt" id="daily-excerpt">{esc(sample["excerpt"])}</p>',
        '  <div class="daily-reflection-foot">',
        f'    <a id="daily-link" class="daily-reflection-link" href="{esc(sample["url"])}">← قراءة الوقفة كاملة</a>',
        '  </div>',
        '</div>',
    ])


def main() -> None:
    stats = scan_verses()
    khatmas = parse_registry(KHATMAS_REG)
    pool = build_daily_pool()
    orig = HOME_MD.read_text(encoding="utf-8")

    updated = orig
    updated = replace_block(updated, "home-quick-khatma", build_quick_khatma(khatmas))
    updated = replace_block(updated, "home-surah-picker", build_surah_picker(stats, khatmas))
    updated = replace_block(updated, "home-daily-reflection", build_daily_reflection_card(pool))
    updated = replace_block(updated, "home-recent-surahs", build_recent_surahs(stats))
    updated = replace_block(updated, "home-khatmas-list", build_khatmas_list(khatmas))

    pop_count = sum(1 for s in stats if s["populated"])
    total_ayahs = sum(s["ayah_count"] for s in stats)
    if updated != orig:
        HOME_MD.write_text(updated, encoding="utf-8")
        print(f"✓ حُدّث {HOME_MD.name} — {pop_count} سورة متدارسة، {total_ayahs} موضع تدبر، {len(pool)} وقفة في daily-pool.json.")
    else:
        print(f"✓ {HOME_MD.name} محدّث بالفعل ({pop_count} سورة متدارسة، {total_ayahs} موضع تدبر).")


if __name__ == "__main__":
    main()
