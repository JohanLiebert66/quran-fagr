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


def main() -> None:
    stats = scan_verses()
    khatmas = parse_registry(KHATMAS_REG)
    orig = HOME_MD.read_text(encoding="utf-8")

    updated = orig
    updated = replace_block(updated, "home-quick-khatma", build_quick_khatma(khatmas))
    updated = replace_block(updated, "home-surah-picker", build_surah_picker(stats, khatmas))
    updated = replace_block(updated, "home-recent-surahs", build_recent_surahs(stats))
    updated = replace_block(updated, "home-khatmas-list", build_khatmas_list(khatmas))

    pop_count = sum(1 for s in stats if s["populated"])
    total_ayahs = sum(s["ayah_count"] for s in stats)
    if updated != orig:
        HOME_MD.write_text(updated, encoding="utf-8")
        print(f"✓ حُدّث {HOME_MD.name} — {pop_count} سورة متدارسة، {total_ayahs} موضع تدبر.")
    else:
        print(f"✓ {HOME_MD.name} محدّث بالفعل ({pop_count} سورة متدارسة، {total_ayahs} موضع تدبر).")


if __name__ == "__main__":
    main()
