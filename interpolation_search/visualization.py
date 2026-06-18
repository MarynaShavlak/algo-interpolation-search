"""Візуалізації для навчального розбору інтерполяційного пошуку.

Інтерполяційний пошук **не змінює** масив — він лише звужує діапазон
``[low..high]`` і **вгадує** позицію проби формулою лінійної інтерполяції. Тому
центральних образів два:

* **пряма-модель і проєкція ключа** (:func:`draw_interpolation_line`) —
  сигнатурний кадр: двовимірний графік ``індекс ↔ значення``, точки масиву, пряма
  ``(low, arr[low]) → (high, arr[high])`` як лінійна модель даних, горизонталь
  ``y = key``; де вони перетинаються — опускаємо проєкцію на вісь X і отримуємо
  оцінену позицію ``pos`` (а проба ``index = int(pos)``);
* **нерухомий ряд комірок зі ЗМІЩЕНОЮ пробою** (:func:`draw_search_window`,
  :func:`draw_probe_step`) — вікно ``[low..high]``, проба ``index`` (рожева, **не
  посередині**), відкинуті частини приглушені, знайдений збіг зелений.

Інші кадри: :func:`draw_step_panel` (пряма-модель + ряд комірок поряд — для
анімацій), :func:`draw_search_evolution` (усі проби одна під одною),
:func:`steps_table` (таблиця ``low/high/index/arr[index]/порівняння``),
:func:`draw_vs_binary` (порівняння кількості проб двійкового й інтерполяційного на
одному масиві), :func:`draw_complexity` (криві ``n`` / ``log₂ n`` / ``log₂ log₂ n``),
:func:`draw_degradation` (скупчені дані: інтерполяційний робить більше проб) та
:func:`draw_intuition` (як людина шукає у словнику).

Кольорова мова (єдина для всіх візуалізацій, див. :mod:`interpolation_search.style`):

* 🟦 блакитний — активне вікно ``[low..high]``;
* 🩶 приглушений — уже відкинуті частини;
* 🟥 світло-червоний (✗) — частина, яку відкидаємо саме зараз;
* 🌸 рожевий — ``index``, поточна (зміщена) проба;
* 🟢 зелений — знайдений збіг;
* 📈 пряма-модель і проєкція ключа ``y = key`` → ``pos``.
"""

from __future__ import annotations

from typing import Callable, List, Optional, Sequence, Tuple

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch

from .core import (
    Event,
    count_binary_probes,
    count_probes,
    interpolation_search_steps,
)
from .i18n import t
from .style import (
    BADGE_EDGE,
    BADGE_FILL,
    BADGE_TXT,
    CELL_CUT,
    CELL_CUT_EDGE,
    CELL_DISCARDED,
    CELL_DISCARDED_EDGE,
    CELL_DISCARDED_TXT,
    CELL_FOUND,
    CELL_FOUND_EDGE,
    CELL_PROBE,
    CELL_PROBE_EDGE,
    CELL_TEXT,
    CELL_WINDOW,
    CELL_WINDOW_EDGE,
    CURVE_BINARY,
    CURVE_INTERP,
    CURVE_LINEAR,
    FIGURE_DPI,
    GREEN_TXT,
    HEADER_TXT,
    MISS_COLOR,
    MODEL_DROP,
    MODEL_KEY,
    MODEL_LINE,
    MODEL_POINT,
    MODEL_POINT_MUTED,
    MUTED_TXT,
    PINK,
    SUBLABEL_TXT,
    TEXT_DARK,
    TEXT_FORMULA,
    WINDOW,
    configure_style,
)

# :func:`configure_style` лишається доступною з цього модуля задля зручності
# (приклади імпортують її саме звідси), але визначена в :mod:`interpolation_search.style`.

__all__ = [
    "configure_style",
    "format_value",
    "array_str",
    "draw_window_cells",
    "draw_search_window",
    "draw_interpolation_line",
    "draw_probe_step",
    "draw_step_panel",
    "draw_search_evolution",
    "steps_table",
    "draw_vs_binary",
    "draw_complexity",
    "draw_degradation",
    "draw_intuition",
    "step_title",
    "step_caption",
    "formula_text",
    "step_summary",
    "show_step",
    "print_result",
]

Label = Callable[[object], str]


# ---------------------------------------------------------------------------
# Допоміжні форматувальники
# ---------------------------------------------------------------------------
def format_value(v: object) -> str:
    """Форматує значення без зайвих нулів (``7`` замість ``7.0``)."""
    if isinstance(v, float) and v.is_integer():
        return f"{int(v)}"
    if isinstance(v, (int, float)):
        return f"{v:g}"
    return str(v)


def _label(label: Optional[Label]) -> Label:
    return label if label is not None else format_value


def array_str(array: Sequence, label: Optional[Label] = None) -> str:
    """Масив одним рядком: ``[1, 3, 5, 7, 9]`` (через підписи елементів)."""
    lab = _label(label)
    return "[" + ", ".join(lab(x) for x in array) + "]"


# ---------------------------------------------------------------------------
# Базова панель: ряд комірок із вікном [low..high] і ЗМІЩЕНОЮ пробою index
# ---------------------------------------------------------------------------
#: Геометрія однієї комірки (у даних-координатах осі).
_CW, _CH = 0.90, 0.90


def _cut_range(low: int, high: int, probe: int, discard: Optional[str]):
    """Діапазон комірок, що відкидаються ЗАРАЗ (без проби — вона рожева)."""
    if discard == "left":
        return low, probe - 1          # arr[index] < x → ліву частину геть (low = index+1)
    if discard == "right":
        return probe + 1, high         # arr[index] > x → праву частину геть (high = index-1)
    return None


