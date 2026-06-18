"""Реалізації інтерполяційного пошуку (Interpolation Search).

Модуль містить кілька рівнів реалізації — від базової «з конспекту» до
навчально-інструментованої:

* :func:`interpolation_search` — базова реалізація з конспекту: тримаємо діапазон
  ``[low, high]``, але замість **середини** (як двійковий пошук) обчислюємо пробу
  ``index`` **формулою лінійної інтерполяції** — «вгадуємо» позицію за значенням
  ключа. Далі каркас той самий: ``arr[index] < x`` → ``low = index + 1``,
  ``arr[index] > x`` → ``high = index - 1``, ``arr[index] == x`` → повертаємо
  ``index``. Саме її код розібрано в README рядок за рядком.
* :func:`interpolation_search_recursive` — той самий алгоритм, але **рекурсією**
  на піддіапазоні (паралель до рекурсивного двійкового; результат збігається
  дослівно).
* :func:`interpolation_search_safe` — **безпечна** версія, що закриває дві пастки
  підручникового коду: ділення на нуль, коли ``arr[high] == arr[low]`` (усі межі
  однакові), і вихід проби ``index`` за межі ``[low, high]`` (кламп).
* :func:`interpolation_search_steps` — інструментована версія для покрокового
  розбору. Повторює логіку базової реалізації **дія в дію**, але кладе у **журнал
  подій** усе для прямої-моделі: межі ``[low, high]``, значення на них
  ``arr[low]``/``arr[high]``, **частку інтерполяції** ``(x-arr[low])/(arr[high]-arr[low])``,
  оцінену позицію ``pos`` та її ціле значення ``index`` — разом із лічильником
  **проб** (обчислень ``index``). Саме її використовують візуалізації.

Допоміжні утиліти: :func:`count_probes` (кількість проб без журналу),
:func:`is_sorted` (перевірка **передумови**: масив мусить бути відсортований) та
:func:`binary_search` / :func:`count_binary_probes` — легкий двійковий пошук для
**контрасту** (середина проти інтерпольованої позиції): на рівномірних даних
інтерполяційний робить менше проб, на скупчених — більше.

Інтерполяційний пошук **не змінює** масив, але вимагає, щоб той був
**відсортований** і — для своєї переваги — щоб ключі були розподілені
**рівномірно**. Метрика «ціни» тут — **кількість проб** (обчислень ``index``):
на рівномірних даних це :math:`O(\\log \\log n)` (часто 1–2 незалежно від ``n``),
а на скупчених деградує аж до :math:`O(n)`. Цей модуль НЕ залежить від
``matplotlib`` — ``import interpolation_search`` лишається легким.
"""

from __future__ import annotations

from typing import Callable, Dict, Hashable, List, Optional, Sequence

#: Один запис журналу подій :func:`interpolation_search_steps` (див. докстрінг).
Event = Dict[str, object]


def interpolation_search(arr, x):
    """Базова реалізація інтерполяційного пошуку (код з конспекту).

    Код навмисно збережено у вигляді «з конспекту» — саме він розібраний у
    README рядок за рядком. Тримає діапазон ``[low, high]``; на кожному кроці
    **обчислює пробу формулою лінійної інтерполяції**::

        index = low + int((float(high - low) / (arr[high] - arr[low])) * (x - arr[low]))

    тобто яку **частку** діапазону значень становить ``(x - arr[low])``, таку саму
    частку діапазону індексів ``(high - low)`` відкладає від ``low``. Потім — як
    двійковий пошук: ``arr[index] < x`` → відкидає ліву частину (``low = index + 1``),
    ``arr[index] > x`` → праву (``high = index - 1``), ``arr[index] == x`` →
    повертає ``index``. Цикл триває, **поки** вікно не порожнє **і** ключ лежить
    у поточному діапазоні значень (``x >= arr[low] and x <= arr[high]``).

    **Передумова:** ``arr`` має бути **відсортований** за зростанням, інакше
    результат не визначений. ``arr`` не змінюється.

    **Пастка:** якщо ``arr[high] == arr[low]`` (наприклад, усі елементи у вікні
    однакові), знаменник дорівнює нулю → :class:`ZeroDivisionError`. Безпечний
    варіант — :func:`interpolation_search_safe`.
    """
    low = 0
    high = len(arr) - 1

    while low <= high and x >= arr[low] and x <= arr[high]:
        index = low + int(((float(high - low) / (arr[high] - arr[low])) * (x - arr[low])))

        if arr[index] == x:
            return index

        if arr[index] < x:
            low = index + 1
        else:
            high = index - 1

    return -1


