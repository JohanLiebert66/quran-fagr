# -*- coding: utf-8 -*-
"""
add_note.py — أداة إدراج ذكية لملاحظات تدبر الآيات ومشاركات الفجر.

المزايا:
  • تجلب نص الآية بالرسم العثماني تلقائياً من obsidian-templates/data/quran-uthmani.json
  • تفرض الترتيب الرقمي التصاعدي الصارم داخل surahs/verses/NNN-اسم.md
  • تطبّق بروتوكول «الإثراء دون التبديل» إذا كانت الآية مدروسةً مسبقاً (إضافة التاريخ + ### جديد)
  • تولّد سطر الميتاداتا بالصيغة القياسية (*YYYY-MM-DD · #وسوم · [السورة:الآية](../verses/NNN-اسم.md)*)

أمثلة:
    python scripts/add_note.py --surah 37 --ayah 92 --tags "لغة تدبر" --title "لطيفة" --body "نص..."
    python scripts/add_note.py --target fajr --category فوائد-لغوية --surah 37 --ayah 175 --tags "لغة" --title "عنوان" --anchor slug --body "نص..."
    python scripts/add_note.py --surah 37 --ayah 89 --tags تدبر --title "إضافة" --body "نص" --dry-run
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
from pathlib import Path
from markdown.extensions.toc import slugify_unicode

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from surahs import BY_NUMBER
from validate_notes import AYAH_COUNTS
from benefit_taxonomy import BENEFIT_BRANCHES, suggest_branch

PROJECT = ROOT.parent
VERSES_DIR = PROJECT / "surahs" / "verses"
FAJR_DIR = PROJECT / "surahs" / "fajr"
QURAN_JSON = PROJECT / "obsidian-templates" / "data" / "quran-uthmani.json"

FAJR_LINKS_RE = re.compile(r"\n*<!-- fajr-links-start -->.*?<!-- fajr-links-end -->", re.DOTALL)
FAJR_GEN_RE = re.compile(r"\n*<!-- fajr-general-start -->.*?<!-- fajr-general-end -->", re.DOTALL)
SKELETON_COMMENT_RE = re.compile(r"\n*<!--\s*قالب إدخال.*?-->\s*", re.DOTALL)
AYAH_HEAD_RE = re.compile(r"^##\s+آي[ا|ة|ات]*\s+(\d+)(?:\s*[-–—]\s*(\d+))?", re.MULTILINE)
META_LINE_RE = re.compile(r"^(\s*\*\s*)(\d{4}-\d{2}-\d{2}\b.*?)(\*\s*)$", re.MULTILINE)


def slug(name: str) -> str:
    return name.strip().replace("/", "-").replace(" ", "-")


def parse_tags(raw: str | None) -> list[str]:
    if not raw:
        return []
    parts = re.split(r"[\s,،·]+", raw.strip())
    out: list[str] = []
    for p in parts:
        t = p.strip().lstrip("#")
        if t and t not in out:
            out.append(t)
    return out


def load_uthmani_ayah(surah: int, ayah: int) -> str:
    data = json.loads(QURAN_JSON.read_text(encoding="utf-8"))
    return data.get(f"{surah}:{ayah}", "").strip()


def merge_meta_line(meta_line: str, new_date: str, new_tags: list[str]) -> str:
    """يدمج تاريخاً جديداً ووسوماً جديدة في سطر ميتاداتا قائم دون تكرار."""
    inner = meta_line.strip().strip("*").strip()
    tokens = [tok.strip() for tok in inner.split("·") if tok.strip()]

    dates: list[str] = []
    tags: list[str] = []
    other: list[str] = []

    for tok in tokens:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", tok):
            if tok not in dates:
                dates.append(tok)
        elif tok.startswith("#"):
            if tok not in tags:
                tags.append(tok)
        else:
            other.append(tok)

    if new_date not in dates:
        dates.append(new_date)
    for t in new_tags:
        ht = f"#{t}"
        if ht not in tags:
            tags.append(ht)

    merged = dates + tags + other
    return f"*{' · '.join(merged)}*"


def apply_verse_note(
    surah: int,
    ayah: int,
    tags: list[str],
    title: str,
    body: str,
    note_date: str,
) -> tuple[Path, str, str]:
    name = BY_NUMBER[surah]
    s_slug = f"{surah:03d}-{slug(name)}"
    target = VERSES_DIR / f"{s_slug}.md"
    if not target.exists():
        raise FileNotFoundError(f"الملف غير موجود: {target}")

    orig = target.read_text(encoding="utf-8")
    cleaned = SKELETON_COMMENT_RE.sub("\n", orig)

    # افصل كتلة الفوائد العامة السفلية إن وُجدت للحفاظ عليها في نهاية الملف
    gen_block = ""
    gm = FAJR_GEN_RE.search(cleaned)
    if gm:
        gen_block = gm.group(0).strip()
        cleaned = FAJR_GEN_RE.sub("", cleaned).rstrip() + "\n"

    lines = cleaned.splitlines(keepends=True)
    h2_indices = [i for i, ln in enumerate(lines) if ln.startswith("## ")]

    preamble = "".join(lines[: h2_indices[0]]).rstrip() + "\n\n" if h2_indices else cleaned.rstrip() + "\n\n"
    sections: list[tuple[int, str]] = []
    augmented = False

    for idx, start in enumerate(h2_indices):
        end = h2_indices[idx + 1] if idx + 1 < len(h2_indices) else len(lines)
        sec_text = "".join(lines[start:end]).rstrip()
        first_line = lines[start].strip()
        am = AYAH_HEAD_RE.match(first_line)
        sec_a1 = int(am.group(1)) if am else 999999
        sec_a2 = int(am.group(2)) if (am and am.group(2)) else sec_a1

        if sec_a1 <= ayah <= sec_a2 and not augmented:
            augmented = True
            # إثراء دون تبديل: تحديث الميتاداتا وإلحاق ### جديد قبل <!-- fajr-links-start -->
            sec_text = re.sub(r"\n+---\s*$", "", sec_text).rstrip()
            fl_m = FAJR_LINKS_RE.search(sec_text)
            fajr_links = fl_m.group(0).strip() if fl_m else ""
            sec_core = FAJR_LINKS_RE.sub("", sec_text).rstrip()

            mm = META_LINE_RE.search(sec_core)
            if mm:
                updated_meta = merge_meta_line(mm.group(0), note_date, tags)
                sec_core = sec_core[: mm.start()] + updated_meta + sec_core[mm.end():]

            addition = f"\n\n---\n\n### {title}\n{body.strip()}"
            sec_new = sec_core + addition
            if fajr_links:
                sec_new += "\n\n" + fajr_links
            sections.append((sec_a1, sec_new))
        else:
            sec_clean = re.sub(r"\n+---\s*$", "", sec_text).rstrip()
            sections.append((sec_a1, sec_clean))

    if not augmented:
        ayah_text = load_uthmani_ayah(surah, ayah)
        if not ayah_text:
            raise ValueError(f"تعذر العثور على الآية {surah}:{ayah} في quran-uthmani.json")
        if not tags:
            tags = ["تدبر"]
        tag_str = " · ".join(f"#{t}" for t in tags)
        meta_line = f"*{note_date} · {tag_str} · [{name}:{ayah}](../verses/{s_slug}.md)*"
        new_sec = (
            f"## آية {ayah} {{: #{ayah} }}\n"
            f'> "{ayah_text}"\n\n'
            f"{meta_line}\n\n"
            f"### {title}\n"
            f"{body.strip()}"
        )
        sections.append((ayah, new_sec))

    sections.sort(key=lambda x: x[0])
    out = preamble.rstrip() + "\n\n" + "\n\n---\n\n".join(s for _, s in sections)
    if gen_block:
        out = out.rstrip() + "\n\n" + gen_block
    out = out.rstrip() + "\n"
    mode = "إثراء آية قائمة" if augmented else "إدراج آية جديدة بالترتيب التصاعدي"
    return target, out, mode


def apply_fajr_note(
    category: str,
    title: str,
    body: str,
    tags: list[str],
    note_date: str,
    surah: int | None,
    ayah: int | None,
    anchor: str | None,
) -> tuple[Path, str, str]:
    fname = category if category.endswith(".md") else f"{category}.md"
    target = FAJR_DIR / fname
    if not target.exists():
        raise FileNotFoundError(f"ملف الباب غير موجود: {target}")

    orig = target.read_text(encoding="utf-8")
    anch = anchor.strip().lstrip("#") if anchor else slugify_unicode(title, "-")
    head_line = f"## {title} {{: #{anch} }}" if anch else f"## {title}"

    if target.stem in BENEFIT_BRANCHES and not any(t in BENEFIT_BRANCHES[target.stem] for t in tags):
        branch = suggest_branch(target.stem, title, body)
        if branch:
            tags = list(tags) + [branch]

    parts = [note_date] + [f"#{t}" for t in tags]
    if surah is not None:
        name = BY_NUMBER[surah]
        s_slug = f"{surah:03d}-{slug(name)}"
        ref = f"{name}:{ayah}" if ayah is not None else name
        parts.append(f"متعلّقة بـ [{ref}](../verses/{s_slug}.md)")
    meta_line = f"*{' · '.join(parts)}*"
    block = f"{head_line}\n{meta_line}\n\n{body.strip()}\n"

    # أدخل في أعلى القائمة: قبل أول عنوان ## موجود
    m_first = re.search(r"^##\s+", orig, re.MULTILINE)
    if m_first:
        pos = m_first.start()
        prefix = orig[:pos].rstrip() + "\n\n"
        suffix = orig[pos:]
        out = prefix + block + "\n---\n\n" + suffix
    else:
        out = orig.rstrip() + "\n\n---\n\n" + block

    return target, out.rstrip() + "\n", "إضافة في أعلى ملف مشاركات الفجر"


def main() -> None:
    parser = argparse.ArgumentParser(description="إدراج ملاحظة تدبر أو مشاركة فجر بالصيغة المعتمدة.")
    parser.add_argument("--target", choices=["verses", "fajr"], default="verses", help="الوجهة: verses أو fajr")
    parser.add_argument("--category", help="اسم ملف الباب في surahs/fajr (عند --target fajr)")
    parser.add_argument("--surah", type=int, help="رقم السورة (1-114)")
    parser.add_argument("--ayah", type=int, help="رقم الآية")
    parser.add_argument("--tags", default="", help="الوسوم مفصولة بمسافة أو فاصلة")
    parser.add_argument("--title", help="عنوان الفائدة أو السؤال")
    parser.add_argument("--anchor", help="مرساة اختيارية {: #slug } لباب الفجر")
    parser.add_argument("--body", help="نص الملاحظة")
    parser.add_argument("--body-file", type=Path, help="قراءة نص الملاحظة من ملف")
    parser.add_argument("--date", default=datetime.date.today().isoformat(), help="التاريخ YYYY-MM-DD")
    parser.add_argument("--dry-run", action="store_true", help="معاينة التغيير دون كتابة الملف")
    args = parser.parse_args()

    datetime.date.fromisoformat(args.date)
    tags = parse_tags(args.tags)

    if args.body_file:
        body = args.body_file.read_text(encoding="utf-8")
    elif args.body is not None:
        body = args.body
    elif not sys.stdin.isatty():
        body = sys.stdin.read()
    else:
        body = input("نص الملاحظة: ").strip()

    if not body.strip():
        sys.exit("✗ نص الملاحظة فارغ.")

    if args.target == "verses":
        surah = args.surah if args.surah is not None else int(input("رقم السورة (1-114): ").strip())
        ayah = args.ayah if args.ayah is not None else int(input("رقم الآية: ").strip())
        title = args.title or input("عنوان الفائدة/السؤال (H3): ").strip()
        if surah not in BY_NUMBER:
            sys.exit(f"✗ رقم سورة غير صالح: {surah}")
        max_a = AYAH_COUNTS[surah]
        if not (1 <= ayah <= max_a):
            sys.exit(f"✗ رقم الآية {ayah} خارج نطاق سورة {BY_NUMBER[surah]} (1..{max_a}).")
        target, new_content, mode = apply_verse_note(surah, ayah, tags, title, body, args.date)
    else:
        category = args.category or input("اسم ملف الباب في fajr/ (مثلاً فوائد-لغوية): ").strip()
        title = args.title or input("عنوان الفائدة (H2): ").strip()
        if args.surah is not None and args.surah not in BY_NUMBER:
            sys.exit(f"✗ رقم سورة غير صالح: {args.surah}")
        target, new_content, mode = apply_fajr_note(
            category, title, body, tags, args.date, args.surah, args.ayah, args.anchor
        )

    rel = target.relative_to(PROJECT).as_posix()
    if args.dry_run:
        print(f"=== DRY RUN ({mode}) -> {rel} ===")
        print(new_content[:2500])
        if len(new_content) > 2500:
            print(f"... [truncated {len(new_content) - 2500} chars]")
    else:
        target.write_text(new_content, encoding="utf-8")
        print(f"✓ تم الحفظ ({mode}): {rel}")


if __name__ == "__main__":
    main()
