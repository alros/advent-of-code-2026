/*
 * befunge.c - a small Befunge-93 interpreter.
 *
 *   cc -O2 -o befunge befunge.c
 *   ./befunge program.bf < input
 *
 * Standard Befunge-93 instruction set. Deviations from the strict spec:
 *  - cells are 128-bit signed integers; arithmetic overflow aborts with an
 *    error instead of silently wrapping (so a wrong answer can't hide there);
 *  - the IP wraps on the program's bounding box (at least 80x25), but `p`/`g`
 *    may address any cell of a 1024x1024 grid, used as extra storage;
 *  - `~` and `&` push -1 at end of input;
 *  - division or modulo by zero aborts with an error;
 *  - `-t` as first argument traces every executed instruction to stderr.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

typedef __int128 cell;
#define W 1024
#define H 1024
#define STACK 1000000

static cell grid[H][W];
static cell stack[STACK];
static long sp = 0;
static long cw = 80, ch = 25; /* IP torus */

static void die(const char *msg, long x, long y) {
    fprintf(stderr, "befunge: %s at (%ld,%ld)\n", msg, x, y);
    exit(2);
}
static void push(cell v) {
    if (sp >= STACK) die("stack overflow", -1, -1);
    stack[sp++] = v;
}
static cell pop(void) { return sp ? stack[--sp] : 0; }

static void print_cell(cell v) {
    char buf[64];
    int i = 63, neg = v < 0;
    unsigned __int128 u = neg ? -(unsigned __int128)v : (unsigned __int128)v;
    buf[i] = 0;
    do { buf[--i] = '0' + (int)(u % 10); u /= 10; } while (u);
    if (neg) buf[--i] = '-';
    printf("%s ", buf + i);
}

static cell read_int(void) {
    int c, neg = 0;
    cell v = 0;
    do { c = getchar(); } while (c != EOF && c != '-' && (c < '0' || c > '9'));
    if (c == EOF) return -1;
    if (c == '-') { neg = 1; c = getchar(); }
    while (c >= '0' && c <= '9') { v = v * 10 + (c - '0'); c = getchar(); }
    if (c != EOF) ungetc(c, stdin);
    return neg ? -v : v;
}

int main(int argc, char **argv) {
    int trace = 0;
    if (argc > 1 && strcmp(argv[1], "-t") == 0) { trace = 1; argv++; argc--; }
    if (argc != 2) { fprintf(stderr, "usage: befunge [-t] program.bf\n"); return 1; }
    FILE *f = fopen(argv[1], "r");
    if (!f) { perror(argv[1]); return 1; }
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) grid[y][x] = ' ';
    { /* load */
        int c; long x = 0, y = 0;
        while ((c = fgetc(f)) != EOF) {
            if (c == '\r') continue;
            if (c == '\n') { y++; x = 0; continue; }
            if (x >= W || y >= H) die("program too large", x, y);
            grid[y][x++] = c;
            if (x > cw) cw = x;
            if (y + 1 > ch) ch = y + 1;
        }
        fclose(f);
    }
    srand((unsigned)time(NULL));
    setvbuf(stdout, NULL, _IOFBF, 1 << 16);

    long x = 0, y = 0, dx = 1, dy = 0;
    int strmode = 0;
    cell a, b, r;
    for (;;) {
        cell ins = grid[y][x];
        if (trace) fprintf(stderr, "(%ld,%ld) %c sp=%ld top=%lld\n", x, y,
                           (ins >= 32 && ins < 127) ? (int)ins : '?', sp,
                           sp ? (long long)stack[sp - 1] : 0LL);
        if (strmode) {
            if (ins == '"') strmode = 0; else push(ins);
        } else switch ((int)(ins >= 0 && ins < 128 ? ins : 0)) {
            case ' ': break;
            case '+': b = pop(); a = pop();
                if (__builtin_add_overflow(a, b, &r)) die("overflow in +", x, y);
                push(r); break;
            case '-': b = pop(); a = pop();
                if (__builtin_sub_overflow(a, b, &r)) die("overflow in -", x, y);
                push(r); break;
            case '*': b = pop(); a = pop();
                if (__builtin_mul_overflow(a, b, &r)) die("overflow in *", x, y);
                push(r); break;
            case '/': b = pop(); a = pop();
                if (b == 0) die("division by zero", x, y);
                push(a / b); break;
            case '%': b = pop(); a = pop();
                if (b == 0) die("modulo by zero", x, y);
                push(a % b); break;
            case '!': push(pop() == 0); break;
            case '`': b = pop(); a = pop(); push(a > b); break;
            case '>': dx = 1; dy = 0; break;
            case '<': dx = -1; dy = 0; break;
            case '^': dx = 0; dy = -1; break;
            case 'v': dx = 0; dy = 1; break;
            case '?': switch (rand() % 4) {
                    case 0: dx = 1; dy = 0; break; case 1: dx = -1; dy = 0; break;
                    case 2: dx = 0; dy = -1; break; default: dx = 0; dy = 1; }
                break;
            case '_': dx = pop() ? -1 : 1; dy = 0; break;
            case '|': dy = pop() ? -1 : 1; dx = 0; break;
            case '"': strmode = 1; break;
            case ':': a = pop(); push(a); push(a); break;
            case '\\': b = pop(); a = pop(); push(b); push(a); break;
            case '$': pop(); break;
            case '.': print_cell(pop()); break;
            case ',': putchar((int)pop()); break;
            case '#': x = (x + dx + cw) % cw; y = (y + dy + ch) % ch; break;
            case 'p': b = pop(); a = pop(); r = pop(); /* y=b x=a v=r */
                if (a < 0 || a >= W || b < 0 || b >= H) die("p out of bounds", x, y);
                grid[(long)b][(long)a] = r; break;
            case 'g': b = pop(); a = pop();
                if (a < 0 || a >= W || b < 0 || b >= H) die("g out of bounds", x, y);
                push(grid[(long)b][(long)a]); break;
            case '&': push(read_int()); break;
            case '~': { int c = getchar(); push(c == EOF ? -1 : c); } break;
            case '@': fflush(stdout); return 0;
            default:
                if (ins >= '0' && ins <= '9') push(ins - '0');
                else die("unknown instruction", x, y);
        }
        x = (x + dx + cw) % cw;
        y = (y + dy + ch) % ch;
    }
}