def interpolation_search_recursive(arr, x, low: int = 0, high: Optional[int] = None) -> int:
    """Рекурсивний інтерполяційний пошук — та сама логіка на піддіапазоні.

    Замість циклу ``while`` алгоритм рекурсивно викликає себе на лівому або
    правому залишку поточного діапазону ``[low, high]`` — паралель до рекурсивного
    двійкового пошуку, тільки проба обчислюється формулою, а не як середина.
    Результат **дослівно** збігається з ітеративним :func:`interpolation_search`.

    Базові випадки рекурсії (= умова виходу з циклу базової версії): порожнє вікно
    ``low > high`` або ключ поза діапазоном значень ``x < arr[low]`` /
    ``x > arr[high]`` — повертаємо ``-1``; ``arr[index] == x`` — знайдено.

    **Пастка** та сама, що й у базовій версії: ``arr[high] == arr[low]`` →
    :class:`ZeroDivisionError` (див. :func:`interpolation_search_safe`).
    """
    if high is None:
        high = len(arr) - 1
    if low > high or x < arr[low] or x > arr[high]:   # вікно порожнє / ключ поза діапазоном
        return -1
    index = low + int(((float(high - low) / (arr[high] - arr[low])) * (x - arr[low])))
    if arr[index] == x:                               # знайдено
        return index
    if arr[index] < x:                                # шукане праворуч → ліву частину відкидаємо
        return interpolation_search_recursive(arr, x, index + 1, high)
    else:                                             # шукане ліворуч → праву частину відкидаємо
        return interpolation_search_recursive(arr, x, low, index - 1)


def interpolation_search_safe(arr, x) -> int:
    """Безпечний інтерполяційний пошук — той самий результат без двох пасток.

    Закриває слабкі місця підручникового :func:`interpolation_search`:

    * **Ділення на нуль.** Коли ``arr[high] == arr[low]`` (увесь діапазон значень
      виродився в точку — напр. усі елементи вікна однакові), знаменник формули —
      нуль. Охоронець циклу ``x >= arr[low] and x <= arr[high]`` **сам по собі
      цього не закриває**: він перевіряє, що ключ лежить *між* межами за значенням,
      але не те, що межі *різні*. Тож якщо ``x`` дорівнює спільному значенню,
      охоронець пропускає — і базова версія падає. Тут ми обробляємо випадок явно:
      повертаємо ``low``, якщо ``arr[low] == x``, інакше ``-1``.
    * **Проба поза межами.** Повна форма охоронця тримає ``index`` у ``[low, high]``,
      доки знаменник додатний; але слабші варіанти (лише ``while low <= high``,
      без перевірки значень) можуть дати ``index`` поза діапазоном. Тут ми
      **клампимо** ``index`` у ``[low, high]`` як захист-про-всяк-випадок.

    На коректних (різні межі) даних результат **збігається** з базовою версією.
    """
    low = 0
    high = len(arr) - 1

    while low <= high and x >= arr[low] and x <= arr[high]:
        if arr[high] == arr[low]:
            # Вироджений діапазон значень: формула неприйнятна (ділення на нуль).
            # Усі елементи вікна однакові — лишилося порівняти зі спільним значенням.
            return low if arr[low] == x else -1

        index = low + int(((float(high - low) / (arr[high] - arr[low])) * (x - arr[low])))
        index = max(low, min(index, high))           # кламп у межі вікна (захист)

        if arr[index] == x:
            return index
        if arr[index] < x:
            low = index + 1
        else:
            high = index - 1

    return -1


