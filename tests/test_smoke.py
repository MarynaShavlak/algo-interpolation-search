"""Smoke-тести: візуалізація, збірка GIF та i18n виконуються без помилок.

На відміну від ``test_core.py`` (який перевіряє ЧИСЛА), ці тести не звіряють
«правильність картинки» — лише що кожна функція малювання повертає фігуру й не
кидає винятків, що ``save_gif`` збирає валідний GIF, що панелі «код ↔ дані»
будуються, інваріант повного трасування тримається, а ВСІ кириличні підписи
пакета мають англійський переклад (аудит ``missing_translations``).

Потребують ``matplotlib`` і ``pillow``.

Запуск::

    pytest
    python tests/test_smoke.py    # вбудований раннер, без pytest
"""

from __future__ import annotations

import os
import sys
import tempfile

import matplotlib

matplotlib.use("Agg")  # без графічного дисплея — ДО імпорту pyplot

import matplotlib.pyplot as plt  # noqa: E402

# корінь репозиторію та examples/ у sys.path
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in (_ROOT, os.path.join(_ROOT, "examples")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from interpolation_search.animation import save_animation, save_gif  # noqa: E402
from interpolation_search.core import interpolation_search_steps  # noqa: E402
from interpolation_search.i18n import missing_translations, set_lang  # noqa: E402
from interpolation_search.visualization import (  # noqa: E402
    array_str,
    configure_style,
    draw_complexity,
    draw_degradation,
    draw_interpolation_line,
    draw_intuition,
    draw_probe_step,
    draw_search_evolution,
    draw_search_window,
    draw_step_panel,
    draw_vs_binary,
    print_result,
    step_caption,
    step_summary,
    step_title,
    steps_table,
)
from interpolation_search.walkthrough import (  # noqa: E402
    build_steps,
    code_legend_handles,
    draw_code_walkthrough_grid,
    pick_illustrative,
    render_code_step,
)

_DEMO1 = [1, 3, 5, 7, 9, 11, 13, 15, 17, 19]
_DEMO2 = [1, 3, 5, 7, 9, 11, 14, 16, 18, 20, 22, 25, 28, 30]
_CLUSTERED = [1, 2, 3, 4, 5, 6, 7, 8, 9, 1000]
_UNIFORM = list(range(1, 30, 2))
_GT = [1, 100, 101, 102, 103]   # дає пробу з arr[index] > x (decision "left")
_DEGRADE_SIZES = [10, 20, 50, 100]


def test_draw_functions_return_figures():
    """Кожна функція малювання відпрацьовує без винятків і дає фігуру."""
    configure_style()
    _, found = interpolation_search_steps(_DEMO2, 25)
    _, gt = interpolation_search_steps(_GT, 100)
    _, guard = interpolation_search_steps(_DEMO2, 100)
    kinds = ({e["kind"] for e in found} | {e["kind"] for e in gt}
             | {e["kind"] for e in guard})
    assert {"init", "probe", "found", "guard_exit", "final"} <= kinds

    probe = next(e for e in found if e["kind"] == "probe")
    figures = [
        draw_interpolation_line(probe),
        draw_search_window(_DEMO1, target=15),
        draw_search_evolution(found),
        draw_search_evolution(guard),       # містить guard_exit
        draw_vs_binary(_UNIFORM, 21),
        draw_vs_binary(_CLUSTERED, 9),
        draw_complexity(1_000_000),
        draw_degradation(_DEGRADE_SIZES),
        draw_intuition(),
    ]
    # головний кадр + комбінована панель — для всіх типів подій
    for events in (found, gt, guard):
        figures.extend(draw_probe_step(e) for e in events)
        figures.extend(draw_step_panel(e) for e in events)
    for fig in figures:
        assert fig is not None
        plt.close(fig)


def test_steps_table_and_texts():
    """Таблиця проб і текстові підписи містять очікувані значення."""
    _, found = interpolation_search_steps(_DEMO2, 25)
    table = steps_table(found)
    assert "low" in table and "high" in table and "index" in table
    assert "arr[index]" in table
    # дві проби → два рядки даних + заголовок + роздільник
    assert len(table.splitlines()) == 2 + 2

    for e in found:
        assert step_title(e)
    probe = next(e for e in found if e["kind"] == "probe")
    assert "зсуваємо" in step_caption(probe)
    fnd = next(e for e in found if e["kind"] == "found")
    assert "збіг" in step_caption(fnd)
    assert array_str(_DEMO1) == "[1, 3, 5, 7, 9, 11, 13, 15, 17, 19]"
    assert step_summary(found[0])
    print_result(found)


def test_evolution_with_guard_exit():
    """Еволюція для ключа поза діапазоном малюється (рядок guard_exit)."""
    _, guard = interpolation_search_steps(_DEMO2, 100)
    assert any(e["kind"] == "guard_exit" for e in guard)
    fig = draw_search_evolution(guard)
    assert fig is not None
    plt.close(fig)


def test_save_gif_creates_valid_gif():
    """save_gif збирає багатокадровий GIF із кількох фігур."""
    from PIL import Image

    frames = []
    for i in range(3):
        fig, ax = plt.subplots(figsize=(2, 2))
        ax.bar([0, 1, 2], [1, i + 1, 2])   # кадри РІЗНІ, інакше GIF злив би їх в один
        ax.set_title(str(i))
        frames.append(fig)

    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "smoke.gif")
        save_gif(frames, out, [200, 200, 200])
        assert os.path.exists(out)
        with Image.open(out) as im:
            assert im.n_frames == 3
            assert im.info.get("loop") == 0


