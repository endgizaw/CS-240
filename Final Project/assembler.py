import re
import sys
from pathlib import Path
from typing import List, Tuple, Dict


class AssemblerError(Exception):
    def __init__(self, line_num: int, message: str):
        super().__init__(f"Line {line_num}: {message}")
        self.line_num = line_num
        self.message = message


OPCODES = {
    "HALT": 0x0,
    "LDI": 0x1,
    "LUI": 0x2,
    "LOAD": 0x3,
    "STORE": 0x4,
    "ADD": 0x5,
    "SUB": 0x6,
    "AND": 0x7,
    "OR": 0x8,
    "XOR": 0x9,
    "SHL": 0xA,
    "SHR": 0xB,
    "BR": 0xC,
    "JMPR": 0xD,
    "JAL": 0xE,
    "IO": 0xF,
}

BRANCH_CONDS = {
    "JMP": 0b000,
    "JZ": 0b001,
    "JNZ": 0b010,
    "JN": 0b011,
    "JC": 0b100,
}

R_TYPE_OPS = {"ADD", "SUB", "AND", "OR", "XOR", "SHL", "SHR"}


def strip_cc_comment(line: str, line_num: int) -> str:
    """Strip case-sensitive lowercase `cc "..."` comments from a line."""
    i = 0
    n = len(line)
    while i < n:
        # Match standalone lowercase 'cc' followed by whitespace and '"'
        if line[i: i + 2] == "cc":
            prev_ok = i == 0 or line[i - 1].isspace() or line[i - 1] in ",:"
            after = i + 2
            if prev_ok and after < n and line[after].isspace():
                j = after
                while j < n and line[j].isspace():
                    j += 1
                if j < n and line[j] == '"':
                    # Scan until closing unescaped '"'
                    k = j + 1
                    closed = False
                    while k < n:
                        if line[k] == "\\" and k + 1 < n:
                            k += 2
                            continue
                        if line[k] == '"':
                            closed = True
                            break
                        k += 1
                    if not closed:
                        raise AssemblerError(
                            line_num, 'Unterminated cc "..." comment')
                    return line[:i].strip()
        i += 1
    return line.strip()


def parse_reg(token: str, line_num: int) -> int:
    t = token.strip().upper()
    if re.fullmatch(r"R[0-7]", t):
        return int(t[1])
    raise AssemblerError(
        line_num, f"Invalid register '{token.strip()}' (expected R0-R7)")


def parse_int(token: str, line_num: int) -> int:
    t = token.strip()
    try:
        return int(t, 0)
    except ValueError:
        raise AssemblerError(line_num, f"Invalid integer literal '{t}'")


def parse_mem_operand(expr: str, line_num: int) -> Tuple[int, int]:
    """Parse [Rb] or [Rb + off6] or [Rb - off6]."""
    s = expr.strip()
    if not (s.startswith("[") and s.endswith("]")):
        raise AssemblerError(
            line_num, f"Expected memory operand '[Rb + off]', got '{expr}'")
    inner = s[1:-1].strip()
    m = re.fullmatch(r"(R[0-7])\s*(?:([+-])\s*(.+))?", inner, re.IGNORECASE)
    if not m:
        raise AssemblerError(line_num, f"Invalid memory operand '{expr}'")
    rb = parse_reg(m.group(1), line_num)
    off = 0
    if m.group(2) is not None:
        val = parse_int(m.group(3), line_num)
        off = val if m.group(2) == "+" else -val
    if not (-32 <= off <= 31):
        raise AssemblerError(
            line_num, f"Memory offset {off} out of range (-32..31)")
    return rb, off & 0x3F


def split_operands(rest: str) -> List[str]:
    if not rest.strip():
        return []
    return [p.strip() for p in rest.split(",")]


def encode_r(op: int, rd: int, rs1: int, rs2: int) -> int:
    return (op << 12) | (rd << 9) | (rs1 << 6) | (rs2 << 3)


def encode_i(op: int, rd: int, mode: int, imm8: int) -> int:
    return (op << 12) | (rd << 9) | ((mode & 1) << 8) | (imm8 & 0xFF)