def interpolation_search_steps(arr: Sequence, x) -> "tuple[int, List[Event]]":
    """Інструментований інтерполяційний пошук для покрокового розбору.

    Повторює :func:`interpolation_search` **дія в дію** — той самий порядок
    обчислень ``index`` і порівнянь, — але кожну пробу супроводжує знімком стану з
    усіма даними для **прямої-моделі**. Масив **не змінюється**, рухаються лише
    межі ``low``/``high`` (вікно звужується несиметрично) та проба ``index``, що
    «стрибає» в інтерпольовану позицію. Знаменник захищено від нуля (вироджений
    діапазон обробляється як ``guard_exit``), щоб журнал не падав; на коректних
    даних поведінка дослівно збігається з базовою версією.

    :returns: кортеж ``(result, events)``, де ``result`` — знайдений індекс або
        ``-1``, а ``events`` — журнал подій. Типи подій (поле ``kind``):

        * ``"init"`` — стартовий знімок (повний діапазон ``[0, n-1]``, нічого не
          перевірено);
        * ``"probe"`` — обчислили ``index`` формулою й порівняли ``arr[index]`` з
          ``x``, але збігу **немає**: ``compare`` — ``"lt"`` (``arr[index] < x``,
          ``decision == "right"``, далі ``low = index + 1``) або ``"gt"``
          (``arr[index] > x``, ``decision == "left"``, далі ``high = index - 1``);
        * ``"found"`` — проба дала збіг (``arr[index] == x``):
          ``decision == "found"``, повертаємо ``index``;
        * ``"guard_exit"`` — вихід за **охоронцем діапазону значень**: вікно ще не
          порожнє (``low <= high``), але ``x < arr[low]`` або ``x > arr[high]`` —
          ключа в масиві немає (``reason`` — ``"below"`` / ``"above"``); результат
          ``-1``;
        * ``"not_found"`` — вікно спорожніло (``low > high``): результат ``-1``;
        * ``"final"`` — підсумок (``result`` і кількість проб).

        Спільні поля події: ``array`` (незмінний знімок масиву), ``target``
        (шукане ``x`` = ключ), ``low``/``high`` (межі поточного діапазону — для
        ``probe``/``found`` це межі **на момент** обчислення ``index``),
        ``lo_val``/``hi_val`` (``arr[low]``/``arr[high]`` — кінці **прямої-моделі**),
        ``frac`` (частка інтерполяції ``(x-arr[low])/(arr[high]-arr[low])`` ∈ [0,1]),
        ``pos`` (оцінена дробова позиція ``low + frac*(high-low)``), ``index``
        (ціла проба ``int(pos)`` або ``None``), ``value`` (``arr[index]`` для
        порівнянь), ``compare``/``decision``/``reason`` (як вище), ``probes``
        (накопичена кількість проб) і ``result`` (індекс / ``-1`` / ``None``).

        Кожне обчислення ``index`` збільшує ``probes`` рівно на одиницю: невдале
        дає подію ``"probe"``, вдале — ``"found"``. Тож кількість проб дорівнює
        числу подій ``"probe"`` плюс одиниця за ``"found"`` (якщо збіг був).
    """
    a = list(arr)
    n = len(a)
    low = 0
    high = n - 1
    probes = 0

    def snapshot(kind: str, *, low: int, high: int,
                 index: Optional[int] = None, value: object = None,
                 lo_val: object = None, hi_val: object = None,
                 frac: Optional[float] = None, pos: Optional[float] = None,
                 compare: Optional[str] = None, decision: Optional[str] = None,
                 reason: Optional[str] = None,
                 result: Optional[int] = None) -> Event:
        return {
            "kind": kind,
            "array": list(a),
            "target": x,
            "low": low,
            "high": high,
            "lo_val": lo_val,
            "hi_val": hi_val,
            "frac": frac,
            "pos": pos,
            "index": index,
            "value": value,
            "compare": compare,
            "decision": decision,
            "reason": reason,
            "probes": probes,
            "result": result,
        }

    if n == 0:
        events: List[Event] = [snapshot("init", low=0, high=-1)]
        events.append(snapshot("not_found", low=0, high=-1, result=-1))
        events.append(snapshot("final", low=0, high=-1, result=-1))
        return -1, events

    events = [snapshot("init", low=low, high=high,
                       lo_val=a[low], hi_val=a[high])]

    result = -1
    while low <= high:
        lo_val, hi_val = a[low], a[high]
        # охоронець діапазону значень: ключ мусить лежати між межами за значенням
        if not (x >= lo_val and x <= hi_val):
            reason = "below" if x < lo_val else "above"
            events.append(snapshot("guard_exit", low=low, high=high,
                                    lo_val=lo_val, hi_val=hi_val,
                                    reason=reason, result=-1))
            break

        if hi_val == lo_val:
            # вироджений діапазон (ділення на нуль у базовій версії) — трактуємо як
            # вихід за охоронцем: лишилося спільне значення, його вже перевірено межами
            if lo_val == x:
                probes += 1                       # пряме порівняння зі спільним значенням
                result = low
                events.append(snapshot("found", low=low, high=high, index=low,
                                        value=lo_val, lo_val=lo_val, hi_val=hi_val,
                                        frac=0.0, pos=float(low), compare="eq",
                                        decision="found", result=low))
            else:
                events.append(snapshot("guard_exit", low=low, high=high,
                                        lo_val=lo_val, hi_val=hi_val,
                                        reason="degenerate", result=-1))
            break

        frac = (float(x) - lo_val) / (hi_val - lo_val)   # частка для прямої-моделі ∈ [0, 1]
        pos = low + frac * (high - low)                  # геометрична проєкція ключа на пряму
        # ІНДЕКС — точно як у дослівній реалізації (той самий порядок float-операцій),
        # щоб журнал був дія-в-дію вірний навіть на float-крайових випадках.
        index = low + int((float(high - low) / (hi_val - lo_val)) * (x - lo_val))
        value = a[index]
        probes += 1

        if value == x:
            result = index
            events.append(snapshot("found", low=low, high=high, index=index,
                                    value=value, lo_val=lo_val, hi_val=hi_val,
                                    frac=frac, pos=pos, compare="eq",
                                    decision="found", result=index))
            break
        if value < x:
            events.append(snapshot("probe", low=low, high=high, index=index,
                                    value=value, lo_val=lo_val, hi_val=hi_val,
                                    frac=frac, pos=pos, compare="lt", decision="right"))
            low = index + 1
        else:
            events.append(snapshot("probe", low=low, high=high, index=index,
                                    value=value, lo_val=lo_val, hi_val=hi_val,
                                    frac=frac, pos=pos, compare="gt", decision="left"))
            high = index - 1
    else:
        events.append(snapshot("not_found", low=low, high=high, result=-1))

    events.append(snapshot("final", low=low, high=high,
                           index=(result if result >= 0 else None), result=result))
    return result, events