def test_save_gif_rejects_empty():
    """Порожній список кадрів має давати зрозумілий ValueError, а не падати глибше."""
    with tempfile.TemporaryDirectory() as d:
        raised = False
        try:
            save_gif([], os.path.join(d, "x.gif"), 100)
        except ValueError:
            raised = True
        assert raised, "save_gif мав кинути ValueError на порожньому списку"


def test_save_animation_writes_gif_and_maybe_mp4():
    """save_animation: GIF збирається ЗАВЖДИ; MP4 — лише якщо доступний ffmpeg."""
    from PIL import Image

    frames = []
    for i in range(3):
        fig, ax = plt.subplots(figsize=(2.5, 2))   # непарні пікселі — перевірка парного паддингу MP4
        ax.bar([0, 1, 2], [1, i + 1, 2])
        ax.set_title(str(i))
        frames.append(fig)

    with tempfile.TemporaryDirectory() as d:
        gif = os.path.join(d, "anim.gif")
        mp4 = os.path.join(d, "anim.mp4")
        result = save_animation(frames, gif, [200, 200, 200], mp4_path=mp4)

        assert os.path.exists(gif)                  # GIF — гарантований формат
        with Image.open(gif) as im:
            assert im.n_frames == 3
        # MP4 — best-effort: якщо ffmpeg є, save_animation повертає шлях і файл існує;
        # якщо немає — повертає None і GIF усе одно зібрано (білд не падає).
        if result is not None:
            assert result == mp4
            assert os.path.exists(mp4) and os.path.getsize(mp4) > 0


def test_walkthrough_builds_and_renders():
    """walkthrough «код ↔ дані»: журнал будується, обидва рівні рендеряться."""
    steps = build_steps(_DEMO2, 25)
    kinds = {s["kind"] for s in steps}
    assert {"init", "test", "right", "found", "final"} <= kinds
    assert any(s["hl"] for s in steps)          # десь є підсвічування рядків коду

    shown = pick_illustrative(steps)
    assert len(shown) < len(steps)              # кадри «перевірка» у сітку не входять
    grid = draw_code_walkthrough_grid(shown, "t")
    assert grid is not None
    plt.close(grid)
    frame = render_code_step(steps[1])
    assert frame is not None
    plt.close(frame)
    assert len(code_legend_handles()) == 4


