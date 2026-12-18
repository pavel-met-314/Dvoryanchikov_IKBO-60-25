"""Синтаксический разбор и подстановка констант варианта 9."""

import math
from pathlib import Path

from lark import Lark, Transformer, v_args
from lark.exceptions import UnexpectedInput, VisitError

GRAMMAR = Path(__file__).with_name("config.lark")
PARSER = Lark.open(str(GRAMMAR), parser="lalr", maybe_placeholders=False)


def location(token):
    """Форматирует координаты токена в исходном тексте."""
    return f"Строка {token.line}, столбец {token.column}"


@v_args(inline=True)
class Evaluator(Transformer):
    """Вычисляет узлы дерева в порядке объявления констант."""

    def __init__(self):
        """Создаёт отдельную таблицу констант для одного документа."""
        super().__init__()
        self.constants = {}

    def number(self, token):
        """Преобразует десятичную запись в конечное число JSON."""
        value = float(token)
        if not math.isfinite(value):
            raise ValueError(f"{location(token)}: слишком большое число")
        return value

    def array(self, *values):
        """Сохраняет порядок элементов массива."""
        return list(values)

    def pair(self, name, value):
        """Сохраняет токен ключа с координатами до проверки повторов."""
        return name, value

    def mapping(self, *pairs):
        """Собирает словарь с уникальными ключами."""
        result = {}
        for name, value in pairs:
            if name in result:
                raise ValueError(f"{location(name)}: повтор ключа {name}")
            result[str(name)] = value
        return result

    def declaration(self, name, value):
        """Запоминает значение константы после вычисления правой части."""
        if name in self.constants:
            raise ValueError(f"{location(name)}: повтор константы {name}")
        self.constants[name] = value

    def reference(self, name):
        """Подставляет ранее объявленное значение любого типа."""
        if name not in self.constants:
            raise ValueError(f"{location(name)}: неизвестная константа {name}")
        return self.constants[name]

    def start(self, *items):
        """Возвращает завершающее значение документа."""
        return items[-1]


def translate(text):
    """Разбирает исходный текст и возвращает готовое значение для JSON."""
    try:
        tree = PARSER.parse(text)
        return Evaluator().transform(tree)
    except UnexpectedInput as error:
        context = error.get_context(text).rstrip()
        raise ValueError(
            f"{location(error)}: синтаксическая ошибка\n{context}"
        ) from error
    except VisitError as error:
        raise error.orig_exc from error
