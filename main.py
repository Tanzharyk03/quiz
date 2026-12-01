# -*- coding: utf-8 -*-
"""
ВИКТОРИНА - мобильное приложение на Python + Kivy

Запуск в PyCharm:
    1) pip install "kivy[base]"
    2) открыть этот файл и нажать Run (Shift+F10)

Что внутри:
    - 10 рубрик по 10 вопросов (словарь QUIZ ниже - можно править и добавлять свои)
    - анимированный фон, плавное появление карточек, нажатия, тряска при ошибке
    - таймер на каждый вопрос (20 секунд), очки за скорость
    - итоговый экран с анимированным кольцом и звёздами
    - рекорды сохраняются в файл progress.json

Для Android: положи файл как main.py и собери APK через buildozer
(requirements = python3,kivy, orientation = portrait).
"""

import json
import math
import os
import random

from kivy.animation import Animation
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import (Color, Ellipse, Line, Mesh, PopMatrix, PushMatrix,
                           Rectangle, RoundedRectangle, Scale, Translate)
from kivy.graphics.texture import Texture
from kivy.metrics import dp, sp
from kivy.properties import ListProperty, NumericProperty
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen, ScreenManager, SlideTransition
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget
from kivy.uix.popup import Popup
from kivy.utils import get_color_from_hex, platform

# ----------------------------------------------------------------------------
#  Настройки и цвета
# ----------------------------------------------------------------------------

QUESTION_TIME = 20  # секунд на один вопрос


def rgba(hex_color, alpha=1.0):
    r, g, b, _ = get_color_from_hex(hex_color)
    return [r, g, b, alpha]


def mix(c1, c2, t):
    return [c1[i] + (c2[i] - c1[i]) * t for i in range(4)]


WHITE = [1, 1, 1, 1]
MUTED = rgba("#9A9AB5")
CARD = rgba("#1D1D30")
ANSWER_BG = rgba("#25253B")
GOOD = rgba("#2ECC71")
BAD = rgba("#FF5C5C")
WARN = rgba("#FFC93C")
GOLD = rgba("#FFC93C")
GOOD_BG = rgba("#1E9E5A")
BAD_BG = rgba("#D64550")

Window.clearcolor = rgba("#0F0F1A")
if platform not in ("android", "ios"):
    Window.size = (380, 720)  # размер телефона для теста на компьютере

# ----------------------------------------------------------------------------
#  Вопросы: (вопрос, ПРАВИЛЬНЫЙ ответ, неверный, неверный, неверный)
#  Правильный ответ всегда первый - варианты перемешиваются при показе.
# ----------------------------------------------------------------------------

