"""Приклад 6 — ПОВНЕ покрокове трасування демо 2 (шукаємо 25).

На відміну від прикладу 05 (де панелі «код ↔ дані» зведено в одну сітку), тут
кожен кадр зберігається **окремим зображенням** і супроводжується детальним
текстовим поясненням (low/high, значення на межах, частка інтерполяції, обчислений
index, порівняння, рух межі / знаходження, лічильник проб). Для демо 2 це рівно
**6 кадрів**: старт (1) + по два кадри на пробу (обчислення index формулою та
зсув межі / знаходження) для двох проб + результат (1).

Окрім картинок, приклад САМ генерує markdown-фрагмент усіх кадрів і вставляє
його в README між маркерами ``<!-- WALKTHROUGH:START -->`` і
``<!-- WALKTHROUGH:END -->`` (для ``uk`` — у ``README.md``, для ``en`` — у
``README.en.md``). Усі числа беруться з журналу подій
:func:`interpolation_search.core.interpolation_search_steps` — **єдиного джерела
правди**; повторний запуск дає байтово той самий результат.

Запуск:  ``python examples/06_full_walkthrough.py``      (uk → docs/images/walkthrough/)
         ``python examples/06_full_walkthrough.py en``   (en → docs/images/en/walkthrough/)
"""

# _common ПЕРШИМ: налаштовує Agg, sys.path і мову до імпорту matplotlib.pyplot
from _common import IMG_DIR, LANG, print_saved_location, save_figure

import os

import matplotlib.pyplot as plt  # noqa: E402

from _searches import DEMO2  # noqa: E402

from interpolation_search.core import interpolation_search_steps  # noqa: E402
from interpolation_search.visualization import array_str, configure_style, format_value  # noqa: E402
from interpolation_search.walkthrough import build_steps, render_code_step  # noqa: E402

EXAMPLE = DEMO2
_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
_SUBDIR = "walkthrough"
# Префікс шляху до зображень у README (залежить від мови).
_IMG_PREFIX = ("docs/images/en/" if LANG == "en" else "docs/images/") + _SUBDIR + "/"
_README = "README.en.md" if LANG == "en" else "README.md"
_START, _END = "<!-- WALKTHROUGH:START -->", "<!-- WALKTHROUGH:END -->"

