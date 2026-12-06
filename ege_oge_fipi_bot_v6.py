import asyncio
import html
import json
import logging
import os
import random
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
)

BASE_DIR = Path(__file__).resolve().parent
TOKEN = os.getenv("BOT_TOKEN")
if not TOKEN:
    raise RuntimeError("Не задана переменная окружения BOT_TOKEN")

DB_PATH = str(BASE_DIR / "fipi_trainer_2026.db")
QUESTIONS_FILE = str(BASE_DIR / "fipi_2026_bank.json")

logging.basicConfig(level=logging.INFO)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

EMBEDDED_BANK: List[Dict[str, Any]] = json.loads(r"""[
  {
    "seq": 1,
    "id": "EGE-RU-01",
    "variant_label": "Вариант 1",
    "exam": "EGE",
    "year": 2026,
    "subject": "Русский язык",
    "task_number": 4,
    "fipi_code": "19723E",
    "difficulty": "Средний",
    "topic": "Орфоэпические нормы (ударение)",
    "question": "Укажите варианты ответов, в которых ВЕРНО выделена буква, обозначающая ударный гласный звук. Запишите номера ответов без пробелов:\n\n1) откУпорить\n2) кровоточАщий\n3) вероисповЕдание\n4) оптОвый\n5) щЕмит",
    "image_url": null,
    "hints": [
      "Проверь глаголы на -ИТЬ и причастия от них: в слове «кровоточащий» ударение падает на суффикс -АЩ-.",
      "Слова «вероисповедание» и «оптовый» в норме имеют ударение на -ВЕД- и -ТО- соответственно.",
      "В слове «щемит» ударение на окончание (щемИт), а «откупорить» произносится как откУпорить. Верны 1, 2, 3, 4."
    ],
    "accepted_answers": [
      "1234"
    ],
    "canonical_answer": "1234",
    "explanation": "Верно: <b>откУпорить</b> (1), <b>кровоточАщий</b> (2), <b>вероисповЕдание</b> (3), <b>оптОвый</b> (4). Ошибка в пункте 5: правильно — <i>щемИт</i>."
  },
  {
    "seq": 2,
    "id": "EGE-RU-02",
    "variant_label": "Вариант 2",
    "exam": "EGE",
    "year": 2026,
    "subject": "Русский язык",
    "task_number": 9,
    "fipi_code": "EGE26R9",
    "difficulty": "Сложный",
    "topic": "Правописание корней",
    "question": "Укажите варианты ответов, в которых во всех словах одного ряда пропущена одна и та же буква. Запишите номера ответов без пробелов:\n\n1) укр..титель, возр..стной, р..стовщик\n2) пром..кашка, вым..кнуть (под дождём), обм..кнуть (перо)\n3) предв..рительный, покл..ниться, ур..внение\n4) бл..стательный, зам..рать, расст..лать\n5) прик..сновение, оз..рение, к..сательная",
    "image_url": null,
    "hints": [
      "Вспомни чередующиеся корни: -РАСТ-/-РАЩ-/-РОС-, -МАК-/-МОК-, -КЛАН-/-КЛОН-, -РАВН-/-РОВН-, -БЛЕСТ-/-БЛИСТ-, -КАС-/-КОС-.",
      "В ряду 1: укрОтитель, возрАстной, рОстовщик (исключение) — буквы разные. В ряду 2: промОкашка, вымОкнуть, обмАкнуть — разные.",
      "В ряду 4 везде пишется И (есть суффикс -А-): блИстательный, замИрать, расстИлать."
    ],
    "accepted_answers": [
      "4"
    ],
    "canonical_answer": "4",
    "explanation": "В ряду 4 во всех словах пишется буква <b>И</b> (<i>блИстательный, замИрать, расстИлать</i>). В остальных рядах буквы различаются."
  },
  {
    "seq": 3,
    "id": "EGE-RU-03",
    "variant_label": "Вариант 3",
    "exam": "EGE",
    "year": 2026,
    "subject": "Русский язык",
    "task_number": 12,
    "fipi_code": "EGE26R12",
    "difficulty": "Сложный",
    "topic": "Личные окончания глаголов и суффиксы причастий",
    "question": "Укажите варианты ответов, в которых в обоих словах одного ряда пропущена одна и та же буква. Запишите номера без пробелов:\n\n1) кле..щий, стро..щий\n2) бор..щийся, стел..щий\n3) вид..мый, слыш..мый\n4) та..щий, се..щий\n5) движ..мый, незыбл..мый",
    "image_url": null,
    "hints": [
      "Определи спряжение инфинитива: клеить (II), строить (II), бороться (I), стелить (I, искл.), таять (I), сеять (I).",
      "У причастий от глаголов I спряжения пишутся суффиксы -УЩ-/-ЮЩ- и -ЕМ-/-ОМ-; от II спряжения — -АЩ-/-ЯЩ- и -ИМ-.",
      "В рядах 1 (клеЯщий, строЯщий), 2 (борЮщийся, стелЮщий) и 4 (таЮщий, сеЮщий) буквы совпадают."
    ],
    "accepted_answers": [
      "124"
    ],
    "canonical_answer": "124",
    "explanation": "1) кле<b>Я</b>щий, стро<b>Я</b>щий (II спр.); 2) бор<b>Ю</b>щийся, стел<b>Ю</b>щий (I спр.); 4) та<b>Ю</b>щий, се<b>Ю</b>щий (I спр.). Ответ: <b>124</b>."
  },
  {
    "seq": 4,
    "id": "EGE-RU-04",
    "variant_label": "Вариант 4",
    "exam": "EGE",
    "year": 2026,
    "subject": "Русский язык",
    "task_number": 15,
    "fipi_code": "EGE26R15",
    "difficulty": "Средний",
    "topic": "Правописание Н и НН",
    "question": "Укажите все цифры, на месте которых пишется НН:\n\nНа столе стояла стари(1)ая серебря(2)ая ваза, украше(3)ая искус(4)ой резьбой.",
    "image_url": null,
    "hints": [
      "В слове «старинная» стык морфем: основа старин- + суффикс -н-.",
      "«Серебряная» — суффикс -ян- (одна Н); «искусной» — одна С.",
      "«Украшенная» — полное страдательное причастие с приставкой у- и зависимым словом -> НН."
    ],
    "accepted_answers": [
      "13"
    ],
    "canonical_answer": "13",
    "explanation": "1) стари<b>нн</b>ая; 2) серебря<b>н</b>ая; 3) украше<b>нн</b>ая; 4) иску<b>сн</b>ой. Ответ: <b>13</b>."
  },
  {
    "seq": 5,
    "id": "EGE-MATH-05",
    "variant_label": "Вариант 5",
    "exam": "EGE",
    "year": 2026,
    "subject": "Математика (профиль)",
    "task_number": 11,
    "fipi_code": "F12026M11",
    "difficulty": "Средний",
    "topic": "Графики функций (парабола)",
    "question": "На рисунке изображён график параболы. Функция f(x) = a·x² + b·x + c имеет вершину в точке (2; −1) и проходит через точку (0; 3). Найдите значение f(5).",
    "image_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/3/3e/Parabola_with_focus_and_directrix.svg/480px-Parabola_with_focus_and_directrix.svg.png",
    "hints": [
      "Запиши уравнение параболы через вершину (x₀; y₀): f(x) = a·(x - 2)² - 1.",
      "Подставь точку (0; 3), чтобы найти коэффициент a: 3 = a·(0 - 2)² - 1 -> 4a = 4 -> a = 1.",
      "Теперь вычисли f(5) = 1·(5 - 2)² - 1 = 9 - 1."
    ],
    "accepted_answers": [
      "8"
    ],
    "canonical_answer": "8",
    "explanation": "f(x) = a(x − 2)² − 1. Из f(0) = 3 получаем 4a − 1 = 3 ⇒ a = 1. Тогда f(5) = (5 − 2)² − 1 = <b>8</b>."
  },
  {
    "seq": 6,
    "id": "EGE-MATH-06",
    "variant_label": "Вариант 6",
    "exam": "EGE",
    "year": 2026,
    "subject": "Математика (профиль)",
    "task_number": 1,
    "fipi_code": "F12026M1",
    "difficulty": "Средний",
    "topic": "Планиметрия: окружность и вписанные углы",
    "question": "В окружности с центром O отрезки AC и BD — диаметры. Центральный угол AOD равен 118°. Найдите вписанный угол ACB (в градусах, запишите только число).",
    "image_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/8/87/Inscribed_angle_theorem.svg/480px-Inscribed_angle_theorem.svg.png",
    "hints": [
      "Углы AOD и BOC — вертикальные, значит ∠BOC = ∠AOD = 118°.",
      "Угол ACB — вписанный и опирается на дугу AB.",
      "Дуга AB равна 180° - 118° = 62°, а вписанный угол равен половине дуги."
    ],
    "accepted_answers": [
      "31"
    ],
    "canonical_answer": "31",
    "explanation": "∠AOB = 180° − 118° = 62°. Вписанный угол ACB равен половине дуги AB: 62° / 2 = <b>31°</b>."
  },
  {
    "seq": 7,
    "id": "EGE-MATH-07",
    "variant_label": "Вариант 7",
    "exam": "EGE",
    "year": 2026,
    "subject": "Математика (профиль)",
    "task_number": 7,
    "fipi_code": "F12026M7",
    "difficulty": "Сложный",
    "topic": "Логарифмические преобразования",
    "question": "Найдите значение выражения:\n\n<code>log₃(54) - log₃(2) + 4^(log₂(3))</code>",
    "image_url": null,
    "hints": [
      "Разность логарифмов с одинаковым основанием равна логарифму частного: log₃(54 / 2) = log₃(27).",
      "Второе слагаемое: 4^(log₂(3)) = (2²)^(log₂(3)) = (2^(log₂(3)))² = 3² = 9.",
      "Сложи оба результата: 3 + 9."
    ],
    "accepted_answers": [
      "12"
    ],
    "canonical_answer": "12",
    "explanation": "log₃(54/2) = log₃(27) = 3; 4^(log₂(3)) = 3² = 9. Итого: 3 + 9 = <b>12</b>."
  },
  {
    "seq": 8,
    "id": "EGE-MATH-08",
    "variant_label": "Вариант 8",
    "exam": "EGE",
    "year": 2026,
    "subject": "Математика (профиль)",
    "task_number": 12,
    "fipi_code": "F12026M12",
    "difficulty": "Сложный",
    "topic": "Производная и исследование функций",
    "question": "Найдите точку минимума функции:\n\n<code>y = (x - 7) · e^(x - 6)</code>",
    "image_url": null,
    "hints": [
      "Используй правило производной произведения: (u·v)' = u'·v + u·v'.",
      "y' = 1·e^(x - 6) + (x - 7)·e^(x - 6) = e^(x - 6)·(x - 6).",
      "Приравняй y' к нулю: e^(x - 6) > 0 всегда, значит x - 6 = 0 -> x = 6."
    ],
    "accepted_answers": [
      "6"
    ],
    "canonical_answer": "6",
    "explanation": "y' = e^(x − 6)·(x − 6). При x < 6 производная отрицательна, при x > 6 положительна ⇒ <b>x = 6</b> — точка минимума."
  },
  {
    "seq": 9,
    "id": "EGE-INF-09",
    "variant_label": "Вариант 9",
    "exam": "EGE",
    "year": 2026,
    "subject": "Информатика",
    "task_number": 4,
    "fipi_code": "EGE26I4",
    "difficulty": "Средний",
    "topic": "Кодирование и условие Фано",
    "question": "Для кодирования букв А, Б, В, Г решили использовать неравномерный двоичный код, удовлетворяющий условию Фано. Для букв А и Б уже выбраны кодовые слова: А = 0, Б = 10. Какова наименьшая возможная суммарная длина кодовых слов для оставшихся двух букв В и Г?",
    "image_url": null,
    "hints": [
      "Ветка 0 полностью занята буквой А.",
      "Ветка 1 делится на 10 (занята буквой Б) и свободную ветку 11.",
      "Разбей ветку 11 на 110 и 111 (по 3 бита каждая)."
    ],
    "accepted_answers": [
      "6"
    ],
    "canonical_answer": "6",
    "explanation": "Свободный узел 11 делим на В = 110 (3) и Г = 111 (3). Суммарная длина: 3 + 3 = <b>6</b>."
  },
  {
    "seq": 10,
    "id": "EGE-INF-10",
    "variant_label": "Вариант 10",
    "exam": "EGE",
    "year": 2026,
    "subject": "Информатика",
    "task_number": 14,
    "fipi_code": "EGE26I14",
    "difficulty": "Сложный",
    "topic": "Позиционные системы счисления",
    "question": "Значение арифметического выражения: <code>9^8 + 3^5 - 9</code> записали в системе счисления с основанием 3. Сколько цифр «2» содержится в этой записи?",
    "image_url": null,
    "hints": [
      "Приведи все числа к степеням тройки: 9^8 = 3^16, 9 = 3^2.",
      "Выражение имеет вид: 3^16 + 3^5 - 3^2.",
      "В троичной системе разность 3^5 - 3^2 даёт серию двоек на позициях с 4-й по 2-ю (5 - 2 = 3 двойки)."
    ],
    "accepted_answers": [
      "3"
    ],
    "canonical_answer": "3",
    "explanation": "3¹⁶ + 3⁵ − 3² = 3¹⁶ + 2·3⁴ + 2·3³ + 2·3². В троичной записи ровно <b>3</b> цифры «2»."
  },
  {
    "seq": 11,
    "id": "EGE-INF-11",
    "variant_label": "Вариант 11",
    "exam": "EGE",
    "year": 2026,
    "subject": "Информатика",
    "task_number": 7,
    "fipi_code": "EGE26I7",
    "difficulty": "Сложный",
    "topic": "Кодирование изображений",
    "question": "Для хранения растрового изображения размером 1024 × 512 пикселей отведено 256 Кбайт памяти без учёта заголовка. Какое максимальное количество цветов можно использовать в палитре изображения?",
    "image_url": null,
    "hints": [
      "Переведи объём памяти в биты: 256 Кбайт = 256 · 1024 · 8 бит = 2^21 бит.",
      "Количество пикселей: 1024 · 512 = 2^19 пикселей.",
      "Глубина цвета i = 2^21 / 2^19 = 4 бита на пиксель. Число цветов N = 2^4."
    ],
    "accepted_answers": [
      "16"
    ],
    "canonical_answer": "16",
    "explanation": "i = (256 · 1024 · 8) / (1024 · 512) = 4 бита на пиксель. Максимальное число цветов: 2⁴ = <b>16</b>."
  },
  {
    "seq": 12,
    "id": "EGE-SOC-12",
    "variant_label": "Вариант 12",
    "exam": "EGE",
    "year": 2026,
    "subject": "Обществознание",
    "task_number": 7,
    "fipi_code": "EGE26S7",
    "difficulty": "Сложный",
    "topic": "Издержки фирмы (постоянные и переменные)",
    "question": "Фирма «Модерн» занимается пошивом школьной формы. Выберите из списка ПОСТОЯННЫЕ издержки фирмы в краткосрочном периоде и запишите цифры в порядке возрастания без пробелов:\n\n1) сдельная оплата труда швей\n2) арендная плата за помещение цеха\n3) приобретение тканей и фурнитуры\n4) оклады администрации и бухгалтерии\n5) проценты по ранее взятому банковскому кредиту\n6) оплата электроэнергии, потребляемой швейными станками",
    "image_url": null,
    "hints": [
      "Постоянные издержки не зависят от объёма выпускаемой продукции в краткосрочном периоде.",
      "Сдельная зарплата (1), ткани (3) и электроэнергия станков (6) — переменные издержки.",
      "Аренда (2), оклады управленцев (4) и проценты по кредиту (5) — постоянные."
    ],
    "accepted_answers": [
      "245"
    ],
    "canonical_answer": "245",
    "explanation": "Постоянные издержки: аренда помещения (<b>2</b>), оклады администрации (<b>4</b>), проценты по кредиту (<b>5</b>). Ответ: <b>245</b>."
  },
  {
    "seq": 13,
    "id": "EGE-SOC-13",
    "variant_label": "Вариант 13",
    "exam": "EGE",
    "year": 2026,
    "subject": "Обществознание",
    "task_number": 15,
    "fipi_code": "EGE26S15",
    "difficulty": "Сложный",
    "topic": "Налоговый кодекс РФ (виды налогов)",
    "question": "Какие из перечисленных налогов и сборов относятся к ФЕДЕРАЛЬНЫМ согласно Налоговому кодексу РФ? Запишите цифры без пробелов:\n\n1) налог на добавленную стоимость (НДС)\n2) транспортный налог\n3) налог на доходы физических лиц (НДФЛ)\n4) земельный налог\n5) водный налог",
    "image_url": null,
    "hints": [
      "Транспортный налог (2) — региональный.",
      "Земельный налог (4) — местный.",
      "НДС (1), НДФЛ (3) и водный налог (5) — федеральные."
    ],
    "accepted_answers": [
      "135"
    ],
    "canonical_answer": "135",
    "explanation": "Федеральные налоги: НДС (<b>1</b>), НДФЛ (<b>3</b>), водный налог (<b>5</b>). Ответ: <b>135</b>."
  },
  {
    "seq": 14,
    "id": "OGE-RU-14",
    "variant_label": "Вариант 14",
    "exam": "OGE",
    "year": 2026,
    "subject": "Русский язык",
    "task_number": 5,
    "fipi_code": "OGE26R5",
    "difficulty": "Базовый",
    "topic": "Пунктуационный анализ",
    "question": "Укажите цифры, на месте которых в предложении должны стоять запятые:\n\nСтарый маяк (1) стоявший на краю обрыва (2) ярко вспыхнул (3) и осветил тёмные волны (4) набегавшие на берег.",
    "image_url": null,
    "hints": [
      "Найди причастные обороты и проверь, стоят ли они после определяемого слова.",
      "«стоявший на краю обрыва» относится к слову «маяк» (обособляется с двух сторон: 1 и 2).",
      "Перед «и» (3) однородные сказуемые «вспыхнул и осветил», а после «волны» (4) стоит второй причастный оборот."
    ],
    "accepted_answers": [
      "124"
    ],
    "canonical_answer": "124",
    "explanation": "Запятые <b>1</b> и <b>2</b> выделяют первый причастный оборот, <b>4</b> открывает второй. Ответ: <b>124</b>."
  },
  {
    "seq": 15,
    "id": "OGE-RU-15",
    "variant_label": "Вариант 15",
    "exam": "OGE",
    "year": 2026,
    "subject": "Русский язык",
    "task_number": 6,
    "fipi_code": "OGE26R6",
    "difficulty": "Средний",
    "topic": "Орфографический анализ",
    "question": "Укажите варианты ответов, в которых дано ВЕРНОЕ объяснение написания выделенного слова. Запишите номера ответов без пробелов:\n\n1) ПРИШКОЛЬНЫЙ — приставка ПРИ- пишется в значении неполноты действия.\n2) РАЗБЕЖАТЬСЯ — на конце приставки перед звонким согласным пишется буква З.\n3) НЕ ВЫУЧЕНЫ (уроки) — частица НЕ с кратким причастием пишется раздельно.\n4) ПОЛ-ЛИМОНА — пишется через дефис, так как после ПОЛ- стоит буква Л.",
    "image_url": null,
    "hints": [
      "В слове «пришкольный» приставка ПРИ- имеет значение пространственной близости (около школы), а не неполноты действия.",
      "В слове «разбежаться» перед звонким Б действительно пишется З.",
      "НЕ с краткими причастиями всегда раздельно (3), ПОЛ- перед Л пишется через дефис (4)."
    ],
    "accepted_answers": [
      "234"
    ],
    "canonical_answer": "234",
    "explanation": "Верные объяснения: <b>2, 3, 4</b>. В пункте 1 неверно указано значение приставки ПРИ- (здесь «близость»)."
  },
  {
    "seq": 16,
    "id": "OGE-RU-16",
    "variant_label": "Вариант 16",
    "exam": "OGE",
    "year": 2026,
    "subject": "Русский язык",
    "task_number": 8,
    "fipi_code": "OGE26R8",
    "difficulty": "Средний",
    "topic": "Грамматические нормы (формы слова)",
    "question": "Раскройте скобки и запишите слово «носки» в правильной форме родительного падежа множественного числа:\n\n«В магазине не оказалось тёплых (носки)».",
    "image_url": null,
    "hints": [
      "Вспомни правило парных предметов: «чулки» — чулок, а «носки» — с окончанием.",
      "Чем короче предмет, тем длиннее слово в родительном падеже.",
      "Правильная форма — «носков»."
    ],
    "accepted_answers": [
      "носков"
    ],
    "canonical_answer": "носков",
    "explanation": "Норма родительного падежа множественного числа — <b>носков</b>."
  },
  {
    "seq": 17,
    "id": "OGE-MATH-17",
    "variant_label": "Вариант 17",
    "exam": "OGE",
    "year": 2026,
    "subject": "Математика",
    "task_number": 9,
    "fipi_code": "OGE26M9",
    "difficulty": "Базовый",
    "topic": "Квадратные уравнения",
    "question": "Решите уравнение: <code>x² - 9x + 14 = 0</code>. Если уравнение имеет более одного корня, в ответ запишите меньший из корней.",
    "image_url": null,
    "hints": [
      "Примени теорему Виета: сумма корней равна 9, а произведение равно 14.",
      "Корни: 2 и 7.",
      "В ответе нужен меньший корень."
    ],
    "accepted_answers": [
      "2"
    ],
    "canonical_answer": "2",
    "explanation": "Корни уравнения: x₁ = 2 и x₂ = 7. Меньший корень — <b>2</b>."
  },
  {
    "seq": 18,
    "id": "OGE-MATH-18",
    "variant_label": "Вариант 18",
    "exam": "OGE",
    "year": 2026,
    "subject": "Математика",
    "task_number": 15,
    "fipi_code": "OGE26M15",
    "difficulty": "Средний",
    "topic": "Геометрия: прямоугольный треугольник",
    "question": "В прямоугольном треугольнике ABC угол C равен 90°, sin B = 5/13, гипотенуза AB = 26. Найдите длину катета AC.",
    "image_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/7/72/Right_triangle.svg/440px-Right_triangle.svg.png",
    "hints": [
      "Синус острого угла прямоугольного треугольника равен отношению противолежащего катета к гипотенузе.",
      "sin B = AC / AB.",
      "AC = 26 · (5 / 13)."
    ],
    "accepted_answers": [
      "10"
    ],
    "canonical_answer": "10",
    "explanation": "AC = AB · sin B = 26 · (5/13) = <b>10</b>."
  },
  {
    "seq": 19,
    "id": "OGE-MATH-19",
    "variant_label": "Вариант 19",
    "exam": "OGE",
    "year": 2026,
    "subject": "Математика",
    "task_number": 14,
    "fipi_code": "OGE26M14",
    "difficulty": "Средний",
    "topic": "Арифметическая прогрессия",
    "question": "В амфитеатре 12 рядов. В первом ряду 18 мест, а в каждом следующем на 3 места больше, чем в предыдущем. Сколько мест в 10-м ряду амфитеатра?",
    "image_url": null,
    "hints": [
      "Это арифметическая прогрессия: a₁ = 18, d = 3.",
      "Формула n-го члена: aₙ = a₁ + d·(n - 1).",
      "a₁₀ = 18 + 3 · 9."
    ],
    "accepted_answers": [
      "45"
    ],
    "canonical_answer": "45",
    "explanation": "a₁₀ = 18 + 3 · (10 − 1) = 18 + 27 = <b>45</b>."
  },
  {
    "seq": 20,
    "id": "OGE-MATH-20",
    "variant_label": "Вариант 20",
    "exam": "OGE",
    "year": 2026,
    "subject": "Математика",
    "task_number": 17,
    "fipi_code": "OGE26M17",
    "difficulty": "Сложный",
    "topic": "Площади четырёхугольников (трапеция)",
    "question": "Основания равнобедренной трапеции равны 8 и 18, а боковая сторона равна 13. Найдите площадь трапеции.",
    "image_url": null,
    "hints": [
      "Опусти две высоты из вершин верхнего основания: отрезки по бокам равны (18 - 8) / 2 = 5.",
      "Высота по теореме Пифагора: h = √(13² - 5²) = 12.",
      "S = ((8 + 18) / 2) · 12."
    ],
    "accepted_answers": [
      "156"
    ],
    "canonical_answer": "156",
    "explanation": "Проекция боковой стороны: (18 − 8)/2 = 5, высота h = √(13² − 5²) = 12. S = 13 · 12 = <b>156</b>."
  },
  {
    "seq": 21,
    "id": "OGE-INF-21",
    "variant_label": "Вариант 21",
    "exam": "OGE",
    "year": 2026,
    "subject": "Информатика",
    "task_number": 9,
    "fipi_code": "OGE26I9",
    "difficulty": "Средний",
    "topic": "Анализ схем и ориентированных графов",
    "question": "В ориентированном графе из города А ведут дороги в Б и В; из Б — в Г и Д; из В — в Д; из Г — в Е; из Д — в Е. Сколько существует различных путей из города А в город Е?",
    "image_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a2/Directed.svg/400px-Directed.svg.png",
    "hints": [
      "N(А) = 1, N(Б) = 1, N(В) = 1.",
      "N(Г) = N(Б) = 1; N(Д) = N(Б) + N(В) = 2.",
      "N(Е) = N(Г) + N(Д) = 1 + 2."
    ],
    "accepted_answers": [
      "3"
    ],
    "canonical_answer": "3",
    "explanation": "Пути: А→Б→Г→Е, А→Б→Д→Е, А→В→Д→Е. Всего <b>3</b> пути."
  },
  {
    "seq": 22,
    "id": "OGE-INF-22",
    "variant_label": "Вариант 22",
    "exam": "OGE",
    "year": 2026,
    "subject": "Информатика",
    "task_number": 10,
    "fipi_code": "OGE26I10",
    "difficulty": "Базовый",
    "topic": "Системы счисления",
    "question": "Среди приведённых ниже трёх чисел, записанных в различных системах счисления, найдите максимальное и запишите его в ответе в десятичной системе счисления:\n\n<code>2F₁₆</code>, <code>55₈</code>, <code>101110₂</code>",
    "image_url": null,
    "hints": [
      "2F₁₆ = 2·16 + 15 = 47.",
      "55₈ = 5·8 + 5 = 45.",
      "101110₂ = 32 + 8 + 4 + 2 = 46."
    ],
    "accepted_answers": [
      "47"
    ],
    "canonical_answer": "47",
    "explanation": "2F₁₆ = 47₁₀, 55₈ = 45₁₀, 101110₂ = 46₁₀. Максимальное число — <b>47</b>."
  },
  {
    "seq": 23,
    "id": "OGE-INF-23",
    "variant_label": "Вариант 23",
    "exam": "OGE",
    "year": 2026,
    "subject": "Информатика",
    "task_number": 8,
    "fipi_code": "OGE26I8",
    "difficulty": "Сложный",
    "topic": "Поисковые запросы и круги Эйлера",
    "question": "В языке запросов поискового сервера для обозначения логической операции «ИЛИ» используется символ «|», а для логической операции «И» — символ «&». В таблице приведены запросы и количество найденных по ним страниц (в тыс.):\n• Пушкин | Лермонтов — 520\n• Пушкин — 310\n• Лермонтов — 290\n\nКакое количество страниц (в тысячах) будет найдено по запросу «Пушкин & Лермонтов»?",
    "image_url": null,
    "hints": [
      "Используй формулу включений и исключений: N(A | B) = N(A) + N(B) - N(A & B).",
      "Подставь числа: 520 = 310 + 290 - N(A & B).",
      "N(A & B) = 600 - 520."
    ],
    "accepted_answers": [
      "80"
    ],
    "canonical_answer": "80",
    "explanation": "N(A & B) = 310 + 290 − 520 = <b>80</b> тыс. страниц."
  },
  {
    "seq": 24,
    "id": "OGE-SOC-24",
    "variant_label": "Вариант 24",
    "exam": "OGE",
    "year": 2026,
    "subject": "Обществознание",
    "task_number": 12,
    "fipi_code": "OGE26S12",
    "difficulty": "Базовый",
    "topic": "Формы правления",
    "question": "В государстве Z верховная власть передаётся по наследству, однако полномочия монарха строго ограничены конституцией, а правительство формируется парламентским большинством. Какая форма правления существует в государстве Z? (напишите два слова: ... монархия)",
    "image_url": null,
    "hints": [
      "Власть передаётся по наследству — это монархия.",
      "Раз власть ограничена парламентом и конституцией, она не абсолютная.",
      "Используй термин «парламентская монархия» или «конституционная монархия»."
    ],
    "accepted_answers": [
      "парламентская монархия",
      "конституционная монархия",
      "ограниченная монархия"
    ],
    "canonical_answer": "парламентская монархия",
    "explanation": "Правительство формируется парламентом, а власть монарха ограничена конституцией — это <b>парламентская (конституционная) монархия</b>."
  },
  {
    "seq": 25,
    "id": "OGE-SOC-25",
    "variant_label": "Вариант 25",
    "exam": "OGE",
    "year": 2026,
    "subject": "Обществознание",
    "task_number": 16,
    "fipi_code": "OGE26S16",
    "difficulty": "Средний",
    "topic": "Правоотношения и дееспособность несовершеннолетних",
    "question": "Что из перечисленного вправе самостоятельно, без согласия родителей, совершать 15-летний подросток в РФ? Запишите цифры без пробелов:\n\n1) распоряжаться своим заработком и стипендией\n2) продать принадлежащую ему квартиру\n3) осуществлять права автора музыкального произведения\n4) вносить вклады в кредитные организации и распоряжаться ими",
    "image_url": null,
    "hints": [
      "Вспомни ст. 26 Гражданского кодекса РФ (дееспособность от 14 до 18 лет).",
      "Сделки с недвижимостью (пункт 2) требуют письменного согласия законных представителей.",
      "Заработок (1), авторские права (3) и банковские вклады (4) доступны самостоятельно с 14 лет."
    ],
    "accepted_answers": [
      "134"
    ],
    "canonical_answer": "134",
    "explanation": "По ст. 26 ГК РФ несовершеннолетние от 14 до 18 лет вправе самостоятельно распоряжаться заработком (<b>1</b>), осуществлять авторские права (<b>3</b>) и вносить вклады (<b>4</b>). Ответ: <b>134</b>."
  }
]""")


