#!/usr/bin/env python3
"""16-bit word-addressed RISC virtual machine."""

import sys
from pathlib import Path
from typing import List, Optional


def sign_extend(val: int, bits: int) -> int:
    sign_bit = 1 << (bits - 1)
    return (val & (sign_bit - 1)) - (val & sign_bit)


class VM:
    def __init__(self, program: List[int], inputs: Optional[List[int]] = None):
        self.memory = [0] * 65536
        for i, word in enumerate(program):
            self.memory[i] = word & 0xFFFF
        self.regs = [0] * 8
        self.pc = 0
        self.flag_z = 0
        self.flag_n = 0
        self.flag_c = 0
        self.halted = False
        self.inputs = list(inputs) if inputs else []
        self.outputs: List[int] = []
        self.steps = 0

    def _update_zn(self, val: int) -> None:
        val &= 0xFFFF
        self.flag_z = 1 if val == 0 else 0
        self.flag_n = 1 if (val & 0x8000) else 0

    def step(self) -> None:
        if self.halted:
            return

        instr = self.memory[self.pc]
        op = (instr >> 12) & 0xF
        f1 = (instr >> 9) & 0x7   # Rd / Cond
        f2 = (instr >> 6) & 0x7   # Rs1 / Rb
        f3 = (instr >> 3) & 0x7   # Rs2
        imm8 = instr & 0xFF
        mode = (instr >> 8) & 0x1
        off6 = sign_extend(instr & 0x3F, 6)
        off9 = sign_extend(instr & 0x1FF, 9)

        next_pc = (self.pc + 1) & 0xFFFF

        if op == 0x0:  # HALT
            self.halted = True
            return

        elif op == 0x1:  # LDI
            self.regs[f1] = imm8 & 0xFF

        elif op == 0x2:  # LUI
            self.regs[f1] = ((imm8 & 0xFF) << 8) | (self.regs[f1] & 0x00FF)

        elif op == 0x3:  # LOAD
            addr = (self.regs[f2] + off6) & 0xFFFF
            self.regs[f1] = self.memory[addr]

        elif op == 0x4:  # STORE
            addr = (self.regs[f2] + off6) & 0xFFFF
            self.memory[addr] = self.regs[f1] & 0xFFFF

        elif op == 0x5:  # ADD
            res = self.regs[f2] + self.regs[f3]
            self.flag_c = 1 if res > 0xFFFF else 0
            self.regs[f1] = res & 0xFFFF
            self._update_zn(self.regs[f1])

        elif op == 0x6:  # SUB
            a, b = self.regs[f2], self.regs[f3]
            self.flag_c = 1 if a < b else 0
            self.regs[f1] = (a - b) & 0xFFFF
            self._update_zn(self.regs[f1])

        elif op == 0x7:  # AND
            self.regs[f1] = self.regs[f2] & self.regs[f3]
            self._update_zn(self.regs[f1])

        elif op == 0x8:  # OR
            self.regs[f1] = self.regs[f2] | self.regs[f3]
            self._update_zn(self.regs[f1])

        elif op == 0x9:  # XOR
            self.regs[f1] = self.regs[f2] ^ self.regs[f3]
            self._update_zn(self.regs[f1])

        elif op == 0xA:  # SHL
            shamt = self.regs[f3] & 0xF
            full = self.regs[f2] << shamt
            self.flag_c = (full >> 16) & 1 if shamt > 0 else 0
            self.regs[f1] = full & 0xFFFF
            self._update_zn(self.regs[f1])

        elif op == 0xB:  # SHR
            shamt = self.regs[f3] & 0xF
            self.regs[f1] = (self.regs[f2] >> shamt) & 0xFFFF
            self._update_zn(self.regs[f1])

        elif op == 0xC:  # BR
            take = (
                (f1 == 0b000)
                or (f1 == 0b001 and self.flag_z == 1)
                or (f1 == 0b010 and self.flag_z == 0)
                or (f1 == 0b011 and self.flag_n == 1)
                or (f1 == 0b100 and self.flag_c == 1)
            )
            if take:
                next_pc = (next_pc + off9) & 0xFFFF

        elif op == 0xD:  # JMPR
            next_pc = self.regs[f2] & 0xFFFF

        elif op == 0xE:  # JAL
            self.regs[f1] = next_pc
            next_pc = self.regs[f2] & 0xFFFF

        elif op == 0xF:  # IO
            if mode == 0:  # IN
                if self.inputs:
                    self.regs[f1] = self.inputs.pop(0) & 0xFFFF
                else:
                    self.regs[f1] = int(input("IN> "), 0) & 0xFFFF
            else:  # OUT
                self.outputs.append(self.regs[f1])

        self.pc = next_pc
        self.steps += 1

    def run(self, max_steps: int = 100000) -> List[int]:
        while not self.halted and self.steps < max_steps:
            self.step()
        if not self.halted:
            raise RuntimeError(f"Execution exceeded {max_steps} steps")
        return self.outputs


def load_binary(path: Path) -> List[int]:
    data = path.read_bytes()
    return [(data[i] << 8) | data[i + 1] for i in range(0, len(data), 2)]


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python3 vm.py <program.bin> [--in v1 v2 ...]")
        sys.exit(1)

    bin_path = Path(sys.argv[1])
    inputs: List[int] = []
    if "--in" in sys.argv:
        idx = sys.argv.index("--in")
        inputs = [int(x, 0) for x in sys.argv[idx + 1 :]]

    vm = VM(load_binary(bin_path), inputs=inputs)
    outputs = vm.run()
    for val in outputs:
        print(val)


if __name__ == "__main__":
    main()
