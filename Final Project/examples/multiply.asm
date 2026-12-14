cc "Example 1: Shift-and-add 16-bit multiplication via subroutine"
cc "Reads two integers (a, b) from input and outputs a * b"

        IN R1                   cc "R1 = multiplicand (a)"
        IN R2                   cc "R2 = multiplier (b)"
        LA R6, multiply         cc "Load subroutine address into R6"
        JAL R7, R6              cc "Call multiply; return address in R7"
        OUT R3                  cc "Print product"
        HALT

multiply:
        LDI R3, 0               cc "R3 = product = 0"
        LDI R4, 1               cc "R4 = constant 1 for bitmask and shift"

mul_loop:
        MOV R0, R2              cc "Check if multiplier == 0 (via OR R0, R2, R2)"
        JZ mul_done             cc "If R2 == 0, multiplication is complete"
        AND R5, R2, R4          cc "R5 = R2 & 1 (test lowest bit)"
        JZ skip_add             cc "If lowest bit is 0, skip adding"
        ADD R3, R3, R1          cc "product += multiplicand"

skip_add:
        SHL R1, R1, R4          cc "multiplicand <<= 1"
        SHR R2, R2, R4          cc "multiplier >>= 1"
        JMP mul_loop

mul_done:
        RET                     cc "Return to caller (JMPR R7)"
