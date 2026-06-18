"""Приклад 5 — покрокова візуалізація «код ↔ дані» для демо 2 (шукаємо 25).

Кожен крок = рядок із трьох панелей: ліворуч код алгоритму з **підсвіченими
активними рядками** (колір показує, яка гілка спрацювала), посередині —
**міні-схема прямої-моделі** з проєкцією ключа, праворуч — **ряд комірок** зі
зміщеною пробою ``index`` саме на цьому кроці. Логіку див. у
``interpolation_search/walkthrough.py``.

Будуємо це для демо 2 (з коригуванням) і генеруємо два артефакти:

* **статичну сітку** (``code_steps_demo2.png``) — лише «розв'язки» (старт +
  обчислення формули/зсув межі/знаходження + підсумок);
* **повну анімацію** (``code_walk_demo2.gif`` + ``.mp4``) — з проміжними кадрами
  «обчислюємо index формулою, порівнюємо arr[index] з x?».

Запуск:  ``python examples/05_code_walkthrough.py``      (uk → docs/images/)
         ``python examples/05_code_walkthrough.py en``   (en → docs/images/en/)
"""

# _common ПЕРШИМ: налаштовує Agg, sys.path і мову до імпорту matplotlib.pyplot
from _common import print_saved_location, save_anim, save_figure
from _searches import DEMO2

import matplotlib.pyplot as plt  # noqa: E402

from interpolation_search.i18n import t  # noqa: E402
from interpolation_search.visualization import configure_style  # noqa: E402
from interpolation_search.walkthrough import (  # noqa: E402
    build_steps,
    draw_code_walkthrough_grid,
    pick_illustrative,
    render_code_step,
)

EXAMPLE = DEMO2

# Тривалість кадру анімації за типом кроку (мс): «розв'язки» тримаємо довше,
# проміжні кадри «перевірка» — коротше (вони лише створюють інтригу).
_DUR = {"init": 1600, "test": 1100, "right": 1700, "left": 1700,
        "found": 2800, "exit": 2400, "final": 2900}


def main() -> None:
    configure_style()
    print(t("Генерую покрокові панелі «код ↔ дані»…"))

    steps = build_steps(EXAMPLE.array, EXAMPLE.target)

    # 1) статична сітка: старт + кожна гілка зсуву/знаходження + підсумок
    shown = pick_illustrative(steps)
    grid = draw_code_walkthrough_grid(
        shown, t("Код ↔ дані: один рядок на кожен крок"))
    save_figure(grid, "code_steps_demo2.png")
    plt.close(grid)
    print(t("  {name}: сітка, {n} рядків").format(name="code_steps_demo2", n=len(shown)))

    # 2) повна анімація (із кадрами «обчислюємо index формулою, порівнюємо?»)
    figures = [render_code_step(s) for s in steps]
    durations = [_DUR.get(s["kind"], 1200) for s in steps]
    save_anim(figures, "code_walk_demo2", durations)
    print(t("  {name}: анімація, {n} кадрів").format(name="code_walk_demo2", n=len(figures)))

    print_saved_location()


if __name__ == "__main__":
    main()
