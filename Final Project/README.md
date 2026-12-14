# 16-Bit Minimlastic RISC Assembly Language
**Concept ** 
A minimalistic 16-bit RISC assembly language and simulator/assembler that makes use of embedded and classic features. This language tries to keep the machine code small, all instructions are 16-bit words, with memory being word-addressed. Pseudo-instructions are also used to keep the language easy to read. 

**Specs **
- Memory has 65,536 addressable 16-bit words, `0x0000`–`0xFFFF`
- To comment, you must use `cc` “comment” syntax, it is case-sensitive and must be cc neither CC or Cc
- All instructions fit in a 4-bit opcode with the 4 types, R-type, I-type, M-type, and B-type
- Has 8 general registers `R0`-`R7`, `PC`, and `FLAGS` (`Z`, `N`, `C`)
- 16 opcodes (`0x0`–`0xF`) across R-type (ALU/register jumps), I-type (`LDI`, `LUI`, `IN`/`OUT`), M-type (`LOAD`/`STORE`), and B-type (`BR` with condition codes).


