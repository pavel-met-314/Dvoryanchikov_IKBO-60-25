"""Проверка языка, диагностики и консольного интерфейса."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from src.translator import translate

ROOT = Path(__file__).resolve().parents[1]


class LanguageTests(unittest.TestCase):
    """Проверяет правила грамматики и вычисление констант."""

    def test_numbers(self):
        """Проверяет оба знака и число без знака."""
        self.assertEqual(translate("+2.50"), 2.5)
        self.assertEqual(translate("[-1.2,0.0,03.4]"), [-1.2, 0, 3.4])

    def test_comments(self):
        """Игнорирует комментарии между элементами и в конце файла."""
        text = "' начало\n[1.0, ' ]\n2.0] ' конец"
        self.assertEqual(translate(text), [1, 2])

    def test_nested(self):
        """Вкладывает массивы и словари друг в друга."""
        text = "{_a2: [[{B: {c: -2.0}}]], other: [{}, []]}"
        expected = {"_a2": [[{"B": {"c": -2}}]], "other": [{}, []]}
        self.assertEqual(translate(text), expected)

    def test_constants(self):
        """Подставляет числа, массивы и словари на разных уровнях."""
        text = """
        const _X1 = -1.0
        const seq = [@(_X1), +2.0]
        const item = {data: @(seq)}
        const alias = @(item)
        [@(alias), {copy: @(item)}]
        """
        obj = {"data": [-1, 2]}
        self.assertEqual(translate(text), [obj, {"copy": obj}])

    def test_scope(self):
        """Каждая трансляция начинает с пустой таблицы."""
        self.assertEqual(translate("const X = 1.0 @(X)"), 1)
        with self.assertRaises(ValueError):
            translate("@(X)")

    def test_syntax(self):
        """Отвергает неверные числа, имена и разделители."""
        cases = [
            "", "1", "1.", ".2", "1.0e2", '"a"', "[1.0,]", "[1.0 2.0]",
            "{1x: 2.0}", "{x=1.0}", "{x:[1.0}", "constx = 1.0 @(x)",
            "const a = 1.0", "1.0 2.0", "@(x", "const 9a = 1.0 @(9a)",
        ]
        for text in cases:
            with self.subTest(text=text), self.assertRaisesRegex(
                ValueError, "Строка .*столбец"
            ):
                translate(text)

    def test_semantics(self):
        """Проверяет повторы и обращения до объявления."""
        for text in (
            "const a = @(b) const b = 1.0 @(a)",
            "const a = 1.0 const a = 2.0 @(a)",
            "{a:1.0,a:2.0}", "const x = @(x) @(x)", "const a = 1.0 @(A)",
        ):
            with self.subTest(text=text), self.assertRaises(ValueError):
                translate(text)


def run_cli(text, *args):
    """Запускает реальную точку входа с заданным stdin."""
    return subprocess.run(
        [sys.executable, "-B", "-X", "utf8", ROOT / "src/main.py", *args],
        input=text, capture_output=True, encoding="utf-8",
    )


class CliTests(unittest.TestCase):
    """Проверяет JSON, аргументы запуска и сохранность файла."""

    def test_examples(self):
        """Сравнивает JSON обеих конфигураций с ожидаемыми данными."""
        bounds = {"min": 18, "max": 28}
        greenhouse = {
            "zones": [
                {"temperature": 22.5, "bounds": bounds},
                {"temperature": 20, "bounds": bounds},
            ],
            "correction": -0.5,
        }
        audio = {
            "sampleRate": 48000,
            "channels": [
                {"gain": [-3, -3], "pan": 0},
                {"gain": [-6, -4.5], "pan": 0.25},
            ],
        }
        with TemporaryDirectory() as folder:
            path = Path(folder) / "итог 1.json"
            cases = (("greenhouse", greenhouse), ("audio", audio))
            for name, expected in cases:
                source = ROOT / "examples" / f"{name}.conf"
                text = source.read_text(encoding="utf-8")
                result = run_cli(text, "--output", path)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, "")
                actual = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(actual, expected)

    def test_failure(self):
        """При ошибке вывода или разбора возвращает ненулевой код."""
        with TemporaryDirectory() as folder:
            path = Path(folder) / "out.json"
            path.write_bytes(b"[]")
            result = run_cli("[1.0,\n]", "-o", path)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Строка 2", result.stderr)
            self.assertEqual(path.read_bytes(), b"[]")
            self.assertNotEqual(run_cli("1.0", "-o", folder).returncode, 0)
            self.assertNotEqual(run_cli("1.0").returncode, 0)
