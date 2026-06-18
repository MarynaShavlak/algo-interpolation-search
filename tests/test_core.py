"""Тести коректності інтерполяційного пошуку.

Покривають те, про що йдеться в README:

* ``interpolation_search`` повертає правильний індекс (значення на ньому дорівнює
  ``key``, а масив відсортований) або ``-1``, коли елемента немає — на всіх
  навчальних інстансах і на серії випадкових **відсортованих** масивів;
* **рекурсивний** і **безпечний** варіанти дають той самий результат, що й
  ітеративний (на коректних, недегенеративних даних);
* **відтворення конспекту**: демо 1 → індекс 7 за 1 пробу; демо 2 → індекс 11 за
  2 проби;
* на **рівномірних** даних кількість проб мала (``≤`` невелика межа), на
  **скупчених** — може перевищувати двійковий (фіксуємо деградацію);
* **пастка**: масив із однаковими елементами (``arr[high] == arr[low]``) —
  дослівний ``interpolation_search`` кидає ``ZeroDivisionError``, а
  ``interpolation_search_safe`` повертає коректний результат без винятку;
* **передумова**: ``is_sorted`` ловить непорядок;
* крайові випадки: порожній масив → ``-1``, один елемент, ключ поза діапазоном
  (охоронець → ранній ``-1``), ключ на першій / останній позиції.

Запуск::

    pytest                       # якщо встановлено pytest
    python tests/test_core.py    # без pytest (вбудований раннер)
"""

from __future__ import annotations

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from interpolation_search import (  # noqa: E402
    binary_search,
    count_binary_probes,
    count_probes,
    interpolation_search,
    interpolation_search_recursive,
    interpolation_search_safe,
    interpolation_search_steps,
    is_sorted,
)

# --- навчальні інстанси (усі ВІДСОРТОВАНІ — передумова інтерполяційного пошуку) -
DEMO1 = [1, 3, 5, 7, 9, 11, 13, 15, 17, 19]
DEMO2 = [1, 3, 5, 7, 9, 11, 14, 16, 18, 20, 22, 25, 28, 30]
UNIFORM_WIN = list(range(1, 30, 2))
CLUSTERED = [1, 2, 3, 4, 5, 6, 7, 8, 9, 1000]
WITH_NEG = [-5, -2, 0, 1, 3, 8]
DISTINCT = [DEMO1, DEMO2, UNIFORM_WIN, CLUSTERED, WITH_NEG, [1, 2], [2, 3, 4, 10, 40]]


def _targets(arr):
    """Набір цілей для масиву: усі значення + кілька відсутніх (краї та середина)."""
    present = list(dict.fromkeys(arr))
    if arr:
        absent = [arr[0] - 1, arr[-1] + 1]
        for a, b in zip(arr, arr[1:]):
            if b - a > 1:
                absent.append(a + 1)
    else:
        absent = [0, 5, -3]
    return present + absent


def _expected(arr, x):
    """Очікуваний індекс (перше входження) або -1 — еталон через лінійне сканування."""
    return arr.index(x) if x in arr else -1


def test_all_instances_are_sorted():
    """Передумова: усі навчальні інстанси справді відсортовані."""
    for arr in DISTINCT:
        assert is_sorted(arr), arr


def test_steps_and_safe_return_valid_index():
    """steps і safe: -1 для відсутнього, інакше індекс, де значення == key (ніколи не падають)."""
    for arr in DISTINCT:
        for x in _targets(arr):
            for fn in (lambda a, k: interpolation_search_steps(a, k)[0],
                       interpolation_search_safe):
                r = fn(arr, x)
                if x in arr:
                    assert r != -1 and arr[r] == x, (fn, arr, x, r)
                else:
                    assert r == -1, (fn, arr, x, r)


def test_matches_binary_and_sorted_index():
    """Результат збігається з двійковим пошуком і sorted-індексом на тих самих даних."""
    for arr in DISTINCT:
        for x in _targets(arr):
            found = interpolation_search_safe(arr, x) != -1
            assert found == (x in arr), (arr, x)
            # двійковий пошук на тих самих даних дає такий самий «знайдено/ні»
            assert (binary_search(arr, x) != -1) == (x in arr), (arr, x)


def test_iterative_recursive_safe_agree():
    """Дослівний, рекурсивний і безпечний варіанти дають той самий результат.

    Дослівний може кинути ``ZeroDivisionError`` на вироджених вікнах (пастка) —
    тоді звіряємо лише рекурсивний (та сама пастка) і безпечний (без винятку).
    """
    for arr in DISTINCT:
        for x in _targets(arr):
            expected = _expected(arr, x)
            safe = interpolation_search_safe(arr, x)
            steps = interpolation_search_steps(arr, x)[0]
            assert safe == steps == expected, (arr, x, safe, steps, expected)
            try:
                it = interpolation_search(arr, x)
            except ZeroDivisionError:
                continue                       # документована пастка — safe її закриває
            assert it == expected, (arr, x, it, expected)
            assert interpolation_search_recursive(arr, x) == expected, (arr, x)


