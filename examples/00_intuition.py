"""Приклад 0 — інтуїція інтерполяційного пошуку.

Ілюстрації для розділу «Інтуїція» README: що взагалі робить метод. На відміну від
двійкового пошуку (який завжди дивиться в **середину**), інтерполяційний **вгадує**
позицію за значенням ключа — як людина, що шукає слово на «Я» у словнику й одразу
гортає ближче до кінця, а не посередині. Малюємо пряму-модель «позиція ↔ літера» і
проєкцію ключа на неї. Усі рисунки зберігаються в ``docs/images/``.

Запуск:  ``python examples/00_intuition.py``      (українською → docs/images/)
         ``python examples/00_intuition.py en``   (англійською → docs/images/en/)
"""

# _common ПЕРШИМ: налаштовує Agg, sys.path і мову до імпорту matplotlib.pyplot
from _common import print_saved_location, save_figure
from _searches import DEMO1

from interpolation_search.core import interpolation_search_steps  # noqa: E402
from interpolation_search.i18n import t  # noqa: E402
from interpolation_search.visualization import (  # noqa: E402
    configure_style,
    draw_interpolation_line,
    draw_intuition,
)


def main() -> None:
    configure_style()

    # 1) інтуїція «словник»: шукаючи слово на «Я», гортаємо одразу в кінець
    save_figure(draw_intuition(), "intuition_dictionary.png")

    # 2) та сама ідея на масиві: проєктуємо ключ на пряму-модель → проба index
    _, events = interpolation_search_steps(DEMO1.array, DEMO1.target)
    first_probe = next(e for e in events if e["kind"] in ("probe", "found"))
    save_figure(draw_interpolation_line(first_probe), "intuition_projection.png")

    print(t("Збережено рисунки інтуїції: пошук у словнику й проєкція ключа на пряму-модель."))
    print_saved_location()


if __name__ == "__main__":
    main()