QUIZ = [
    {
        "name": "Наука",
        "color": "#6C5CE7",
        "questions": [
            ("Какой химический символ у золота?", "Au", "Ag", "Fe", "Pb"),
            ("Сколько костей в теле взрослого человека?", "206", "186", "226", "256"),
            ("Какой газ преобладает в атмосфере Земли?", "Азот", "Кислород", "Углекислый газ", "Аргон"),
            ("Какова скорость света в вакууме?", "Около 300 000 км/с", "Около 150 000 км/с",
             "Около 30 000 км/с", "Около 1 000 000 км/с"),
            ("Кто сформулировал закон всемирного тяготения?", "Исаак Ньютон", "Галилео Галилей",
             "Альберт Эйнштейн", "Никола Тесла"),
            ("Какой минерал самый твёрдый по шкале Мооса?", "Алмаз", "Кварц", "Корунд", "Топаз"),
            ("В каких единицах измеряется электрическое сопротивление?", "В омах", "В вольтах",
             "В амперах", "В ваттах"),
            ("Какая частица атома имеет отрицательный заряд?", "Электрон", "Протон", "Нейтрон", "Позитрон"),
            ("Какой элемент имеет атомный номер 1?", "Водород", "Гелий", "Литий", "Кислород"),
            ("Как называется процесс, в котором растения создают органические вещества из света, воды и CO2?",
             "Фотосинтез", "Дыхание", "Брожение", "Испарение"),
        ],
    },
    {
        "name": "География",
        "color": "#00B894",
        "questions": [
            ("Какой город является столицей Австралии?", "Канберра", "Сидней", "Мельбурн", "Перт"),
            ("Какой океан самый большой по площади?", "Тихий", "Атлантический", "Индийский",
             "Северный Ледовитый"),
            ("Как называется высочайшая гора мира?", "Эверест (Джомолунгма)", "К2", "Канченджанга", "Монблан"),
            ("Какой город является столицей Казахстана?", "Астана", "Алматы", "Шымкент", "Караганда"),
            ("Какое озеро является самым глубоким в мире?", "Байкал", "Танганьика", "Виктория", "Балхаш"),
            ("На каком материке находится пустыня Сахара?", "В Африке", "В Азии", "В Австралии",
             "В Южной Америке"),
            ("Контуры какой страны напоминают сапог?", "Италии", "Испании", "Греции", "Португалии"),
            ("Какое море отделяет Южную Европу от Северной Африки?", "Средиземное", "Чёрное", "Красное",
             "Балтийское"),
            ("Какая страна самая большая по площади?", "Россия", "Канада", "Китай", "США"),
            ("В какой стране находится древний город Мачу-Пикчу?", "В Перу", "В Мексике", "В Чили",
             "В Боливии"),
        ],
    },
    {
        "name": "История",
        "color": "#E17055",
        "questions": [
            ("В каком году началась Вторая мировая война?", "1939", "1941", "1914", "1936"),
            ("Кто был первым президентом США?", "Джордж Вашингтон", "Томас Джефферсон",
             "Авраам Линкольн", "Джон Адамс"),
            ("В каком году пала Берлинская стена?", "1989", "1991", "1985", "1979"),
            ("Какая древняя цивилизация построила пирамиды в Гизе?", "Египетская", "Цивилизация майя",
             "Шумерская", "Римская"),
            ("Кто возглавил экспедицию, достигшую Америки в 1492 году?", "Христофор Колумб",
             "Америго Веспуччи", "Васко да Гама", "Фернан Магеллан"),
            ("Как назывался древний торговый путь из Китая в Европу?", "Великий шёлковый путь",
             "Янтарный путь", "Путь из варяг в греки", "Королевская дорога"),
            ("В каком году распался СССР?", "1991", "1989", "1993", "1986"),
            ("Кто считается первым императором Древнего Рима?", "Октавиан Август", "Юлий Цезарь",
             "Нерон", "Траян"),
            ("Какое событие произошло в 1066 году?", "Битва при Гастингсе", "Битва при Ватерлоо",
             "Падение Константинополя", "Подписание Магна Карты"),
            ("Кто создал Монгольскую империю в начале XIII века?", "Чингисхан", "Тамерлан", "Аттила",
             "Батый"),
        ],
    },
    {
        "name": "Космос",
        "color": "#0984E3",
        "questions": [
            ("Какая планета самая большая в Солнечной системе?", "Юпитер", "Сатурн", "Нептун", "Земля"),
            ("Кто первым в мире полетел в космос?", "Юрий Гагарин", "Алан Шепард", "Нил Армстронг",
             "Герман Титов"),
            ("Какая планета ближе всего к Солнцу?", "Меркурий", "Венера", "Марс", "Земля"),
            ("Какую планету называют «красной»?", "Марс", "Венера", "Юпитер", "Меркурий"),
            ("Как называется галактика, в которой находится Солнечная система?", "Млечный Путь",
             "Андромеда", "Треугольника", "Сомбреро"),
            ("Сколько планет в Солнечной системе по современной классификации?", "8", "9", "7", "10"),
            ("Кто первым в истории ступил на поверхность Луны?", "Нил Армстронг", "Базз Олдрин",
             "Юрий Гагарин", "Майкл Коллинз"),
            ("Как называется космодром, расположенный в Казахстане?", "Байконур", "Плесецк", "Восточный",
             "Куру"),
            ("У какой планеты самая заметная система колец?", "У Сатурна", "У Марса", "У Земли",
             "У Меркурия"),
            ("За сколько минут примерно свет от Солнца доходит до Земли?", "Около 8 минут",
             "Около 1 минуты", "Около 30 минут", "Около 2 часов"),
        ],
    },
    {
        "name": "Животные",
        "color": "#F39C12",
        "questions": [
            ("Какое животное самое большое на Земле?", "Синий кит", "Африканский слон", "Жираф",
             "Белая акула"),
            ("Сколько ног у паука?", "8", "6", "10", "4"),
            ("Какое наземное животное быстрее всех бегает?", "Гепард", "Лев", "Антилопа", "Страус"),
            ("Какое млекопитающее способно к настоящему полёту?", "Летучая мышь", "Белка-летяга",
             "Сумчатая летяга", "Колуго"),
            ("Какая нелетающая птица обитает в Антарктиде?", "Пингвин", "Страус", "Киви", "Эму"),
            ("Какое животное является символом Австралии и передвигается прыжками?", "Кенгуру", "Коала",
             "Вомбат", "Тасманский дьявол"),
            ("Сколько сердец у осьминога?", "Три", "Одно", "Два", "Восемь"),
            ("У какого животного самая длинная шея?", "У жирафа", "У верблюда", "У страуса", "У лебедя"),
            ("Чем питаются коалы?", "Листьями эвкалипта", "Бамбуком", "Травой", "Рыбой"),
            ("К какому классу животных относятся дельфины?", "Млекопитающие", "Рыбы", "Земноводные",
             "Рептилии"),
        ],
    },
    {
        "name": "Кино",
        "color": "#E84393",
        "questions": [
            ("Кто снял фильм «Титаник» (1997)?", "Джеймс Кэмерон", "Стивен Спилберг",
             "Кристофер Нолан", "Ридли Скотт"),
            ("Как называется школа магии, где учится Гарри Поттер?", "Хогвартс", "Дурмстранг",
             "Шармбатон", "Ильверморни"),
            ("Какой южнокорейский фильм первым из неанглоязычных получил «Оскар» как лучший фильм?",
             "«Паразиты»", "«Олдбой»", "«Поезд в Пусан»", "«Мать»"),
            ("Кто сыграл капитана Джека Воробья в «Пиратах Карибского моря»?", "Джонни Депп",
             "Орландо Блум", "Брэд Питт", "Том Круз"),
            ("Какая студия создала мультфильм «История игрушек»?", "Pixar", "DreamWorks",
             "Illumination", "Blue Sky"),
            ("Кто режиссёр фильмов «Начало» и «Интерстеллар»?", "Кристофер Нолан", "Дени Вильнёв",
             "Дэвид Финчер", "Квентин Тарантино"),
            ("В какой стране снимали трилогию «Властелин колец» Питера Джексона?", "В Новой Зеландии",
             "В Ирландии", "В Канаде", "В Исландии"),
            ("Как зовут львёнка - героя мультфильма «Король Лев»?", "Симба", "Муфаса", "Шрам", "Тимон"),
            ("В каком фильме главного героя зовут Нео?", "«Матрица»", "«Начало»", "«Терминатор»",
             "«Пятый элемент»"),
            ("Кто снял фильм «Крёстный отец»?", "Фрэнсис Форд Коппола", "Мартин Скорсезе",
             "Брайан Де Пальма", "Сидни Люмет"),
        ],
    },
    {
        "name": "Музыка",
        "color": "#A55EEA",
        "questions": [
            ("Сколько струн у классической гитары?", "6", "4", "7", "12"),
            ("Кто автор «Лунной сонаты»?", "Людвиг ван Бетховен", "Вольфганг Моцарт", "Иоганн Бах",
             "Фредерик Шопен"),
            ("Как называется казахский двухструнный щипковый инструмент?", "Домбра", "Кобыз", "Сыбызгы",
             "Жетыген"),
            ("Кто написал балет «Лебединое озеро»?", "Пётр Чайковский", "Сергей Прокофьев",
             "Игорь Стравинский", "Михаил Глинка"),
            ("Сколько основных нот в музыкальной октаве (без диезов и бемолей)?", "7", "5", "8", "12"),
            ("Как называется человек, управляющий оркестром?", "Дирижёр", "Конферансье", "Режиссёр",
             "Аранжировщик"),
            ("К какой группе инструментов относится скрипка?", "Струнные смычковые", "Духовые",
             "Ударные", "Клавишные"),
            ("Из какой страны родом группа The Beatles?", "Из Великобритании", "Из США", "Из Ирландии",
             "Из Австралии"),
            ("Какого исполнителя называют «королём поп-музыки»?", "Майкла Джексона", "Элвиса Пресли",
             "Принса", "Фредди Меркьюри"),
            ("Какой термин в музыке означает быстрый темп?", "Аллегро", "Адажио", "Анданте", "Ларго"),
        ],
    },
    {
        "name": "Литература",
        "color": "#D63031",
        "questions": [
            ("Кто автор романа «Война и мир»?", "Лев Толстой", "Фёдор Достоевский", "Антон Чехов",
             "Иван Тургенев"),
            ("Кто написал роман-эпопею «Путь Абая»?", "Мухтар Ауэзов", "Ильяс Есенберлин",
             "Сакен Сейфуллин", "Габит Мусрепов"),
            ("Кто автор трагедии «Гамлет»?", "Уильям Шекспир", "Кристофер Марло", "Чарльз Диккенс",
             "Джон Мильтон"),
            ("Как зовут главного героя романа «Преступление и наказание»?", "Родион Раскольников",
             "Пьер Безухов", "Евгений Онегин", "Григорий Печорин"),
            ("Кто написал роман в стихах «Евгений Онегин»?", "Александр Пушкин", "Михаил Лермонтов",
             "Николай Гоголь", "Фёдор Тютчев"),
            ("Кто автор антиутопии «1984»?", "Джордж Оруэлл", "Олдос Хаксли", "Рэй Брэдбери",
             "Герберт Уэллс"),
            ("Какой писатель создал детектива Шерлока Холмса?", "Артур Конан Дойл", "Агата Кристи",
             "Эдгар По", "Жюль Верн"),
            ("Кто написал сказку «Маленький принц»?", "Антуан де Сент-Экзюпери", "Ганс Христиан Андерсен",
             "Льюис Кэрролл", "Астрид Линдгрен"),
            ("Кто автор романа «Мастер и Маргарита»?", "Михаил Булгаков", "Борис Пастернак",
             "Владимир Набоков", "Максим Горький"),
            ("Кто написал повесть «Старик и море»?", "Эрнест Хемингуэй", "Джон Стейнбек", "Марк Твен",
             "Джек Лондон"),
        ],
    },
    {
        "name": "Спорт",
        "color": "#00CEC9",
        "questions": [
            ("Сколько игроков одной команды одновременно на футбольном поле (с вратарём)?", "11", "10",
             "9", "12"),
            ("В какой стране прошли первые современные Олимпийские игры в 1896 году?", "В Греции",
             "Во Франции", "В США", "В Англии"),
            ("Сколько колец на олимпийском флаге?", "5", "4", "6", "7"),
            ("Какой теннисный турнир Большого шлема проходит на траве?", "Уимблдон", "Ролан Гаррос",
             "US Open", "Australian Open"),
            ("В каком виде спорта играют шайбой?", "В хоккее", "В гольфе", "В бейсболе", "В регби"),
            ("Сколько очков приносит бросок из-за трёхочковой линии в баскетболе?", "3", "2", "4", "1"),
            ("Какая сборная выиграла чемпионат мира по футболу 2022 года?", "Аргентина", "Франция",
             "Бразилия", "Хорватия"),
            ("Какой казахстанский боксёр известен под прозвищем GGG?", "Геннадий Головкин",
             "Серик Сапиев", "Данияр Елеусинов", "Василий Жиров"),
            ("Какова длина марафонской дистанции?", "42,195 км", "21,1 км", "50 км", "36,6 км"),
            ("Каким видом спорта прославился Усэйн Болт?", "Лёгкой атлетикой", "Плаванием", "Футболом",
             "Велоспортом"),
        ],
    },
    {
        "name": "IT и технологии",
        "color": "#3742FA",
        "questions": [
            ("Что означает аббревиатура CPU?", "Центральный процессор", "Графический процессор",
             "Оперативная память", "Жёсткий диск"),
            ("Какой язык программирования назван в честь британского комик-шоу Monty Python?", "Python",
             "Java", "Ruby", "Swift"),
            ("Сколько бит в одном байте?", "8", "4", "16", "10"),
            ("Что означает аббревиатура HTML?", "Язык гипертекстовой разметки", "Язык каскадных стилей",
             "Язык структурированных запросов", "Язык описания баз данных"),
            ("Кто основал Microsoft вместе с Полом Алленом?", "Билл Гейтс", "Стив Джобс",
             "Марк Цукерберг", "Илон Маск"),
            ("Какая мобильная ОС от Google построена на ядре Linux?", "Android", "iOS", "Windows Phone",
             "Symbian"),
            ("Какой протокол используется для защищённой передачи веб-страниц?", "HTTPS", "FTP", "SMTP",
             "DHCP"),
            ("Какая из этих систем предназначена для контроля версий кода?", "Git", "Docker", "Nginx",
             "Redis"),
            ("Как расшифровывается SQL?", "Structured Query Language", "Standard Quality Logic",
             "Sequential Query Link", "Simple Queue Language"),
            ("Кто создал ядро операционной системы Linux?", "Линус Торвальдс", "Ричард Столлман",
             "Деннис Ритчи", "Гвидо ван Россум"),
        ],
    },
]