def test_konspekt_demo1_one_probe():
    """Демо 1 з конспекту: шукаємо 15 → індекс 7 за ОДНУ пробу (ідеальний здогад)."""
    assert interpolation_search(DEMO1, 15) == 7
    assert count_probes(DEMO1, 15) == 1
    result, events = interpolation_search_steps(DEMO1, 15)
    assert result == 7
    probes = [e for e in events if e["kind"] in ("probe", "found")]
    assert len(probes) == 1 and probes[0]["kind"] == "found"
    assert probes[0]["index"] == 7


def test_konspekt_demo2_two_probes():
    """Демо 2 з конспекту: шукаємо 25 → індекс 11 за ДВІ проби (з коригуванням)."""
    assert interpolation_search(DEMO2, 25) == 11
    assert count_probes(DEMO2, 25) == 2
    result, events = interpolation_search_steps(DEMO2, 25)
    assert result == 11
    probes = [e for e in events if e["kind"] in ("probe", "found")]
    assert [int(e["index"]) for e in probes] == [10, 11]
    assert probes[0]["compare"] == "lt" and probes[0]["value"] == 22
    assert probes[1]["kind"] == "found"


def test_uniform_data_few_probes():
    """На рівномірних даних кількість проб мала (≤ ⌊log2 n⌋ + 1, а часто 1)."""
    for n in (50, 100, 1000, 10_000):
        arr = list(range(0, 2 * n, 2))       # рівномірна прогресія
        bound = math.floor(math.log2(n)) + 1
        for x in (arr[0], arr[n // 2], arr[-1], arr[n // 4]):
            p = count_probes(arr, x)
            assert p <= bound, (n, x, p, bound)
        assert count_probes(arr, arr[n // 2]) <= 2   # «майже O(1)»


def test_clustered_data_degrades_below_binary():
    """На скупчених даних інтерполяційний робить БІЛЬШЕ проб, ніж двійковий (деградація)."""
    for n in (20, 50, 100):
        arr = list(range(1, n)) + [10 ** 9]
        target = n - 1                       # найгірший випадок
        ip = count_probes(arr, target)
        bp = count_binary_probes(arr, target)
        assert ip > bp, (n, ip, bp)
        assert ip >= n - 1                    # фактично лінійно повзе


def test_zero_division_trap_and_safe_fix():
    """Пастка: arr[high] == arr[low] → дослівний код кидає ZeroDivisionError.

    Безпечна версія обробляє це без винятку, а інструментована (steps) теж
    не падає (вироджений діапазон трактує окремо).
    """
    for arr, x, expected in (([7, 7, 7, 7], 7, 0), ([42], 42, 0), ([5, 5, 5], 9, -1)):
        # дослівний код падає, коли ключ дорівнює спільному значенню вироджених меж
        if expected != -1:
            raised = False
            try:
                interpolation_search(arr, x)
            except ZeroDivisionError:
                raised = True
            assert raised, f"очікували ZeroDivisionError на {arr}, шукаючи {x}"
        # безпечна версія та steps — без винятку, коректний результат
        assert interpolation_search_safe(arr, x) == expected, (arr, x)
        assert interpolation_search_steps(arr, x)[0] == expected, (arr, x)


def test_is_sorted_detects_disorder():
    """is_sorted ловить непорядок (передумова коректності пошуку)."""
    assert is_sorted([1, 2, 3, 3, 4])
    assert is_sorted([])
    assert is_sorted([5])
    assert not is_sorted([1, 3, 2])
    assert not is_sorted([5, 4, 3, 2, 1])


def test_edge_cases():
    """Крайові випадки: порожній, один елемент, краї, ключ поза діапазоном."""
    # порожній масив
    assert interpolation_search([], 1) == -1
    assert interpolation_search_safe([], 1) == -1
    assert count_probes([], 1) == 0
    # один елемент: safe/steps дають коректно; дослівний на «знайдено» падає (пастка)
    assert interpolation_search_safe([42], 42) == 0
    assert interpolation_search_safe([42], 41) == -1
    assert interpolation_search([42], 41) == -1       # не входить у цикл — без винятку
    # перша / остання позиція (на масиві з різними межами)
    assert interpolation_search(DEMO2, DEMO2[0]) == 0
    assert interpolation_search_safe(DEMO2, DEMO2[-1]) == len(DEMO2) - 1
    # ключ поза діапазоном значень → охоронець дає ранній вихід (0 проб) → -1
    assert interpolation_search(DEMO2, DEMO2[-1] + 100) == -1
    assert interpolation_search(DEMO2, DEMO2[0] - 100) == -1
    assert count_probes(DEMO2, DEMO2[-1] + 100) == 0   # ранній вихід — жодної проби


def test_guard_exit_vs_not_found_journal():
    """Журнал розрізняє вихід за охоронцем (ключ поза діапазоном) і порожнє вікно."""
    # ключ поза діапазоном значень → guard_exit без жодної проби
    _, ev_out = interpolation_search_steps(DEMO2, 100)
    assert any(e["kind"] == "guard_exit" for e in ev_out)
    assert ev_out[-1]["result"] == -1
    assert ev_out[-1]["probes"] == 0
    # ключ усередині діапазону, але відсутній → принаймні одна проба, потім -1
    _, ev_in = interpolation_search_steps(DEMO2, 26)
    assert ev_in[-1]["result"] == -1
    assert ev_in[-1]["probes"] >= 1


def test_input_not_mutated_by_steps():
    """interpolation_search_steps працює над копією — вхідний список не змінюється."""
    arr = list(DEMO2)
    interpolation_search_steps(arr, 25)
    assert arr == DEMO2


def test_journal_consistency():
    """Журнал подій внутрішньо узгоджений (на ньому стоять усі візуалізації)."""
    result, events = interpolation_search_steps(DEMO2, 25)
    assert events[0]["kind"] == "init"
    assert events[0]["array"] == DEMO2
    assert events[0]["probes"] == 0
    assert events[-1]["kind"] == "final"
    assert events[-1]["result"] == result == 11

    probes = [e for e in events if e["kind"] in ("probe", "found")]
    # кожна проба збільшує лічильник рівно на 1, монотонно
    prev = 0
    for e in events:
        assert e["probes"] >= prev
        prev = e["probes"]
    assert events[-1]["probes"] == len(probes)

    # рівно одна подія found; compare/decision узгоджені з arr[index] та key
    for e in probes:
        v, x, idx = e["value"], e["target"], int(e["index"])
        assert v == DEMO2[idx]
        # частка інтерполяції коректна та в [0, 1]
        assert 0.0 <= e["frac"] <= 1.0
        if e["kind"] == "found":
            assert v == x and e["decision"] == "found"
        elif e["compare"] == "lt":
            assert v < x and e["decision"] == "right"
        else:
            assert v > x and e["decision"] == "left"


def test_probe_index_within_window():
    """Проба index завжди в межах поточного вікна [low, high] (повний охоронець)."""
    for arr in DISTINCT:
        for x in _targets(arr):
            _, events = interpolation_search_steps(arr, x)
            for e in events:
                if e["kind"] in ("probe", "found"):
                    assert e["low"] <= e["index"] <= e["high"], (arr, x, e)


def test_random_sorted_arrays_match_sorted_index():
    """Серія випадкових ВІДСОРТОВАНИХ масивів: звірка зі sorted-індексом і двійковим."""
    rng = random.Random(20260618)
    for _ in range(800):
        n = rng.randint(0, 40)
        arr = sorted(rng.randint(-30, 30) for _ in range(n))
        for _ in range(6):
            x = rng.randint(-35, 35)
            expected = _expected(arr, x)
            # steps і safe ніколи не падають і завжди коректні
            steps = interpolation_search_steps(arr, x)[0]
            safe = interpolation_search_safe(arr, x)
            # коректність: -1 ⇔ відсутній; інакше значення на індексі дорівнює x
            for r in (steps, safe):
                assert (r == -1) == (x not in arr), (arr, x, r)
                if r != -1:
                    assert arr[r] == x
            # збігається з двійковим пошуком (як «знайдено/ні»)
            assert (binary_search(arr, x) != -1) == (x in arr), (arr, x)
            # дослівний: або коректний, або падає на виродженому вікні (пастка)
            try:
                it = interpolation_search(arr, x)
                assert (it == -1) == (x not in arr) and (it == -1 or arr[it] == x)
                assert interpolation_search_recursive(arr, x) == it
            except ZeroDivisionError:
                pass


def _run_without_pytest():
    """Мінімальний раннер на випадок, якщо pytest не встановлено."""
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failures = 0
    for test in tests:
        try:
            test()
            print(f"PASS  {test.__name__}")
        except AssertionError as exc:
            failures += 1
            print(f"FAIL  {test.__name__}: {exc}")
    print(f"\n{len(tests) - failures}/{len(tests)} тестів пройдено")
    return failures


if __name__ == "__main__":
    sys.exit(1 if _run_without_pytest() else 0)
