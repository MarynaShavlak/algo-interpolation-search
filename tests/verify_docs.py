"""Перевірка цілісності документації (запускати вручну; НЕ частина pytest-набору).

1. Кожне посилання на локальний файл у README/USAGE/PROJECT_STRUCTURE існує.
2. Усі ```text-блоки в README.md / README.en.md є дослівними підрядками реального
   виводу прикладів (01/02/03/04) відповідною мовою.
3. Авто-блок повного трасування ідемпотентний (повторний запуск 06 нічого не змінює).

Запуск:  python tests/verify_docs.py
"""

from __future__ import annotations

import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLES = os.path.join(ROOT, "examples")
sys.path.insert(0, ROOT)
sys.path.insert(0, EXAMPLES)

_LINK = re.compile(r"\]\((?!https?://|#)([^)]+)\)")
_IMG = re.compile(r"!\[[^\]]*\]\((?!https?://)([^)]+)\)")
_TEXTBLOCK = re.compile(r"```text\n(.*?)```", re.DOTALL)

failures = []


def check_links(doc: str) -> None:
    path = os.path.join(ROOT, doc)
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    targets = set(_LINK.findall(text)) | set(_IMG.findall(text))
    for target in sorted(targets):
        clean = target.split("#", 1)[0]
        if not clean:
            continue
        if not os.path.exists(os.path.join(ROOT, clean)):
            failures.append(f"[{doc}] нема файлу: {clean}")
    print(f"  {doc}: перевірено {len(targets)} посилань")


def run_example(script: str, lang: str) -> str:
    """Запускає приклад окремим процесом і повертає його stdout (чисте середовище)."""
    cmd = [sys.executable, os.path.join(EXAMPLES, script)]
    if lang == "en":
        cmd.append("en")
    proc = subprocess.run(cmd, check=True, capture_output=True, text=True)
    return proc.stdout


def check_textblocks(doc: str, lang: str) -> None:
    path = os.path.join(ROOT, doc)
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    blocks = _TEXTBLOCK.findall(text)
    # збираємо реальний вивід прикладів 01/02/03/04 цією мовою
    out = ""
    for script in ("01_intro.py", "02_adjusting.py", "03_vs_binary.py", "04_complexity.py"):
        out += run_example(script, lang)
    n_ok = 0
    for block in blocks:
        b = block.rstrip("\n")
        if b in out:
            n_ok += 1
        else:
            failures.append(f"[{doc}] ```text-блок НЕ збігається з виводом:\n----\n{b}\n----")
    print(f"  {doc}: {n_ok}/{len(blocks)} ```text-блоків збігаються з виводом ({lang})")


def check_idempotent() -> None:
    for lang in ("", "en"):
        readme = "README.en.md" if lang == "en" else "README.md"
        before = open(os.path.join(ROOT, readme), encoding="utf-8").read()
        cmd = [sys.executable, os.path.join(EXAMPLES, "06_full_walkthrough.py")]
        if lang:
            cmd.append(lang)
        subprocess.run(cmd, check=True, capture_output=True)
        after = open(os.path.join(ROOT, readme), encoding="utf-8").read()
        if before == after:
            print(f"  {readme}: авто-блок ідемпотентний ✓")
        else:
            failures.append(f"[{readme}] авто-блок НЕ ідемпотентний (06 змінив README)")


def main() -> int:
    import matplotlib
    matplotlib.use("Agg")

    print("1) Перевірка посилань на файли:")
    for doc in ("README.md", "README.en.md", "USAGE.md", "USAGE.en.md",
                "PROJECT_STRUCTURE.md", "PROJECT_STRUCTURE.en.md"):
        check_links(doc)

    print("2) Перевірка ```text-блоків (байт-у-байт із виводом прикладів):")
    check_textblocks("README.md", "uk")
    check_textblocks("README.en.md", "en")

    print("3) Ідемпотентність авто-блоку повного трасування:")
    check_idempotent()

    print()
    if failures:
        print(f"❌ {len(failures)} проблем(и):")
        for f in failures:
            print("  -", f)
        return 1
    print("✅ Усе гаразд: посилання цілі, текстові блоки збігаються, авто-блок ідемпотентний.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