# ----------------------------------------------------------------------------
#  Вспомогательные функции и базовые виджеты
# ----------------------------------------------------------------------------


def label(text="", size=16, color=WHITE, bold=False, halign="left", valign="middle", **kw):
    """Label, у которого текст переносится по ширине и выравнивается внутри виджета."""
    lb = Label(text=text, font_size=sp(size), color=color, bold=bold,
               halign=halign, valign=valign, **kw)
    lb.bind(size=lambda inst, val: setattr(inst, "text_size", val))
    return lb


def pop_in(widget, delay=0.0, dy=-36, duration=0.45):
    """Плавное появление: прозрачность + выезд снизу (если у виджета есть ty)."""
    widget.opacity = 0
    has_ty = hasattr(widget, "ty")
    if has_ty:
        widget.ty = dp(dy)

    def go(_dt):
        props = {"opacity": 1}
        if has_ty:
            props["ty"] = 0
        Animation(d=duration, t="out_cubic", **props).start(widget)

    Clock.schedule_once(go, delay)


def shake(widget):
    amp = dp(10)
    anim = (Animation(tx=amp, d=0.05) + Animation(tx=-amp, d=0.07) +
            Animation(tx=amp * 0.6, d=0.06) + Animation(tx=0, d=0.06))
    anim.start(widget)