def load_bank(path: str = QUESTIONS_FILE) -> List[Dict[str, Any]]:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(EMBEDDED_BANK, f, ensure_ascii=False, indent=2)
    data = list(EMBEDDED_BANK)
    data.sort(key=lambda item: int(item.get("seq", 0)))
    return data


BANK: List[Dict[str, Any]] = load_bank()
BANK_BY_ID: Dict[str, Dict[str, Any]] = {q["id"]: q for q in BANK}


def normalize_answer(text: str) -> str:
    cleaned = text.strip().lower().replace("ё", "е")
    return "".join(ch for ch in cleaned if not ch.isspace())


class TrainerStates(StatesGroup):
    waiting_answer = State()


class Database:
    def __init__(self, db_path: str = DB_PATH) -> None:
        self.db_path = db_path
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    full_name TEXT,
                    exam_mode TEXT NOT NULL DEFAULT 'NONE',
                    subject_filter TEXT NOT NULL DEFAULT 'NONE',
                    solved_total INTEGER NOT NULL DEFAULT 0,
                    correct_total INTEGER NOT NULL DEFAULT 0,
                    streak INTEGER NOT NULL DEFAULT 0,
                    best_streak INTEGER NOT NULL DEFAULT 0,
                    updated_at INTEGER NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS attempts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    question_id TEXT NOT NULL,
                    user_answer TEXT NOT NULL,
                    is_correct INTEGER NOT NULL,
                    hints_used INTEGER NOT NULL DEFAULT 0,
                    created_at INTEGER NOT NULL
                )
                """
            )
            cols = [r["name"] for r in conn.execute("PRAGMA table_info(users)").fetchall()]
            if "exam_mode" not in cols:
                conn.execute("ALTER TABLE users ADD COLUMN exam_mode TEXT NOT NULL DEFAULT 'NONE'")
            if "subject_filter" not in cols:
                conn.execute("ALTER TABLE users ADD COLUMN subject_filter TEXT NOT NULL DEFAULT 'NONE'")
            conn.commit()

    def ensure_user(self, user_id: int, username: Optional[str], full_name: str) -> sqlite3.Row:
        now = int(time.time())
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
            if row:
                conn.execute(
                    "UPDATE users SET username = ?, full_name = ?, updated_at = ? WHERE user_id = ?",
                    (username, full_name, now, user_id),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO users (user_id, username, full_name, exam_mode, subject_filter, updated_at)
                    VALUES (?, ?, ?, 'NONE', 'NONE', ?)
                    """,
                    (user_id, username, full_name, now),
                )
            conn.commit()
            return conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()

    def set_exam_only(self, user_id: int, exam_mode: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE users SET exam_mode = ?, subject_filter = 'NONE', updated_at = ? WHERE user_id = ?",
                (exam_mode, int(time.time()), user_id),
            )
            conn.commit()

    def set_exam_and_subject(self, user_id: int, exam_mode: str, subject: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE users SET exam_mode = ?, subject_filter = ?, updated_at = ? WHERE user_id = ?",
                (exam_mode, subject, int(time.time()), user_id),
            )
            conn.commit()

    def record_attempt(
        self, user_id: int, question_id: str, user_answer: str, is_correct: bool, hints_used: int
    ) -> sqlite3.Row:
        now = int(time.time())
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO attempts (user_id, question_id, user_answer, is_correct, hints_used, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (user_id, question_id, user_answer, 1 if is_correct else 0, hints_used, now),
            )
            row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
            solved = (row["solved_total"] if row else 0) + 1
            correct = (row["correct_total"] if row else 0) + (1 if is_correct else 0)
            prev_streak = row["streak"] if row else 0
            best = row["best_streak"] if row else 0

            new_streak = (prev_streak + 1) if is_correct else 0
            new_best = max(best, new_streak)

            conn.execute(
                """
                UPDATE users
                SET solved_total = ?, correct_total = ?, streak = ?, best_streak = ?, updated_at = ?
                WHERE user_id = ?
                """,
                (solved, correct, new_streak, new_best, now, user_id),
            )
            conn.commit()
            return conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()

    def get_weak_question_ids(self, user_id: int, limit: int = 25) -> List[str]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT question_id, COUNT(*) AS fails
                FROM attempts
                WHERE user_id = ? AND is_correct = 0
                GROUP BY question_id
                ORDER BY fails DESC, MAX(created_at) DESC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
            return [r["question_id"] for r in rows]


