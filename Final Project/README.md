# 16-Bit Minimalistic RISC Assembly Language
## Concept  
A minimalistic 16-bit RISC assembly language and simulator/assembler that makes use of embedded and classic features. This language tries to keep the machine code small, all instructions are 16-bit words, with memory being word-addressed. Pseudo-instructions are also used to keep the language easy to read. 

## Repository 
- `assembler.py` — Two-pass assembler translating `.asm` source into 16-bit machine code
- `vm.py` — 16-bit virtual machine
- `examples/` — Nontrivial assembly programs
- `tests/` — Automated test suite (normal and edge cases)

## How to Run
Assemble and run a program:
```bash
python3 assembler.py examples/program.asm -o program.bin
python3 vm.py program.bin
```

Run the test:
```bash
python3 -m unittest discover tests
```

## Nontrivial Examples

### Example 1: Shift-and-Add Multiplication
- **Input:** `examples/multiply.asm` run with `--in 7 13` (reads `7` into `R1` and `13` into `R2` via `IN`)
- **Expected Result:** `OUT` prints `91` (`7 * 13`) and halts cleanly.
- **Actual Result:**
```text
Assembled 18 words -> multiply.bin
91
```

### Example 2: Array Sum in Memory
- **Input:** `examples/array_sum.asm` (stores `[10, 25, 7, 18, 40]` in memory via `.word` directives and loops with `LOAD` and `ADD`)
- **Expected Result:** `OUT` prints `100` (`10 + 25 + 7 + 18 + 40`) and halts cleanly.
- **Actual Result:**
```text
Assembled 17 words -> array_sum.bin
100
```

## Specs
- Memory has `65,536` addressable 16-bit words, `0x0000`–`0xFFFF`
- All words have a fixed 16-bit width for instructions
- To comment, you must use cc "comment" syntax, it is case-sensitive and must be cc neither CC or Cc
- All instructions fit in a 4-bit opcode with the 4 types, R-type, I-type, M-type, and B-type
- Has 8 general registers `R0`-`R7`, `PC`, and `FLAGS` (`Z`, `N`, `C`)
- 16 opcodes (`0x0`–`0xF`) across R-type (ALU/register jumps), I-type (`LDI`, `LUI`, `IN`/`OUT`), M-type (`LOAD`/`STORE`), and B-type (`BR` with condition codes).

**Test Cases**
| # | Test Case | Category | Expected | Result |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `test_add_sub_flags` | Normal | `10 - 10 = 0`, sets `Z=1, N=0, C=0` | Pass |
| 2 | `test_bitwise_and_shifts` | Normal | `AND`, `OR`, `XOR`, `SHL`, `SHR` produce `[12, 15, 0x3C]` | Pass |
| 3 | `test_load_store_with_offsets` | Normal | `LOAD`/`STORE` with `+2` and `-1` offsets return `[42, 99]` | Pass |
| 4 | `test_forward_and_backward_branches` | Normal | `JZ` (forward) and `JMP` (backward) loop to `0` | Pass |
| 5 | `test_subroutine_jal_ret` | Normal | `LA` + `JAL R7, R6` + `RET` doubles `21` to `42` | Pass |
| 6 | `test_case_sensitive_cc_comments` | Normal/Edge | `cc "..."` ignored; `CC "..."` and `Cc "..."` raise `AssemblerError` | Pass |
| 7 | `test_unterminated_cc_comment` | Edge | Unclosed `cc "` raises `AssemblerError` on line `2` | Pass |
| 8 | `test_immediate_and_offset_bounds` | Edge | `LDI` > `255` or `off6` outside `-32..31` raises `AssemblerError` | Pass |
| 9 | `test_16bit_overflow_and_underflow` | Edge | `0xFFFF + 1 -> 0` (`Z=1, C=1`); `0 - 1 -> 0xFFFF` (`N=1, C=1`) | Pass |
| 10 | `test_unknown_opcode_and_undefined_label` | Edge | Invalid mnemonic or missing label raises `AssemblerError` | Pass |
| 11 | `test_nontrivial_multiply_program` | Integration | `examples/multiply.asm` with `[7, 13]` outputs `[91]` | Pass |
| 12 | `test_nontrivial_array_sum_program` | Integration | `examples/array_sum.asm` outputs `[100]` | Pass |