# Текстові шаблони пояснень — окремо для кожної мови (обидва переклади тут, тож
# блок повністю самодостатній і байтово-стабільний). Підписи зображень (alt)
# беруться з title знімка, який build_steps уже переклав поточною мовою.
_TEXT = {
    "uk": {
        "step": "Крок",
        "generating": "Генерую повне покрокове трасування «код ↔ дані»…",
        "saved": "  збережено {n} кадрів у {sub}",
        "readme": "  README-блок ({doc}) оновлено між маркерами WALKTHROUGH.",
        "init": (
            "Початкове вікно охоплює весь масив `{arr}`: `low = 0`, `high = {hi}`. "
            "Шукаємо `{x}`. Усі комірки активні (блакитні), число під коміркою — "
            "індекс. Праворуч — пряма-модель `(low, arr[low]) → (high, arr[high])`. "
            "У коді підсвічено ініціалізацію `low`/`high`."
        ),
        "test": (
            "Проба {k}. Вікно `[low={lo}, high={hi}]`, значення на межах "
            "`arr[{lo}]={lo_val}`, `arr[{hi}]={hi_val}`. Частка інтерполяції "
            "`({x}−{lo_val})/({hi_val}−{lo_val}) ≈ {frac}`, тож "
            "`index = {lo} + ⌊{frac}·({hi}−{lo})⌋ = {m}`. Проба `arr[{m}] = {v}` "
            "(рожева, **зміщена** — не посередині). Порівнюємо `{v}` з `x = {x}`."
        ),
        "right": (
            "`arr[{m}] = {v} < {x}`: ключ більший, отже він **праворуч**. Зсуваємо "
            "нижню межу `low = index + 1 = {nlow}` (відкидаємо ліву частину — "
            "червоні комірки з ✗). Проб: {k}."
        ),
        "left": (
            "`arr[{m}] = {v} > {x}`: ключ менший, отже він **ліворуч**. Зсуваємо "
            "верхню межу `high = index - 1 = {nhigh}` (відкидаємо праву частину — "
            "червоні комірки з ✗). Проб: {k}."
        ),
        "found": (
            "`arr[{m}] = {v} = {x}`: збіг! Комірка зелена, повертаємо індекс `{m}`. "
            "Підсвічено гілку `if arr[index] == x: return index`. Усього проб: {k}."
        ),
        "exit": (
            "Вихід із циклу: {why} Перевіряти більше нема де — повертаємо `-1`. "
            "Підсвічено `return -1`."
        ),
        "exit_below": "ключ `{x}` менший за `arr[low] = {lo_val}` (вийшов за охоронець діапазону).",
        "exit_above": "ключ `{x}` більший за `arr[high] = {hi_val}` (вийшов за охоронець діапазону).",
        "exit_degenerate": "усі межі однакові (`arr[low] = arr[high]`), а ключа серед них немає.",
        "exit_empty": "вікно спорожніло (`low > high`).",
        "final_found": (
            "Результат: `{x}` знайдено на індексі `{i}` за {k} проби. "
            "Підсвічено `return index`."
        ),
        "final_miss": (
            "Результат: `{x}` у масиві немає — повертаємо `-1` за {k} проби. "
            "Підсвічено `return -1`."
        ),
    },
    "en": {
        "step": "Step",
        "generating": "Generating the full step-by-step code ↔ data trace…",
        "saved": "  saved {n} frames to {sub}",
        "readme": "  README block ({doc}) updated between the WALKTHROUGH markers.",
        "init": (
            "The initial window spans the whole array `{arr}`: `low = 0`, "
            "`high = {hi}`. We search for `{x}`. All cells are active (blue); the "
            "number below a cell is its index. On the right is the straight-line "
            "model `(low, arr[low]) → (high, arr[high])`. In the code, the "
            "`low`/`high` initialization is highlighted."
        ),
        "test": (
            "Probe {k}. Window `[low={lo}, high={hi}]`, boundary values "
            "`arr[{lo}]={lo_val}`, `arr[{hi}]={hi_val}`. The interpolation fraction "
            "is `({x}−{lo_val})/({hi_val}−{lo_val}) ≈ {frac}`, so "
            "`index = {lo} + ⌊{frac}·({hi}−{lo})⌋ = {m}`. The probe `arr[{m}] = {v}` "
            "(pink, **shifted** — not in the middle). We compare `{v}` with `x = {x}`."
        ),
        "right": (
            "`arr[{m}] = {v} < {x}`: the key is larger, so it is on the **right**. "
            "We move the lower bound `low = index + 1 = {nlow}` (drop the left part — "
            "red cells with ✗). Probes: {k}."
        ),
        "left": (
            "`arr[{m}] = {v} > {x}`: the key is smaller, so it is on the **left**. "
            "We move the upper bound `high = index - 1 = {nhigh}` (drop the right "
            "part — red cells with ✗). Probes: {k}."
        ),
        "found": (
            "`arr[{m}] = {v} = {x}`: a match! The cell turns green, we return index "
            "`{m}`. The `if arr[index] == x: return index` branch is highlighted. "
            "Total probes: {k}."
        ),
        "exit": (
            "The loop exits: {why} There is nowhere left to look — we return `-1`. "
            "`return -1` is highlighted."
        ),
        "exit_below": "the key `{x}` is smaller than `arr[low] = {lo_val}` (fell outside the range guard).",
        "exit_above": "the key `{x}` is larger than `arr[high] = {hi_val}` (fell outside the range guard).",
        "exit_degenerate": "all boundaries are equal (`arr[low] = arr[high]`) and the key is not among them.",
        "exit_empty": "the window became empty (`low > high`).",
        "final_found": (
            "Result: `{x}` is found at index `{i}` in {k} probes. `return index` is "
            "highlighted."
        ),
        "final_miss": (
            "Result: `{x}` is not in the array — we return `-1` in {k} probes. "
            "`return -1` is highlighted."
        ),
    },
}
T = _TEXT[LANG]


