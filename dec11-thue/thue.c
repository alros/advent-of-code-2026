/* A fast Thue interpreter, leftmost strategy only: the same language and conventions as
 * thue.py (see its docstring), for the long runs; use thue.py for random / rightmost order.
 *
 *   cc -O2 -o thue thue.c
 *   ./thue [-v] [-n MAXSTEPS] program.t < input
 *
 * Leftmost: the match starting leftmost is applied, ties going to the rule listed first.  The
 * state is a gap buffer of code points with the gap at the scan position; after a rewrite the
 * scan resumes (maxlhs - 1) symbols to the left of it, as nothing further left can have changed.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef int32_t sym;

static void die(const char *m) { fprintf(stderr, "thue: %s\n", m); exit(2); }
static void *xrealloc(void *p, size_t n) { p = realloc(p, n); if (!p && n) die("out of memory"); return p; }

/* ---- UTF-8 */
static size_t decode(const unsigned char *s, size_t n, sym *out) {
    size_t i = 0, k = 0;
    while (i < n) {
        unsigned c = s[i];
        int len = c < 0x80 ? 1 : c < 0xE0 ? 2 : c < 0xF0 ? 3 : 4;
        sym v = len == 1 ? c : len == 2 ? c & 0x1F : len == 3 ? c & 0x0F : c & 0x07;
        for (int j = 1; j < len && i + j < n; j++) v = (v << 6) | (s[i + j] & 0x3F);
        out[k++] = v;
        i += len;
    }
    return k;
}
static void put_utf8(FILE *f, sym c) {
    if (c < 0x80) fputc(c, f);
    else if (c < 0x800) { fputc(0xC0 | c >> 6, f); fputc(0x80 | (c & 0x3F), f); }
    else if (c < 0x10000) { fputc(0xE0 | c >> 12, f); fputc(0x80 | (c >> 6 & 0x3F), f); fputc(0x80 | (c & 0x3F), f); }
    else { fputc(0xF0 | c >> 18, f); fputc(0x80 | (c >> 12 & 0x3F), f); fputc(0x80 | (c >> 6 & 0x3F), f); fputc(0x80 | (c & 0x3F), f); }
}

/* ---- rules */
enum { PLAIN, INPUT, OUTPUT };
typedef struct { sym *lhs, *rhs; int nl, nr, kind; } Rule;
static Rule *rules;
static int nrules;

/* ---- trie: symbols mapped to dense ids; root has a dense table, other nodes sorted lists */
#define MAXCP 0x110000
static int *symid;                         /* code point -> id (0 = not in any lhs) */
static int nsyms = 1;
typedef struct { int first, rule; } Node; /* rule: lowest rule index ending here, or -1 */
typedef struct { int sym, node, next; } Edge;
static Node *nodes; static int nnodes, capnodes;
static Edge *edges; static int nedges, capedges;
static int *root;                          /* id -> node */

