# -*- coding: utf-8 -*-
"""
build_benefit_hubs.py — يولّد ويحدّث «شريط وفهرس الفروع الموضوعية» أعلى ملفات الفوائد:
  • surahs/fajr/فوائد-لغوية.md
  • surahs/fajr/فوائد-بلاغية.md
  • surahs/fajr/فوائد-فقهية.md

يعمل بتكرار آمن (idempotent) عبر علامتي:
    <!-- benefit-hub-start --> ... <!-- benefit-hub-end -->

التشغيل:
    python scripts/build_benefit_hubs.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from benefit_taxonomy import BENEFIT_BRANCHES

PROJECT = ROOT.parent
FAJR_DIR = PROJECT / "surahs" / "fajr"

HUB_RE = re.compile(
    r"\n*<!-- benefit-hub-start -->.*?<!-- benefit-hub-end -->(?:\s*\r?\n---[ \t]*)*\n*",
    re.DOTALL,
)
HEAD_RE = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)
ATTR_ID_RE = re.compile(r"\{:\s*#([^\s}]+)\s*\}")
META_RE = re.compile(r"^\s*\*\s*\d{4}-\d{2}-\d{2}\b(.*)\*\s*$", re.MULTILINE)
TAG_RE = re.compile(r"#([^\s#·)\]*،,]+)")
_AR = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def ar(n: int) -> str:
    return str(n).translate(_AR)


def update_benefit_file(stem: str) -> tuple[int, int]:
    path = FAJR_DIR / f"{stem}.md"
    if not path.exists():
        return 0, 0
    branches = BENEFIT_BRANCHES[stem]
    orig = path.read_text(encoding="utf-8")
    body = HUB_RE.sub("\n\n", orig)

    clean = re.sub(r"<!--.*?-->", "", body, flags=re.DOTALL)
    heads = list(HEAD_RE.finditer(clean))

    grouped: dict[str, list[tuple[str, str]]] = {b: [] for b in branches}
    other: list[tuple[str, str]] = []

    for i, h in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(clean)
        sec = clean[h.end():end]
        raw_head = h.group(1).strip()
        id_m = ATTR_ID_RE.search(raw_head)
        anchor = id_m.group(1) if id_m else ""
        title = ATTR_ID_RE.sub("", raw_head).strip()

        mm = META_RE.search(sec)
        tags = TAG_RE.findall(mm.group(1)) if mm else []
        matched = [t for t in tags if t in branches]
        if matched:
            for bt in matched:
                grouped[bt].append((title, anchor))
        else:
            other.append((title, anchor))

    total = len(heads)
    btns = [
        f'<button type="button" class="benefit-branch-btn is-active" data-branch="all">الكل ({ar(total)})</button>'
    ]
    toc_lines: list[str] = []
    for bt, (label, desc) in branches.items():
        items = grouped[bt]
        if not items:
            continue
        btns.append(
            f'<button type="button" class="benefit-branch-btn" data-branch="{bt}" title="{desc}">{label} ({ar(len(items))})</button>'
        )
        toc_lines.append(f"    #### {label} ({ar(len(items))})")
        toc_lines.append(f"    *{desc}*")
        toc_lines.append("")
        for title, anchor in items:
            if anchor:
                toc_lines.append(f"    - [{title}](#{anchor})")
            else:
                toc_lines.append(f"    - {title}")
        toc_lines.append("")

    if other:
        toc_lines.append(f"    #### فوائد غير مصنفة ({ar(len(other))})")
        for title, anchor in other:
            toc_lines.append(f"    - [{title}](#{anchor})" if anchor else f"    - {title}")
        toc_lines.append("")

    hub_block = "\n".join([
        "<!-- benefit-hub-start -->",
        '<div class="benefit-branch-bar" aria-label="تصفية الفوائد حسب الفرع الموضوعي">',
        '  <span class="benefit-branch-label">📂 تصفية حسب الفرع الموضوعي:</span>',
        '  <div class="benefit-branch-buttons">',
        "    " + "\n    ".join(btns),
        "  </div>",
        "</div>",
        "",
        '??? note "📑 فهرس الفوائد مصنفة حسب الفرع الموضوعي (انقر لعرض القائمة)"',
        "",
        *toc_lines,
        "<!-- benefit-hub-end -->",
    ]).rstrip()

    # أدرج الكتلة قبل أول عنوان ## حقيقي (خارج التعليقات وكتل الكود)
    lines = body.splitlines(keepends=True)
    in_comment = False
    in_fence = False
    insert_pos = None
    offset = 0
    for ln in lines:
        if re.match(r"^\s*(```|~~~)", ln):
            in_fence = not in_fence
        elif not in_fence:
            if "<!--" in ln:
                in_comment = True
            if in_comment:
                if "-->" in ln:
                    in_comment = False
            elif ln.startswith("## "):
                insert_pos = offset
                break
        offset += len(ln)

    if insert_pos is not None:
        prefix = re.sub(r"(?:\s*\r?\n---[ \t]*){2,}", "\n\n---", body[:insert_pos].rstrip())
        suffix = body[insert_pos:]
        new_text = prefix + "\n\n" + hub_block + "\n\n---\n\n" + suffix
    else:
        new_text = body.rstrip() + "\n\n" + hub_block + "\n"

    # تنظيف فواصل --- المكررة إن وُجدت قبل أول ##
    new_text = re.sub(r"(<!-- benefit-hub-end -->)\n+(?:---\n+){2,}", r"\1\n\n---\n\n", new_text)

    if new_text != orig:
        path.write_text(new_text, encoding="utf-8")
    return total, sum(1 for v in grouped.values() if v)


def main() -> None:
    for stem in BENEFIT_BRANCHES:
        total, active_branches = update_benefit_file(stem)
        print(f"✓ {stem}.md — {total} فائدة موزعة على {active_branches} فروع موضوعية.")


if __name__ == "__main__":
    main()
