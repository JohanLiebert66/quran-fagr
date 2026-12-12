# -*- coding: utf-8 -*-
"""
rebuild.py — أمر موحّد لإعادة بناء كافة الفهارس والروابط وفحص الملاحظات والموقع.

الاستخدام:
    python scripts/rebuild.py                  # ربط الفجر بالآيات + توليد الفهارس + الفحص الصارم
    python scripts/rebuild.py --hadith         # + فحص وتخريج الأحاديث في الملاحظات
    python scripts/rebuild.py --build          # + بناء الموقع عبر mkdocs build --strict
    python scripts/rebuild.py --hadith --build # الحزمة الكاملة قبل النشر
    python scripts/rebuild.py --serve          # تشغيل المعاينة المحلية mkdocs serve
    python scripts/rebuild.py --no-strict      # تشغيل validate_notes دون --strict
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

SCRIPTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPTS_DIR.parent

BUILD_PIPELINE = [
    "build_qa_digest.py",
    "link_fajr_to_verses.py",
    "build_benefit_hubs.py",
    "build_khatmas.py",
    "build_surah_index.py",
    "build_whatsnew.py",
    "build_tags_index.py",
    "build_tags_doc.py",
    "build_ayah_compare.py",
    "build_home.py",
]


def run_step(cmd: list[str], label: str) -> None:
    print(f"▶ {label}...")
    res = subprocess.run(cmd, cwd=PROJECT_ROOT)
    if res.returncode != 0:
        print(f"✗ توقّف التنفيذ عند: {label} (exit={res.returncode})", file=sys.stderr)
        sys.exit(res.returncode)


def main() -> None:
    parser = argparse.ArgumentParser(description="إعادة بناء فهارس مشروع قُرآن فجر وفحصها بأمر واحد.")
    parser.add_argument("--hadith", action="store_true", help="فحص وتخريج الأحاديث عبر validate_hadith.py")
    parser.add_argument("--build", action="store_true", help="تشغيل python -m mkdocs build --strict")
    parser.add_argument("--serve", action="store_true", help="تشغيل المعاينة المحلية mkdocs serve بعد الفحص")
    parser.add_argument("--no-strict", action="store_true", help="تشغيل validate_notes.py دون --strict")
    args = parser.parse_args()

    for script in BUILD_PIPELINE:
        run_step([sys.executable, str(SCRIPTS_DIR / script)], script)

    val_cmd = [sys.executable, str(SCRIPTS_DIR / "validate_notes.py")]
    if not args.no_strict:
        val_cmd.append("--strict")
    run_step(val_cmd, "validate_notes.py")

    if args.hadith:
        run_step(
            [sys.executable, str(SCRIPTS_DIR / "validate_hadith.py"), "--check-notes"],
            "validate_hadith.py --check-notes",
        )

    if args.build:
        run_step([sys.executable, "-m", "mkdocs", "build", "--strict"], "mkdocs build --strict")

    print("✓ اكتملت إعادة البناء والفحص بنجاح.")

    if args.serve:
        run_step([sys.executable, "-m", "mkdocs", "serve"], "mkdocs serve")


if __name__ == "__main__":
    main()