def glow_texture(size=64):
    """Мягкое радиальное пятно для анимированного фона."""
    tex = Texture.create(size=(size, size), colorfmt="rgba")
    buf = bytearray()
    c = (size - 1) / 2.0
    for y in range(size):
        for x in range(size):
            d = math.hypot(x - c, y - c) / c
            a = max(0.0, 1.0 - d)
            a = a * a
            buf += bytes((255, 255, 255, int(255 * a)))
    tex.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
    tex.mag_filter = "linear"
    tex.min_filter = "linear"
    return tex


class Blobs(Widget):
    """Медленно плывущие цветные пятна на заднем плане."""

    def __init__(self, colors, **kw):
        super().__init__(**kw)
        self.tex = glow_texture()
        self.t = 0.0
        self.blobs = []
        with self.canvas:
            for i, col in enumerate(colors):
                c = Color(*rgba(col, 0.30))
                r = Rectangle(texture=self.tex, size=(10, 10))
                self.blobs.append((r, random.uniform(0, 6.28), 0.14 + 0.05 * i))
        Clock.schedule_interval(self._tick, 1 / 30.0)

    def _tick(self, dt):
        self.t += dt
        w, h = self.size
        for i, (rect, phase, speed) in enumerate(self.blobs):
            d = max(w, h) * (0.95 - 0.1 * i)
            rect.size = (d, d)
            x = w * (0.5 + 0.45 * math.sin(self.t * speed + phase)) - d / 2
            y = h * (0.5 + 0.45 * math.cos(self.t * speed * 1.3 + phase * 1.7)) - d / 2
            rect.pos = (x, y)


class Card(BoxLayout):
    """Скруглённая карточка. Свойства tx, ty, sc можно анимировать (сдвиг и масштаб)."""
    bg = ListProperty(CARD)
    radius = NumericProperty(dp(20))
    tx = NumericProperty(0)
    ty = NumericProperty(0)
    sc = NumericProperty(1)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            PushMatrix()
            self._translate = Translate(0, 0)
            self._scale = Scale(1, 1, 1)
            self._color = Color(*self.bg)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self.radius])
        with self.canvas.after:
            PopMatrix()
        self.bind(pos=self._sync, size=self._sync, bg=self._sync, radius=self._sync,
                  tx=self._sync, ty=self._sync, sc=self._sync)
        self._sync()

    def _sync(self, *_):
        self._rect.pos = self.pos
        self._rect.size = self.size
        self._rect.radius = [self.radius]
        self._color.rgba = self.bg
        self._translate.x = self.tx
        self._translate.y = self.ty
        self._scale.origin = self.center
        self._scale.xyz = (self.sc, self.sc, 1)


class PressCard(ButtonBehavior, Card):
    """Карточка-кнопка с эффектом нажатия."""

    def on_press(self):
        Animation.cancel_all(self, "sc")
        Animation(sc=0.96, d=0.08, t="out_quad").start(self)

    def on_release(self):
        Animation.cancel_all(self, "sc")
        Animation(sc=1.0, d=0.28, t="out_back").start(self)


class Badge(Label):
    """Круглая плашка с текстом (номер рубрики, буква ответа)."""
    fill = ListProperty([1, 1, 1, 0.2])

    def __init__(self, **kw):
        super().__init__(**kw)
        with self.canvas.before:
            self._c = Color(*self.fill)
            self._e = Ellipse(pos=self.pos, size=self.size)
        self.bind(pos=self._upd, size=self._upd, fill=self._upd)

    def _upd(self, *_):
        d = min(self.width, self.height)
        self._e.size = (d, d)
        self._e.pos = (self.center_x - d / 2, self.center_y - d / 2)
        self._c.rgba = self.fill