def draw_window_cells(
    ax,
    array: Sequence,
    *,
    target: object = None,
    low: Optional[int] = None,
    high: Optional[int] = None,
    probe: Optional[int] = None,
    found: Optional[int] = None,
    discard: Optional[str] = None,
    label: Optional[Label] = None,
    show_index: bool = True,
    show_pointers: bool = True,
    show_badge: bool = True,
    value_fs: float = 13.0,
    index_fs: float = 9.5,
) -> None:
    """Малює нерухомий ряд комірок у стані однієї проби пошуку на осі ``ax``.

    :param target: шукане значення для бейджа «шукаємо: key» (``None`` — без бейджа).
    :param low, high: межі активного вікна ``[low..high]`` (комірки поза ним —
        приглушені, уже відкинуті частини).
    :param probe: індекс **зміщеної** проби ``index`` (рожева комірка + покажчик ▼).
    :param found: індекс знайденого збігу (зелена комірка); ``None`` — не знайдено.
    :param discard: ``"left"`` / ``"right"`` — яку частину відкидаємо саме зараз
        (світло-червоні комірки з ✗); ``None`` — нічого не відкидаємо на цьому кадрі.
    """
    lab = _label(label)
    n = len(array)
    has_window = low is not None and high is not None
    cut = _cut_range(low, high, probe, discard) if (has_window and probe is not None) else None

    def in_cut(i: int) -> bool:
        return cut is not None and cut[0] <= i <= cut[1]

    for i, v in enumerate(array):
        if found is not None and i == found:
            fill, edge, txt, lw = CELL_FOUND, CELL_FOUND_EDGE, CELL_TEXT, 2.6
            mark, mark_c = "✓", CELL_FOUND_EDGE
        elif probe is not None and i == probe:
            fill, edge, txt, lw = CELL_PROBE, CELL_PROBE_EDGE, CELL_TEXT, 2.6
            mark, mark_c = None, None
        elif in_cut(i):
            fill, edge, txt, lw = CELL_CUT, CELL_CUT_EDGE, CELL_DISCARDED_TXT, 1.5
            mark, mark_c = "✗", MISS_COLOR
        elif has_window and low <= i <= high:
            fill, edge, txt, lw = CELL_WINDOW, CELL_WINDOW_EDGE, CELL_TEXT, 1.8
            mark, mark_c = None, None
        else:
            fill, edge, txt, lw = CELL_DISCARDED, CELL_DISCARDED_EDGE, CELL_DISCARDED_TXT, 1.2
            mark, mark_c = None, None

        ax.add_patch(FancyBboxPatch(
            (i - _CW / 2, -_CH / 2), _CW, _CH,
            boxstyle="round,pad=0,rounding_size=0.10",
            facecolor=fill, edgecolor=edge, linewidth=lw, zorder=2,
            mutation_aspect=1.0))
        ax.text(i, 0, lab(v), ha="center", va="center", fontsize=value_fs,
                color=txt, fontweight="bold", zorder=3)
        if mark:
            ax.text(i + _CW / 2 - 0.08, _CH / 2 - 0.06, mark, ha="right", va="top",
                    fontsize=index_fs + 1.0, color=mark_c, fontweight="bold", zorder=4)

        if show_index:
            ax.text(i, -_CH / 2 - 0.22, str(i), ha="center", va="top",
                    fontsize=index_fs, color=MUTED_TXT, zorder=3)

    # покажчик ▼ index над поточною / знайденою коміркою (ЗМІЩЕНИЙ — не посередині)
    if show_pointers and found is not None:
        ax.text(found, _CH / 2 + 0.26, "▼", ha="center", va="center",
                fontsize=15, color=CELL_FOUND_EDGE, fontweight="bold", zorder=4)
        ax.text(found, _CH / 2 + 0.60, "index", ha="center", va="center",
                fontsize=9.5, color=CELL_FOUND_EDGE, fontweight="bold", zorder=4)
    elif show_pointers and probe is not None:
        ax.text(probe, _CH / 2 + 0.26, "▼", ha="center", va="center",
                fontsize=15, color=PINK, fontweight="bold", zorder=4)
        ax.text(probe, _CH / 2 + 0.60, "index", ha="center", va="center",
                fontsize=9.5, color=PINK, fontweight="bold", zorder=4)

    # дужка активного вікна [low..high] + покажчики low/high під рядом комірок
    yb = -_CH / 2 - 0.50
    if show_pointers and has_window and low <= high:
        ax.plot([low - _CW / 2 + 0.06, high + _CW / 2 - 0.06], [yb, yb],
                color=WINDOW, lw=2.0, zorder=3, solid_capstyle="round")
        for xb in (low - _CW / 2 + 0.06, high + _CW / 2 - 0.06):
            ax.plot([xb, xb], [yb - 0.07, yb + 0.07], color=WINDOW, lw=2.0, zorder=3)
        if low == high:
            ax.text(low, yb - 0.20, "low = high", ha="center", va="top",
                    fontsize=9.5, color=WINDOW, fontweight="bold", zorder=4)
        else:
            ax.text(low, yb - 0.20, "low", ha="center", va="top",
                    fontsize=9.5, color=WINDOW, fontweight="bold", zorder=4)
            ax.text(high, yb - 0.20, "high", ha="center", va="top",
                    fontsize=9.5, color=WINDOW, fontweight="bold", zorder=4)
    elif show_pointers and has_window and low > high:
        # порожнє вікно (low > high) — діапазону немає
        xm = (low + high) / 2.0
        ax.text(xm, yb - 0.04, t("вікно порожнє (low > high)"), ha="center", va="top",
                fontsize=10, color=MISS_COLOR, fontweight="bold", zorder=4)

    # бейдж «шукаємо: key» — угорі ліворуч
    if show_badge and target is not None:
        ax.text(-0.46, _CH / 2 + 1.02, t("шукаємо: {x}").format(x=format_value(target)),
                ha="left", va="center", fontsize=11.5, color=BADGE_TXT,
                fontweight="bold", zorder=5,
                bbox=dict(boxstyle="round,pad=0.34", facecolor=BADGE_FILL,
                          edgecolor=BADGE_EDGE, linewidth=1.4))

    ax.set_xlim(-0.7, n - 0.3)
    top = _CH / 2 + (1.42 if (show_badge and target is not None) else 0.92)
    bottom = yb - (0.50 if show_pointers else 0.0) - (0.28 if show_index else 0.0)
    ax.set_ylim(bottom, top)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ("top", "right", "left", "bottom"):
        ax.spines[spine].set_visible(False)


