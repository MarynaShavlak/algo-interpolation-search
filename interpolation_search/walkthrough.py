# -*- coding: utf-8 -*-
"""Покрокова візуалізація «код ↔ дані» для інтерполяційного пошуку.

Кожен крок — це рядок із трьох панелей: **ліворуч фрагмент коду з підсвіченими
активними рядками**, **посередині міні-схема прямої-моделі** з проєкцією ключа, а
**праворуч ряд комірок** зі зміщеною пробою ``index`` у цей момент. Колір рядка
коду кодує, що відбувається: 🟡 рядок виконується зараз (цикл / обчислення
``index`` формулою / перевірка), 🟦 спрацювала гілка зсуву межі (``low = index + 1``
/ ``high = index - 1``), 🟢 гілка «знайдено» (``arr[index] == x`` → ``return index``),
🔴 вихід (вікно порожнє або ключ поза діапазоном) → ``return -1``.

Три незалежні блоки + композитор:

* **журнал** (:func:`build_steps`) — переганяє журнал подій
  :func:`interpolation_search.core.interpolation_search_steps` у список **незмінних
  знімків** із мапою підсвічування й готовими аргументами панелей; знає алгоритм,
  нічого не малює;
* **кодова панель** (:func:`draw_code_panel`) — малює :data:`CODE` і підсвічує
  рядки за мапою ``{індекс: колір}`` зі знімка; нічого не знає про алгоритм;
* **панелі даних** — повторно використовуємо
  :func:`interpolation_search.visualization.draw_window_cells` (комірки) та
  :func:`interpolation_search.visualization._line_model_on_ax` (пряма-модель);
* **композитор** (:func:`render_code_step`, :func:`draw_code_walkthrough_grid`) —
  складає панелі в одну фігуру / у високу сітку.

Кожна проба дає **два знімки**: «обчислюємо ``index`` формулою, порівнюємо
``arr[index]`` з ``x``?» (інтрига) та «гілка спрацювала» (зсуваємо межу / знайдено).
Статична сітка показує лише розв'язки (:func:`pick_illustrative`), повна
анімація — обидва.

Двомовність: увесь видимий текст через :func:`interpolation_search.i18n.t`;
кольори — зі :mod:`interpolation_search.style`. Сам код (:data:`CODE`) —
мовно-нейтральний.
"""

from __future__ import annotations

from typing import Callable, Dict, List, Optional, Sequence

import matplotlib.pyplot as plt
from matplotlib.patches import Patch

from .core import interpolation_search_steps
from .i18n import t
from .style import (
    GREEN_TXT,
    HL_ACTIVE,
    HL_ADJUST,
    HL_FOUND,
    HL_MISS,
    MISS_COLOR,
    TEXT_DARK,
    TEXT_FORMULA,
    WINDOW,
)
from .visualization import _line_data, _line_model_on_ax, draw_window_cells, format_value

__all__ = [
    "CODE",
    "build_steps",
    "pick_illustrative",
    "draw_code_panel",
    "render_code_step",
    "draw_code_walkthrough_grid",
    "code_legend_handles",
]

Label = Callable[[object], str]

# ---------------------------------------------------------------------------
# «Код як дані»: один елемент списку = один рядок коду. Індекси СТАБІЛЬНІ — саме
# на них посилається мапа підсвічування `hl`. Дослівно повторює базову
# реалізацію `core.interpolation_search` (як у конспекті).
# ---------------------------------------------------------------------------
CODE: List[str] = [
    "def interpolation_search(arr, x):",                              # 0
    "    low = 0",                                                    # 1
    "    high = len(arr) - 1",                                        # 2
    "    while low <= high and x >= arr[low] and x <= arr[high]:",    # 3  ← вікно + охоронець діапазону
    "        index = low + int(((float(high - low)",                  # 4  ← проба ФОРМУЛОЮ
    "                / (arr[high] - arr[low])) * (x - arr[low])))",   # 5  ← (продовження формули)
    "        if arr[index] == x:",                                    # 6  ← збіг?
    "            return index",                                       # 7  ← знайдено → повертаємо index
    "        if arr[index] < x:",                                     # 8  ← ключ праворуч?
    "            low = index + 1",                                    # 9  ← зсуваємо нижню межу
    "        else:",                                                  # 10 ← ключ ліворуч
    "            high = index - 1",                                   # 11 ← зсуваємо верхню межу
    "    return -1",                                                  # 12 ← вихід → -1
]

