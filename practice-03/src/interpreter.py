import argparse
import csv
from pathlib import Path

from assembler import (
    COMMAND_SIZE, MAX_ADDRESS, MAX_CONSTANT, MAX_REGISTER, OPCODES,
)

OPCODE_MASK = 0b111111
MIN_ADDRESS = 0
MIN_BYTE = 0
MAX_BYTE = 255


class VirtualMachine:
    """Хранит команды и данные в общей байтовой памяти УВМ."""

    def __init__(self, path):
        """Загружает программу с адреса 0 и обнуляет регистры."""
        capacity = MAX_ADDRESS + 1
        if path.stat().st_size > capacity:
            raise ValueError("Программа превышает объём памяти УВМ")
        code = path.read_bytes()
        if len(code) % COMMAND_SIZE:
            raise ValueError(
                f"Размер файла должен быть кратен {COMMAND_SIZE} байтам"
            )
        self.memory = dict(enumerate(code))
        self.program_size = len(code)
        self.registers = [0] * (MAX_REGISTER + 1)
        self.pc = 0

    def read_byte(self, address):
        """Возвращает ноль для незаполненных ячеек памяти."""
        if not MIN_ADDRESS <= address <= MAX_ADDRESS:
            raise ValueError(f"Недопустимый адрес: {address}")
        return self.memory.get(address, 0)

    def write_byte(self, address, value):
        """Записывает один байт по указанному адресу."""
        if not MIN_ADDRESS <= address <= MAX_ADDRESS:
            raise ValueError(f"Недопустимый адрес: {address}")
        if not MIN_BYTE <= value <= MAX_BYTE:
            raise ValueError(f"Значение вне диапазона байта: {value}")
        self.memory[address] = value

    def decode_command(self):
        """Восстанавливает поля команды по текущему адресу PC."""
        end = self.pc + COMMAND_SIZE
        if self.pc < MIN_ADDRESS or end > self.program_size:
            raise ValueError(f"Команда за пределами программы: {self.pc}")
        data = bytes(self.read_byte(i) for i in range(self.pc, end))
        word = int.from_bytes(data, byteorder="little")
        opcode = word & OPCODE_MASK
        if opcode not in OPCODES.values():
            raise ValueError(f"Неизвестный код {opcode} по адресу {self.pc}")

        fields = {"A": opcode, "B": (word >> 6) & MAX_REGISTER}
        if opcode == OPCODES["GT"]:
            fields["C"] = (word >> 11) & MAX_REGISTER
            fields["D"] = (word >> 16) & MAX_REGISTER
        elif opcode == OPCODES["LOAD"]:
            fields["C"] = (word >> 11) & MAX_CONSTANT
        else:
            fields["C"] = (word >> 11) & MAX_ADDRESS
        return fields

    def execute_command(self, fields):
        """Выполняет одну декодированную команду УВМ."""
        opcode = fields["A"]
        register = fields["B"]
        operand = fields["C"]
        if opcode == OPCODES["LOAD"]:
            self.registers[register] = operand
        elif opcode == OPCODES["READ"]:
            self.registers[register] = self.read_byte(operand)
        elif opcode == OPCODES["WRITE"]:
            self.write_byte(operand, self.registers[register])
        elif opcode == OPCODES["GT"]:
            left = self.registers[fields["D"]]
            right = self.read_byte(self.registers[register])
            self.registers[operand] = int(left > right)

    def run(self):
        """Выполняет команды из общей памяти до конца загруженной программы."""
        while self.pc < self.program_size:
            fields = self.decode_command()
            self.execute_command(fields)
            self.pc += COMMAND_SIZE

    def save_dump(self, path, start, end):
        """Сохраняет в CSV значения ячеек от start до end включительно."""
        with path.open("w", encoding="utf-8", newline="") as output:
            writer = csv.writer(output)
            writer.writerow(["address", "value"])
            for address in range(start, end + 1):
                writer.writerow([address, self.read_byte(address)])


def parse_args():
    """Читает пути и проверяет включительные границы дампа памяти."""
    parser = argparse.ArgumentParser(description="Интерпретатор учебной УВМ")
    parser.add_argument("program", type=Path, help="Двоичный файл программы")
    parser.add_argument("dump", type=Path, help="Путь к дампу памяти в CSV")
    parser.add_argument("start", type=int, help="Первый адрес дампа")
    parser.add_argument("end", type=int, help="Последний адрес включительно")
    args = parser.parse_args()

    if not MIN_ADDRESS <= args.start <= args.end <= MAX_ADDRESS:
        parser.error(f"Допустимый диапазон: 0 <= start <= end <= {MAX_ADDRESS}")
    return args


def main():
    """Загружает и выполняет программу УВМ."""
    args = parse_args()
    try:
        machine = VirtualMachine(args.program)
        if args.dump.exists() and args.dump.samefile(args.program):
            raise ValueError("Для дампа и программы нужны разные файлы")
        machine.run()
        machine.save_dump(args.dump, args.start, args.end)
    except (OSError, ValueError) as error:
        raise SystemExit(f"Ошибка интерпретатора: {error}") from error
    print(f"Программа: {args.program}")
    print(f"Выполнено команд: {machine.pc // COMMAND_SIZE}")
    print(f"Дамп памяти: {args.dump}")


if __name__ == "__main__":
    main()