def draw_search_window(
    array: Sequence,
    *,
    target: object = None,
    low: Optional[int] = None,
    high: Optional[int] = None,
    probe: Optional[int] = None,
    found: Optional[int] = None,
    discard: Optional[str] = None,
    label: Optional[Label] = None,
    title: Optional[str] = None,
    figsize: Tuple[float, float] = (8.4, 2.9),
):
    """Сигнатурний кадр-ряд: відсортований масив із вікном ``[low..high]`` і пробою.

    Якщо ``low``/``high`` не задано — показує весь масив як активне вікно
    (нейтральний стан, ще до першої проби). Проба ``index`` тут **зміщена**, а не
    посередині — у цьому й відмінність від двійкового пошуку.

    :returns: об'єкт ``Figure``.
    """
    if low is None and high is None and found is None:
        low, high = 0, len(array) - 1
    fig, ax = plt.subplots(figsize=figsize)
    draw_window_cells(ax, array, target=target, low=low, high=high, probe=probe,
                      found=found, discard=discard, label=label)
    if title is None:
        title = t("Відсортований масив — усе вікно [low..high] активне")
    ax.set_title(title, fontsize=13)
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# Сигнатурний кадр: пряма-модель і проєкція ключа (індекс ↔ значення)
# ---------------------------------------------------------------------------
def _line_model_on_ax(
    ax,
    array: Sequence,
    *,
    low: int,
    high: int,
    key,
    pos: Optional[float] = None,
    index: Optional[int] = None,
    found: Optional[int] = None,
    show_legend: bool = False,
) -> None:
    """Малює пряму-модель і проєкцію ключа на осі ``ax`` (двовимірний графік).

    Точки ``(i, arr[i])``; пряма ``(low, arr[low]) → (high, arr[high])`` — лінійна
    модель даних; горизонталь ``y = key`` перетинає пряму в ``(pos, key)``; звідти
    опускаємо вертикаль на вісь X → оцінена позиція ``pos`` (проба ``index``).
    """
    n = len(array)
    xs = np.arange(n)
    ys = np.array(array, dtype=float)
    lo_val, hi_val = float(array[low]), float(array[high])

    # точки масиву: активні (у вікні) насичені, поза вікном — приглушені
    in_win = (xs >= low) & (xs <= high)
    ax.scatter(xs[~in_win], ys[~in_win], s=42, color=MODEL_POINT_MUTED,
               zorder=3, edgecolors="white", linewidths=0.8)
    ax.scatter(xs[in_win], ys[in_win], s=52, color=MODEL_POINT,
               zorder=3, edgecolors="white", linewidths=0.8,
               label=t("точки масиву"))

    # пряма-модель між кінцями вікна
    ax.plot([low, high], [lo_val, hi_val], color=MODEL_LINE, lw=2.2, zorder=2,
            label=t("пряма-модель"))
    ax.scatter([low, high], [lo_val, hi_val], s=46, color=MODEL_LINE, zorder=4,
               edgecolors="white", linewidths=0.8)

    # горизонталь y = key
    ax.axhline(key, color=MODEL_KEY, lw=1.6, ls="--", zorder=2,
               label=t("y = key"))

    if pos is not None:
        # точка перетину прямої з y = key і вертикальна проєкція на вісь X
        ymin = min(float(np.min(ys)), float(key))
        ax.plot([pos, pos], [ymin, key], color=MODEL_DROP, lw=1.6, ls=":", zorder=2)
        ax.scatter([pos], [key], s=60, color=MODEL_KEY, zorder=5, marker="o",
                   edgecolors="white", linewidths=1.0)
        ax.annotate(f"pos ≈ {pos:.2f}", xy=(pos, key),
                    xytext=(6, 10), textcoords="offset points",
                    fontsize=10, color=MODEL_DROP, fontweight="bold", zorder=6)

    # позначаємо пробу index (зміщену) або знайдений збіг
    mark = found if found is not None else index
    if mark is not None:
        mc = CELL_FOUND_EDGE if found is not None else PINK
        ax.scatter([mark], [float(array[mark])], s=150, facecolors="none",
                   edgecolors=mc, linewidths=2.4, zorder=6)
        ax.annotate(f"index = {mark}", xy=(mark, float(array[mark])),
                    xytext=(6, -16), textcoords="offset points",
                    fontsize=10, color=mc, fontweight="bold", zorder=6)

    ax.set_xlabel(t("індекс"), fontsize=10.5, color=HEADER_TXT)
    ax.set_ylabel(t("значення"), fontsize=10.5, color=HEADER_TXT)
    ax.grid(True, linestyle=":", alpha=0.45)
    ax.margins(x=0.06, y=0.12)
    if show_legend:
        ax.legend(loc="upper left", fontsize=9.0, frameon=True, framealpha=0.92)


def _line_data(event: Event):
    """Витягує (low, high, key, pos, index, found) із події probe/found журналу."""
    low, high = int(event["low"]), int(event["high"])
    key = event["target"]
    pos = event["pos"]
    index = None if event["index"] is None else int(event["index"])
    found = index if event["kind"] == "found" else None
    return low, high, key, pos, index, found


