#!/usr/bin/env python3
"""Unit and integration tests for the 16-bit RISC assembler and VM."""

import unittest
from pathlib import Path
from assembler import assemble, AssemblerError
from vm import VM


class TestRISC16(unittest.TestCase):
    def run_asm(self, source: str, inputs=None):
        words = assemble(source)
        vm = VM(words, inputs=inputs)
        outputs = vm.run()
        return vm, outputs

    # 1. Normal: ADD, SUB, and Z/N/C flags
    def test_add_sub_flags(self):
        vm, out = self.run_asm("""
            LDI R1, 10
            LDI R2, 10
            SUB R3, R1, R2      cc "10 - 10 = 0 -> Z=1, N=0, C=0"
            OUT R3
            HALT
        """)
        self.assertEqual(out, [0])
        self.assertEqual((vm.flag_z, vm.flag_n, vm.flag_c), (1, 0, 0))

    # 2. Normal: Bitwise AND, OR, XOR, SHL, SHR
    def test_bitwise_and_shifts(self):
        _, out = self.run_asm("""
            LDI R1, 0x0F
            LDI R2, 0x33
            AND R3, R1, R2      cc "0x0F & 0x33 = 0x03"
            OR  R4, R1, R2      cc "0x0F | 0x33 = 0x3F"
            XOR R5, R1, R2      cc "0x0F ^ 0x33 = 0x3C"
            LDI R6, 2
            SHL R3, R3, R6      cc "0x03 << 2 = 0x0C (12)"
            SHR R4, R4, R6      cc "0x3F >> 2 = 0x0F (15)"
            OUT R3
            OUT R4
            OUT R5
            HALT
        """)
        self.assertEqual(out, [12, 15, 0x3C])

    # 3. Normal: Memory LOAD/STORE with positive and negative offsets
    def test_load_store_with_offsets(self):
        _, out = self.run_asm("""
            LA R1, buf
            LDI R2, 42
            LDI R3, 99
            STORE R2, [R1 + 2]
            STORE R3, [R1 - 1]
            LOAD R4, [R1 + 2]
            LOAD R5, [R1 - 1]
            OUT R4
            OUT R5
            HALT
            .word 0
        buf:
            .word 0
            .word 0
            .word 0
        """)
        self.assertEqual(out, [42, 99])

    # 4. Normal: Forward and backward branches
    def test_forward_and_backward_branches(self):
        _, out = self.run_asm("""
            LDI R1, 3
            LDI R2, 1
        loop:
            SUB R1, R1, R2
            JZ done
            JMP loop
        done:
            OUT R1
            HALT
        """)
        self.assertEqual(out, [0])

    # 5. Normal: Subroutine call and return (JAL / RET)
    def test_subroutine_jal_ret(self):
        _, out = self.run_asm("""
            LDI R1, 21
            LA R6, double
            JAL R7, R6
            OUT R1
            HALT
        double:
            ADD R1, R1, R1
            RET
        """)
        self.assertEqual(out, [42])

    # 6. Normal/Edge: Case-sensitive cc "..." comments
    def test_case_sensitive_cc_comments(self):
        _, out = self.run_asm("""
            LDI R1, 7   cc "valid lowercase comment"
            OUT R1
            HALT
        """)
        self.assertEqual(out, [7])
        with self.assertRaises(AssemblerError):
            assemble('CC "uppercase should fail"')
        with self.assertRaises(AssemblerError):
            assemble('Cc "mixed case should fail"')

    # 7. Edge: Unterminated cc "..." comment raises line-numbered error
    def test_unterminated_cc_comment(self):
        with self.assertRaises(AssemblerError) as ctx:
            assemble('LDI R1, 1\ncc "missing closing quote')
        self.assertEqual(ctx.exception.line_num, 2)

    # 8. Edge: Out-of-range immediate and memory offset
    def test_immediate_and_offset_bounds(self):
        with self.assertRaises(AssemblerError):
            assemble("LDI R1, 256")
        with self.assertRaises(AssemblerError):
            assemble("LOAD R1, [R2 + 32]")
        with self.assertRaises(AssemblerError):
            assemble("STORE R1, [R2 - 33]")

    # 9. Edge: 16-bit unsigned overflow and underflow wraparound
    def test_16bit_overflow_and_underflow(self):
        vm, out = self.run_asm("""
            LDI R1, 0xFF
            LUI R1, 0xFF        cc "R1 = 0xFFFF"
            LDI R2, 1
            ADD R3, R1, R2      cc "0xFFFF + 1 = 0x0000, Z=1, C=1"
            OUT R3
            HALT
        """)
        self.assertEqual(out, [0])
        self.assertEqual((vm.flag_z, vm.flag_c), (1, 1))

        vm2, out2 = self.run_asm("""
            LDI R1, 0
            LDI R2, 1
            SUB R3, R1, R2      cc "0 - 1 = 0xFFFF, N=1, C=1"
            OUT R3
            HALT
        """)
        self.assertEqual(out2, [0xFFFF])
        self.assertEqual((vm2.flag_n, vm2.flag_c), (1, 1))

    # 10. Edge: Unknown opcode and undefined label
    def test_unknown_opcode_and_undefined_label(self):
        with self.assertRaises(AssemblerError):
            assemble("FOOBAR R1, R2")
        with self.assertRaises(AssemblerError):
            assemble("JMP nowhere")

    # 11. Integration: Nontrivial Example 1 (shift-and-add multiply)
    def test_nontrivial_multiply_program(self):
        src = (Path(__file__).resolve().parent.parent / "examples" / "multiply.asm").read_text()
        _, out = self.run_asm(src, inputs=[7, 13])
        self.assertEqual(out, [91])

    # 12. Integration: Nontrivial Example 2 (array sum from memory)
    def test_nontrivial_array_sum_program(self):
        src = (Path(__file__).resolve().parent.parent / "examples" / "array_sum.asm").read_text()
        _, out = self.run_asm(src)
        self.assertEqual(out, [100])


if __name__ == "__main__":
    unittest.main()
