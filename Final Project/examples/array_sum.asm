cc "Example 2: Sum a 5-element array stored in memory"

        LA R1, arr              cc "R1 = base pointer to array"
        LDI R2, 5               cc "R2 = remaining element count"
        LDI R3, 0               cc "R3 = running sum"
        LDI R4, 1               cc "R4 = constant 1"

sum_loop:
        LOAD R5, [R1 + 0]       cc "R5 = Mem[R1]"
        ADD R3, R3, R5          cc "sum += R5"
        ADD R1, R1, R4          cc "advance pointer to next word"
        SUB R2, R2, R4          cc "count -= 1 (sets Z flag at 0)"
        JNZ sum_loop            cc "repeat while count != 0"

        OUT R3                  cc "Print total sum (expected: 100)"
        HALT

arr:
        .word 10
        .word 25
        .word 7
        .word 18
        .word 40