def count_probes(arr: Sequence, x) -> int:
    """Кількість проб (обчислень ``index``) до результату — без журналу.

    Зручно для таблиць «ціни» алгоритму та для **контрасту** з двійковим пошуком
    (:func:`count_binary_probes`). Рахує через :func:`interpolation_search_steps`,
    тож число гарантовано збігається з тим, що показано в покрокових кадрах.

    На рівномірних даних — часто ``1``–``2`` незалежно від ``n`` (:math:`O(\\log
    \\log n)`); на скупчених може сягати ``O(n)`` (деградація).
    """
    _, events = interpolation_search_steps(arr, x)
    return int(events[-1]["probes"])


def binary_search(arr, x) -> int:
    """Легкий двійковий пошук — для **контрасту** з інтерполяційним.

    Той самий каркас (вікно ``[low, high]``, звуження за порівнянням), але проба —
    **геометрична середина** ``(low + high) // 2``, а не інтерпольована позиція.
    Повертає індекс збігу або ``-1``. Передумова — відсортований ``arr``.
    """
    low = 0
    high = len(arr) - 1
    while low <= high:
        mid = (low + high) // 2
        if arr[mid] < x:
            low = mid + 1
        elif arr[mid] > x:
            high = mid - 1
        else:
            return mid
    return -1


def count_binary_probes(arr: Sequence, x) -> int:
    """Кількість проб двійкового пошуку (порівнянь ``arr[mid]`` з ``x``).

    Метрика-двійник до :func:`count_probes`: дозволяє на тому самому масиві
    порівняти, скільки проб робить **середина** (двійковий) проти **формули**
    (інтерполяційний). На рівномірних даних інтерполяційний зазвичай виграє, на
    скупчених — програє (деградація).
    """
    low = 0
    high = len(arr) - 1
    probes = 0
    while low <= high:
        mid = (low + high) // 2
        probes += 1
        if arr[mid] < x:
            low = mid + 1
        elif arr[mid] > x:
            high = mid - 1
        else:
            return probes
    return probes


def is_sorted(
    arr: Sequence,
    *,
    key: Optional[Callable[[object], Hashable]] = None,
) -> bool:
    """Чи відсортований ``arr`` за зростанням (за ключем ``key``)?

    Це **передумова** коректності інтерполяційного пошуку (як і двійкового): на
    невідсортованих даних формула проби й висновок «ліворуч/праворуч» втрачають
    сенс — алгоритм може «відкинути» частину, де насправді лежить шукане, і
    повернути ``-1`` для наявного елемента. Тому перед пошуком має сенс перевірити
    масив цією утилітою (приклади й тести працюють лише з відсортованими інстансами).
    """
    keyf = key if key is not None else (lambda v: v)
    return all(keyf(arr[i]) <= keyf(arr[i + 1]) for i in range(len(arr) - 1))
