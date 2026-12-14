# 16-Bit Minimlastic RISC Assembly Language
##Concept:** 
**A minimalistic 16-bit RISC assembly language that makes use of embedded and classic features. This language tries to keep machine load small, all instructions are a 16-bit word with memory being word addressed, pseudo-instructions are also used to keep language easy to read. 

**Specs:**
- **Memory has 65,536 addressable 16-bit words
- **To comment you must use cc “comment”, it is case sensitive must be cc can not be CC
- **All instructions fit in a 4-bit opcode with the 4 types, R-type, I-type, M-type, and B-type
- **Has 8 general registers R0-R7, also has PC at 0x0000