def draw_interpolation_line(
    event: Event,
    *,
    title: Optional[str] = None,
    show_legend: bool = True,
    figsize: Tuple[float, float] = (8.0, 4.6),
):
    """Сигнатурний кадр: пряма-модель ``(low,arr[low])→(high,arr[high])`` і проєкція ``y=key``.

    :param event: подія ``probe`` або ``found`` журналу
        :func:`interpolation_search.core.interpolation_search_steps`.
    :returns: об'єкт ``Figure``.
    """
    low, high, key, pos, index, found = _line_data(event)
    fig, ax = plt.subplots(figsize=figsize)
    _line_model_on_ax(ax, event["array"], low=low, high=high, key=key, pos=pos,
                      index=index, found=found, show_legend=show_legend)
    if title is None:
        title = t("Пряма-модель: проєктуємо ключ {x} на дані → проба index").format(
            x=format_value(key))
    ax.set_title(title, fontsize=13)
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# Текстові заголовки/підписи проби + формула
# ---------------------------------------------------------------------------
def step_title(event: Event) -> str:
    """Типовий заголовок кадру для події журналу."""
    kind = event["kind"]
    x = format_value(event["target"])
    if kind == "init":
        return t("Старт: вікно [0..{h}], шукаємо {x}").format(h=event["high"], x=x)
    if kind in ("probe", "found"):
        return t("Проба {k}: low={lo}, high={hi}, index={idx}").format(
            k=event["probes"], lo=event["low"], hi=event["high"], idx=event["index"])
    if kind == "guard_exit":
        return t("Ключ поза діапазоном: {x} ∉ [{lo}, {hi}]").format(
            x=x, lo=format_value(event["lo_val"]), hi=format_value(event["hi_val"]))
    if kind == "not_found":
        return t("Вікно порожнє: low={lo} > high={hi}").format(
            lo=event["low"], hi=event["high"])
    # final
    if int(event["result"]) >= 0:
        return t("Готово: знайдено на індексі {i}").format(i=event["result"])
    return t("Готово: елемента немає (-1)")


def step_caption(event: Event) -> str:
    """Підпис-вердикт під кадром (що сталося на цій пробі)."""
    kind = event["kind"]
    x = format_value(event["target"])
    if kind == "probe":
        v = format_value(event["value"])
        if event["compare"] == "lt":
            return t("arr[index] = {v} < {x} → ключ праворуч, зсуваємо low = index+1").format(v=v, x=x)
        return t("arr[index] = {v} > {x} → ключ ліворуч, зсуваємо high = index-1").format(v=v, x=x)
    if kind == "found":
        v = format_value(event["value"])
        return t("arr[index] = {v} = {x} → збіг! повертаємо {i}").format(
            v=v, x=x, i=event["index"])
    if kind == "guard_exit":
        if event["reason"] == "below":
            return t("{x} < arr[low] = {lo} → ключа немає в масиві, повертаємо -1").format(
                x=x, lo=format_value(event["lo_val"]))
        if event["reason"] == "above":
            return t("{x} > arr[high] = {hi} → ключа немає в масиві, повертаємо -1").format(
                x=x, hi=format_value(event["hi_val"]))
        return t("усі межі однакові (arr[low] = arr[high]) → ключа немає, повертаємо -1")
    if kind == "not_found":
        return t("діапазон порожній → {x} немає, повертаємо -1").format(x=x)
    return ""


def formula_text(event: Event, *, numeric: bool = True) -> str:
    """Рядок формули проби — символьний або з підставленими числами.

    Символьний:
        ``index = low + ⌊(key − arr[low]) / (arr[high] − arr[low]) · (high − low)⌋``
    Числовий (для події probe/found):
        ``index = {lo} + ⌊({x}−{lo_val}) / ({hi_val}−{lo_val}) · ({hi}−{lo})⌋ = {idx}``
    """
    if not numeric or event.get("frac") is None:
        return "index = low + ⌊(key − arr[low]) / (arr[high] − arr[low]) · (high − low)⌋"
    lo, hi = int(event["low"]), int(event["high"])
    lo_val, hi_val = format_value(event["lo_val"]), format_value(event["hi_val"])
    x = format_value(event["target"])
    idx = int(event["index"])
    return (f"index = {lo} + ⌊({x}−{lo_val}) / ({hi_val}−{lo_val}) · "
            f"({hi}−{lo})⌋ = {idx}")


def _counters(event: Event) -> str:
    return t("проб: {c}").format(c=event["probes"])


def _state_args(event: Event) -> dict:
    """Аргументи стану (low/high/probe/found/discard) із події журналу."""
    kind = event["kind"]
    if kind == "probe":
        discard = "left" if event["compare"] == "lt" else "right"
        return dict(low=int(event["low"]), high=int(event["high"]),
                    probe=int(event["index"]), found=None, discard=discard)
    if kind == "found":
        return dict(low=int(event["low"]), high=int(event["high"]),
                    probe=int(event["index"]), found=int(event["index"]), discard=None)
    if kind in ("guard_exit", "not_found"):
        return dict(low=int(event["low"]), high=int(event["high"]),
                    probe=None, found=None, discard=None)
    if kind == "final":
        r = int(event["result"])
        if r >= 0:
            return dict(low=r, high=r, probe=None, found=r, discard=None)
        n = len(event["array"])
        return dict(low=0, high=n - 1, probe=None, found=None, discard=None)
    # init
    return dict(low=int(event["low"]), high=int(event["high"]),
                probe=None, found=None, discard=None)