def test_full_walkthrough_frames_match_journal():
    """Повне трасування демо 2 (шукаємо 25): рівно 6 кадрів, порядок із журналу.

    Це інваріант, на якому стоїть приклад ``examples/06_full_walkthrough.py``
    (старт + по 2 кадри на кожну з 2 проб + результат) і авто-блок у README.
    """
    _, events = interpolation_search_steps(_DEMO2, 25)
    steps = build_steps(_DEMO2, 25)
    assert len(steps) == 6

    expected = ["init"]
    for e in events[1:]:
        if e["kind"] == "probe":
            expected.append("test")
            expected.append("right" if e["compare"] == "lt" else "left")
        elif e["kind"] == "found":
            expected.append("test")
            expected.append("found")
        elif e["kind"] in ("guard_exit", "not_found"):
            expected.append("exit")
    expected.append("final")
    assert [s["kind"] for s in steps] == expected

    # кожен кадр несе свою сиру подію журналу (картинка й текст з одного списку)
    for s in steps:
        assert "event" in s and isinstance(s["event"], dict)
    # лічильники кадрів не спадають — збігаються з монотонним журналом
    counts = [s["event"]["probes"] for s in steps]
    assert counts == sorted(counts)


def test_guard_exit_walkthrough_has_exit_frame():
    """Трасування ключа поза діапазоном містить кадр виходу за охоронцем."""
    steps = build_steps(_DEMO2, 100)
    assert any(s["kind"] == "exit" for s in steps)
    assert steps[-1]["kind"] == "final"


def test_english_labels_complete():
    """Аудит i18n: ПОВНИЙ рендер у режимі en не лишає неперекладених підписів пакета.

    Прогін покриває всі гілки підписів: проба (зсув low/high, збіг), вихід за
    охоронцем (ключ поза діапазоном), порожнє вікно, порівняння vs binary, криві
    складності й деградації, інтуїцію, панелі коду й легенду. Якщо якийсь
    кириличний рядок не знайшов перекладу, він опиниться в ``missing_translations``.
    """
    set_lang("en")
    missing_translations.clear()
    try:
        cases = [
            interpolation_search_steps(_DEMO2, 25)[1],      # lt + found
            interpolation_search_steps(_GT, 100)[1],        # gt (decision left) + found
            interpolation_search_steps(_DEMO2, 100)[1],     # guard_exit (above)
            interpolation_search_steps(_DEMO2, 0)[1],       # guard_exit (below)
            interpolation_search_steps([], 5)[1],           # not_found (порожній масив)
        ]
        for events in cases:
            for e in events:
                step_summary(e)
                step_title(e)
                step_caption(e)
        print_result(cases[0])
        steps_table(cases[0])
        steps_table(cases[2])

        # усі статичні рисунки
        probe = next(e for e in cases[0] if e["kind"] == "probe")
        plt.close(draw_interpolation_line(probe))
        plt.close(draw_search_window(_DEMO1, target=15))
        plt.close(draw_search_evolution(cases[0]))
        plt.close(draw_search_evolution(cases[2]))          # guard_exit
        plt.close(draw_vs_binary(_UNIFORM, 21))
        plt.close(draw_vs_binary(_CLUSTERED, 9))
        plt.close(draw_complexity(1_000_000))
        plt.close(draw_degradation(_DEGRADE_SIZES))
        plt.close(draw_intuition())
        for events in (cases[0], cases[1], cases[2]):
            for e in events:
                plt.close(draw_probe_step(e))
                plt.close(draw_step_panel(e))

        # панелі «код ↔ дані» (збіг + вихід за охоронцем + порожній масив)
        for arr, x in ((_DEMO2, 25), (_GT, 100), (_DEMO2, 100), ([], 5)):
            steps = build_steps(arr, x)
            grid = draw_code_walkthrough_grid(pick_illustrative(steps), "t")
            plt.close(grid)
            for s in steps:
                plt.close(render_code_step(s))
        code_legend_handles()

        assert not missing_translations, \
            f"бракує перекладів: {sorted(missing_translations)}"
    finally:
        set_lang("uk")
        missing_translations.clear()


def _run_without_pytest():
    """Мінімальний раннер; на відміну від ядра, ловить БУДЬ-ЯКИЙ виняток."""
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failures = 0
    for test in tests:
        try:
            test()
            print(f"PASS  {test.__name__}")
        except Exception as exc:  # noqa: BLE001 — smoke: будь-яка помилка = провал
            failures += 1
            print(f"FAIL  {test.__name__}: {type(exc).__name__}: {exc}")
    print(f"\n{len(tests) - failures}/{len(tests)} smoke-тестів пройдено")
    return failures


if __name__ == "__main__":
    sys.exit(1 if _run_without_pytest() else 0)