# Семантичні набори рядків для `hl` (значення — кольори зі style.py):
_HL_INIT = {0: HL_ACTIVE, 1: HL_ACTIVE, 2: HL_ACTIVE}        # def + ініціалізація low/high
_HL_TEST = {3: HL_ACTIVE, 4: HL_ACTIVE, 5: HL_ACTIVE, 6: HL_ACTIVE}  # while + формула + перша перевірка
_HL_FOUND = {6: HL_ACTIVE, 7: HL_FOUND}                      # if arr[index]==x → return index
_HL_RIGHT = {8: HL_ACTIVE, 9: HL_ADJUST}                     # arr[index] < x → low = index+1
_HL_LEFT = {10: HL_ACTIVE, 11: HL_ADJUST}                    # else → high = index-1
_HL_EXIT = {3: HL_ACTIVE, 12: HL_MISS}                       # охоронець не пройшов → return -1
_HL_FINAL_FOUND = {7: HL_FOUND}                              # підсумок: знайдено
_HL_FINAL_MISS = {12: HL_MISS}                               # підсумок: не знайдено


# ---------------------------------------------------------------------------
# Блок 1 — журнал кроків (знімки НЕЗМІННІ: складаємо з копій подій core)
# ---------------------------------------------------------------------------
def build_steps(
    array: Sequence,
    target: object,
    *,
    label: Optional[Label] = None,
) -> List[Dict]:
    """Журнал знімків «код ↔ дані» для покрокових панелей.

    Кожна проба розгортається у два знімки: ``test`` (обчислили ``index`` формулою,
    порівнюємо ``arr[index]`` з ``x``) і ``right``/``left``/``found`` (гілка
    спрацювала). На початку — ``init``, наприкінці — ``final``; якщо вихід стався
    за охоронцем діапазону чи з порожнім вікном — ``exit``. Кожен знімок містить
    готові аргументи для :func:`visualization.draw_window_cells` (``array_args``),
    а також **сиру подію** журналу під ключем ``event`` — щоб і картинка
    (комірки + пряма-модель), і текстове пояснення йшли з одного списку.
    """
    _, events = interpolation_search_steps(array, target)
    init = events[0]
    arr = init["array"]
    n = len(arr)
    x = format_value(target)

    def win(low, high, probe, found, discard) -> dict:
        return dict(array=arr, target=target, low=low, high=high, probe=probe,
                    found=found, discard=discard)

    steps: List[Dict] = [{
        "kind": "init",
        "event": init,
        "hl": dict(_HL_INIT),
        "title": t("Старт: вікно [0..{h}]").format(h=n - 1),
        "caption": t("low = 0, high = {h} — усе вікно активне").format(h=n - 1),
        "array_args": win(0, n - 1, None, None, None),
    }]

    for event in events[1:]:
        kind = event["kind"]
        if kind in ("probe", "found"):
            lo, hi, idx = int(event["low"]), int(event["high"]), int(event["index"])
            v = format_value(event["value"])
            title = t("Проба {k}: low={lo}, high={hi}, index={idx}").format(
                k=event["probes"], lo=lo, hi=hi, idx=idx)
            lo_val, hi_val = format_value(event["lo_val"]), format_value(event["hi_val"])
            # 1) test: обчислили index формулою, порівнюємо
            steps.append({
                "kind": "test",
                "event": event,
                "hl": dict(_HL_TEST),
                "title": title,
                "caption": (f"index = {lo} + ⌊({x}−{lo_val})/({hi_val}−{lo_val})·"
                            f"({hi}−{lo})⌋ = {idx};  arr[{idx}] = {v} ? {x}"),
                "array_args": win(lo, hi, idx, None, None),
            })
            # 2) гілка спрацювала
            if kind == "found":
                steps.append({
                    "kind": "found",
                    "event": event,
                    "hl": dict(_HL_FOUND),
                    "title": title,
                    "caption": t("arr[index] = {v} = {x} → знайдено, повертаємо {m}").format(
                        v=v, x=x, m=idx),
                    "array_args": win(lo, hi, idx, idx, None),
                })
            elif event["compare"] == "lt":
                steps.append({
                    "kind": "right",
                    "event": event,
                    "hl": dict(_HL_RIGHT),
                    "title": title,
                    "caption": t("arr[index] = {v} < {x} → low = index+1 = {nlow} (відкидаємо ліву частину)").format(
                        v=v, x=x, nlow=idx + 1),
                    "array_args": win(lo, hi, idx, None, "left"),
                })
            else:
                steps.append({
                    "kind": "left",
                    "event": event,
                    "hl": dict(_HL_LEFT),
                    "title": title,
                    "caption": t("arr[index] = {v} > {x} → high = index-1 = {nhigh} (відкидаємо праву частину)").format(
                        v=v, x=x, nhigh=idx - 1),
                    "array_args": win(lo, hi, idx, None, "right"),
                })
        elif kind in ("guard_exit", "not_found"):
            if kind == "guard_exit" and event["reason"] == "below":
                cap = t("{x} < arr[low] = {lo} → ключа немає, повертаємо -1").format(
                    x=x, lo=format_value(event["lo_val"]))
                title = t("Ключ поза діапазоном: {x} < arr[low]").format(x=x)
            elif kind == "guard_exit" and event["reason"] == "above":
                cap = t("{x} > arr[high] = {hi} → ключа немає, повертаємо -1").format(
                    x=x, hi=format_value(event["hi_val"]))
                title = t("Ключ поза діапазоном: {x} > arr[high]").format(x=x)
            elif kind == "guard_exit":
                cap = t("усі межі однакові → ключа немає, повертаємо -1")
                title = t("Вироджений діапазон: arr[low] = arr[high]")
            else:
                cap = t("діапазон порожній → повертаємо -1")
                title = t("Вікно порожнє: low={lo} > high={hi}").format(
                    lo=event["low"], hi=event["high"])
            steps.append({
                "kind": "exit",
                "event": event,
                "hl": dict(_HL_EXIT),
                "title": title,
                "caption": cap,
                "array_args": win(int(event["low"]), int(event["high"]), None, None, None),
            })

    last = events[-1]
    r = int(last["result"])
    if r >= 0:
        steps.append({
            "kind": "final",
            "event": last,
            "hl": dict(_HL_FINAL_FOUND),
            "title": t("Готово"),
            "caption": t("знайдено {x} на індексі {i} за {c} проб").format(
                x=x, i=r, c=last["probes"]),
            "array_args": win(r, r, None, r, None),
        })
    else:
        steps.append({
            "kind": "final",
            "event": last,
            "hl": dict(_HL_FINAL_MISS),
            "title": t("Готово"),
            "caption": t("{x} немає в масиві: -1 за {c} проб").format(
                x=x, c=last["probes"]),
            "array_args": win(0, n - 1, None, None, None),
        })
    return steps


