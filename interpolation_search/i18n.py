# -*- coding: utf-8 -*-
"""Двомовні підписи для візуалізацій (uk за замовчуванням / en).

Замість важкої інфраструктури ``gettext``/``.po`` тут застосовано прийом
**«вихідний рядок — це і є ключ»**: ключем у словнику перекладів виступає сам
український рядок. Наслідки:

* **Мова за замовчуванням лишається байт-у-байт незмінною.** Коли ``LANG == "uk"``,
  :func:`t` повертає аргумент *без жодного пошуку* — український вивід (і всі
  раніше згенеровані рисунки) ідентичні тим, що були б і без i18n узагалі.
* **Відсутній переклад «деградує» безпечно** до вихідного рядка (``_EN.get(s, s)``):
  забули перекласти — отримаєте український підпис, а не ``KeyError`` чи ``"???"``.
* **Нуль інфраструктури** — один Python-файл, жодних білд-кроків.

Оркестратор (скрипти ``examples/``) перемикає мову через :func:`set_lang`
(``"en"`` із аргументів CLI) і кладе рисунки в ``docs/images/en/``. Той самий код
малювання, той самий білдер — змінюється лише глобальний ``LANG``, і всі виклики
:func:`t` всередині повертають переклад. Жодна функція-фігура не знає про мову.

Правила вживання у коді фігур:

* обгортайте **шаблон**, а не результат: ``t("…{x}…").format(x=v)``, ніколи
  ``t(f"…{v}…")`` — інакше ключ щоразу інакший і переклад не знайдеться;
* ключ у :data:`_EN` має збігатися з рядком у коді **символ-у-символ**, включно з
  пробілами, переносами ``\\n``, тире (``–`` en-dash ≠ ``-`` дефіс), стрілками
  (``→``, ``↔``), лапками (``«»``) та позначками ``✓``/``✗``/``∉``/``≈``;
* суто символьні/числові рядки (без жодного українського слова — напр.
  ``"y = key"`` чи ``"-1"``) у словник НЕ заносимо: :func:`t` поверне їх
  незмінними, а виглядають вони однаково обома мовами.
"""

from __future__ import annotations

import re
from typing import Dict, Set

#: Мова за замовчуванням (= вихідна мова рядків-ключів у коді).
LANG = "uk"

#: Будь-яка кирилична літера — ознака «це український рядок, а не формула/символи».
_CYRILLIC = re.compile(r"[Ѐ-ӿ]")

#: Аудит повноти перекладу: рядки з кирилицею, які в режимі ``en`` НЕ знайшлися в
#: :data:`_EN` (тобто лишилися б українськими). Наповнюється на льоту в :func:`t`;
#: має бути порожнім після повного прогону ``en`` — це й перевіряють тести/збірка.
missing_translations: Set[str] = set()


def set_lang(lang: str) -> None:
    """Встановити мову підписів: ``"uk"`` (типово) або ``"en"``."""
    global LANG
    assert lang in ("uk", "en"), lang
    LANG = lang


def get_lang() -> str:
    """Повернути поточну мову підписів (``"uk"`` або ``"en"``)."""
    return LANG


def t(s: str) -> str:
    """Повернути підпис мовою :data:`LANG` (ключ — вихідний український рядок).

    Для ``LANG == "uk"`` повертає ``s`` без змін (нульовий ризик регресій); для
    ``"en"`` — переклад із :data:`_EN`, а якщо його немає — безпечно сам ``s``.
    Якщо в режимі ``en`` рядок містить кирилицю, але перекладу немає, він
    запам'ятовується в :data:`missing_translations` (мовчазний аудит — не падаємо,
    лише фіксуємо «забутий» ключ).
    """
    if LANG == "uk":
        return s                # мова за замовчуванням: жодного пошуку, байт-у-байт
    out = _EN.get(s)
    if out is None:
        if _CYRILLIC.search(s):
            missing_translations.add(s)   # забутий/неточний ключ — фіксуємо для аудиту
        return s                # відсутній ключ -> безпечно повертаємо вихідний рядок
    return out


