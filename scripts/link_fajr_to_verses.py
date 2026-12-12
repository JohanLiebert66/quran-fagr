# -*- coding: utf-8 -*-
"""
link_fajr_to_verses.py — ربط فوائد ومشاركات حلقة الفجر (`surahs/fajr/`)
بصفحات تدبر الآيات (`surahs/verses/NNN-السورة.md`) تلقائياً.

- لكل فائدة مرتبطة بآية معينة `[السورة:آية](../verses/NNN-السورة.md)`:
  - إن وُجد قسم للآية في `verses/NNN-السورة.md`: تُدرج روابط الفوائد في نهايته.
  - إن لم يوجد قسم للآية: يُنشأ قسم `## آية N: {: #N }` مع نص الآية العثماني
    في موضعه الرقمي التصاعدي الصحيح متبوعاً بروابط الفوائد المرتبطة بها.
- للفوائد المرتبطة بالسورة عامةً بدون رقم آية:
  - تُدرج في نهاية ملف السورة تحت `### 📚 فوائد ومشاركات عامة مرتبطة بالسورة`.

السكريبت قابل لإعادة التشغيل بأمان (idempotent) عبر وسوم HTML الحدودية.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from markdown.extensions.toc import slugify_unicode

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

PROJECT = Path(__file__).resolve().parent.parent
FAJR = PROJECT / "surahs" / "fajr"
VERSES = PROJECT / "surahs" / "verses"
QURAN_JSON = PROJECT / "obsidian-templates" / "data" / "quran-uthmani.json"

EXCLUDED_FAJR = {
    "index.md",
    "أسئلة-وأجوبة-مختصرة.md",
    "سجل-الأسئلة.md",
    "أدعية-ختم-القرآن.md",
}

SOURCE_LABELS = {
    "أسئلة-وأجوبة": "أسئلة وأجوبة",
    "فوائد-لغوية": "فوائد لغوية",
    "فوائد-بلاغية": "فوائد بلاغية",
    "فوائد-فقهية": "فوائد فقهية",
    "تجويد": "تجويد",
    "قواعد-وتنبيهات-عامة": "قواعد وتنبيهات عامة",
}

LINK_RE = re.compile(r"\[([^\]]+)\]\(\.\./(?:verses|quran)/(\d{3}-[^)#]+)\.md(?:#[^)]*)?\)")
HEAD_RE = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)
ATTR_ID_RE = re.compile(r"\{:\s*#([^\s}]+)\s*\}")
AYAH_IN_REF_RE = re.compile(r":\s*(\d+)")
VERSE_RANGE_RE = re.compile(r"^##\s+آي[ا|ة|ات]*\s+(\d+)(?:\s*[-–—]\s*(\d+))?")

STUB_MARKER = "<!-- auto-verse-stub -->"
LINKS_BLOCK_RE = re.compile(
    r"\n*<!-- fajr-links-start -->.*?<!-- fajr-links-end -->", re.DOTALL
)
GENERAL_BLOCK_RE = re.compile(
    r"\n*<!-- fajr-general-start -->.*?<!-- fajr-general-end -->", re.DOTALL
)
TEMPLATE_COMMENT_RE = re.compile(r"\n*<!--\s*قالب إدخال.*?-->\s*", re.DOTALL)


def clean_for_scan(text: str) -> str:
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    return text


def collect_fajr_links() -> dict[str, dict[int | None, list[tuple[str, str, str]]]]:
    """
    Returns:
      {surah_slug: {ayah_num_or_None: [(title, rel_link, source_label), ...]}}
    """
    result: dict[str, dict[int | None, list[tuple[str, str, str]]]] = {}
    if not FAJR.exists():
        return result

    for page in sorted(FAJR.glob("*.md")):
        if page.name in EXCLUDED_FAJR:
            continue
        raw = page.read_text(encoding="utf-8")
        text = clean_for_scan(raw)
        heads = [(m.start(), m.group(1).strip()) for m in HEAD_RE.finditer(text)]
        source_label = SOURCE_LABELS.get(page.stem, page.stem.replace("-", " "))

        for m in LINK_RE.finditer(text):
            link_text = m.group(1).strip()
            surah_slug = m.group(2)
            preceding = [h for h in heads if h[0] < m.start()]
            if not preceding:
                continue
            raw_head = preceding[-1][1]
            id_m = ATTR_ID_RE.search(raw_head)
            clean_title = ATTR_ID_RE.sub("", raw_head).strip()
            anchor = id_m.group(1) if id_m else slugify_unicode(clean_title, "-")

            rel_link = f"../fajr/{page.stem}.md#{anchor}" if anchor else f"../fajr/{page.stem}.md"
            ayah_m = AYAH_IN_REF_RE.search(link_text)
            ayah_num = int(ayah_m.group(1)) if ayah_m else None

            by_ayah = result.setdefault(surah_slug, {})
            entries = by_ayah.setdefault(ayah_num, [])
            entry = (clean_title, rel_link, source_label)
            if entry not in entries:
                entries.append(entry)

    return result


def format_links_block(entries: list[tuple[str, str, str]], is_general: bool = False) -> str:
    if is_general:
        lines = [
            "<!-- fajr-general-start -->",
            "---",
            "",
            "### 📚 فوائد ومشاركات عامة مرتبطة بالسورة {: #فوائد-السورة-العامة }",
            "",
        ]
        for title, rel_link, label in entries:
            lines.append(f"* [{title}]({rel_link}) *({label})*")
        lines.append("<!-- fajr-general-end -->")
        return "\n".join(lines)

    lines = [
        "<!-- fajr-links-start -->",
        "> 🔗 **فوائد ومشاركات مرتبطة بهذه الآية في حلقة الفجر:**",
        ">",
    ]
    for title, rel_link, label in entries:
        lines.append(f"> - [{title}]({rel_link}) *({label})*")
    lines.append("<!-- fajr-links-end -->")
    return "\n".join(lines)


def strip_auto_blocks(content: str) -> str:
    # Remove auto-generated stub sections completely
    sections = re.split(r"(?=^##\s+)", content, flags=re.MULTILINE)
    kept: list[str] = []
    for sec in sections:
        if sec.lstrip().startswith(STUB_MARKER) or STUB_MARKER in sec.splitlines()[:2]:
            continue
        # Check if previous section ended with STUB_MARKER right before ##
        kept.append(sec)

    # Also remove trailing STUB_MARKER left at end of preceding section
    joined = "".join(kept)
    joined = re.sub(r"\n*---\n+<!-- auto-verse-stub -->\s*$", "", joined, flags=re.MULTILINE)
    joined = re.sub(r"\n*<!-- auto-verse-stub -->\s*", "\n", joined)

    # Remove links and general blocks
    joined = LINKS_BLOCK_RE.sub("", joined)
    joined = GENERAL_BLOCK_RE.sub("", joined)
    # Clean excessive trailing separators
    joined = re.sub(r"(\n---)+\s*$", "", joined).rstrip() + "\n"
    return joined


def remove_stub_sections(content: str) -> str:
    """Cleanly remove auto-generated stub sections and auto-injected link blocks."""
    # Split by H2 headings keeping delimiters
    lines = content.splitlines(keepends=True)
    header_indices = [i for i, l in enumerate(lines) if l.startswith("## ")]

    if not header_indices:
        cleaned = LINKS_BLOCK_RE.sub("", content)
        cleaned = GENERAL_BLOCK_RE.sub("", cleaned)
        return cleaned

    preamble = "".join(lines[: header_indices[0]])
    # Remove trailing STUB_MARKER from preamble if any
    preamble = preamble.replace(STUB_MARKER, "").rstrip() + "\n\n"

    kept_sections: list[str] = []
    for idx, start in enumerate(header_indices):
        end = header_indices[idx + 1] if idx + 1 < len(header_indices) else len(lines)
        sec_text = "".join(lines[start:end])

        # Check if this section itself was tagged as stub (marker placed inside or right after heading)
        if STUB_MARKER in sec_text:
            continue

        sec_text = LINKS_BLOCK_RE.sub("", sec_text)
        sec_text = GENERAL_BLOCK_RE.sub("", sec_text)
        kept_sections.append(sec_text.rstrip() + "\n")

    res = preamble + "\n".join(kept_sections)
    res = GENERAL_BLOCK_RE.sub("", res)
    return res.rstrip() + "\n"


def parse_existing_sections(content: str) -> tuple[str, list[tuple[int, int, int, str]]]:
    """
    Returns (preamble, [(start_ayah, end_ayah, order_key, section_text), ...])
    """
    lines = content.splitlines(keepends=True)
    header_indices = [i for i, l in enumerate(lines) if l.startswith("## ")]
    if not header_indices:
        return content.rstrip() + "\n", []

    preamble = "".join(lines[: header_indices[0]]).rstrip() + "\n\n"
    sections: list[tuple[int, int, int, str]] = []
    for idx, start in enumerate(header_indices):
        end = header_indices[idx + 1] if idx + 1 < len(header_indices) else len(lines)
        sec_text = "".join(lines[start:end]).rstrip()
        first_line = lines[start].strip()
        m = VERSE_RANGE_RE.match(first_line)
        if m:
            a1 = int(m.group(1))
            a2 = int(m.group(2)) if m.group(2) else a1
        else:
            a1 = a2 = 999999
        sections.append((a1, a2, a1, sec_text))
    return preamble, sections


def update_verse_file(
    verse_file: Path,
    surah_num: int,
    by_ayah: dict[int | None, list[tuple[str, str, str]]],
    uthmani: dict[str, str],
) -> bool:
    orig = verse_file.read_text(encoding="utf-8")
    cleaned = remove_stub_sections(orig)

    # If file still has template comment and we're adding content, remove template comment
    if TEMPLATE_COMMENT_RE.search(cleaned):
        cleaned = TEMPLATE_COMMENT_RE.sub("\n", cleaned)

    preamble, sections = parse_existing_sections(cleaned)
    general_entries = by_ayah.get(None, [])
    ayah_entries_map = {k: v for k, v in by_ayah.items() if k is not None}

    assigned_ayahs: set[int] = set()
    new_sections: list[tuple[int, str]] = []

    for a1, a2, order_key, sec_text in sections:
        # Remove trailing --- separator before appending links block, then re-add if needed
        sec_body = re.sub(r"\n+---\s*$", "", sec_text).rstrip()
        matched_entries: list[tuple[str, str, str]] = []
        for anum, entries in sorted(ayah_entries_map.items()):
            if a1 <= anum <= a2:
                matched_entries.extend(entries)
                assigned_ayahs.add(anum)

        if matched_entries:
            # Deduplicate preserving order
            seen: set[tuple[str, str, str]] = set()
            deduped = []
            for e in matched_entries:
                if e not in seen:
                    seen.add(e)
                    deduped.append(e)
            sec_body = sec_body + "\n\n" + format_links_block(deduped, is_general=False)

        new_sections.append((order_key, sec_body))

    # Create stub sections for unassigned ayahs
    for anum, entries in sorted(ayah_entries_map.items()):
        if anum in assigned_ayahs:
            continue
        verse_key = f"{surah_num}:{anum}"
        ayah_text = uthmani.get(verse_key, "").strip()
        stub_lines = [
            f"## آية {anum}: {{: #{anum} }}",
            STUB_MARKER,
        ]
        if ayah_text:
            stub_lines.append(f'> "{ayah_text}"')
            stub_lines.append("")
        stub_lines.append(format_links_block(entries, is_general=False))
        new_sections.append((anum, "\n".join(stub_lines)))

    # Sort all sections strictly ascending by ayah number
    new_sections.sort(key=lambda x: x[0])

    body_parts = [sec for _, sec in new_sections]
    output = preamble.rstrip() + "\n\n" + "\n\n---\n\n".join(body_parts)

    if general_entries:
        output = output.rstrip() + "\n\n" + format_links_block(general_entries, is_general=True)

    output = output.rstrip() + "\n"
    if output != orig:
        verse_file.write_text(output, encoding="utf-8")
        return True
    return False


def main() -> None:
    uthmani = json.loads(QURAN_JSON.read_text(encoding="utf-8"))
    fajr_map = collect_fajr_links()

    updated = 0
    for surah_slug, by_ayah in sorted(fajr_map.items(), key=lambda x: int(x[0].split("-")[0])):
        verse_file = VERSES / f"{surah_slug}.md"
        if not verse_file.exists():
            print(f"⚠ تخطّي: الملف غير موجود {verse_file.name}")
            continue
        surah_num = int(surah_slug.split("-")[0])
        if update_verse_file(verse_file, surah_num, by_ayah, uthmani):
            updated += 1
            print(f"✓ حُدّث {verse_file.name}")

    print(f"✓ اكتمل الربط: حُدّث {updated} ملف سورة في surahs/verses/.")


if __name__ == "__main__":
    main()
