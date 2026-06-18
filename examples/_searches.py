"""Дані прикладів — єдине джерело правди для всіх навчальних інстансів пошуку.

Навчальний інстанс інтерполяційного пошуку — це **пара** (відсортований масив,
шукане значення): :class:`SearchCase`. Конструктор **перевіряє передумову** —
масив мусить бути відсортований (інакше пошук некоректний), тож зіпсовані дані
впадуть одразу на завантаженні модуля. Поле ``distribution`` позначає характер
ключів (``"uniform"`` — рівномірні, де метод сильний; ``"clustered"`` — скупчені,
де він деградує). Приклади лише імпортують потрібний інстанс, тож дані визначені
рівно один раз.

* :data:`DEMO1` — демо 1 з конспекту: ``[1, 3, 5, 7, 9, 11, 13, 15, 17, 19]``,
  шукаємо ``15`` → індекс ``7`` за **одну** пробу («ідеальний здогад»);
* :data:`DEMO2` — демо 2 з конспекту: ``[1, 3, 5, 7, 9, 11, 14, 16, 18, 20, 22,
  25, 28, 30]``, шукаємо ``25`` → індекс ``11`` за **дві** проби (перша проба
  ``10`` → ``22`` замало → коригуємо ``low``);
* :data:`UNIFORM_WIN` — рівномірні дані ``[1, 3, …, 29]``, шукаємо ``21``:
  інтерполяційний знаходить за **1** пробу, двійковий — за 4 (метод виграє);
* :data:`CLUSTERED` — скупчені дані ``[1, 2, …, 9, 1000]``, шукаємо ``9``:
  інтерполяційний **деградує** (багато проб), двійковий лишається швидким;
* :data:`BIG_UNIFORM` — велика арифметична прогресія: пошук за 1–2 проби
  незалежно від розміру (демонстрація майже ``O(1)`` / ``O(log log n)``);
* :data:`ABSENT_OUT` — ключ поза діапазоном значень: охоронець
  ``x >= arr[low] and x <= arr[high]`` дає ранній вихід (0 проб) → ``-1``;
* :data:`ABSENT_IN` — ключ усередині діапазону, але відсутній → ``-1``;
* :data:`ALL_EQUAL` — усі елементи однакові: тригер **ділення на нуль** у
  дослівному коді (``arr[high] == arr[low]``) — обробляє безпечна версія.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from typing import Callable, List, Optional

# корінь репозиторію в sys.path (на випадок імпорту до _common)
_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from interpolation_search.core import is_sorted  # noqa: E402


@dataclass(frozen=True)
class SearchCase:
    """Один навчальний інстанс: **відсортований** масив + шукане значення.

    :param array: відсортований за зростанням список (передумова перевіряється).
    :param target: шукане значення ``x`` (ключ).
    :param name: коротка назва (для імен файлів/журналів).
    :param note: людський підпис випадку (для заголовків рисунків).
    :param distribution: характер ключів — ``"uniform"`` / ``"clustered"`` / ``None``.
    :param label: функція підпису елемента; ``None`` — значення без зайвих нулів.
    """

    array: List = field(default_factory=list)
    target: object = None
    name: str = ""
    note: str = ""
    distribution: Optional[str] = None
    label: Optional[Callable[[object], str]] = None

    def __post_init__(self) -> None:
        # ПЕРЕДУМОВА інтерполяційного пошуку: масив має бути відсортований.
        assert is_sorted(self.array), (
            f"SearchCase '{self.name}': масив не відсортований — {self.array}")
        assert self.distribution in (None, "uniform", "clustered"), self.distribution

    @property
    def n(self) -> int:
        """Кількість елементів."""
        return len(self.array)

    def fresh(self) -> List:
        """Свіжа копія масиву (на випадок, якщо споживач його змінює)."""
        return list(self.array)


#: Демо 1 з конспекту: шукаємо 15 → індекс 7 за ОДНУ пробу («ідеальний здогад»).
DEMO1 = SearchCase(array=[1, 3, 5, 7, 9, 11, 13, 15, 17, 19], target=15,
                   name="demo1", distribution="uniform",
                   note="демо 1 (з конспекту): ідеальний здогад за 1 пробу")

#: Демо 2 з конспекту: шукаємо 25 → індекс 11 за ДВІ проби (з коригуванням low).
DEMO2 = SearchCase(array=[1, 3, 5, 7, 9, 11, 14, 16, 18, 20, 22, 25, 28, 30],
                   target=25, name="demo2", distribution="uniform",
                   note="демо 2 (з конспекту): з коригуванням за 2 проби")

#: Рівномірні дані: інтерполяційний за 1 пробу, двійковий — за 4 (метод виграє).
UNIFORM_WIN = SearchCase(array=list(range(1, 30, 2)), target=21,
                         name="uniform_win", distribution="uniform",
                         note="рівномірні дані: інтерполяційний виграє")

#: Скупчені дані: один величезний «викид» — інтерполяційний деградує (багато проб).
CLUSTERED = SearchCase(array=[1, 2, 3, 4, 5, 6, 7, 8, 9, 1000], target=9,
                       name="clustered", distribution="clustered",
                       note="скупчені дані: інтерполяційний деградує")

#: Велика рівномірна прогресія: пошук за 1–2 проби незалежно від розміру.
BIG_UNIFORM = SearchCase(array=list(range(0, 1000, 5)), target=500,
                         name="big_uniform", distribution="uniform",
                         note="велика рівномірна прогресія: майже O(1)")

#: Ключ поза діапазоном значень → ранній вихід за охоронцем (0 проб) → -1.
ABSENT_OUT = SearchCase(array=[1, 3, 5, 7, 9, 11, 14, 16, 18, 20, 22, 25, 28, 30],
                        target=100, name="absent_out", distribution="uniform",
                        note="ключ поза діапазоном: ранній вихід → -1")

#: Ключ усередині діапазону, але відсутній → -1.
ABSENT_IN = SearchCase(array=[1, 3, 5, 7, 9, 11, 14, 16, 18, 20, 22, 25, 28, 30],
                       target=26, name="absent_in", distribution="uniform",
                       note="ключ усередині діапазону, але відсутній → -1")

#: Усі елементи однакові: arr[high] == arr[low] → ділення на нуль (пастка).
ALL_EQUAL = SearchCase(array=[7, 7, 7, 7], target=7, name="all_equal",
                       distribution="clustered",
                       note="усі елементи однакові: тригер ділення на нуль")