class Bar(Widget):
    """Скруглённая полоса прогресса (value от 0 до 1)."""
    value = NumericProperty(0)
    fill = ListProperty(rgba("#6C5CE7"))
    track = ListProperty([1, 1, 1, 0.10])

    def __init__(self, **kw):
        super().__init__(**kw)
        with self.canvas:
            self._tc = Color(*self.track)
            self._tr = RoundedRectangle()
            self._fc = Color(*self.fill)
            self._fr = RoundedRectangle()
        self.bind(pos=self._upd, size=self._upd, value=self._upd,
                  fill=self._upd, track=self._upd)

    def _upd(self, *_):
        r = self.height / 2.0
        self._tc.rgba = self.track
        self._tr.pos = self.pos
        self._tr.size = self.size
        self._tr.radius = [r]
        v = max(0.0, min(1.0, self.value))
        w = 0 if v <= 0 else max(self.height, self.width * v)
        self._fc.rgba = self.fill
        self._fr.pos = self.pos
        self._fr.size = (w, self.height)
        self._fr.radius = [r]


class Ring(Widget):
    """Круговой индикатор результата."""
    value = NumericProperty(0)
    color = ListProperty(rgba("#6C5CE7"))

    def __init__(self, **kw):
        super().__init__(**kw)
        thick = dp(12)
        with self.canvas:
            Color(1, 1, 1, 0.09)
            self._track = Line(circle=(0, 0, 1), width=thick)
            self._fc = Color(*self.color)
            self._arc = Line(circle=(0, 0, 1, 0, 1), width=thick, cap="round")
        self.bind(pos=self._upd, size=self._upd, value=self._upd, color=self._upd)

    def _upd(self, *_):
        cx, cy = self.center
        r = min(self.width, self.height) / 2.0 - dp(10)
        v = max(0.0, min(1.0, self.value))
        self._track.circle = (cx, cy, r)
        self._fc.rgba = self.color if v > 0.004 else [0, 0, 0, 0]
        self._arc.circle = (cx, cy, r, 0, max(1.0, 360.0 * v))


def star_points(cx, cy, radius):
    inner = radius * 0.45
    verts = [cx, cy, 0, 0]
    for i in range(11):
        ang = math.radians(90 - i * 36)
        rad = radius if i % 2 == 0 else inner
        verts += [cx + rad * math.cos(ang), cy + rad * math.sin(ang), 0, 0]
    return verts, list(range(12))


class Star(Widget):
    """Звезда: серая подложка + золотая, которая «выскакивает» (sc 0 -> 1)."""
    sc = NumericProperty(0)

    def __init__(self, **kw):
        super().__init__(**kw)
        with self.canvas:
            Color(1, 1, 1, 0.13)
            self._base = Mesh(mode="triangle_fan")
            Color(*GOLD)
            self._lit = Mesh(mode="triangle_fan")
        self.bind(pos=self._upd, size=self._upd, sc=self._upd)

    def _upd(self, *_):
        cx, cy = self.center
        radius = min(self.size) / 2.0
        v, i = star_points(cx, cy, radius)
        self._base.vertices, self._base.indices = v, i
        v, i = star_points(cx, cy, radius * max(self.sc, 0.001))
        self._lit.vertices, self._lit.indices = v, i


# ----------------------------------------------------------------------------
#  Главный экран
# ----------------------------------------------------------------------------


class CategoryCard(PressCard):
    def __init__(self, index, cat, **kw):
        super().__init__(orientation="vertical", padding=dp(14), spacing=dp(2),
                         bg=rgba(cat["color"]), radius=dp(22), **kw)
        self.index = index
        top = BoxLayout(size_hint_y=0.45)
        top.add_widget(Widget())
        top.add_widget(Badge(text="%02d" % (index + 1), font_size=sp(14), bold=True,
                             size_hint=(None, 1), width=dp(42)))
        self.add_widget(top)
        self.add_widget(label(cat["name"], 16, bold=True, size_hint_y=0.33))
        self.meta = label("", 12, color=[1, 1, 1, 0.85], size_hint_y=0.22)
        self.add_widget(self.meta)
        self.set_best(None)

    def set_best(self, best):
        if best is None:
            self.meta.text = "10 вопросов"
        else:
            self.meta.text = "Лучший: %d/10" % best