def pick_illustrative(steps: List[Dict]) -> List[Dict]:
    """Зріз журналу для СТАТИЧНОЇ сітки: лише розв'язки, без кадрів «перевірка».

    Кадри ``test`` («інтрига» перед розв'язком) важливі в анімації, але в
    статичній сітці вони подвоювали б кожен рядок. Лишаємо ``init``, усі
    ``right``/``left``/``found``, ``exit`` та ``final`` — видно і відкинуті
    частини, і збіг.
    """
    return [s for s in steps if s["kind"] != "test"]


# ---------------------------------------------------------------------------
# Блок 2 — кодова панель (ліворуч)
# ---------------------------------------------------------------------------
def draw_code_panel(ax, highlights: Dict[int, str], code: Sequence[str] = CODE,
                    *, fontsize: float = 9.0) -> None:
    """Малює ``code`` на осі ``ax`` і підсвічує рядки за мапою ``highlights``.

    :param highlights: ``{індекс_рядка: колір_заливки}`` зі знімка журналу.
    Рендер **чистий**: та сама мапа → та сама картинка, без знання про алгоритм.
    """
    from matplotlib.patches import Rectangle

    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    nlines = len(code)
    line_h = 1.0 / nlines
    for i, line in enumerate(code):
        y = 1.0 - (i + 0.5) * line_h
        if i in highlights:
            ax.add_patch(Rectangle((0, y - line_h * 0.46), 1, line_h * 0.92,
                                   facecolor=highlights[i], edgecolor="none", zorder=0))
        ax.text(0.02, y, line, family="monospace", fontsize=fontsize,
                va="center", ha="left", color=TEXT_DARK, zorder=2)


def code_legend_handles() -> List[Patch]:
    """Хендли легенди підсвічування коду (для ``fig.legend``)."""
    return [
        Patch(facecolor=HL_ACTIVE, edgecolor="none", label=t("активний рядок")),
        Patch(facecolor=HL_ADJUST, edgecolor="none", label=t("зсуваємо межу")),
        Patch(facecolor=HL_FOUND, edgecolor="none", label=t("збіг → return index")),
        Patch(facecolor=HL_MISS, edgecolor="none", label=t("вихід → return -1")),
    ]


