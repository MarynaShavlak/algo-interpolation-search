"""Приклад 3 — інтерполяційний проти двійкового: коли який виграє.

Той самий каркас (вікно ``[low..high]``, звуження за порівнянням), але двійковий
бере **середину**, а інтерполяційний — **інтерпольовану позицію** за формулою.
На РІВНОМІРНИХ даних формула вгадує майже точно — інтерполяційний робить менше
проб; на СКУПЧЕНИХ (один величезний «викид») формула систематично промахується —
інтерполяційний **деградує** й програє двійковому. Прямий контраст із
[algo-binary-search](https://github.com/MarynaShavlak/algo-binary-search).

Малює кадри порівняння проб на обох масивах і дві анімації (деградація + ключ поза
діапазоном). Друкує таблицю кількості проб — дослівно в README у ```text-блок.

Запуск:  ``python examples/03_vs_binary.py``      (українською → docs/images/)
         ``python examples/03_vs_binary.py en``   (англійською → docs/images/en/)
"""

# _common ПЕРШИМ: налаштовує Agg, sys.path і мову до імпорту matplotlib.pyplot
from _common import print_saved_location, save_anim, save_figure
from _searches import ABSENT_IN, CLUSTERED, UNIFORM_WIN

from interpolation_search.core import (  # noqa: E402
    count_binary_probes,
    count_probes,
    interpolation_search_steps,
)
from interpolation_search.i18n import t  # noqa: E402
from interpolation_search.visualization import (  # noqa: E402
    configure_style,
    draw_step_panel,
    draw_vs_binary,
    format_value,
)

_DUR = {"init": 1400, "probe": 900, "found": 2400, "guard_exit": 2200,
        "not_found": 2200, "final": 2600}


def _anim(case, name: str) -> None:
    _, events = interpolation_search_steps(case.array, case.target)
    figures = [draw_step_panel(e) for e in events]
    durations = [_DUR.get(e["kind"], 1000) for e in events]
    save_anim(figures, name, durations)
    print(t("  {name}: {n} кадрів").format(name=name, n=len(figures)))


def main() -> None:
    configure_style()

    print(t("Порівняння кількості проб: інтерполяційний проти двійкового"))
    print()
    for case in (UNIFORM_WIN, CLUSTERED):
        ip = count_probes(case.array, case.target)
        bp = count_binary_probes(case.array, case.target)
        kind = t("рівномірні") if case.distribution == "uniform" else t("скупчені")
        print(t("  {kind} дані (n={n}), шукаємо {x}: інтерполяційний {ip} / двійковий {bp} проб").format(
            kind=kind, n=case.n, x=format_value(case.target), ip=ip, bp=bp))
    print()
    print(t("Висновок: на рівномірних даних формула вгадує точніше за середину;"))
    print(t("на скупчених — систематично промахується, і метод деградує."))
    print()

    # 1) рівномірні дані: інтерполяційний виграє (менше проб)
    save_figure(draw_vs_binary(UNIFORM_WIN.array, UNIFORM_WIN.target),
                "vs_binary_uniform.png")

    # 2) скупчені дані: інтерполяційний деградує (більше проб за двійковий)
    save_figure(draw_vs_binary(CLUSTERED.array, CLUSTERED.target),
                "vs_binary_clustered.png")

    # 3) анімації: деградація (скупчені) і ключ усередині діапазону, але відсутній
    print(t("Генерую анімації…"))
    _anim(CLUSTERED, "search_degrade")
    _anim(ABSENT_IN, "search_absent")

    print_saved_location()


if __name__ == "__main__":
    main()