class HomeScreen(Screen):
    def __init__(self, **kw):
        super().__init__(name="home", **kw)
        root = BoxLayout(orientation="vertical", padding=[dp(18), dp(28), dp(18), 0], spacing=dp(4))
        self.title = label("Викторина", 36, bold=True, size_hint_y=None, height=dp(52))
        self.subtitle = label("Выбери рубрику и проверь свои знания", 14, color=MUTED,
                              size_hint_y=None, height=dp(24))
        self.stats = label("", 13, color=rgba("#B8B8D0"), size_hint_y=None, height=dp(28))
        root.add_widget(self.title)
        root.add_widget(self.subtitle)
        root.add_widget(self.stats)

        self.reset_button = PressCard(
            size_hint_y=None, height=dp(44),
            bg=rgba("#3A2634"), radius=dp(14)
        )
        self.reset_button.add_widget(
            label("Сбросить весь прогресс", 14, bold=True, halign="center")
        )
        self.reset_button.bind(on_release=self._confirm_reset)
        root.add_widget(self.reset_button)

        scroll = ScrollView(do_scroll_x=False, bar_width=0)
        self.grid = GridLayout(cols=2, spacing=dp(12), padding=[0, dp(10), 0, dp(24)],
                               size_hint_y=None)
        self.grid.bind(minimum_height=self.grid.setter("height"))
        self.cards = []
        for i, cat in enumerate(QUIZ):
            card = CategoryCard(i, cat, size_hint_y=None, height=dp(136))
            card.bind(on_release=self._open)
            self.grid.add_widget(card)
            self.cards.append(card)
        scroll.add_widget(self.grid)
        root.add_widget(scroll)
        self.add_widget(root)

    def _open(self, card):
        App.get_running_app().start_quiz(card.index)

    def _confirm_reset(self, *_):
        content = BoxLayout(orientation="vertical", spacing=dp(14), padding=dp(18))
        content.add_widget(label(
            "Удалить все рекорды и очки? Это действие нельзя отменить.",
            16, halign="center"
        ))

        buttons = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(10))
        cancel = PressCard(bg=[1, 1, 1, 0.10], radius=dp(14))
        cancel.add_widget(label("Отмена", 15, bold=True, halign="center"))
        confirm = PressCard(bg=rgba("#D64550"), radius=dp(14))
        confirm.add_widget(label("Удалить", 15, bold=True, halign="center"))
        buttons.add_widget(cancel)
        buttons.add_widget(confirm)
        content.add_widget(buttons)

        popup = Popup(
            title="Сброс прогресса",
            content=content,
            size_hint=(0.88, None),
            height=dp(220),
            auto_dismiss=False
        )
        cancel.bind(on_release=lambda *_: popup.dismiss())

        def reset(*_):
            app = App.get_running_app()
            app.progress = {}
            app._save()
            popup.dismiss()
            self.on_pre_enter()

        confirm.bind(on_release=reset)
        popup.open()

    def on_pre_enter(self, *_):
        app = App.get_running_app()
        played, total = 0, 0
        for i, card in enumerate(self.cards):
            info = app.progress.get(str(i))
            card.set_best(info["best"] if info else None)
            if info:
                played += 1
                total += info.get("points", 0)
        self.stats.text = "Сыграно: %d из %d  |  Очки: %d" % (played, len(QUIZ), total)
        pop_in(self.title, 0.0)
        pop_in(self.subtitle, 0.08)
        pop_in(self.stats, 0.14)
        for i, card in enumerate(self.cards):
            pop_in(card, 0.15 + 0.06 * i)


# ----------------------------------------------------------------------------
#  Экран вопроса
# ----------------------------------------------------------------------------


class AnswerButton(PressCard):
    def __init__(self, letter, **kw):
        super().__init__(orientation="horizontal", padding=[dp(12), dp(8)], spacing=dp(12),
                         bg=ANSWER_BG, radius=dp(18), **kw)
        self.answer = ""
        self.badge = Badge(text=letter, bold=True, font_size=sp(16), size_hint=(None, 1), width=dp(38),
                           fill=[1, 1, 1, 0.12])
        self.lbl = label("", 17, halign="left")
        self.add_widget(self.badge)
        self.add_widget(self.lbl)

    def reset(self, text):
        Animation.cancel_all(self)
        self.answer = text
        self.lbl.text = text
        self.bg = ANSWER_BG
        self.sc = 1
        self.tx = 0
        self.opacity = 1
        self.badge.fill = [1, 1, 1, 0.12]

    def flash(self, good):
        Animation(bg=GOOD_BG if good else BAD_BG, d=0.25).start(self)
        self.badge.fill = [1, 1, 1, 0.30]
        if good:
            (Animation(sc=1.05, d=0.12) + Animation(sc=1.0, d=0.28, t="out_back")).start(self)
        else:
            shake(self)

    def dim(self):
        Animation(opacity=0.4, d=0.3).start(self)