static int newnode(void) {
    if (nnodes == capnodes) { capnodes = capnodes ? 2 * capnodes : 1024; nodes = xrealloc(nodes, capnodes * sizeof *nodes); }
    nodes[nnodes].first = -1; nodes[nnodes].rule = -1;
    return nnodes++;
}
static int child_list(int n, int id) {
    for (int e = nodes[n].first; e >= 0; e = edges[e].next) if (edges[e].sym == id) return edges[e].node;
    return -1;
}
/* after build: open-addressing hash (node, id) -> child, for the matcher */
static uint64_t *hkeys; static int *hvals; static size_t hmask;
static inline size_t hslot(uint64_t key) { return (size_t)((key * 0x9E3779B97F4A7C15ull) >> 20) & hmask; }
static void build_hash(void) {
    size_t size = 1;
    while (size < 2 * (size_t)nedges + 2) size <<= 1;
    hmask = size - 1;
    hkeys = calloc(size, sizeof *hkeys); hvals = malloc(size * sizeof *hvals);
    for (int n = 0; n < nnodes; n++)
        for (int e = nodes[n].first; e >= 0; e = edges[e].next) {
            uint64_t key = ((uint64_t)n << 32 | (uint32_t)edges[e].sym) + 1;
            size_t i = hslot(key);
            while (hkeys[i]) i = (i + 1) & hmask;
            hkeys[i] = key; hvals[i] = edges[e].node;
        }
}
static inline int child(int n, int id) {
    uint64_t key = ((uint64_t)n << 32 | (uint32_t)id) + 1;
    for (size_t i = hslot(key); hkeys[i]; i = (i + 1) & hmask)
        if (hkeys[i] == key) return hvals[i];
    return -1;
}
static void build(void) {
    symid = calloc(MAXCP, sizeof *symid);
    for (int k = 0; k < nrules; k++)
        for (int i = 0; i < rules[k].nl; i++)
            if (!symid[rules[k].lhs[i]]) symid[rules[k].lhs[i]] = nsyms++;
    root = malloc(nsyms * sizeof *root);
    for (int i = 0; i < nsyms; i++) root[i] = -1;
    newnode();                             /* node 0 unused */
    for (int k = 0; k < nrules; k++) {
        Rule *r = &rules[k];
        int id = symid[r->lhs[0]];
        if (root[id] < 0) root[id] = newnode();
        int n = root[id];
        for (int i = 1; i < r->nl; i++) {
            int id2 = symid[r->lhs[i]], c = child_list(n, id2);
            if (c < 0) {
                c = newnode();
                if (nedges == capedges) { capedges = capedges ? 2 * capedges : 1024; edges = xrealloc(edges, capedges * sizeof *edges); }
                edges[nedges] = (Edge){id2, c, nodes[n].first};
                nodes[n].first = nedges++;
            }
            n = c;
        }
        if (nodes[n].rule < 0) nodes[n].rule = k;
    }
    build_hash();
}

/* ---- gap buffer: left = buf[0..gl), right = buf[gr..cap) */
static sym *buf; static size_t cap, gl, gr;
static void ensure(size_t extra) {
    if (gr - gl >= extra) return;
    size_t ncap = 2 * cap + extra, nright = cap - gr;
    buf = xrealloc(buf, ncap * sizeof *buf);
    memmove(buf + ncap - nright, buf + gr, nright * sizeof *buf);
    gr = ncap - nright; cap = ncap;
}
/* lowest rule matching at the start of the right part, -1 if none */
static int match_here(void) {
    if (gr == cap) return -1;
    int id = symid[buf[gr]];
    if (!id || root[id] < 0) return -1;
    int n = root[id], best = nodes[n].rule;
    for (size_t i = gr + 1; i < cap; i++) {
        int id2 = symid[buf[i]];
        if (!id2) break;
        n = child(n, id2);
        if (n < 0) break;
        if (nodes[n].rule >= 0 && (best < 0 || nodes[n].rule < best)) best = nodes[n].rule;
    }
    return best;
}

static sym *read_line(int *len) {          /* one stdin line, CR/LF stripped; EOF -> "" */
    static char *line; static size_t lcap;
    size_t n = 0; int c;
    while ((c = getchar()) != EOF && c != '\n') {
        if (n + 1 >= lcap) { lcap = lcap ? 2 * lcap : 256; line = xrealloc(line, lcap); }
        line[n++] = (char)c;
    }
    if (c == '\n' && n && line[n - 1] == '\r') n--;
    sym *out = malloc((n + 1) * sizeof *out);
    *len = (int)decode((unsigned char *)line, n, out);
    return out;
}

