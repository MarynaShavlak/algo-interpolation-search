"""Приклад 2 — демо 2 з конспекту: ``[1, 3, 5, 7, 9, 11, 14, 16, 18, 20, 22, 25, 28, 30]``, шукаємо 25.

Тут «здогад» не ідеальний: перша проба — ``index = 10`` (``arr[10] = 22``), а
``22 < 25`` — замало. Алгоритм **коригує** межу (``low = index + 1 = 11``) і
обчислює пробу заново — тепер ``index = 11``, ``arr[11] = 25`` — збіг. Це і є цикл
уточнення «здогаду», подібний до двійкового пошуку, але з пробою за формулою, а не
з серединою. Відтворює пряму-модель на обох пробах, ряд комірок, «драбинку» й
підсумок; друкує таблицю проб і дослівний приклад-драйвер із конспекту (вивід
``25``). Анімація ``search_adjust`` показує коригування в русі.

Запуск:  ``python examples/02_adjusting.py``      (українською → docs/images/)
         ``python examples/02_adjusting.py en``   (англійською → docs/images/en/)
"""

# _common ПЕРШИМ: налаштовує Agg, sys.path і мову до імпорту matplotlib.pyplot
from _common import print_saved_location, save_anim, save_figure
from _searches import DEMO2

from interpolation_search.core import (  # noqa: E402
    interpolation_search,
    interpolation_search_recursive,
    interpolation_search_safe,
    interpolation_search_steps,
)
from interpolation_search.i18n import t  # noqa: E402
from interpolation_search.visualization import (  # noqa: E402
    array_str,
    configure_style,
    draw_interpolation_line,
    draw_probe_step,
    draw_search_evolution,
    draw_step_panel,
    format_value,
    print_result,
    steps_table,
)

EXAMPLE = DEMO2

_DUR = {"init": 1400, "probe": 1500, "found": 2600, "guard_exit": 2200,
        "not_found": 2200, "final": 2600}


def driver() -> None:
    """Дослівний приклад-драйвер із конспекту — друкує 25."""
    arr = [1, 3, 5, 7, 9, 11, 14, 16, 18, 20, 22, 25, 28, 30]
    index = interpolation_search(arr, 25)
    print(f"index = interpolation_search(arr, 25)   # {index}")
    print(f"print(arr[index])                       # {arr[index]}")


def main() -> None:
    configure_style()
    arr = EXAMPLE.array
    target = EXAMPLE.target

    result, events = interpolation_search_steps(arr, target)
    probes = events[-1]["probes"]
    probe_events = [e for e in events if e["kind"] in ("probe", "found")]

    print(t("Покроковий розбір: шукаємо {x} у масиві {arr}").format(
        x=format_value(target), arr=array_str(arr)))
    print(t("Журнал: {n} подій, {c} проб.").format(n=len(events), c=probes))
    print()

    print(t("Таблиця проб (low/high/index/arr[index]/порівняння):"))
    print(steps_table(events))
    print()

    print_result(events)
    print()

    print(t("Приклад-драйвер із конспекту:"))
    driver()
    print()

    # 1) пряма-модель на КОЖНІЙ пробі: видно, як проєкція ключа зсувається
    for k, e in enumerate(probe_events):
        save_figure(draw_interpolation_line(e), f"line_demo2_{k}.png")

    # 2) головний кадр кожної проби (формула + зміщена проба + рух межі)
    for k, e in enumerate(probe_events):
        save_figure(draw_probe_step(e), f"step_demo2_{k}.png")

    # 3) зведена «драбинка»: дві проби одна під одною (вікно звузилось несиметрично)
    save_figure(draw_search_evolution(events), "evolution_demo2.png")

    # 4) підсумковий кадр (знайдено на індексі 11)
    save_figure(draw_probe_step(events[-1]), "result_demo2.png")

    # 5) анімація коригування: проба стрибає в 10 (замало) → у 11 (збіг)
    figures = [draw_step_panel(e) for e in events]
    durations = [_DUR.get(e["kind"], 1200) for e in events]
    save_anim(figures, "search_adjust", durations)
    print(t("  {name}: {n} кадрів").format(name="search_adjust", n=len(figures)))

    # 6) звірка
    assert result == 11 and probes == 2, (result, probes)
    assert interpolation_search_recursive(arr, target) == result
    assert interpolation_search_safe(arr, target) == result
    assert arr[result] == target
    print(t("Звірка: ітеративний, рекурсивний, безпечний і sorted-індекс збігаються ✓"))

    print_saved_location()


if __name__ == "__main__":
    main()
