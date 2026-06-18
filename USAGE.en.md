# Quick start

[🇺🇦 Українська](USAGE.md)  ·  **🇬🇧 English**

> Part of the documentation for the project [“Interpolation Search: a step-by-step walkthrough”](README.en.md). Here are the commands to install and run the examples and tests. For the repository structure see [PROJECT_STRUCTURE.en.md](PROJECT_STRUCTURE.en.md).

> **Requires Python ≥ 3.8.** The code uses `from __future__ import annotations`, so it works on 3.8+ (developed and tested on 3.12).

```bash
# 1. Dependencies
pip install -r requirements.txt
# or install the package in development mode:
pip install -e .
# (optional) MP4 video for the animations without root — adds ffmpeg from imageio-ffmpeg:
pip install -e ".[video]"

# 2. Reproduce all figures and text outputs (English → docs/images/en/)
python examples/00_intuition.py en          # intuition: dictionary search + key projection
python examples/01_intro.py en              # demo 1 [1..19], searching for 15 (perfect guess, 1 probe)
python examples/02_adjusting.py en          # demo 2 [1..30], searching for 25 (with correction, 2 probes)
python examples/03_vs_binary.py en          # interpolation vs binary (uniform / clustered)
python examples/04_complexity.py en         # complexity O(log log n) vs O(n) + degradation chart
python examples/05_code_walkthrough.py en   # code ↔ data panels (grid + animation)
python examples/06_full_walkthrough.py en   # full trace (6 frames) + auto-block in the README

# 3. The same in Ukrainian (→ docs/images/) — drop the `en` argument:
python examples/01_intro.py
python examples/03_vs_binary.py
```

The seven scripts together generate **24 static figures** (`.png`), **5 GIF animations** (`.gif`) and **5 MP4 videos** (`.mp4`) in [`docs/images/`](docs/images) and print text output to the console; with the `en` argument the same media in English go to [`docs/images/en/`](docs/images/en). The `06_full_walkthrough.py` example additionally updates the full-trace block in the README between the `<!-- WALKTHROUGH:START/END -->` markers (idempotently). They run in a few seconds (animations — up to half a minute). **MP4** is encoded only if `ffmpeg` is available (system or from `imageio-ffmpeg`); without it only GIFs are built — the build does not fail.

Check the algorithm's correctness (results cross-checked with linear scanning, binary search and recursion):

```bash
python tests/test_core.py     # core correctness (no external dependencies)
python tests/test_smoke.py    # smoke: rendering, GIF and i18n do not fail (matplotlib, pillow)
python tests/verify_docs.py   # README links and ```text blocks (run manually)
# or core+smoke via pytest (pip install -e ".[dev]"):
pytest
```

The `test_core.py` tests cover: `interpolation_search` returns the correct index (the value at it equals `key`) or `-1`; the recursive and safe variants give the same result as the iterative one; **reproducing the notes** (demo 1 → index 7 in 1 probe, demo 2 → index 11 in 2 probes); on **uniform** data the probe count is small, on **clustered** data it may exceed binary (we pin down the degradation); the **division-by-zero pitfall** (`arr[high] == arr[low]`) — the verbatim code raises `ZeroDivisionError`, while the safe version returns a correct result; `is_sorted` detects disorder; edge cases (empty array, single element, key out of range, first/last position) and a batch of random sorted arrays. The `test_smoke.py` smoke tests verify that all drawing functions (in particular the straight-line model, the window frame with the shifted probe, the vs-binary comparison, the complexity and degradation curves) and the GIF assembly run without errors, that the full-trace invariant holds, and that **all Cyrillic labels have an English translation** (the `missing_translations` audit).

Minimal library usage:

```python
from interpolation_search import (
    interpolation_search, count_probes, count_binary_probes,
)

arr = [1, 3, 5, 7, 9, 11, 13, 15, 17, 19]
print(interpolation_search(arr, 15))   # 7  (in one probe — a "perfect guess")
print(count_probes(arr, 15))           # 1

arr2 = [1, 3, 5, 7, 9, 11, 14, 16, 18, 20, 22, 25, 28, 30]
print(interpolation_search(arr2, 25))  # 11 (in two probes, with correction)
print(count_probes(arr2, 25))          # 2

# contrast with binary on clustered data (degradation):
clustered = [1, 2, 3, 4, 5, 6, 7, 8, 9, 1000]
print(count_probes(clustered, 9))         # 9 (crawls one at a time)
print(count_binary_probes(clustered, 9))  # 3
```