# ---------------------------------------------------------------------------
# Головний кадр проби: ряд комірок + формула + вердикт + лічильник проб
# ---------------------------------------------------------------------------
def draw_probe_step(
    event: Event,
    *,
    label: Optional[Label] = None,
    title: Optional[str] = None,
    show_formula: bool = True,
    figsize: Tuple[float, float] = (8.4, 3.8),
):
    """Головний кадр однієї проби: ряд комірок зі зміщеним index, формула, вердикт.

    :param event: подія журналу :func:`interpolation_search.core.interpolation_search_steps`.
    :returns: об'єкт ``Figure``.
    """
    fig, ax = plt.subplots(figsize=figsize)
    draw_window_cells(ax, event["array"], target=event["target"], label=label,
                      **_state_args(event))
    ax.set_title(step_title(event) if title is None else title, fontsize=13)

    # формула (числова) — над вердиктом, лише для проб/збігу
    if show_formula and event["kind"] in ("probe", "found") and event.get("frac") is not None:
        ax.text(0.5, 0.08, formula_text(event), transform=ax.transAxes, ha="center",
                va="top", fontsize=10.5, family="monospace", color=TEXT_FORMULA)

    caption = step_caption(event)
    if event["kind"] == "found" or (event["kind"] == "final" and int(event["result"]) >= 0):
        color = GREEN_TXT
    elif event["kind"] in ("guard_exit", "not_found") or (
            event["kind"] == "final" and int(event["result"]) < 0):
        color = MISS_COLOR
    else:
        color = TEXT_FORMULA
    if caption:
        ax.text(0.5, -0.02, caption, transform=ax.transAxes, ha="center", va="top",
                fontsize=11.0, color=color, fontweight="bold")
    ax.text(0.5, -0.14, _counters(event), transform=ax.transAxes, ha="center",
            va="top", fontsize=10, color=TEXT_FORMULA)
    fig.tight_layout(rect=(0, 0.10, 1, 1))
    return fig


# ---------------------------------------------------------------------------
# Комбінований кадр: пряма-модель (ліворуч) + ряд комірок (праворуч) — для анімацій
# ---------------------------------------------------------------------------
def draw_step_panel(
    event: Event,
    *,
    label: Optional[Label] = None,
    figsize: Tuple[float, float] = (11.6, 4.2),
):
    """Один крок двома панелями: пряма-модель + ряд комірок зі зміщеною пробою.

    Для подій ``probe``/``found`` ліворуч малюється пряма-модель із проєкцією
    ключа, праворуч — ряд комірок. Для решти подій (init/guard_exit/not_found/final)
    ліва панель показує поточне вікно без проєкції.

    :returns: об'єкт ``Figure``.
    """
    fig, (axl, axr) = plt.subplots(
        1, 2, figsize=figsize, gridspec_kw={"width_ratios": [1.0, 1.05]})

    arr = event["array"]
    st = _state_args(event)
    if event["kind"] in ("probe", "found"):
        low, high, key, pos, index, found = _line_data(event)
        _line_model_on_ax(axl, arr, low=low, high=high, key=key, pos=pos,
                          index=index, found=found, show_legend=False)
    else:
        low = st["low"]
        high = st["high"]
        if 0 <= low <= high < len(arr):
            _line_model_on_ax(axl, arr, low=low, high=high,
                              key=event["target"], pos=None,
                              index=None, found=st["found"], show_legend=False)
        else:
            axl.axis("off")
    axl.set_title(t("пряма-модель"), fontsize=11.5)

    draw_window_cells(axr, arr, target=event["target"], label=label,
                      value_fs=12.5, **st)
    axr.set_title(step_title(event), fontsize=11.5)

    caption = step_caption(event)
    if caption:
        if event["kind"] == "found":
            color = GREEN_TXT
        elif event["kind"] in ("guard_exit", "not_found"):
            color = MISS_COLOR
        else:
            color = TEXT_FORMULA
        fig.text(0.5, 0.045, caption, ha="center", va="bottom", fontsize=10.5,
                 color=color, fontweight="bold")
    fig.text(0.5, 0.005, _counters(event), ha="center", va="bottom", fontsize=9.5,
             color=TEXT_FORMULA)
    fig.subplots_adjust(left=0.07, right=0.98, top=0.9, bottom=0.13, wspace=0.18)
    return fig


# ---------------------------------------------------------------------------
# Зведена «драбинка»: усі проби одна під одною — вікно звужується несиметрично
# ---------------------------------------------------------------------------
def _mini_cell(ax, x, y, w, h, text, fill, edge, txt, lw, fs, mark=None,
               mark_color=None):
    ax.add_patch(FancyBboxPatch(
        (x - w / 2, y - h / 2), w, h,
        boxstyle="round,pad=0,rounding_size=0.08",
        facecolor=fill, edgecolor=edge, linewidth=lw, zorder=2))
    ax.text(x, y, text, ha="center", va="center", fontsize=fs, color=txt,
            fontweight="bold", zorder=3)
    if mark:
        ax.text(x + w / 2 - 0.07, y + h / 2 - 0.05, mark, ha="right", va="top",
                fontsize=fs - 2, color=mark_color, fontweight="bold", zorder=4)


