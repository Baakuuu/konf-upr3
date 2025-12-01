import sys
import argparse
import re
from typing import List, Dict, Any

# команды
OPCODES = {
    'LOAD': 76,
    'READ': 138,
    'WRITE': 83,
    'LE': 245
}

def parse_line(line: str) -> Dict[str, Any] | None:
    line = line.strip()
    if not line or line.startswith('#'):
        return None

    # Алгебраический синтаксис: LOAD R5 = 228
    match = re.match(r'(\w+)\s+R(\d+)\s*=\s*(\d+)', line)
    if not match:
        raise ValueError(f"Invalid syntax: {line}")

    op, reg, operand = match.groups()
    op = op.upper()
    reg = int(reg)
    operand = int(operand)

    if op not in OPCODES:
        raise ValueError(f"Unknown operation: {op}")

    if op == 'LOAD':
        return {'opcode': op, 'reg': reg, 'const': operand}
    else:
        return {'opcode': op, 'reg': reg, 'addr': operand}

def read_asm_file(path: str) -> List[Dict[str, Any]]:
    with open(path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    instructions = []
    for line in lines:
        instr = parse_line(line)
        if instr:
            instructions.append(instr)
    return instructions

def encode_instruction(instr: Dict[str, Any]) -> bytes:
    word = 0  # 64-битное слово
    opcode = OPCODES[instr['opcode']]
    word |= opcode  # биты 0–7

    if instr['opcode'] == 'LOAD':
        const = instr['const']
        reg = instr['reg']
        if not (0 <= const < (1 << 30)):
            raise ValueError("Constant must fit in 30 bits")
        if not (0 <= reg < (1 << 6)):
            raise ValueError("Register address must fit in 6 bits")
        word |= (const & ((1 << 30) - 1)) << 8          # биты 8–37
        word |= (reg & ((1 << 6) - 1)) << 38            # биты 38–43
    else:
        reg = instr['reg']
        addr = instr['addr']
        if not (0 <= reg < (1 << 6)):
            raise ValueError("Register address must fit in 6 bits")
        if not (0 <= addr < (1 << 28)):
            raise ValueError("Memory address must fit in 28 bits")
        word |= (reg & ((1 << 6) - 1)) << 8             # биты 8–13
        word |= (addr & ((1 << 28) - 1)) << 14          # биты 14–41

    return word.to_bytes(8, byteorder='little')

def main():
    parser = argparse.ArgumentParser(description="Assembler for UVM variant 4")
    parser.add_argument('input', help='Input assembly file (.asm)')
    parser.add_argument('output', help='Output binary file (.bin)')
    parser.add_argument('--test', action='store_true', help='Print internal representation and encoded bytes')
    args = parser.parse_args()

    try:
        instructions = read_asm_file(args.input)
        binary = b''.join(encode_instruction(instr) for instr in instructions)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    # Сохранение в бинарный файл
    with open(args.output, 'wb') as f:
        f.write(binary)

    print(f"Successfully assembled {len(instructions)} instructions.")

    if args.test:
        print("\n[Intermediate Representation]")
        for i, instr in enumerate(instructions):
            print(f"{i}: {instr}")

        print("\n[Encoded Bytes (hex)]")
        for i in range(0, len(binary), 8):
            chunk = binary[i:i+8]
            hex_str = ' '.join(f"0x{b:02X}" for b in chunk)
            print(f"{i // 8}: {hex_str}")

if __name__ == '__main__':
    main()