class QuizScreen(Screen):
    def __init__(self, **kw):
        super().__init__(name="quiz", **kw)
        self.cat_index = 0
        self.qid = 0
        self.locked = True
        self._next_event = None
        self.questions = []
        self.i = 0
        self.correct = 0
        self.points = 0
        self.right_text = ""

        self.layer = FloatLayout()
        main = BoxLayout(orientation="vertical", padding=[dp(18), dp(24), dp(18), dp(18)],
                         spacing=dp(10))

        # верхняя строка
        head = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(12))
        back = PressCard(size_hint=(None, None), size=(dp(44), dp(44)),
                         bg=[1, 1, 1, 0.09], radius=dp(22))
        back.add_widget(label("<", 22, bold=True, halign="center"))
        back.bind(on_release=lambda *_: App.get_running_app().quit_quiz())
        self.cat_label = label("", 19, bold=True)
        self.counter = label("1/10", 16, color=MUTED, halign="right", size_hint_x=None, width=dp(56))
        head.add_widget(back)
        head.add_widget(self.cat_label)
        head.add_widget(self.counter)

        # прогресс по вопросам
        self.progress = Bar(size_hint_y=None, height=dp(8))

        # очки и время
        info = BoxLayout(size_hint_y=None, height=dp(24))
        self.score_label = label("Очки: 0", 14, bold=True)
        self.time_label = label(str(QUESTION_TIME), 14, bold=True, halign="right")
        info.add_widget(self.score_label)
        info.add_widget(self.time_label)
        self.timer = Bar(size_hint_y=None, height=dp(6), value=1)
        self.timer.bind(value=self._on_timer)

        # вопрос
        self.q_card = Card(bg=CARD, radius=dp(24), padding=dp(20), size_hint_y=0.32)
        self.q_label = label("", 21, bold=True, halign="center")
        self.q_card.add_widget(self.q_label)

        # ответы
        answers = BoxLayout(orientation="vertical", spacing=dp(10), size_hint_y=0.68)
        self.buttons = []
        for letter in "ABCD":
            b = AnswerButton(letter)
            b.bind(on_release=self.on_answer)
            answers.add_widget(b)
            self.buttons.append(b)

        for w in (head, self.progress, info, self.timer, self.q_card, answers):
            main.add_widget(w)
        self.layer.add_widget(main)
        self.add_widget(self.layer)

    # ----- запуск рубрики -----

    def start(self, cat_index):
        self.stop()
        self.cat_index = cat_index
        cat = QUIZ[cat_index]
        accent = rgba(cat["color"])
        qs = list(cat["questions"])
        random.shuffle(qs)
        self.questions = qs
        self.i = 0
        self.correct = 0
        self.points = 0
        self.cat_label.text = cat["name"]
        self.progress.fill = accent
        self.progress.value = 0
        self.q_card.bg = mix(CARD, accent, 0.28)
        self.score_label.text = "Очки: 0"
        self.show_question()

    def stop(self):
        """Остановить таймер и отложенные переходы (при выходе из рубрики)."""
        self.qid += 1
        self.locked = True
        Animation.cancel_all(self.timer)
        if self._next_event is not None:
            self._next_event.cancel()
            self._next_event = None

    # ----- вопрос -----

    def show_question(self):
        self.qid += 1
        self.locked = False
        text, right, w1, w2, w3 = self.questions[self.i]
        options = [right, w1, w2, w3]
        random.shuffle(options)
        self.right_text = right

        self.counter.text = "%d/%d" % (self.i + 1, len(self.questions))
        Animation.cancel_all(self.progress)
        Animation(value=self.i / float(len(self.questions)), d=0.5, t="out_cubic").start(self.progress)

        self.q_label.text = text
        self.q_label.font_size = sp(22 if len(text) < 55 else 19)
        Animation.cancel_all(self.q_card)
        self.q_card.tx = 0
        pop_in(self.q_card, 0.0)
        for k, btn in enumerate(self.buttons):
            btn.reset(options[k])
            pop_in(btn, 0.12 + 0.07 * k)
        self.start_timer()

    def start_timer(self):
        Animation.cancel_all(self.timer)
        self.timer.value = 1
        qid = self.qid
        anim = Animation(value=0, d=QUESTION_TIME, t="linear")
        anim.bind(on_complete=lambda *_: self.on_timeout(qid))
        anim.start(self.timer)

    def _on_timer(self, bar, value):
        if value > 0.5:
            bar.fill = mix(WARN, GOOD, (value - 0.5) * 2)
        else:
            bar.fill = mix(BAD, WARN, value * 2)
        self.time_label.text = str(max(0, int(math.ceil(value * QUESTION_TIME - 1e-6))))
        self.time_label.color = bar.fill

    # ----- ответ -----

    def on_answer(self, btn):
        if self.locked:
            return
        self.locked = True
        Animation.cancel_all(self.timer)
        ok = btn.answer == self.right_text
        if ok:
            gain = 10 + int(round(self.timer.value * 10))
            self.correct += 1
            self.points += gain
            self.score_label.text = "Очки: %d" % self.points
            self.float_text("+%d" % gain, btn.center, GOOD)
        self.reveal(btn)
        self._next_event = Clock.schedule_once(self.advance, 1.3)

    def reveal(self, chosen):
        for b in self.buttons:
            if b.answer == self.right_text:
                b.flash(True)
            elif b is chosen:
                b.flash(False)
            else:
                b.dim()

    def on_timeout(self, qid):
        if qid != self.qid or self.locked:
            return
        self.locked = True
        self.reveal(None)
        shake(self.q_card)
        self.float_text("Время вышло", self.q_card.center, BAD)
        self._next_event = Clock.schedule_once(self.advance, 1.5)

    def advance(self, *_):
        self._next_event = None
        self.i += 1
        if self.i >= len(self.questions):
            Animation(value=1, d=0.4).start(self.progress)
            App.get_running_app().finish_quiz(self.cat_index, self.correct,
                                              len(self.questions), self.points)
        else:
            self.show_question()

    def float_text(self, text, pos, color):
        lbl = Label(text=text, font_size=sp(30), bold=True, color=color,
                    size_hint=(None, None), size=(dp(260), dp(46)))
        lbl.center = pos
        self.layer.add_widget(lbl)
        anim = Animation(y=lbl.y + dp(80), opacity=0, d=1.0, t="out_cubic")
        anim.bind(on_complete=lambda *_: self.layer.remove_widget(lbl))
        anim.start(lbl)


# ----------------------------------------------------------------------------
#  Экран результата
# ----------------------------------------------------------------------------