def draw_search_evolution(
    events: List[Event],
    suptitle: Optional[str] = None,
    *,
    label: Optional[Label] = None,
    figsize: Optional[Tuple[float, float]] = None,
):
    """Зведена «драбинка»: рядок на кожну пробу, вікно звужується **несиметрично**.

    Кожен рядок — стан масиву на одній пробі: блакитні комірки = активне вікно,
    рожева = ``index`` (зміщена проба), приглушені = вже відкинуті частини, зелена
    (✓) = знайдена. Видно, що проба сидить **не посередині**, а там, куди її
    «спроєктував» ключ.

    :returns: об'єкт ``Figure``.
    """
    lab = _label(label)
    rows = [e for e in events if e["kind"] in ("probe", "found", "guard_exit", "not_found")]
    arr = events[0]["array"]
    n = len(arr)
    nrows = len(rows)
    last = events[-1]

    if figsize is None:
        figsize = (max(6.4, n * 0.92 + 3.2), nrows * 0.78 + 1.6)
    fig, ax = plt.subplots(figsize=figsize)
    w = h = 0.84

    # шапка зі стовпчиком індексів
    for j in range(n):
        ax.text(j, nrows + 0.05, str(j), ha="center", va="bottom",
                fontsize=9, color=MUTED_TXT)
    ax.text(-1.7, nrows + 0.05, t("індекс"), ha="right", va="bottom",
            fontsize=9, color=HEADER_TXT)

    for r, ev in enumerate(rows):
        y = nrows - 1 - r
        st = _state_args(ev)
        lo, hi, probe, fnd = st["low"], st["high"], st["probe"], st["found"]
        discard = st["discard"]
        cut = _cut_range(lo, hi, probe, discard) if probe is not None else None
        for j in range(n):
            if fnd is not None and j == fnd:
                fill, edge, txt, lw, mark, mc = (
                    CELL_FOUND, CELL_FOUND_EDGE, CELL_TEXT, 2.2, "✓", CELL_FOUND_EDGE)
            elif probe is not None and j == probe:
                fill, edge, txt, lw, mark, mc = (
                    CELL_PROBE, CELL_PROBE_EDGE, CELL_TEXT, 2.2, None, None)
            elif cut is not None and cut[0] <= j <= cut[1]:
                fill, edge, txt, lw, mark, mc = (
                    CELL_CUT, CELL_CUT_EDGE, CELL_DISCARDED_TXT, 1.2, "✗", MISS_COLOR)
            elif lo <= j <= hi:
                fill, edge, txt, lw, mark, mc = (
                    CELL_WINDOW, CELL_WINDOW_EDGE, CELL_TEXT, 1.6, None, None)
            else:
                fill, edge, txt, lw, mark, mc = (
                    CELL_DISCARDED, CELL_DISCARDED_EDGE, CELL_DISCARDED_TXT, 1.1, None, None)
            _mini_cell(ax, j, y, w, h, lab(arr[j]), fill, edge, txt, lw, 11,
                       mark=mark, mark_color=mc)

        # лівий підпис рядка
        if ev["kind"] == "found":
            left = t("збіг!")
            lc = GREEN_TXT
        elif ev["kind"] in ("guard_exit", "not_found"):
            left = t("-1")
            lc = MISS_COLOR
        else:
            left = t("проба {k}").format(k=ev["probes"])
            lc = PINK
        ax.text(-1.7, y, left, ha="right", va="center", fontsize=10,
                color=lc, fontweight="bold")

    ax.text((n - 1) / 2.0, -1.15,
            t("разом: {c} проб").format(c=last["probes"]),
            ha="center", va="top", fontsize=10.5, color=TEXT_FORMULA,
            fontweight="bold")

    if suptitle is None:
        suptitle = t("Вікно звужується несиметрично — проба сидить не посередині")
    ax.set_title(suptitle, fontsize=13)
    ax.set_xlim(-3.8, n - 0.3)
    ax.set_ylim(-1.6, nrows + 0.7)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ("top", "right", "left", "bottom"):
        ax.spines[spine].set_visible(False)
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# Таблиця проб: low / high / index / arr[index] / порівняння
# ---------------------------------------------------------------------------
def steps_table(events: List[Event], *, label: Optional[Label] = None) -> str:
    """Текстова таблиця проб ``low/high/index/arr[index]/порівняння``.

    Будується з журналу :func:`interpolation_search.core.interpolation_search_steps`,
    тож числа гарантовано збігаються з покроковими кадрами. Усі індекси —
    **абсолютні** (у вихідному масиві), тож останній ``index`` для знайденого і є
    відповіддю. Колонка «порівняння» показує результат ``arr[index] ? key``.
    """
    lab = _label(label)
    rows = [e for e in events if e["kind"] in ("probe", "found", "guard_exit", "not_found")]
    x = format_value(events[0]["target"])
    headers = [t("проба"), "low", "high", "index", "arr[index]", t("порівняння")]
    data: List[List[str]] = []
    k = 0
    for e in rows:
        if e["kind"] in ("guard_exit", "not_found"):
            data.append([str(k) if k else "—", str(e["low"]), str(e["high"]),
                         "—", "—", t("ключа немає → -1")])
        else:
            k += 1
            v = lab(e["value"])
            if e["compare"] == "lt":
                cmp = f"{v} < {x}"
            elif e["compare"] == "gt":
                cmp = f"{v} > {x}"
            else:
                cmp = f"{v} = {x} ✓"
            data.append([str(k), str(e["low"]), str(e["high"]), str(e["index"]),
                         v, cmp])

    widths = [len(h) for h in headers]
    for row in data:
        for c, cell in enumerate(row):
            widths[c] = max(widths[c], len(cell))

    def fmt(row: Sequence[str]) -> str:
        return " | ".join(cell.rjust(widths[c]) for c, cell in enumerate(row))

    sep = "-+-".join("-" * w for w in widths)
    lines = [fmt(headers), sep]
    lines.extend(fmt(row) for row in data)
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Порівняння проб: двійковий (середина) проти інтерполяційного (формула)
# ---------------------------------------------------------------------------
def _probe_order(events: List[Event]) -> List[int]:
    """Список індексів проб у порядку їх обчислення (для розмітки комірок)."""
    return [int(e["index"]) for e in events if e["kind"] in ("probe", "found")]


def _binary_probe_order(arr: Sequence, x) -> Tuple[List[int], int]:
    """Послідовність проб двійкового пошуку (індекси mid) і результат."""
    low, high = 0, len(arr) - 1
    order: List[int] = []
    result = -1
    while low <= high:
        mid = (low + high) // 2
        order.append(mid)
        if arr[mid] < x:
            low = mid + 1
        elif arr[mid] > x:
            high = mid - 1
        else:
            result = mid
            break
    return order, result