# ---------------------------------------------------------------------------
# Словник перекладів (uk -> en).
#
# Згруповано за місцем появи. Шаблони з {плейсхолдерами} перекладені цілком — у
# коді їх викликають як t(шаблон).format(...). НЕ перейменовуйте плейсхолдери:
# їхні імена (і специфікатори формату на кшталт {n:>9}) мусять збігатися з тими,
# що у виклику .format().
# ---------------------------------------------------------------------------
_EN: Dict[str, str] = {
    # --- visualization: бейдж, вікно, лічильники ------------------------------
    "шукаємо: {x}": "searching for: {x}",
    "вікно порожнє (low > high)": "window empty (low > high)",
    "Відсортований масив — усе вікно [low..high] активне":
        "Sorted array — the whole window [low..high] is active",
    "проб: {c}": "probes: {c}",
    "індекс": "index",
    "значення": "value",

    # --- visualization: пряма-модель ------------------------------------------
    "точки масиву": "array points",
    "пряма-модель": "straight-line model",
    "Пряма-модель: проєктуємо ключ {x} на дані → проба index":
        "Straight-line model: project key {x} onto the data → probe index",

    # --- visualization.step_title ---------------------------------------------
    "Старт: вікно [0..{h}], шукаємо {x}": "Start: window [0..{h}], searching for {x}",
    "Проба {k}: low={lo}, high={hi}, index={idx}":
        "Probe {k}: low={lo}, high={hi}, index={idx}",
    "Ключ поза діапазоном: {x} ∉ [{lo}, {hi}]":
        "Key out of range: {x} ∉ [{lo}, {hi}]",
    "Вікно порожнє: low={lo} > high={hi}": "Window empty: low={lo} > high={hi}",
    "Готово: знайдено на індексі {i}": "Done: found at index {i}",
    "Готово: елемента немає (-1)": "Done: the element is absent (-1)",

    # --- visualization.step_caption -------------------------------------------
    "arr[index] = {v} < {x} → ключ праворуч, зсуваємо low = index+1":
        "arr[index] = {v} < {x} → key is on the right, move low = index+1",
    "arr[index] = {v} > {x} → ключ ліворуч, зсуваємо high = index-1":
        "arr[index] = {v} > {x} → key is on the left, move high = index-1",
    "arr[index] = {v} = {x} → збіг! повертаємо {i}":
        "arr[index] = {v} = {x} → match! return {i}",
    "{x} < arr[low] = {lo} → ключа немає в масиві, повертаємо -1":
        "{x} < arr[low] = {lo} → the key is not in the array, return -1",
    "{x} > arr[high] = {hi} → ключа немає в масиві, повертаємо -1":
        "{x} > arr[high] = {hi} → the key is not in the array, return -1",
    "усі межі однакові (arr[low] = arr[high]) → ключа немає, повертаємо -1":
        "all boundaries are equal (arr[low] = arr[high]) → the key is absent, return -1",
    "діапазон порожній → {x} немає, повертаємо -1":
        "the range is empty → {x} is absent, return -1",

    # --- visualization.draw_search_evolution ----------------------------------
    "збіг!": "match!",
    "проба {k}": "probe {k}",
    "разом: {c} проб": "total: {c} probes",
    "Вікно звужується несиметрично — проба сидить не посередині":
        "The window narrows asymmetrically — the probe is not in the middle",

    # --- visualization.steps_table --------------------------------------------
    "проба": "probe",
    "порівняння": "comparison",
    "ключа немає → -1": "key absent → -1",

    # --- visualization.draw_vs_binary -----------------------------------------
    "Шукаємо {x}: проби двійкового проти інтерполяційного":
        "Searching for {x}: binary vs interpolation probes",
    "двійковий\n(середина)": "binary\n(middle)",
    "інтерполяційний\n(формула)": "interpolation\n(formula)",
    "{c} проб": "{c} probes",

    # --- visualization.draw_complexity ----------------------------------------
    "лінійний  O(n)": "linear  O(n)",
    "двійковий  O(log n)": "binary  O(log n)",
    "інтерполяційний  O(log log n)": "interpolation  O(log log n)",
    "Кількість проб: лінійний vs двійковий vs інтерполяційний":
        "Number of probes: linear vs binary vs interpolation",
    "кількість елементів (n)": "number of elements (n)",
    "кількість проб (порядок)": "number of probes (order of growth)",

    # --- visualization.draw_degradation ---------------------------------------
    "інтерполяційний (скупчені дані)": "interpolation (clustered data)",
    "двійковий": "binary",
    "Деградація: на скупчених даних інтерполяційний програє двійковому":
        "Degradation: on clustered data interpolation loses to binary",
    "розмір масиву (n)": "array size (n)",
    "кількість проб (реальна)": "number of probes (actual)",

    # --- visualization.draw_intuition -----------------------------------------
    "пряма-модель «позиція ↔ літера»": "model «position ↔ letter»",
    "сторінка літери «{L}»": "page of letter «{L}»",
    "одразу гортаємо\nближче до кінця": "flip straight\ncloser to the end",
    "літера (ключ)": "letter (key)",
    "сторінка": "page",
    "Інтуїція: шукаємо слово на «Я» — гортаємо одразу в кінець":
        "Intuition: a word starting with «Я» — flip straight to the end",

    # --- visualization.print_result -------------------------------------------
    "Масив:   {arr}": "Array:   {arr}",
    "Шукаємо: {x}": "Target:  {x}",
    "Результат: індекс {r}   ·   проб: {c}":
        "Result: index {r}   ·   probes: {c}",

    # --- walkthrough: заголовки/підписи знімків -------------------------------
    "Старт: вікно [0..{h}]": "Start: window [0..{h}]",
    "low = 0, high = {h} — усе вікно активне":
        "low = 0, high = {h} — the whole window is active",
    "arr[index] = {v} = {x} → знайдено, повертаємо {m}":
        "arr[index] = {v} = {x} → found, return {m}",
    "arr[index] = {v} < {x} → low = index+1 = {nlow} (відкидаємо ліву частину)":
        "arr[index] = {v} < {x} → low = index+1 = {nlow} (drop the left part)",
    "arr[index] = {v} > {x} → high = index-1 = {nhigh} (відкидаємо праву частину)":
        "arr[index] = {v} > {x} → high = index-1 = {nhigh} (drop the right part)",
    "{x} < arr[low] = {lo} → ключа немає, повертаємо -1":
        "{x} < arr[low] = {lo} → the key is absent, return -1",
    "{x} > arr[high] = {hi} → ключа немає, повертаємо -1":
        "{x} > arr[high] = {hi} → the key is absent, return -1",
    "усі межі однакові → ключа немає, повертаємо -1":
        "all boundaries are equal → the key is absent, return -1",
    "діапазон порожній → повертаємо -1": "the range is empty → return -1",
    "Ключ поза діапазоном: {x} < arr[low]": "Key out of range: {x} < arr[low]",
    "Ключ поза діапазоном: {x} > arr[high]": "Key out of range: {x} > arr[high]",
    "Вироджений діапазон: arr[low] = arr[high]":
        "Degenerate range: arr[low] = arr[high]",
    "Готово": "Done",
    "знайдено {x} на індексі {i} за {c} проб":
        "found {x} at index {i} in {c} probes",
    "{x} немає в масиві: -1 за {c} проб":
        "{x} is not in the array: -1 after {c} probes",

    # --- walkthrough: легенда підсвічування коду ------------------------------
    "активний рядок": "active line",
    "зсуваємо межу": "move a bound",
    "збіг → return index": "match → return index",
    "вихід → return -1": "exit → return -1",

    # --- animation.save_animation (діагностика MP4, рідкісні шляхи) ------------
    "  ({name} пропущено — ffmpeg недоступний; pip install imageio-ffmpeg для відео)":
        "  ({name} skipped — ffmpeg unavailable; pip install imageio-ffmpeg for video)",
    "  ({name} пропущено: {err})": "  ({name} skipped: {err})",

    # --- _common.report / print_saved_location --------------------------------
    "\nРисунки збережено у: {path}": "\nFigures saved to: {path}",

    # --- examples/00_intuition ------------------------------------------------
    "Збережено рисунки інтуїції: пошук у словнику й проєкція ключа на пряму-модель.":
        "Saved the intuition figures: dictionary search and projecting the key onto the model.",

    # --- examples/01_intro, 02_adjusting --------------------------------------
    "Покроковий розбір: шукаємо {x} у масиві {arr}":
        "Step-by-step walkthrough: searching for {x} in {arr}",
    "Журнал: {n} подій, {c} проб.": "Journal: {n} events, {c} probes.",
    "Таблиця проб (low/high/index/arr[index]/порівняння):":
        "Probe table (low/high/index/arr[index]/comparison):",
    "Приклад-драйвер:": "Driver example:",
    "Приклад-драйвер із конспекту:": "Driver example from the notes:",
    "Звірка: ітеративний, рекурсивний, безпечний і sorted-індекс збігаються ✓":
        "Check: iterative, recursive, safe and the sorted index all agree ✓",
    "  {name}: {n} кадрів": "  {name}: {n} frames",

    # --- examples/03_vs_binary ------------------------------------------------
    "Порівняння кількості проб: інтерполяційний проти двійкового":
        "Probe-count comparison: interpolation vs binary",
    "  {kind} дані (n={n}), шукаємо {x}: інтерполяційний {ip} / двійковий {bp} проб":
        "  {kind} data (n={n}), searching for {x}: interpolation {ip} / binary {bp} probes",
    "рівномірні": "uniform",
    "скупчені": "clustered",
    "Висновок: на рівномірних даних формула вгадує точніше за середину;":
        "Conclusion: on uniform data the formula guesses more precisely than the middle;",
    "на скупчених — систематично промахується, і метод деградує.":
        "on clustered data it misses systematically, and the method degrades.",
    "Генерую анімації…": "Generating animations…",

    # --- examples/04_complexity -----------------------------------------------
    "Складність інтерполяційного пошуку: O(log log n) проти O(n)":
        "Complexity of interpolation search: O(log log n) vs O(n)",
    "Очікувана складність (рівномірні дані): O(log log n) — часто 1–2 проби:":
        "Expected complexity (uniform data): O(log log n) — often 1–2 probes:",
    "  n = {n:>9} → інтерполяційний {ip} / двійковий {bp} проб":
        "  n = {n:>9} → interpolation {ip} / binary {bp} probes",
    "Найгірший випадок (скупчені дані): O(n) — деградація:":
        "Worst case (clustered data): O(n) — degradation:",
    "  n = {n:>4} → інтерполяційний {ip:>3} / двійковий {bp} проб":
        "  n = {n:>4} → interpolation {ip:>3} / binary {bp} probes",
    "Збережено: криві складності та графік деградації.":
        "Saved: the complexity curves and the degradation chart.",

    # --- examples/05_code_walkthrough -----------------------------------------
    "Генерую покрокові панелі «код ↔ дані»…":
        "Generating step-by-step code ↔ data panels…",
    "Код ↔ дані: один рядок на кожен крок":
        "Code ↔ data: one row per step",
    "  {name}: сітка, {n} рядків": "  {name}: grid, {n} rows",
    "  {name}: анімація, {n} кадрів": "  {name}: animation, {n} frames",
}