def encode_m(op: int, r: int, rb: int, off6: int) -> int:
    return (op << 12) | (r << 9) | (rb << 6) | (off6 & 0x3F)


def encode_b(cond: int, off9: int) -> int:
    return (OPCODES["BR"] << 12) | (cond << 9) | (off9 & 0x1FF)


def assemble(source: str) -> List[int]:
    """Assemble source text into a list of 16-bit unsigned integer words."""
    labels: Dict[str, int] = {}
    # (line_num, addr, mnemonic, rest)
    parsed_lines: List[Tuple[int, int, str, str]] = []

    pc = 0
    for line_num, raw_line in enumerate(source.splitlines(), start=1):
        clean = strip_cc_comment(raw_line, line_num)
        if not clean:
            continue

        # Handle one or more labels at the start of the line
        while ":" in clean:
            label_part, after = clean.split(":", 1)
            label = label_part.strip()
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", label):
                raise AssemblerError(line_num, f"Invalid label name '{label}'")
            if label in labels:
                raise AssemblerError(line_num, f"Duplicate label '{label}'")
            labels[label] = pc
            clean = after.strip()
            if not clean:
                break

        if not clean:
            continue

        parts = clean.split(None, 1)
        mnemonic = parts[0]
        rest = parts[1] if len(parts) > 1 else ""

        # Enforce case-sensitive error if someone tries CC "..."
        if mnemonic in ("CC", "Cc", "cC"):
            raise AssemblerError(
                line_num, f"Comments must use lowercase 'cc \"...\"', got '{mnemonic}'"
            )

        upper_m = mnemonic.upper()
        # LA expands to 2 words (LDI + LUI), everything else is 1 word
        word_count = 2 if upper_m == "LA" else 1
        parsed_lines.append((line_num, pc, upper_m, rest))
        pc += word_count

    # Pass 2: encode instructions
    machine_code: List[int] = []
    for line_num, addr, m, rest in parsed_lines:
        ops = split_operands(rest)

        if m == ".WORD":
            if len(ops) != 1:
                raise AssemblerError(line_num, ".word expects 1 value")
            val = parse_int(ops[0], line_num)
            if not (-32768 <= val <= 65535):
                raise AssemblerError(
                    line_num, f".word value {val} out of 16-bit range")
            machine_code.append(val & 0xFFFF)

        elif m == "HALT":
            if ops:
                raise AssemblerError(line_num, "HALT takes no operands")
            machine_code.append(0x0000)

        elif m == "NOP":
            if ops:
                raise AssemblerError(line_num, "NOP takes no operands")
            machine_code.append(encode_b(BRANCH_CONDS["JMP"], 0))

        elif m in ("LDI", "LUI"):
            if len(ops) != 2:
                raise AssemblerError(
                    line_num, f"{m} expects 2 operands: {m} Rd, imm8")
            rd = parse_reg(ops[0], line_num)
            imm = parse_int(ops[1], line_num)
            if not (0 <= imm <= 255):
                raise AssemblerError(
                    line_num, f"{m} immediate {imm} out of range (0..255)")
            machine_code.append(encode_i(OPCODES[m], rd, 0, imm))

        elif m == "LA":
            if len(ops) != 2:
                raise AssemblerError(
                    line_num, "LA expects 2 operands: LA Rd, label")
            rd = parse_reg(ops[0], line_num)
            target = ops[1]
            if target not in labels:
                raise AssemblerError(line_num, f"Undefined label '{target}'")
            target_addr = labels[target]
            machine_code.append(
                encode_i(OPCODES["LDI"], rd, 0, target_addr & 0xFF))
            machine_code.append(
                encode_i(OPCODES["LUI"], rd, 0, (target_addr >> 8) & 0xFF))

        elif m in ("LOAD", "STORE"):
            if len(ops) != 2:
                raise AssemblerError(
                    line_num, f"{m} expects 2 operands: {m} R, [Rb + off]")
            r = parse_reg(ops[0], line_num)
            rb, off6 = parse_mem_operand(ops[1], line_num)
            machine_code.append(encode_m(OPCODES[m], r, rb, off6))

        elif m in R_TYPE_OPS:
            if len(ops) != 3:
                raise AssemblerError(
                    line_num, f"{m} expects 3 operands: {m} Rd, Rs1, Rs2")
            rd = parse_reg(ops[0], line_num)
            rs1 = parse_reg(ops[1], line_num)
            rs2 = parse_reg(ops[2], line_num)
            machine_code.append(encode_r(OPCODES[m], rd, rs1, rs2))

        elif m == "MOV":
            if len(ops) != 2:
                raise AssemblerError(
                    line_num, "MOV expects 2 operands: MOV Rd, Rs")
            rd = parse_reg(ops[0], line_num)
            rs = parse_reg(ops[1], line_num)
            machine_code.append(encode_r(OPCODES["OR"], rd, rs, rs))

        elif m in BRANCH_CONDS:
            if len(ops) != 1:
                raise AssemblerError(
                    line_num, f"{m} expects 1 operand: {m} label")
            target = ops[0]
            if target in labels:
                off9 = labels[target] - (addr + 1)
            else:
                try:
                    off9 = parse_int(target, line_num)
                except AssemblerError:
                    raise AssemblerError(
                        line_num, f"Undefined label '{target}'")
            if not (-256 <= off9 <= 255):
                raise AssemblerError(
                    line_num, f"Branch offset {off9} out of range (-256..255)")
            machine_code.append(encode_b(BRANCH_CONDS[m], off9))

        elif m == "JMPR":
            if len(ops) != 1:
                raise AssemblerError(
                    line_num, "JMPR expects 1 operand: JMPR Rs")
            rs = parse_reg(ops[0], line_num)
            machine_code.append(encode_r(OPCODES["JMPR"], 0, rs, 0))

        elif m == "RET":
            if ops:
                raise AssemblerError(line_num, "RET takes no operands")
            machine_code.append(encode_r(OPCODES["JMPR"], 0, 7, 0))

        elif m == "JAL":
            if len(ops) != 2:
                raise AssemblerError(
                    line_num, "JAL expects 2 operands: JAL Rd, Rs")
            rd = parse_reg(ops[0], line_num)
            rs = parse_reg(ops[1], line_num)
            machine_code.append(encode_r(OPCODES["JAL"], rd, rs, 0))

        elif m == "IN":
            if len(ops) != 1:
                raise AssemblerError(line_num, "IN expects 1 operand: IN Rd")
            rd = parse_reg(ops[0], line_num)
            machine_code.append(encode_i(OPCODES["IO"], rd, 0, 0))

        elif m == "OUT":
            if len(ops) != 1:
                raise AssemblerError(line_num, "OUT expects 1 operand: OUT Rs")
            rs = parse_reg(ops[0], line_num)
            machine_code.append(encode_i(OPCODES["IO"], rs, 1, 0))

        else:
            raise AssemblerError(line_num, f"Unknown instruction '{mnemonic}'")

    return machine_code


def write_binary(words: List[int], out_path: Path) -> None:
    data = bytearray()
    for w in words:
        data.append((w >> 8) & 0xFF)
        data.append(w & 0xFF)
    out_path.write_bytes(bytes(data))


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python3 assembler.py <input.asm> [-o output.bin]")
        sys.exit(1)

    in_path = Path(sys.argv[1])
    out_path = in_path.with_suffix(".bin")
    if "-o" in sys.argv:
        idx = sys.argv.index("-o")
        if idx + 1 >= len(sys.argv):
            print("Error: -o requires an output path")
            sys.exit(1)
        out_path = Path(sys.argv[idx + 1])

    source = in_path.read_text(encoding="utf-8")
    try:
        words = assemble(source)
    except AssemblerError as e:
        print(f"Assembly error: {e}", file=sys.stderr)
        sys.exit(1)

    write_binary(words, out_path)
    print(f"Assembled {len(words)} words -> {out_path}")


if __name__ == "__main__":
    main()