def _probe_row(ax, arr, order, result, y, *, label, title, color, num_above=True):
    """Один ряд комірок із пронумерованими пробами (порядок над/під коміркою).

    :param num_above: ``True`` — номери проб над коміркою (верхній ряд),
        ``False`` — під коміркою (нижній ряд); так номери двох рядів не злипаються
        у проміжку між ними.
    """
    lab = _label(label)
    n = len(arr)
    w = h = 0.84
    seen = {}
    for j, idx in enumerate(order, 1):
        seen.setdefault(idx, j)            # перший номер, коли пробу відвідали
    for j in range(n):
        if result >= 0 and j == result:
            fill, edge, txt, lw = CELL_FOUND, CELL_FOUND_EDGE, CELL_TEXT, 2.2
        elif j in seen:
            fill, edge, txt, lw = CELL_PROBE, CELL_PROBE_EDGE, CELL_TEXT, 2.0
        else:
            fill, edge, txt, lw = CELL_DISCARDED, CELL_DISCARDED_EDGE, CELL_DISCARDED_TXT, 1.1
        _mini_cell(ax, j, y, w, h, lab(arr[j]), fill, edge, txt, lw, 10.5)
        if j in seen:
            if num_above:
                ax.text(j, y + h / 2 + 0.16, str(seen[j]), ha="center", va="bottom",
                        fontsize=8.5, color=color, fontweight="bold")
            else:
                ax.text(j, y - h / 2 - 0.16, str(seen[j]), ha="center", va="top",
                        fontsize=8.5, color=color, fontweight="bold")
    ax.text(-1.3, y, title, ha="right", va="center", fontsize=10.5,
            color=color, fontweight="bold")