db = Database()


def esc(text: Optional[str]) -> str:
    return html.escape(text or "")


def exam_name_ru(exam_code: str) -> str:
    if exam_code == "OGE":
        return "ОГЭ"
    if exam_code == "EGE":
        return "ЕГЭ"
    return "Не выбран"


def main_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📝 Новое задание"), KeyboardButton(text="🎯 Работа над ошибками")],
            [KeyboardButton(text="📚 Выбрать предмет"), KeyboardButton(text="📊 Моя статистика")],
        ],
        resize_keyboard=True,
    )


def choose_subject_inline_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="📚 Выбрать предмет", callback_data="choose_exam_step")]]
    )


def exam_choice_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📘 ОГЭ (9 класс)", callback_data="pick_exam:OGE"),
                InlineKeyboardButton(text="🎓 ЕГЭ (11 класс)", callback_data="pick_exam:EGE"),
            ]
        ]
    )


def subjects_for_exam_kb(exam_code: str) -> InlineKeyboardMarkup:
    subjects = sorted({q.get("subject", "") for q in BANK if q.get("exam") == exam_code and q.get("subject")})
    exam_label = "ОГЭ" if exam_code == "OGE" else "ЕГЭ"
    rows = [
        [InlineKeyboardButton(text=f"📖 {s} ({exam_label})", callback_data=f"pick_subj:{exam_code}:{s}")]
        for s in subjects
    ]
    rows.append(
        [InlineKeyboardButton(text=f"🌐 Все предметы {exam_label}", callback_data=f"pick_subj:{exam_code}:ALL")]
    )
    rows.append(
        [InlineKeyboardButton(text="⬅️ Сменить ОГЭ / ЕГЭ", callback_data="choose_exam_step")]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def is_ready_to_solve(user_row: sqlite3.Row) -> bool:
    exam = (user_row["exam_mode"] or "").strip()
    subj = (user_row["subject_filter"] or "").strip()
    return exam in ("OGE", "EGE") and bool(subj) and subj != "NONE"


async def send_selection_required_prompt(message: Message, user_row: sqlite3.Row) -> None:
    exam = (user_row["exam_mode"] or "").strip()
    if exam in ("OGE", "EGE"):
        exam_label = exam_name_ru(exam)
        await message.answer(
            f"⚠️ <b>Вы выбрали {exam_label}, но ещё не выбрали предмет!</b>\n"
            f"Выберите предмет для <b>{exam_label}</b> ниже:",
            parse_mode="HTML",
            reply_markup=subjects_for_exam_kb(exam),
        )
        return

    await message.answer(
        "⚠️ <b>Сначала выберите экзамен и предмет!</b>\n"
        "Без выбранного предмета начать тренировку нельзя. Нажмите на кнопку ниже:",
        parse_mode="HTML",
        reply_markup=choose_subject_inline_kb(),
    )


def pick_random_question(user_row: sqlite3.Row, mistakes_only: bool = False) -> Optional[Dict[str, Any]]:
    exam = user_row["exam_mode"]
    subj = user_row["subject_filter"]

    if mistakes_only:
        weak_ids = db.get_weak_question_ids(user_row["user_id"], limit=25)
        candidates = [BANK_BY_ID[qid] for qid in weak_ids if qid in BANK_BY_ID]
        if exam in ("OGE", "EGE"):
            by_exam = [q for q in candidates if q.get("exam") == exam]
            if by_exam:
                candidates = by_exam
        if subj and subj not in ("ALL", "NONE"):
            by_subj = [q for q in candidates if q.get("subject") == subj]
            if by_subj:
                candidates = by_subj
        if not candidates:
            return None
        return random.choice(candidates)

    pool = [q for q in BANK if q.get("exam") == exam] if exam in ("OGE", "EGE") else list(BANK)
    if subj and subj not in ("ALL", "NONE"):
        filtered = [q for q in pool if q.get("subject") == subj]
        if filtered:
            pool = filtered
    if not pool:
        pool = BANK

    return random.choice(pool)


def format_question_card(q: Dict[str, Any]) -> str:
    exam_label = "ЕГЭ-2026" if q.get("exam") == "EGE" else "ОГЭ-2026"
    diff = esc(q.get("difficulty", "Средний"))
    return (
        f"📘 <b>{esc(q.get('variant_label'))} • {exam_label} • {esc(q.get('subject'))}</b>\n"
        f"№ задания: <b>{esc(str(q.get('task_number')))}</b> | Сложность: <b>{diff}</b> | Код ФИПИ: <code>{esc(q.get('fipi_code', '—'))}</code>\n"
        f"Тема: <i>{esc(q.get('topic'))}</i>\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"{q['question']}\n\n"
        "✍️ <i>Напиши ответ следующим сообщением.</i>"
    )


def question_inline_kb(qid: str, hints_used: int) -> InlineKeyboardMarkup:
    if hints_used < 3:
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text=f"💡 Подсказка ({hints_used + 1}/3)", callback_data=f"hint:{qid}"),
                    InlineKeyboardButton(text="⏭ Пропустить", callback_data=f"skip:{qid}"),
                ]
            ]
        )
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🔓 Показать ответ и разбор", callback_data=f"reveal:{qid}"),
                InlineKeyboardButton(text="⏭ Пропустить", callback_data=f"skip:{qid}"),
            ]
        ]
    )