def explain(step: dict) -> str:
    """Текстове пояснення кадру — усі числа з події журналу (`step['event']`)."""
    kind, ev = step["kind"], step["event"]
    x = format_value(ev["target"])
    if kind == "init":
        return T["init"].format(arr=array_str(ev["array"]), hi=ev["high"], x=x)
    if kind == "test":
        return T["test"].format(
            k=ev["probes"], lo=ev["low"], hi=ev["high"],
            lo_val=format_value(ev["lo_val"]), hi_val=format_value(ev["hi_val"]),
            frac=f"{ev['frac']:.2f}", m=ev["index"], v=format_value(ev["value"]), x=x)
    if kind == "right":
        return T["right"].format(m=ev["index"], v=format_value(ev["value"]), x=x,
                                 nlow=int(ev["index"]) + 1, k=ev["probes"])
    if kind == "left":
        return T["left"].format(m=ev["index"], v=format_value(ev["value"]), x=x,
                                nhigh=int(ev["index"]) - 1, k=ev["probes"])
    if kind == "found":
        return T["found"].format(m=ev["index"], v=format_value(ev["value"]), x=x,
                                 k=ev["probes"])
    if kind == "exit":
        if ev["kind"] == "not_found":
            why = T["exit_empty"]
        elif ev["reason"] == "below":
            why = T["exit_below"].format(x=x, lo_val=format_value(ev["lo_val"]))
        elif ev["reason"] == "above":
            why = T["exit_above"].format(x=x, hi_val=format_value(ev["hi_val"]))
        else:
            why = T["exit_degenerate"]
        return T["exit"].format(why=why)
    # final
    if int(ev["result"]) >= 0:
        return T["final_found"].format(x=x, i=ev["result"], k=ev["probes"])
    return T["final_miss"].format(x=x, k=ev["probes"])


def build_markdown(frames: list) -> str:
    """Markdown-фрагмент усіх кадрів: підзаголовок + зображення + пояснення."""
    parts = []
    for nn, step in enumerate(frames):
        img = f"{_IMG_PREFIX}step_{nn:02d}.png"
        alt = step["title"]
        parts.append(
            f"#### {T['step']} {nn:02d}\n\n"
            f"![{alt}]({img})\n\n"
            f"{explain(step)}")
    return "\n\n".join(parts) + "\n"


def update_readme(block: str) -> str:
    """Ідемпотентно вставляє ``block`` між маркерами WALKTHROUGH у README."""
    path = os.path.join(_ROOT, _README)
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    if _START not in text or _END not in text:
        raise SystemExit(f"маркери {_START}/{_END} не знайдено у {_README}")
    head = text.split(_START, 1)[0]
    tail = text.split(_END, 1)[1]
    new_text = f"{head}{_START}\n\n{block}\n{_END}{tail}"
    if new_text != text:                      # не торкаємось файлу, якщо нічого не змінилось
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(new_text)
    return path


def main() -> None:
    configure_style()
    print(T["generating"])

    arr = EXAMPLE.array
    target = EXAMPLE.target

    # журнал подій — єдине джерело правди; з нього ж build_steps робить знімки
    _, events = interpolation_search_steps(arr, target)
    steps = build_steps(arr, target)
    frames = list(steps)  # повне трасування: усі кадри (включно з «перевірка»)

    # очікуваний порядок кадрів — рівно з порядку подій журналу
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

    assert len(frames) == len(expected), (
        f"очікували {len(expected)} кадрів, отримали {len(frames)}")
    assert [f["kind"] for f in frames] == expected, \
        "порядок кадрів не збігається з порядком подій журналу"

    # 1) кожен кадр — окремим файлом docs/images[/en]/walkthrough/step_NN.png
    for nn, step in enumerate(frames):
        fig = render_code_step(step)
        save_figure(fig, f"{_SUBDIR}/step_{nn:02d}.png")
        plt.close(fig)
    print(T["saved"].format(n=len(frames), sub=os.path.join(_SUBDIR, "")))

    # 2) авто-генерація README-блоку (ідемпотентно, між маркерами)
    block = build_markdown(frames)
    update_readme(block)
    print(T["readme"].format(doc=_README))

    print_saved_location()


if __name__ == "__main__":
    main()