def draw_vs_binary(
    array: Sequence,
    target,
    *,
    label: Optional[Label] = None,
    title: Optional[str] = None,
    figsize: Optional[Tuple[float, float]] = None,
):
    """Порівняння проб на ОДНОМУ масиві: двійковий (середина) проти інтерполяційного.

    Два ряди тих самих комірок: угорі — проби **двійкового** пошуку (геометрична
    середина), унизу — проби **інтерполяційного** (формула). Номери над комірками
    показують порядок проб, бейджі праворуч — їх кількість. На рівномірних даних
    інтерполяційний робить **менше** проб, на скупчених — **більше** (деградація).

    :returns: об'єкт ``Figure``.
    """
    n = len(array)
    _, ev = interpolation_search_steps(array, target)
    interp_order = _probe_order(ev)
    interp_result = int(ev[-1]["result"])
    interp_probes = int(ev[-1]["probes"])
    bin_order, bin_result = _binary_probe_order(array, target)
    bin_probes = count_binary_probes(array, target)

    if figsize is None:
        figsize = (max(7.6, n * 0.78 + 3.4), 3.6)
    fig, ax = plt.subplots(figsize=figsize)

    _probe_row(ax, array, bin_order, bin_result, 1.3, label=label,
               title=t("двійковий\n(середина)"), color=CURVE_BINARY, num_above=True)
    _probe_row(ax, array, interp_order, interp_result, 0.0, label=label,
               title=t("інтерполяційний\n(формула)"), color=CURVE_INTERP, num_above=False)

    # бейджі кількості проб
    ax.text(n - 0.3, 1.3, t("{c} проб").format(c=bin_probes), ha="left", va="center",
            fontsize=11.5, color=CURVE_BINARY, fontweight="bold")
    ax.text(n - 0.3, 0.0, t("{c} проб").format(c=interp_probes), ha="left", va="center",
            fontsize=11.5, color=CURVE_INTERP, fontweight="bold")

    if title is None:
        title = t("Шукаємо {x}: проби двійкового проти інтерполяційного").format(
            x=format_value(target))
    ax.set_title(title, fontsize=13)
    ax.set_xlim(-3.4, n + 1.8)
    ax.set_ylim(-1.1, 2.2)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ("top", "right", "left", "bottom"):
        ax.spines[spine].set_visible(False)
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# Криві складності: n (лінійний) / log2 n (двійковий) / log2 log2 n (інтерполяційний)
# ---------------------------------------------------------------------------
def draw_complexity(
    n_max: int = 1_000_000,
    *,
    figsize: Tuple[float, float] = (8.6, 5.4),
):
    """Криві складності: ``n`` (лінійний) / ``log₂ n`` (двійковий) / ``log₂ log₂ n``.

    Логарифмічна вісь X (від ``4`` до ``n_max``). Видно ієрархію: лінійний росте
    як ``n``, двійковий — як ``log₂ n``, а інтерполяційний на рівномірних даних —
    як ``log₂ log₂ n``, тобто майже **плоска** лінія (часто 1–2 проби незалежно
    від розміру).

    :returns: об'єкт ``Figure``.
    """
    n = np.logspace(np.log2(4), np.log2(n_max), 200, base=2.0)
    linear = n
    binary = np.log2(n)
    interp = np.log2(np.log2(n))

    fig, ax = plt.subplots(figsize=figsize)
    ax.plot(n, linear, color=CURVE_LINEAR, lw=2.6, label=t("лінійний  O(n)"))
    ax.plot(n, binary, color=CURVE_BINARY, lw=2.6, label=t("двійковий  O(log n)"))
    ax.plot(n, interp, color=CURVE_INTERP, lw=2.8, label=t("інтерполяційний  O(log log n)"))

    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title(t("Кількість проб: лінійний vs двійковий vs інтерполяційний"), fontsize=13)
    ax.set_xlabel(t("кількість елементів (n)"), fontsize=11, color=HEADER_TXT)
    ax.set_ylabel(t("кількість проб (порядок)"), fontsize=11, color=HEADER_TXT)
    ax.legend(loc="upper left", fontsize=11, frameon=True, framealpha=0.92)
    ax.grid(True, which="both", linestyle=":", alpha=0.5)
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# Деградація: на скупчених даних інтерполяційний робить більше проб за двійковий
# ---------------------------------------------------------------------------
def draw_degradation(
    sizes: Sequence[int],
    *,
    figsize: Tuple[float, float] = (8.6, 5.0),
):
    """Антиприклад: на **скупчених** даних інтерполяційний деградує до ``O(n)``.

    Для кожного ``n`` із ``sizes`` будуємо скупчений масив ``[1, 2, …, n-1,
    HUGE]`` (один величезний «викид» наприкінці) і шукаємо найгірший випадок —
    передостанній елемент. Порівнюємо реальну кількість проб інтерполяційного й
    двійкового пошуку: інтерполяційний росте майже **лінійно**, двійковий лишається
    ``log₂ n``. Це чесний контр-приклад до переваги методу.

    :returns: об'єкт ``Figure``.
    """
    sizes = list(sizes)
    interp_probes, binary_probes = [], []
    for n in sizes:
        arr = list(range(1, n)) + [10 ** 9]      # скупчені 1..n-1 + один викид
        target = n - 1                            # передостанній елемент (найгірший для interp)
        interp_probes.append(count_probes(arr, target))
        binary_probes.append(count_binary_probes(arr, target))

    fig, ax = plt.subplots(figsize=figsize)
    ax.plot(sizes, interp_probes, color=CURVE_INTERP, lw=2.6, marker="o",
            label=t("інтерполяційний (скупчені дані)"))
    ax.plot(sizes, binary_probes, color=CURVE_BINARY, lw=2.6, marker="s",
            label=t("двійковий"))

    ax.set_title(t("Деградація: на скупчених даних інтерполяційний програє двійковому"),
                 fontsize=12.5)
    ax.set_xlabel(t("розмір масиву (n)"), fontsize=11, color=HEADER_TXT)
    ax.set_ylabel(t("кількість проб (реальна)"), fontsize=11, color=HEADER_TXT)
    ax.legend(loc="upper left", fontsize=11, frameon=True, framealpha=0.92)
    ax.grid(True, linestyle=":", alpha=0.5)
    ax.margins(x=0.03)
    ax.set_ylim(bottom=0)
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# Інтуїція: як людина шукає у словнику (для слова на «Я» одразу гортаємо в кінець)
# ---------------------------------------------------------------------------
def draw_intuition(
    *,
    figsize: Tuple[float, float] = (8.6, 4.6),
):
    """Ілюстрація для розділу «Інтуїція»: пошук у словнику як інтерполяція.

    Уявімо словник на 1000 сторінок із приблизно рівномірним розподілом літер.
    Шукаючи слово на «Я» (кінець абетки), людина не розкриває книгу **посередині**,
    а одразу гортає **ближче до кінця** — інтуїтивно проєктує «значення» (літеру) на
    «позицію» (сторінку). Це і є інтерполяція: пряма-модель ``позиція ↔ літера`` і
    проєкція ключа на неї.

    :returns: об'єкт ``Figure``.
    """
    # абетка як «дані»: рівномірно розподілені позиції 0..N-1 ↔ номер літери
    letters = list("АБВГДЕЄЖЗИКЛМНОПРСТУФХЦЧШЩЮЯ")
    n = len(letters)
    pages = 1000
    # масив: позиція сторінки для кожної літери (рівномірно)
    arr = [round(i * (pages - 1) / (n - 1)) for i in range(n)]
    key_letter = "Я"
    key_idx = letters.index(key_letter)
    key_val = arr[key_idx]

    low, high = 0, n - 1
    frac = (key_val - arr[low]) / (arr[high] - arr[low])
    pos = low + frac * (high - low)

    fig, ax = plt.subplots(figsize=figsize)
    xs = np.arange(n)
    ys = np.array(arr, dtype=float)
    ax.scatter(xs, ys, s=46, color=MODEL_POINT, zorder=3,
               edgecolors="white", linewidths=0.8)
    ax.plot([low, high], [arr[low], arr[high]], color=MODEL_LINE, lw=2.2, zorder=2,
            label=t("пряма-модель «позиція ↔ літера»"))
    ax.axhline(key_val, color=MODEL_KEY, lw=1.6, ls="--", zorder=2,
               label=t("сторінка літери «{L}»").format(L=key_letter))
    ax.plot([pos, pos], [0, key_val], color=MODEL_DROP, lw=1.6, ls=":", zorder=2)
    ax.scatter([pos], [key_val], s=70, color=MODEL_KEY, zorder=5,
               edgecolors="white", linewidths=1.0)
    ax.annotate(t("одразу гортаємо\nближче до кінця"), xy=(pos, key_val),
                xytext=(-150, -40), textcoords="offset points", fontsize=10.5,
                color=MODEL_DROP, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=MODEL_DROP, lw=1.6))

    ax.set_xticks(xs)
    ax.set_xticklabels(letters, fontsize=8.5)
    ax.set_xlabel(t("літера (ключ)"), fontsize=10.5, color=HEADER_TXT)
    ax.set_ylabel(t("сторінка"), fontsize=10.5, color=HEADER_TXT)
    ax.set_title(t("Інтуїція: шукаємо слово на «Я» — гортаємо одразу в кінець"), fontsize=12.5)
    ax.legend(loc="upper left", fontsize=9.5, frameon=True, framealpha=0.92)
    ax.grid(True, linestyle=":", alpha=0.4)
    ax.margins(y=0.1)
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# Текстовий підсумок проби + кадр
# ---------------------------------------------------------------------------
def step_summary(event: Event, *, label: Optional[Label] = None) -> str:
    """Повертає текстовий підсумок однієї події журналу (що сталося і чому)."""
    title = step_title(event)
    caption = step_caption(event)
    if caption:
        return f"{title}: {caption}"
    return title


def show_step(
    event: Event,
    *,
    label: Optional[Label] = None,
    save_path: Optional[str] = None,
):
    """Друкує текстовий підсумок події та малює головний кадр проби.

    :param save_path: якщо задано — зберігає кадр у файл.
    :returns: об'єкт ``Figure``.
    """
    print(step_summary(event, label=label))
    fig = draw_probe_step(event, label=label)
    if save_path:
        fig.savefig(save_path, bbox_inches="tight", dpi=FIGURE_DPI)
    return fig


def print_result(events: List[Event], *, label: Optional[Label] = None) -> None:
    """Друкує підсумок: масив, шукане значення та результат (формат для консолі)."""
    first, last = events[0], events[-1]
    print(t("Масив:   {arr}").format(arr=array_str(first["array"], label=label)))
    print(t("Шукаємо: {x}").format(x=format_value(first["target"])))
    print(t("Результат: індекс {r}   ·   проб: {c}").format(
        r=last["result"], c=last["probes"]))