async def send_next_question(message: Message, state: FSMContext, user_row: sqlite3.Row, mistakes_only: bool = False) -> None:
    if not is_ready_to_solve(user_row):
        await state.clear()
        await send_selection_required_prompt(message, user_row)
        return

    q = pick_random_question(user_row, mistakes_only=mistakes_only)
    if not q:
        await state.clear()
        await message.answer(
            "🎉 Ошибок по выбранному направлению пока нет! Жми <b>«📝 Новое задание»</b>.",
            parse_mode="HTML",
            reply_markup=main_kb(),
        )
        return

    await state.set_state(TrainerStates.waiting_answer)
    await state.update_data(active_question_id=q["id"], hints_used=0, mistakes_only=mistakes_only)

    caption = format_question_card(q)
    kb = question_inline_kb(q["id"], hints_used=0)
    img_url = q.get("image_url")

    if img_url:
        try:
            await message.answer_photo(
                photo=img_url,
                caption=caption,
                parse_mode="HTML",
                reply_markup=kb,
            )
            return
        except Exception:
            logging.warning("Не удалось отправить картинку по URL %s, отправляем текстом", img_url)

    await message.answer(caption, parse_mode="HTML", reply_markup=kb)


def format_current_choice(user_row: sqlite3.Row) -> str:
    exam = (user_row["exam_mode"] or "").strip()
    subj = (user_row["subject_filter"] or "").strip()
    if exam not in ("OGE", "EGE"):
        return "не выбран"
    e_str = exam_name_ru(exam)
    if not subj or subj == "NONE":
        return f"{e_str} (предмет не выбран)"
    s_str = f"Все предметы {e_str}" if subj == "ALL" else f"{subj} ({e_str})"
    return s_str