class ResultScreen(Screen):
    def __init__(self, **kw):
        super().__init__(name="result", **kw)
        self.cat_idx = 0
        self.total = 10
        root = BoxLayout(orientation="vertical", padding=[dp(24), dp(36), dp(24), dp(24)],
                         spacing=dp(10))

        self.cat_label = label("", 14, color=MUTED, bold=True, halign="center",
                               size_hint_y=None, height=dp(24))

        ring_box = FloatLayout(size_hint_y=None, height=dp(230))
        ring_size = (dp(216), dp(216))
        center = {"center_x": 0.5, "center_y": 0.5}
        self.ring = Ring(size_hint=(None, None), size=ring_size, pos_hint=center)
        self.score = Label(markup=True, halign="center", valign="middle",
                           size_hint=(None, None), size=ring_size, pos_hint=center)
        self.ring.bind(value=self._on_ring)
        ring_box.add_widget(self.ring)
        ring_box.add_widget(self.score)

        self.title = label("", 30, bold=True, halign="center", size_hint_y=None, height=dp(44))
        self.sub = label("", 15, color=MUTED, halign="center", size_hint_y=None, height=dp(24))

        star_row = AnchorLayout(anchor_x="center", size_hint_y=None, height=dp(60))
        stars_box = BoxLayout(size_hint=(None, None), size=(dp(3 * 58 + 2 * 10), dp(58)),
                              spacing=dp(10))
        self.stars = [Star() for _ in range(3)]
        for s in self.stars:
            stars_box.add_widget(s)
        star_row.add_widget(stars_box)

        self.points_label = label("", 18, bold=True, halign="center", size_hint_y=None, height=dp(30))
        self.record_label = label("", 15, bold=True, color=GOLD, halign="center",
                                  size_hint_y=None, height=dp(24))

        buttons = BoxLayout(size_hint_y=None, height=dp(56), spacing=dp(12))
        self.again = PressCard(bg=rgba("#6C5CE7"), radius=dp(18))
        self.again.add_widget(label("Заново", 18, bold=True, halign="center"))
        self.again.bind(on_release=lambda *_: App.get_running_app().start_quiz(self.cat_idx, "up"))
        self.menu = PressCard(bg=[1, 1, 1, 0.10], radius=dp(18))
        self.menu.add_widget(label("В меню", 18, bold=True, halign="center"))
        self.menu.bind(on_release=lambda *_: App.get_running_app().go("home", "right"))
        buttons.add_widget(self.again)
        buttons.add_widget(self.menu)

        for w in (self.cat_label, ring_box, self.title, self.sub, star_row,
                  self.points_label, self.record_label, Widget(), buttons):
            root.add_widget(w)
        self.add_widget(root)

    def _on_ring(self, _inst, value):
        n = int(round(value * self.total))
        self.score.text = ("[b][size=56sp]%d[/size][/b][size=20sp][color=#9a9ab5] / %d[/color][/size]"
                           % (n, self.total))

    def show(self, cat_idx, correct, total, points, record):
        self.cat_idx = cat_idx
        self.total = total
        cat = QUIZ[cat_idx]
        accent = rgba(cat["color"])

        if correct == total:
            title = "Безупречно!"
        elif correct >= 8:
            title = "Отлично!"
        elif correct >= 6:
            title = "Хорошо!"
        elif correct >= 4:
            title = "Неплохо"
        else:
            title = "Попробуй ещё раз"
        n_stars = 3 if correct >= 9 else 2 if correct >= 6 else 1 if correct >= 3 else 0

        self.cat_label.text = cat["name"].upper()
        self.title.text = title
        self.sub.text = "Правильных ответов: %d из %d" % (correct, total)
        self.points_label.text = "Очки: %d" % points
        self.record_label.text = "Новый рекорд!" if record else ""
        self.ring.color = accent
        self.again.bg = accent

        Animation.cancel_all(self.ring)
        self.ring.value = 0
        Animation(value=correct / float(total), d=1.3, t="out_cubic").start(self.ring)

        for s in self.stars:
            Animation.cancel_all(s)
            s.sc = 0
        for k in range(n_stars):
            Clock.schedule_once(
                lambda _dt, s=self.stars[k]: Animation(sc=1, d=0.5, t="out_back").start(s),
                0.9 + 0.25 * k)

        pop_in(self.cat_label, 0.0)
        pop_in(self.title, 0.35)
        pop_in(self.sub, 0.45)
        pop_in(self.points_label, 0.6)
        pop_in(self.record_label, 0.7)
        pop_in(self.again, 0.9)
        pop_in(self.menu, 1.0)


# ----------------------------------------------------------------------------
#  Приложение
# ----------------------------------------------------------------------------


class QuizApp(App):
    title = "Викторина"

    def build(self):
        self.store_path = ""
        try:
            self.store_path = os.path.join(self.user_data_dir, "progress.json")
        except Exception:
            pass
        self.progress = self._load()

        root = FloatLayout()
        root.add_widget(Blobs(["#6C5CE7", "#0984E3", "#E84393", "#00B894"]))
        self.sm = ScreenManager(transition=SlideTransition(duration=0.3))
        self.home = HomeScreen()
        self.quiz = QuizScreen()
        self.result = ResultScreen()
        for screen in (self.home, self.quiz, self.result):
            self.sm.add_widget(screen)
        root.add_widget(self.sm)
        Window.bind(on_keyboard=self._on_key)
        return root

    # ----- навигация -----

    def go(self, name, direction="left"):
        self.sm.transition.direction = direction
        self.sm.current = name

    def start_quiz(self, idx, direction="left"):
        self.quiz.start(idx)
        self.go("quiz", direction)

    def quit_quiz(self):
        self.quiz.stop()
        self.go("home", "right")

    def finish_quiz(self, idx, correct, total, points):
        key = str(idx)
        old = self.progress.get(key, {"best": 0, "points": 0})
        record = points > 0 and points > old.get("points", 0)
        self.progress[key] = {"best": max(old.get("best", 0), correct),
                              "points": max(old.get("points", 0), points)}
        self._save()
        self.result.show(idx, correct, total, points, record)
        self.go("result", "left")

    def _on_key(self, _window, key, *args):
        if key == 27:  # Esc / кнопка «Назад» на Android
            if self.sm.current == "quiz":
                self.quit_quiz()
                return True
            if self.sm.current == "result":
                self.go("home", "right")
                return True
        return False

    def on_pause(self):
        return True  # Android: не закрывать приложение при сворачивании

    # ----- сохранение рекордов -----

    def _load(self):
        try:
            with open(self.store_path, encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _save(self):
        try:
            with open(self.store_path, "w", encoding="utf-8") as f:
                json.dump(self.progress, f, ensure_ascii=False)
        except Exception:
            pass


if __name__ == "__main__":
    QuizApp().run()