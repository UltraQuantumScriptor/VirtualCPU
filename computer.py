# ==============================#
#         SETUP v2 CPU          #
# ==============================#
import random
import sys
import time
import warnings

warnings.filterwarnings("ignore", category=UserWarning)

import os

os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import pygame

from typing import Any

# ------------------------------
# REGISTERS & MEMORY
# ------------------------------
REGISTERS = {f"R{i}": 0 for i in range(64)}
REGISTERS["SP"] = 0
REGISTERS["FP"] = 0  # frame pointer for local vars
RAM: list[Any] = [None] * (1024 * 10)
DATA: list[Any] = [0] * (1024 * 50)
STACK: list[Any] = [None] * 2048
FLAGS = {"eq": False, "lt": False, "gt": False}
screen = None
KEYBOARD = {"buffer": []}


# ------------------------------
# HELPER FUNCTIONS
# ------------------------------


def add_instruction(instr):
    global next_ram_index
    RAM[next_ram_index] = instr
    next_ram_index += 1


# ------------------------------
# INSTRUCTION HANDLERS
# ------------------------------


def instr_load(reg, value):
    REGISTERS[reg] = value


def instr_load_memory(reg, addr):
    REGISTERS[reg] = DATA[addr]


def instr_storem(reg, addr):
    DATA[addr] = REGISTERS[reg]


def instr_copy_memory(start_addr, dest_addr, length):
    for i in range(length):
        DATA[start_addr + i] = DATA[dest_addr + i]


def instr_fill_memory(addr, value, length):
    for i in range(length):
        DATA[addr + i] = value


def instr_clear_memory(addr, length):
    for i in range(length):
        DATA[addr + i] = 0


def instr_add(r1, *r2):
    for r in r2:
        REGISTERS[r1] += REGISTERS[r]


def instr_sub(r1, *r2):
    for r in r2:
        REGISTERS[r1] -= REGISTERS[r]


def instr_mul(r1, *r2):
    for r in r2:
        REGISTERS[r1] *= REGISTERS[r]


def instr_div(r1, *r2):
    for r in r2:
        REGISTERS[r1] //= REGISTERS[r]


def instr_mod(r1, r2):
    REGISTERS[r1] %= REGISTERS[r2]


def instr_pow(r1, r2):
    REGISTERS[r1] **= REGISTERS[r2]


def instr_abs(number):
    REGISTERS[number] = abs(REGISTERS[number])


def instr_OR(r1, r2):
    REGISTERS[r1] |= REGISTERS[r2]


def instr_AND(r1, r2):
    REGISTERS[r1] &= REGISTERS[r2]


def instr_XOR(r1, r2):
    REGISTERS[r1] ^= REGISTERS[r2]


def instr_NOT(r):
    REGISTERS[r] = ~REGISTERS[r]


def instr_left_shift(r1, r2):
    REGISTERS[r1] = REGISTERS[r1] << REGISTERS[r2]


def instr_right_shift(r1, r2):
    REGISTERS[r1] = REGISTERS[r1] >> REGISTERS[r2]


def instr_cmp(r1, r2):
    v1, v2 = REGISTERS[r1], REGISTERS[r2]
    FLAGS["eq"] = v1 == v2
    FLAGS["lt"] = v1 < v2
    FLAGS["gt"] = v1 > v2


def instr_jump(addr):
    EXEC.pc = addr


def instr_jeq(addr):
    if FLAGS["eq"]:
        EXEC.pc = addr


def instr_jlt(addr):
    if FLAGS["lt"]:
        EXEC.pc = addr


def instr_jgt(addr):
    if FLAGS["gt"]:
        EXEC.pc = addr


def instr_jnz(reg, addr):
    if REGISTERS[reg] != 0:
        EXEC.pc = addr


def instr_push(reg):
    REGISTERS["SP"] -= 1
    STACK[REGISTERS["SP"]] = REGISTERS[reg]


def instr_pop(reg):
    REGISTERS[reg] = STACK[REGISTERS["SP"]]
    REGISTERS["SP"] += 1


def instr_call(addr):
    REGISTERS["SP"] -= 1
    STACK[REGISTERS["SP"]] = EXEC.pc + 1
    EXEC.pc = addr


