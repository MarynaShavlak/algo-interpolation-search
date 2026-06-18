"""Приклад 4 — складність: ``O(log log n)`` (рівномірні) проти ``O(n)`` (скупчені).

Двостороння чесна картина. На РІВНОМІРНИХ даних кількість проб майже не залежить
від розміру — часто 1–2 навіть на сотнях тисяч елементів (очікувана складність
``O(log log n)``). На СКУПЧЕНИХ даних формула систематично промахується, і метод
**деградує** до ``O(n)`` — робить більше проб, ніж двійковий. Малюємо криві
``n`` / ``log₂ n`` / ``log₂ log₂ n`` та реальну деградацію на скупченому сімействі.

Друкує дві таблиці (рівномірні / скупчені) — дослівно в README у ```text-блоки.

Запуск:  ``python examples/04_complexity.py``      (українською → docs/images/)
         ``python examples/04_complexity.py en``   (англійською → docs/images/en/)
"""

# _common ПЕРШИМ: налаштовує Agg, sys.path і мову до імпорту matplotlib.pyplot
from _common import print_saved_location, save_figure

from interpolation_search.core import count_binary_probes, count_probes  # noqa: E402
from interpolation_search.i18n import t  # noqa: E402
from interpolation_search.visualization import (  # noqa: E402
    configure_style,
    draw_complexity,
    draw_degradation,
)

_DEGRADE_SIZES = [10, 20, 50, 100, 200, 500]


def _uniform(n: int):
    """Рівномірна прогресія з ``n`` елементів (крок 2) і ключ-середина."""
    arr = list(range(0, 2 * n, 2))
    target = arr[n // 2]
    return arr, target


def _clustered(n: int):
    """Скупчений масив ``[1..n-1, 10^9]`` і найгірший ключ (передостанній)."""
    arr = list(range(1, n)) + [10 ** 9]
    target = n - 1
    return arr, target


def main() -> None:
    configure_style()

    print(t("Складність інтерполяційного пошуку: O(log log n) проти O(n)"))
    print()
    print(t("Очікувана складність (рівномірні дані): O(log log n) — часто 1–2 проби:"))
    for n in (100, 1000, 10_000, 100_000, 1_000_000):
        arr, target = _uniform(n)
        ip = count_probes(arr, target)
        bp = count_binary_probes(arr, target)
        print(t("  n = {n:>9} → інтерполяційний {ip} / двійковий {bp} проб").format(
            n=n, ip=ip, bp=bp))
    print()
    print(t("Найгірший випадок (скупчені дані): O(n) — деградація:"))
    for n in _DEGRADE_SIZES:
        arr, target = _clustered(n)
        ip = count_probes(arr, target)
        bp = count_binary_probes(arr, target)
        print(t("  n = {n:>4} → інтерполяційний {ip:>3} / двійковий {bp} проб").format(
            n=n, ip=ip, bp=bp))
    print()

    # 1) криві складності: n vs log2 n vs log2 log2 n
    save_figure(draw_complexity(1_000_000), "complexity.png")

    # 2) реальна деградація на скупченому сімействі
    save_figure(draw_degradation(_DEGRADE_SIZES), "degradation.png")

    print(t("Збережено: криві складності та графік деградації."))
    print_saved_location()


if __name__ == "__main__":
    main()
