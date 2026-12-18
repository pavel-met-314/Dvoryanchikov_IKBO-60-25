import argparse
import csv
from pathlib import Path

OPCODES = {"LOAD": 5, "READ": 59, "WRITE": 35, "GT": 18}
MAX_REGISTER = 31
MAX_CONSTANT = 255
MAX_ADDRESS = (1 << 30) - 1
COMMAND_SIZE = 6


def parse_number(text, maximum):
    """Проверяет диапазон беззнакового десятичного числа."""
    if not text.isascii() or not text.isdecimal():
        raise ValueError(f"ожидалось целое число от 0 до {maximum}: {text!r}")
    value = int(text)
    if value > maximum:
        raise ValueError(f"{value} вне диапазона 0–{maximum}")
    return value


def parse_register(text):
    """Извлекает номер регистра из обозначения R0–R31."""
    if not text.startswith("R"):
        raise ValueError(f"ожидался регистр R0–R31: {text!r}")
    return parse_number(text[1:], MAX_REGISTER)


def translate(row):
    """Преобразует одну команду CSV в числовые поля УВМ."""
    name, *operands = [cell.strip() for cell in row]
    if name not in OPCODES:
        raise ValueError(f"неизвестная команда {name!r}")
    expected = 3 if name == "GT" else 2
    if len(operands) != expected:
        raise ValueError(f"{name}: ожидается операндов — {expected}")

    opcode = OPCODES[name]
    if name == "GT":
        result, left, pointer = map(parse_register, operands)
        return {"A": opcode, "B": pointer, "C": result, "D": left}

    register = parse_register(operands[0])
    maximum = MAX_CONSTANT if name == "LOAD" else MAX_ADDRESS
    value = parse_number(operands[1], maximum)
    return {"A": opcode, "B": register, "C": value}


def read_program(path):
    """Переводит CSV в список команд и сообщает номер ошибочной строки."""
    program = []
    with open(path, encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source, skipinitialspace=True, strict=True)
        try:
            for row in reader:
                if row:
                    program.append(translate(row))
        except (ValueError, csv.Error) as error:
            raise ValueError(f"Строка {reader.line_num}: {error}") from error
    return program


def encode_command(command):
    """Упаковывает проверенные поля команды в шесть байт УВМ."""
    word = command["A"] | (command["B"] << 6) | (command["C"] << 11)
    if command["A"] == OPCODES["GT"]:
        word |= command["D"] << 16
    return word.to_bytes(COMMAND_SIZE, byteorder="little")


def main():
    """Записывает машинный код и сообщает число собранных команд."""
    parser = argparse.ArgumentParser(description="Ассемблер учебной УВМ")
    parser.add_argument("source", help="Путь к исходной программе в CSV")
    parser.add_argument("output", help="Путь к выходному двоичному файлу")
    parser.add_argument("--test", action="store_true", help="Тестовый режим")
    args = parser.parse_args()

    try:
        program = read_program(args.source)
        output = Path(args.output)
        if output.exists() and output.samefile(args.source):
            parser.error("Для результата выбери файл, отличный от исходного CSV")
        machine_code = [encode_command(command) for command in program]
        with output.open("wb") as binary_file:
            binary_file.writelines(machine_code)
    except (OSError, ValueError) as error:
        parser.error(str(error))

    print(f"Ассемблировано команд: {len(machine_code)}")
    if args.test:
        for instruction in machine_code:
            print(", ".join(f"0x{byte:02X}" for byte in instruction))


if __name__ == "__main__":
    main()