def instr_ret():
    EXEC.pc = STACK[REGISTERS["SP"]]
    REGISTERS["SP"] += 1


def instr_print(reg):
    print(REGISTERS[reg])


def instr_replace_Load(reg1, reg2):
    REGISTERS[reg1] = REGISTERS[reg2]


def instr_swap(reg1, reg2):
    REGISTERS[reg1], REGISTERS[reg2] = REGISTERS[reg2], REGISTERS[reg1]


def instr_rand(addr, low, high):
    REGISTERS[addr] = random.randint(low, high)


# EXTENDED I/O


def instr_input(reg):
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            exit()
        if event.type == pygame.KEYDOWN:
            KEYBOARD["buffer"].append(event.key)
    if KEYBOARD["buffer"]:
        REGISTERS[reg] = KEYBOARD["buffer"].pop(0)
    else:
        REGISTERS[reg] = -1


def instr_screen(w_reg, h_reg):
    pygame.init()
    global screen
    screen = pygame.display.set_mode((REGISTERS[w_reg], REGISTERS[h_reg]))
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                break


def instr_clear_screen(color):
    if screen:
        screen.fill(color)
        pygame.display.flip()


def instr_pixel(rx, ry, rw, rh, color):
    if screen:
        pygame.draw.rect(
            screen, color, (REGISTERS[rx], REGISTERS[ry], REGISTERS[rw], REGISTERS[rh])
        )


def instr_draw_circle(xr, yr, rr, color):
    if screen:
        pygame.draw.circle(screen, color, (REGISTERS[xr], REGISTERS[yr]), REGISTERS[rr])


def instr_draw_line(x1r, y1r, x2r, y2r, color):
    if screen:
        pygame.draw.line(
            screen,
            color,
            (REGISTERS[x1r], REGISTERS[y1r]),
            (REGISTERS[x2r], REGISTERS[y2r]),
        )


def SLEEP(ms):
    time.sleep(ms / 1000)


# ------------------------------
# DISPATCH TABLE
# ------------------------------

INSTRUCTION_SET = {
    "load": instr_load,
    "rload": instr_replace_Load,
    "swap": instr_swap,
    "loadm": instr_load_memory,
    "copym": instr_copy_memory,
    "fillm": instr_fill_memory,
    "clearm": instr_clear_memory,
    "storem": instr_storem,
    "add": instr_add,
    "sub": instr_sub,
    "mul": instr_mul,
    "div": instr_div,
    "mod": instr_mod,
    "pow": instr_pow,
    "NOT": instr_NOT,
    "OR": instr_OR,
    "AND": instr_AND,
    "XOR": instr_XOR,
    "left_shift": instr_left_shift,
    "right_shift": instr_right_shift,
    "cmp": instr_cmp,
    "jump": instr_jump,
    "jeq": instr_jeq,
    "jlt": instr_jlt,
    "jgt": instr_jgt,
    "jnz": instr_jnz,
    "push": instr_push,
    "pop": instr_pop,
    "call": instr_call,
    "ret": instr_ret,
    "print": instr_print,
    "input": instr_input,
    "screen": instr_screen,
    "sleep": SLEEP,
    "clear_screen": instr_clear_screen,
    "pixel": instr_pixel,
}


# ------------------------------
# EXECUTOR
# ------------------------------


class EXEC:
    pc = 0


def execute():
    EXEC.pc = 0
    while EXEC.pc < len(RAM):
        if screen:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
            pygame.display.flip()
        instr = RAM[EXEC.pc]
        if instr is None or instr[0] == "halt":
            break
        cmd, *args = instr
        if cmd in INSTRUCTION_SET:
            # store current PC before instruction
            current_pc = EXEC.pc
            INSTRUCTION_SET[cmd](*args)
            # If PC didn't change (jump didn't happen), increment
            if EXEC.pc == current_pc:
                EXEC.pc += 1
        else:
            raise NameError(f"Unknown instr: {cmd}")


# ------------------------------
# STACK INIT
# ------------------------------

REGISTERS["SP"] = len(STACK)
next_ram_index = 0

execute()
pygame.quit()
sys.exit()
