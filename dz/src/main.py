"""Перевод конфигурации из стандартного ввода в JSON-файл."""

import argparse
import json
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

from translator import translate


def save_json(path, value):
    """Заменяет результат только после успешной записи всего документа."""
    stream = NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False
    )
    temporary = Path(stream.name)
    try:
        with stream:
            json.dump(value, stream, indent=2, allow_nan=False)
            stream.write("\n")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    """Читает UTF-8 из stdin и сообщает ошибки в stderr."""
    parser = argparse.ArgumentParser(description="Конфигурация → JSON")
    parser.add_argument(
        "-o", "--output", type=Path, required=True, help="Путь к JSON-файлу"
    )
    args = parser.parse_args()
    try:
        text = sys.stdin.buffer.read().decode("utf-8-sig")
        save_json(args.output, translate(text))
    except (ValueError, OSError, RecursionError) as error:
        parser.exit(1, f"Ошибка: {error}\n")


if __name__ == "__main__":
    main()
