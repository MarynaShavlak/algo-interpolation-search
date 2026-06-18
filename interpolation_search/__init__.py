"""Навчальна реалізація та візуалізація інтерполяційного пошуку (Interpolation Search).

Пакет розділено на модулі:

* :mod:`interpolation_search.core` — сам алгоритм (``interpolation_search``,
  ``interpolation_search_recursive``, ``interpolation_search_safe``,
  ``interpolation_search_steps``), лічильники проб і утиліти (``count_probes``,
  ``count_binary_probes``, ``binary_search``, ``is_sorted``);
* :mod:`interpolation_search.visualization` — функції малювання **прямої-моделі**
  (графік індекс↔значення з проєкцією ключа), вікна ``[low..high]`` зі зміщеною
  пробою, кроків, порівняння з двійковим, кривих складності та деградації
  (потребують ``matplotlib``);
* :mod:`interpolation_search.walkthrough` — покрокова візуалізація «код ↔ дані» із
  підсвічуванням активних рядків коду (потребує ``matplotlib``);
* :mod:`interpolation_search.animation` — збірка анімацій GIF (Pillow) + MP4 (ffmpeg).

``core`` та ``i18n`` не тягнуть ``matplotlib``, тож ``import interpolation_search``
лишається легким; модулі малювання імпортують явно
(``from interpolation_search.visualization import …`` / ``… .walkthrough import …``).

Приклад::

    from interpolation_search import interpolation_search, count_probes

    arr = [1, 3, 5, 7, 9, 11, 13, 15, 17, 19]
    print(interpolation_search(arr, 15))   # 7 (за ОДНУ пробу — «ідеальний здогад»)
    print(count_probes(arr, 15))           # 1

    arr2 = [1, 3, 5, 7, 9, 11, 14, 16, 18, 20, 22, 25, 28, 30]
    print(interpolation_search(arr2, 25))  # 11 (за ДВІ проби, з коригуванням)
"""

from .core import (
    Event,
    binary_search,
    count_binary_probes,
    count_probes,
    interpolation_search,
    interpolation_search_recursive,
    interpolation_search_safe,
    interpolation_search_steps,
    is_sorted,
)
from .i18n import get_lang, set_lang, t

__all__ = [
    "interpolation_search",
    "interpolation_search_recursive",
    "interpolation_search_safe",
    "interpolation_search_steps",
    "count_probes",
    "count_binary_probes",
    "binary_search",
    "is_sorted",
    "Event",
    # двомовні підписи (uk/en) — без важких залежностей, тож безпечно тут
    "t",
    "set_lang",
    "get_lang",
]

# Єдине джерело правди для версії пакета: pyproject.toml читає його звідси через
# [tool.setuptools.dynamic] version = { attr = "interpolation_search.__version__" }.
__version__ = "1.0.0"