@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    user = message.from_user
    if not user:
        return
    row = db.ensure_user(user.id, user.username, user.full_name)

    text = (
        "🎓 <b>ТРЕНАЖЁР ОГЭ / ЕГЭ • БАНК ФИПИ (2026)</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Актуальные тренировочные задания формата 2026 года разного уровня сложности — от базовых до повышенных, "
        "мгновенная проверка ответов, разбор решений и персональная работа над ошибками.\n\n"
        f"Текущий выбор: <b>{esc(format_current_choice(row))}</b>\n"
        "👇 Нажми кнопку ниже, чтобы выбрать экзамен и предмет:"
    )
    await message.answer(text, parse_mode="HTML", reply_markup=choose_subject_inline_kb())
    await message.answer("Панель управления:", reply_markup=main_kb())


@dp.callback_query(F.data == "choose_exam_step")
async def cb_choose_exam_step(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.answer()
    if callback.message:
        await callback.message.answer(
            "🎯 <b>Что вы сдаёте — ОГЭ или ЕГЭ?</b>\n"
            "Выберите экзамен, чтобы открыть список предметов:",
            parse_mode="HTML",
            reply_markup=exam_choice_kb(),
        )


@dp.message(F.text == "📚 Выбрать предмет")
async def btn_choose_subject(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "🎯 <b>Что вы сдаёте — ОГЭ или ЕГЭ?</b>\n"
        "Выберите экзамен, чтобы открыть список предметов:",
        parse_mode="HTML",
        reply_markup=exam_choice_kb(),
    )


@dp.callback_query(F.data.startswith("pick_exam:"))
async def cb_pick_exam(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.data:
        return
    exam_code = callback.data.split(":", 1)[1]
    if exam_code not in ("OGE", "EGE"):
        await callback.answer("Неверный выбор", show_alert=True)
        return

    await state.clear()
    db.ensure_user(callback.from_user.id, callback.from_user.username, callback.from_user.full_name)
    db.set_exam_only(callback.from_user.id, exam_code)

    exam_label = exam_name_ru(exam_code)
    await callback.answer(f"Выбрано: {exam_label}")
    if callback.message:
        await callback.message.answer(
            f"📚 <b>Выберите предмет для {exam_label}:</b>",
            parse_mode="HTML",
            reply_markup=subjects_for_exam_kb(exam_code),
        )


@dp.callback_query(F.data.startswith("pick_subj:"))
async def cb_pick_subj(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.data:
        return
    parts = callback.data.split(":", 2)
    if len(parts) != 3:
        await callback.answer("Ошибка выбора", show_alert=True)
        return

    _, exam_code, subj = parts
    db.ensure_user(callback.from_user.id, callback.from_user.username, callback.from_user.full_name)
    db.set_exam_and_subject(callback.from_user.id, exam_code, subj)
    row = db.ensure_user(callback.from_user.id, callback.from_user.username, callback.from_user.full_name)

    exam_label = exam_name_ru(exam_code)
    subj_label = f"Все предметы ({exam_label})" if subj == "ALL" else f"{subj} ({exam_label})"

    await callback.answer(f"Выбрано: {subj_label}")
    if callback.message:
        await callback.message.answer(
            f"✅ Выбрано: <b>{esc(subj_label)}</b>. Начинаем!",
            parse_mode="HTML",
            reply_markup=main_kb(),
        )
        await send_next_question(callback.message, state, row, mistakes_only=False)


@dp.message(F.text == "📝 Новое задание")
@dp.message(Command("task"))
async def btn_new_task(message: Message, state: FSMContext) -> None:
    user = message.from_user
    if not user:
        return
    row = db.ensure_user(user.id, user.username, user.full_name)
    if not is_ready_to_solve(row):
        await state.clear()
        await send_selection_required_prompt(message, row)
        return
    await send_next_question(message, state, row, mistakes_only=False)


@dp.message(F.text == "🎯 Работа над ошибками")
async def btn_mistakes(message: Message, state: FSMContext) -> None:
    user = message.from_user
    if not user:
        return
    row = db.ensure_user(user.id, user.username, user.full_name)
    if not is_ready_to_solve(row):
        await state.clear()
        await send_selection_required_prompt(message, row)
        return
    await send_next_question(message, state, row, mistakes_only=True)


@dp.message(F.text == "📊 Моя статистика")
@dp.message(Command("stats"))
async def btn_stats(message: Message) -> None:
    user = message.from_user
    if not user:
        return
    row = db.ensure_user(user.id, user.username, user.full_name)
    solved = row["solved_total"]
    correct = row["correct_total"]
    accuracy = round((correct / solved) * 100) if solved else 0
    await message.answer(
        "📊 <b>ПРОГРЕСС ПОДГОТОВКИ (2026)</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"Направление: <b>{esc(format_current_choice(row))}</b>\n"
        f"Решено заданий: <b>{solved}</b>\n"
        f"Правильных ответов: <b>{correct}</b>\n"
        f"Точность: <b>{accuracy}%</b>\n"
        f"Текущая серия: <b>{row['streak']}</b>  |  Рекорд серии: <b>{row['best_streak']}</b>",
        parse_mode="HTML",
        reply_markup=main_kb(),
    )


@dp.callback_query(F.data.startswith("hint:"))
async def cb_hint(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.data:
        return
    qid = callback.data.split(":", 1)[1]
    q = BANK_BY_ID.get(qid)
    if not q:
        await callback.answer("Задание не найдено", show_alert=True)
        return

    data = await state.get_data()
    hints_used = int(data.get("hints_used", 0))
    hints_list: List[str] = q.get("hints") or []

    if hints_used >= 3:
        await callback.answer("Все 3 подсказки уже открыты!", show_alert=True)
        return

    new_hints_used = hints_used + 1
    await state.update_data(hints_used=new_hints_used)
    hint_text = hints_list[new_hints_used - 1] if new_hints_used <= len(hints_list) else "Внимательно проверь условие."

    await callback.answer(f"Подсказка {new_hints_used}/3")
    if callback.message:
        suffix = (
            "\n🔓 <i>Все 3 подсказки открыты — теперь можно посмотреть ответ и разбор.</i>"
            if new_hints_used == 3
            else ""
        )
        await callback.message.answer(
            f"💡 <b>{esc(q['variant_label'])} • Подсказка {new_hints_used}/3:</b>\n{esc(hint_text)}{suffix}",
            parse_mode="HTML",
            reply_markup=question_inline_kb(qid, hints_used=new_hints_used),
        )


@dp.callback_query(F.data.startswith("reveal:"))
async def cb_reveal(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.data:
        return
    qid = callback.data.split(":", 1)[1]
    q = BANK_BY_ID.get(qid)
    if not q:
        await callback.answer("Задание не найдено", show_alert=True)
        return

    data = await state.get_data()
    hints_used = int(data.get("hints_used", 0))
    if hints_used < 3:
        await callback.answer(f"Сначала открой все 3 подсказки ({hints_used}/3)!", show_alert=True)
        return

    await state.clear()
    await callback.answer()
    if callback.message:
        canonical = esc(q.get("canonical_answer") or (q.get("accepted_answers") or ["—"])[0])
        next_kb = InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="➡️ Следующее задание", callback_data="next_q")]]
        )
        await callback.message.answer(
            f"🔓 <b>{esc(q['variant_label'])} • ОТВЕТ И РАЗБОР</b>\n"
            f"Правильный ответ: <b>{canonical}</b>\n\n"
            f"{q.get('explanation', '')}",
            parse_mode="HTML",
            reply_markup=next_kb,
        )


@dp.callback_query(F.data.startswith("skip:"))
async def cb_skip(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user:
        return
    row = db.ensure_user(callback.from_user.id, callback.from_user.username, callback.from_user.full_name)
    await callback.answer("Пропущено")
    if callback.message:
        await send_next_question(callback.message, state, row, mistakes_only=False)


@dp.message(TrainerStates.waiting_answer)
async def handle_answer(message: Message, state: FSMContext) -> None:
    user = message.from_user
    if not user or not message.text:
        return

    row = db.ensure_user(user.id, user.username, user.full_name)
    if not is_ready_to_solve(row):
        await state.clear()
        await send_selection_required_prompt(message, row)
        return

    data = await state.get_data()
    qid = data.get("active_question_id")
    hints_used = int(data.get("hints_used", 0))
    q = BANK_BY_ID.get(qid) if qid else None
    if not q:
        await state.clear()
        await message.answer("Нажми <b>«📝 Новое задание»</b>.", parse_mode="HTML", reply_markup=main_kb())
        return

    user_norm = normalize_answer(message.text)
    accepted_norms = {normalize_answer(ans) for ans in q.get("accepted_answers", [])}
    is_correct = user_norm in accepted_norms

    updated_row = db.record_attempt(user.id, q["id"], message.text, is_correct=is_correct, hints_used=hints_used)
    await state.clear()

    if is_correct:
        verdict = (
            f"✅ <b>{esc(q['variant_label'])} — ПРАВИЛЬНО!</b>\n"
            f"Серия верных ответов: <b>{updated_row['streak']}</b>\n\n"
            f"{q.get('explanation', '')}"
        )
    else:
        canonical = esc(q.get("canonical_answer") or (q.get("accepted_answers") or ["—"])[0])
        verdict = (
            f"❌ <b>{esc(q['variant_label'])} — НЕВЕРНО.</b>\n"
            f"Твой ответ: <code>{esc(message.text)}</code>\n"
            f"Правильный ответ: <b>{canonical}</b>\n\n"
            f"{q.get('explanation', '')}\n\n"
            f"<i>Задание добавлено в «🎯 Работа над ошибками».</i>"
        )

    next_kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="➡️ Следующее задание", callback_data="next_q")]]
    )
    await message.answer(verdict, parse_mode="HTML", reply_markup=next_kb)


@dp.callback_query(F.data == "next_q")
async def cb_next_q(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user:
        return
    row = db.ensure_user(callback.from_user.id, callback.from_user.username, callback.from_user.full_name)
    await callback.answer()
    if callback.message:
        await send_next_question(callback.message, state, row, mistakes_only=False)


async def main() -> None:
    bot = Bot(token=TOKEN)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
