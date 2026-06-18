"""Приклад 1 — демо 1 з конспекту: ``[1, 3, 5, 7, 9, 11, 13, 15, 17, 19]``, шукаємо 15.

Показовий «ідеальний здогад»: інтерполяційний пошук обчислює пробу формулою —
``index = int(0 + ((15-1)/(19-1)) * (9-0)) = 7`` — і одразу влучає в ``15``. Це
**одна** проба незалежно від того, що масив має 10 елементів. Відтворює сигнатурні
кадри з README: пряму-модель із проєкцією ключа, ряд комірок зі зміщеною пробою,
зведену «драбинку» й підсумок. Друкує покрокову таблицю
``low/high/index/arr[index]/порівняння`` та приклад-драйвер — усе це дослівно йде
в README у ```text-блоки. Анімація ``search_demo1`` показує пошук у русі.

Запуск:  ``python examples/01_intro.py``      (українською → docs/images/)
         ``python examples/01_intro.py en``   (англійською → docs/images/en/)
"""

# _common ПЕРШИМ: налаштовує Agg, sys.path і мову до імпорту matplotlib.pyplot
from _common import print_saved_location, save_anim, save_figure
from _searches import DEMO1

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
    draw_search_window,
    draw_step_panel,
    format_value,
    print_result,
    steps_table,
)

EXAMPLE = DEMO1

# Тривалість кадру анімації за типом події (мс): розв'язки тримаємо довше.
_DUR = {"init": 1400, "probe": 1300, "found": 2600, "guard_exit": 2200,
        "not_found": 2200, "final": 2600}


def driver() -> None:
    """Дослівний приклад-драйвер: друкує індекс і значення на ньому."""
    arr = EXAMPLE.array
    index = interpolation_search(arr, EXAMPLE.target)
    print(f"index = interpolation_search(arr, {EXAMPLE.target})   # {index}")
    print(f"print(arr[index])                          # {arr[index]}")


def main() -> None:
    configure_style()
    arr = EXAMPLE.array
    target = EXAMPLE.target

    # алгоритм із журналом подій
    result, events = interpolation_search_steps(arr, target)
    probes = events[-1]["probes"]

    print(t("Покроковий розбір: шукаємо {x} у масиві {arr}").format(
        x=format_value(target), arr=array_str(arr)))
    print(t("Журнал: {n} подій, {c} проб.").format(n=len(events), c=probes))
    print()

    # таблиця проб (саме вона дослівно наведена в README)
    print(t("Таблиця проб (low/high/index/arr[index]/порівняння):"))
    print(steps_table(events))
    print()

    # підсумок (вхід / шукане / результат)
    print_result(events)
    print()

    # приклад-драйвер (байт-у-байт у README)
    print(t("Приклад-драйвер:"))
    driver()
    print()

    # 1) сигнатурний кадр прямої-моделі: проєкція ключа 15 → проба index=7
    probe = next(e for e in events if e["kind"] in ("probe", "found"))
    save_figure(draw_interpolation_line(probe), "line_demo1.png")

    # 2) сигнатурний ряд комірок: усе вікно активне (нейтральний стан)
    save_figure(draw_search_window(arr, target=target), "array_demo1.png")

    # 3) головний кадр проби: формула, зміщена проба, збіг
    save_figure(draw_probe_step(events[1]), "step_demo1_0.png")

    # 4) зведена «драбинка» (тут — один рядок: знайдено за одну пробу)
    save_figure(draw_search_evolution(events), "evolution_demo1.png")

    # 5) підсумковий кадр (знайдено на індексі 7)
    save_figure(draw_probe_step(events[-1]), "result_demo1.png")

    # 6) анімація: проба «стрибає» в інтерпольовану позицію (пряма-модель + комірки)
    figures = [draw_step_panel(e) for e in events]
    durations = [_DUR.get(e["kind"], 1200) for e in events]
    save_anim(figures, "search_demo1", durations)
    print(t("  {name}: {n} кадрів").format(name="search_demo1", n=len(figures)))

    # 7) звірка: ітеративний / рекурсивний / безпечний / sorted-індекс збігаються
    expected = arr.index(target) if target in arr else -1
    assert result == expected == 7, (result, expected)
    assert interpolation_search_recursive(arr, target) == result
    assert interpolation_search_safe(arr, target) == result
    assert probes == 1
    print(t("Звірка: ітеративний, рекурсивний, безпечний і sorted-індекс збігаються ✓"))

    print_saved_location()


if __name__ == "__main__":
    main()