def _caption_color(kind: str) -> str:
    """Колір підпису-вердикту за типом кроку."""
    if kind == "found":
        return GREEN_TXT
    if kind == "exit":
        return MISS_COLOR
    if kind in ("right", "left"):
        return WINDOW
    return TEXT_FORMULA


def _final_kind(step: Dict) -> str:
    """Тип кроку для вибору кольору вердикту (final розрізняємо за found)."""
    kind = step["kind"]
    if kind == "final":
        return "found" if step["array_args"].get("found") is not None else "exit"
    return kind


def _draw_line_panel(ax, step: Dict) -> None:
    """Малює міні-схему прямої-моделі для кроку (з проєкцією на test/found)."""
    event = step["event"]
    arr = event["array"]
    args = step["array_args"]
    lo, hi = args["low"], args["high"]
    if step["kind"] in ("test", "found", "right", "left"):
        _, _, key, pos, index, found = _line_data(event)
        # на right/left пробу вже відомо, але проєкцію лишаємо як на test
        _line_model_on_ax(ax, arr, low=lo, high=hi, key=key, pos=pos,
                          index=index, found=(index if step["kind"] == "found" else None),
                          show_legend=False)
    elif 0 <= lo <= hi < len(arr):
        _line_model_on_ax(ax, arr, low=lo, high=hi, key=event["target"], pos=None,
                          index=None, found=args.get("found"), show_legend=False)
    else:
        ax.axis("off")


# ---------------------------------------------------------------------------
# Композитор — одна фігура на крок (анімація) + повна сітка (статика)
# ---------------------------------------------------------------------------
def render_code_step(
    step: Dict,
    *,
    label: Optional[Label] = None,
    figsize=(15.0, 4.2),
    code: Sequence[str] = CODE,
):
    """Один крок → одна фігура ``[код | пряма-модель | комірки]`` (кадр для анімації).

    :returns: об'єкт ``Figure``.
    """
    fig, (axc, axl, axa) = plt.subplots(
        1, 3, figsize=figsize, gridspec_kw={"width_ratios": [1.35, 1.0, 1.1]})
    draw_code_panel(axc, step["hl"], code)
    _draw_line_panel(axl, step)
    axl.set_title(t("пряма-модель"), fontsize=10.5)
    draw_window_cells(axa, label=label, value_fs=12.0, **step["array_args"])
    axa.set_title(step["title"], fontsize=11.0)
    color = _caption_color(_final_kind(step))
    if step.get("caption"):
        fig.text(0.5, 0.015, step["caption"], ha="center", va="bottom",
                 fontsize=9.5, family="monospace", color=color)
    fig.subplots_adjust(left=0.015, right=0.99, top=0.9, bottom=0.2, wspace=0.18)
    return fig


def draw_code_walkthrough_grid(
    steps: List[Dict],
    suptitle: str,
    *,
    label: Optional[Label] = None,
    code: Sequence[str] = CODE,
    row_h: float = 3.3,
    width: float = 15.0,
    legend: bool = True,
):
    """Усі ``steps`` в ОДНІЙ високій сітці: рядок = ``[код | пряма-модель | комірки]``.

    :param steps: журнал (повний або зріз :func:`pick_illustrative`).
    :returns: об'єкт ``Figure``.
    """
    nrow = len(steps)
    fig, axes = plt.subplots(nrow, 3, figsize=(width, row_h * nrow),
                             gridspec_kw={"width_ratios": [1.35, 1.0, 1.1]})
    if nrow == 1:
        axes = [axes]
    for r, step in enumerate(steps):
        axc, axl, axa = axes[r]
        draw_code_panel(axc, step["hl"], code)
        _draw_line_panel(axl, step)
        axl.set_title(t("пряма-модель"), fontsize=10.0)
        draw_window_cells(axa, label=label, value_fs=11.5, show_badge=False,
                          **step["array_args"])
        axa.set_title(step["title"], fontsize=10.5)
        if step.get("caption"):
            axa.text(0.5, -0.16, step["caption"], transform=axa.transAxes,
                     ha="center", va="top", fontsize=8.5, family="monospace",
                     color=_caption_color(_final_kind(step)), clip_on=False)

    fig.suptitle(suptitle, fontsize=14, fontweight="bold")
    if legend:
        fig.legend(handles=code_legend_handles(), loc="lower center", ncol=4,
                   frameon=False, fontsize=9.5, bbox_to_anchor=(0.5, 0.004))
    bottom = 0.03 if legend else 0.01
    fig.tight_layout(rect=(0, bottom, 1, 0.985), h_pad=3.4)
    return fig