int main(int argc, char **argv) {
    long long maxsteps = 0; int verbose = 0; const char *path = NULL;
    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "-n") && i + 1 < argc) maxsteps = atoll(argv[++i]);
        else if (!strcmp(argv[i], "-v")) verbose = 1;
        else if (!path) path = argv[i];
        else die("usage: thue [-v] [-n MAXSTEPS] program.t < input");
    }
    if (!path) die("usage: thue [-v] [-n MAXSTEPS] program.t < input");
    FILE *f = fopen(path, "rb");
    if (!f) die("cannot open the program");
    fseek(f, 0, SEEK_END); long size = ftell(f); fseek(f, 0, SEEK_SET);
    char *src = malloc(size + 1);
    if (fread(src, 1, size, f) != (size_t)size) die("read error");
    src[size] = 0; fclose(f);

    /* parse: lines with ::= are rules until one with both sides blank */
    char *p = src, *init = NULL;
    int caprules = 0;
    while (*p) {
        char *eol = strchr(p, '\n'); if (!eol) eol = p + strlen(p);
        char *sep = NULL;
        for (char *q = p; q + 3 <= eol; q++) if (q[0] == ':' && q[1] == ':' && q[2] == '=') { sep = q; break; }
        if (sep) {
            int blank = 1;
            for (char *q = p; q < eol; q++) if (q < sep || q >= sep + 3) if (*q != ' ' && *q != '\t' && *q != '\r') blank = 0;
            if (blank) { init = *eol ? eol + 1 : eol; break; }
            if (sep == p) die("empty left-hand side");
            if (nrules == caprules) { caprules = caprules ? 2 * caprules : 1024; rules = xrealloc(rules, caprules * sizeof *rules); }
            Rule *r = &rules[nrules++];
            size_t nl = sep - p, nr = eol - (sep + 3);
            r->lhs = malloc((nl + 1) * sizeof(sym)); r->rhs = malloc((nr + 1) * sizeof(sym));
            r->nl = (int)decode((unsigned char *)p, nl, r->lhs);
            r->nr = (int)decode((unsigned char *)sep + 3, nr, r->rhs);
            r->kind = PLAIN;
            if (r->nr == 3 && r->rhs[0] == ':' && r->rhs[1] == ':' && r->rhs[2] == ':') r->kind = INPUT;
            else if (r->nr >= 1 && r->rhs[0] == '~') r->kind = OUTPUT;
        }
        p = *eol ? eol + 1 : eol;
    }
    if (!init) die("no `::=` line terminating the rule list");
    if (!nrules) return 0;
    size_t ilen = strlen(init);
    if (ilen && init[ilen - 1] == '\n') ilen--;
    build();
    int back = 0;
    for (int k = 0; k < nrules; k++) if (rules[k].nl - 1 > back) back = rules[k].nl - 1;

    cap = ilen + 1024; buf = malloc(cap * sizeof *buf);
    sym *tmp = malloc((ilen + 1) * sizeof *tmp);
    size_t n0 = decode((unsigned char *)init, ilen, tmp);
    gl = 0; gr = cap - n0;
    memcpy(buf + gr, tmp, n0 * sizeof *buf);
    free(tmp);

    long long steps = 0;
    for (;;) {
        int k;
        while ((k = match_here()) < 0) {   /* advance the gap */
            if (gr == cap) goto halt;
            buf[gl++] = buf[gr++];
        }
        Rule *r = &rules[k];
        gr += r->nl;                       /* delete the match */
        sym *rep = r->rhs; int nrep = r->nr; sym *owned = NULL;
        if (r->kind == INPUT) { fflush(stdout); owned = rep = read_line(&nrep); }
        else if (r->kind == OUTPUT) {
            if (r->nr == 1) putchar('\n');
            else for (int i = 1; i < r->nr; i++) put_utf8(stdout, r->rhs[i]);
            nrep = 0;
        }
        ensure(nrep);
        gr -= nrep;
        memcpy(buf + gr, rep, nrep * sizeof *buf);
        free(owned);
        for (int i = 0; i < back && gl > 0; i++) buf[--gr] = buf[--gl];
        steps++;
        if (maxsteps && steps >= maxsteps) { fflush(stdout); die("step limit reached"); }
    }
halt:
    fflush(stdout);
    if (verbose) fprintf(stderr, "halted after %lld steps, final length %zu\n", steps, gl + (cap - gr));
    return 0;
}
