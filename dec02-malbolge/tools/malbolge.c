/* Strict Malbolge interpreter following Ben Olmstead's reference semantics.
 * Usage: malbolge [-s] program.mb < input
 *   -s  print the number of executed steps to stderr
 * Aborts (exit 3) if execution ever touches a cell outside 33..126, which the
 * reference interpreter would treat as undefined behaviour.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>

#define MEMSZ 59049
static const char *xlat1 = "+b(29e*j1VMEKLyC})8&m#~W>qxdRp0wkrUo[D7,XTcA\"lI.v%{gJh4G\\-=O@5`_3i<?Z';FNQuY]szf$!BS/|t:Pn6^Ha";
static const char *xlat2 = "5z]&gqtyfr$(we4{WP)H-Zn,[%\\3dL+Q;>U!pJS72FhOA1CB6v^=I_0/8|jsb9m<.TVac`uY*MK'X~xDl}REokN:#?G\"i@";
static unsigned short mem[MEMSZ];

static unsigned crz(unsigned a, unsigned d) {
    static const unsigned t[9] = {1,0,0, 1,0,2, 2,2,1}; /* t[a + 3*d] */
    unsigned r = 0, p = 1;
    for (int i = 0; i < 10; i++) { r += t[a % 3 + 3 * (d % 3)] * p; a /= 3; d /= 3; p *= 3; }
    return r;
}

int main(int argc, char **argv) {
    int steps_flag = 0; const char *path = NULL;
    for (int i = 1; i < argc; i++) { if (!strcmp(argv[i], "-s")) steps_flag = 1; else path = argv[i]; }
    if (!path) { fprintf(stderr, "usage: %s [-s] program\n", argv[0]); return 2; }
    FILE *f = fopen(path, "rb"); if (!f) { perror(path); return 2; }
    unsigned n = 0; int ch;
    while ((ch = fgetc(f)) != EOF) {
        if (isspace(ch)) continue;
        if (ch < 33 || ch > 126 || !strchr("ji*p</vo", xlat1[(ch - 33 + n) % 94])) {
            fprintf(stderr, "invalid character %d at position %u\n", ch, n); return 2;
        }
        if (n == MEMSZ) { fprintf(stderr, "program too long\n"); return 2; }
        mem[n++] = (unsigned short)ch;
    }
    fclose(f);
    if (n < 2) { fprintf(stderr, "program too short\n"); return 2; }
    for (unsigned i = n; i < MEMSZ; i++) mem[i] = (unsigned short)crz(mem[i - 1], mem[i - 2]);

    unsigned a = 0, c = 0, d = 0; unsigned long long steps = 0;
    for (;;) {
        unsigned v = mem[c];
        if (v < 33 || v > 126) { fprintf(stderr, "executed out-of-range cell %u (value %u) after %llu steps\n", c, v, steps); return 3; }
        steps++;
        switch (xlat1[(v - 33 + c) % 94]) {
            case 'j': d = mem[d]; break;
            case 'i': c = mem[d]; break;
            case '*': a = mem[d] = (unsigned short)(mem[d] / 3 + mem[d] % 3 * 19683); break;
            case 'p': a = mem[d] = (unsigned short)crz(a, mem[d]); break;
            case '<': putchar((int)(a & 0xff)); break;
            case '/': { int x = getchar(); a = (x == EOF) ? 59048 : (unsigned)x; } break;
            case 'v': fflush(stdout); if (steps_flag) fprintf(stderr, "steps: %llu\n", steps); return 0;
        }
        if (mem[c] < 33 || mem[c] > 126) { fprintf(stderr, "encrypting out-of-range cell %u (value %u) after %llu steps\n", c, mem[c], steps); return 3; }
        mem[c] = (unsigned short)xlat2[mem[c] - 33];
        c = (c == MEMSZ - 1) ? 0 : c + 1;
        d = (d == MEMSZ - 1) ? 0 : d + 1;
    }
}
