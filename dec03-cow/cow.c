/*
 * Minimal COW interpreter.
 *
 *   cc -O2 -o cow cow.c
 *   ./cow program.cow < input.txt
 *
 * Instructions (code number in brackets):
 *   moo [0]  jump back to the matching MOO
 *   mOo [1]  pointer left            moO [2]  pointer right
 *   mOO [3]  execute the instruction whose code is in the cell (3 or invalid: exit)
 *   Moo [4]  cell == 0: read one byte (EOF -> 0), else print the cell as a char
 *   MOo [5]  decrement               MoO [6]  increment
 *   MOO [7]  cell == 0: skip past the matching moo
 *   OOO [8]  cell = 0
 *   MMM [9]  register empty: copy cell to it; otherwise paste it into the cell and empty it
 *   OOM [10] print the cell as an integer followed by a newline
 *   oom [11] read a line from stdin and store it as an integer
 *
 * Differences from the original interpreter: Moo reads exactly one byte (the
 * original throws away the rest of the line, so a map can't be read char by
 * char), cells are 64 bit and the tape grows as needed.
 * Runs of moO/mOo/MoO/MOo are merged into a single step to make it faster.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char *NAMES[12] = {"moo", "mOo", "moO", "mOO", "Moo", "MOo",
                                "MoO", "MOO", "OOO", "MMM", "OOM", "oom"};

typedef struct { int op; long arg; } Ins;

static long long *tape;
static long tape_len, ptr;
static long long reg;
static int has_reg;

static void ensure(long p) {
    if (p < 0) { fprintf(stderr, "cow: pointer moved left of cell 0\n"); exit(2); }
    if (p >= tape_len) {
        long n = tape_len;
        while (p >= n) n *= 2;
        tape = realloc(tape, n * sizeof *tape);
        memset(tape + tape_len, 0, (n - tape_len) * sizeof *tape);
        tape_len = n;
    }
}

/* Executes a simple (non-loop) instruction. Returns 0 to stop the program. */
static int simple(int op, long arg) {
    long long *m = &tape[ptr];
    switch (op) {
    case 1: ptr -= arg; ensure(ptr); break;
    case 2: ptr += arg; ensure(ptr); break;
    case 3: {
        long long v = *m;
        if (v < 0 || v > 11 || v == 3 || v == 0 || v == 7) return 0;
        return simple((int)v, 1);
    }
    case 4:
        if (*m != 0) putchar((int)*m);
        else { int c = getchar(); *m = c == EOF ? 0 : c; }
        break;
    case 5: *m -= arg; break;
    case 6: *m += arg; break;
    case 8: *m = 0; break;
    case 9:
        if (has_reg) { *m = reg; has_reg = 0; } else { reg = *m; has_reg = 1; }
        break;
    case 10: printf("%lld\n", *m); break;
    case 11: {
        char buf[128];
        *m = fgets(buf, sizeof buf, stdin) ? atoll(buf) : 0;
        break;
    }
    }
    return 1;
}

int main(int argc, char **argv) {
    if (argc != 2) { fprintf(stderr, "usage: %s program.cow < input\n", argv[0]); return 1; }
    FILE *f = fopen(argv[1], "rb");
    if (!f) { perror(argv[1]); return 1; }
    fseek(f, 0, SEEK_END);
    long size = ftell(f);
    fseek(f, 0, SEEK_SET);
    char *src = malloc(size + 1);
    size = (long)fread(src, 1, size, f);
    src[size] = 0;
    fclose(f);

    /* tokenize: every occurrence of a 3-letter instruction, anything else is ignored */
    Ins *prog = malloc((size / 3 + 1) * sizeof *prog);
    long n = 0;
    for (long i = 0; i + 3 <= size;) {
        int op = -1;
        for (int k = 0; k < 12; k++)
            if (memcmp(src + i, NAMES[k], 3) == 0) { op = k; break; }
        if (op < 0) { i++; continue; }
        i += 3;
        if (n > 0 && (op == 1 || op == 2 || op == 5 || op == 6) && prog[n - 1].op == op)
            prog[n - 1].arg++;
        else
            prog[n++] = (Ins){op, 1};
    }

    /* match loops: MOO.arg = index of its moo, moo.arg = index of its MOO */
    long *stack = malloc((n + 1) * sizeof *stack), sp = 0;
    for (long i = 0; i < n; i++) {
        if (prog[i].op == 7) stack[sp++] = i;
        else if (prog[i].op == 0) {
            if (!sp) { fprintf(stderr, "cow: moo without MOO\n"); return 1; }
            long j = stack[--sp];
            prog[j].arg = i;
            prog[i].arg = j;
        }
    }
    if (sp) { fprintf(stderr, "cow: MOO without moo\n"); return 1; }

    tape_len = 1 << 16;
    tape = calloc(tape_len, sizeof *tape);
    for (long ip = 0; ip < n; ip++) {
        Ins in = prog[ip];
        if (in.op == 7) { if (tape[ptr] == 0) ip = in.arg; }
        else if (in.op == 0) { if (tape[ptr] != 0) ip = in.arg; } /* = jump to MOO and retest */
        else if (!simple(in.op, in.arg)) break;
    }
    fflush(stdout);
    return 0;
}
