/* The first version of plain-part1.c, kept as an independent check: every open border cell is a
 * port (dense arrays), no pruning.  Exact, but the memory grows with the side of the map. */
/* (original header follows)
 *
 * usage: plain-part1 [K] < input      K = expansions of the first room's letter (default 9:
 *                                      the first room's map, expanded 8 more times)
 *
 * Every block "letter c expanded k times, then drawn with the second maps" is a square of
 * S = m * n^k cells.  Its paths can only reach the outside through its open border cells, so
 * it is summarised as a small weighted graph: the open border cells ("ports") plus the junctions
 * of its corridors, with the corridors contracted into weighted edges.  A block of level k+1 is
 * 25 (n*n) copies of level-k graphs glued along matching ports, contracted again.  The answer is
 * a multi-source Dijkstra from the left ports of the top block to its right ports.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    int nn, ne;          /* nodes, edges */
    int *a, *b, *w;      /* edge list */
    int S;               /* side in cells */
    int *port;           /* 4*S: side s (0 top,1 right,2 bottom,3 left), offset o -> node or -1 */
} G;

static int n, m, L;                  /* first-map side, second-map side, number of letters */
static char first[64][32][32], second[64][32][32];
static int id[256];

static void addedge(G *g, int *cap, int u, int v, int w) {
    if (g->ne == *cap) {
        *cap = *cap * 2 + 16;
        g->a = realloc(g->a, *cap * sizeof(int));
        g->b = realloc(g->b, *cap * sizeof(int));
        g->w = realloc(g->w, *cap * sizeof(int));
    }
    g->a[g->ne] = u; g->b[g->ne] = v; g->w[g->ne] = w; g->ne++;
}

/* CSR adjacency: head[x]..head[x+1] in adj (edge ids) */
static int *head, *adj;
static void csr(G *g) {
    head = calloc(g->nn + 2, sizeof(int));
    adj = malloc((2 * g->ne + 1) * sizeof(int));
    for (int e = 0; e < g->ne; e++) head[g->a[e] + 2]++, head[g->b[e] + 2]++;
    for (int x = 0; x <= g->nn; x++) head[x + 1] += head[x];
    for (int e = 0; e < g->ne; e++) adj[head[g->a[e] + 1]++] = e, adj[head[g->b[e] + 1]++] = e;
}

/* keep ports and junctions (degree >= 3); replace chains of degree-2 nodes by one edge; drop
 * dead ends and isolated cycles */
static G contract(G *g) {
    csr(g);
    int *isport = calloc(g->nn, sizeof(int)), *nid = malloc(g->nn * sizeof(int));
    for (int i = 0; i < 4 * g->S; i++) if (g->port[i] >= 0) isport[g->port[i]] = 1;
    G r = {0};
    int cap = 0;
    for (int x = 0; x < g->nn; x++) {
        int d = head[x + 1] - head[x];
        nid[x] = (isport[x] || d >= 3) ? r.nn++ : -1;
    }
    for (int x = 0; x < g->nn; x++) {
        if (nid[x] < 0) continue;
        for (int i = head[x]; i < head[x + 1]; i++) {
            int e = adj[i], y = g->a[e] ^ g->b[e] ^ x, w = g->w[e];
            while (nid[y] < 0 && head[y + 1] - head[y] == 2) {
                int f = adj[head[y]] == e ? adj[head[y] + 1] : adj[head[y]];
                e = f; w += g->w[e]; y = g->a[e] ^ g->b[e] ^ y;
            }
            if (nid[y] >= 0 && x < y) addedge(&r, &cap, nid[x], nid[y], w);
        }
    }
    r.S = g->S;
    r.port = malloc(4 * r.S * sizeof(int));
    for (int i = 0; i < 4 * r.S; i++) r.port[i] = g->port[i] < 0 ? -1 : nid[g->port[i]];
    free(head); free(adj); free(isport); free(nid);
    free(g->a); free(g->b); free(g->w); free(g->port);
    return r;
}

/* level 0: the cells of the second map of letter c */
static G tile(int c) {
    G g = {0};
    int cap = 0;
    g.S = m;
    g.nn = m * m;
    for (int y = 0; y < m; y++)
        for (int x = 0; x < m; x++) {
            if (second[c][y][x] != '.') continue;
            if (x + 1 < m && second[c][y][x + 1] == '.') addedge(&g, &cap, y * m + x, y * m + x + 1, 1);
            if (y + 1 < m && second[c][y + 1][x] == '.') addedge(&g, &cap, y * m + x, y * m + x + m, 1);
        }
    g.port = malloc(4 * m * sizeof(int));
    for (int o = 0; o < m; o++) {
        g.port[o] = second[c][0][o] == '.' ? o : -1;
        g.port[m + o] = second[c][o][m - 1] == '.' ? o * m + m - 1 : -1;
        g.port[2 * m + o] = second[c][m - 1][o] == '.' ? (m - 1) * m + o : -1;
        g.port[3 * m + o] = second[c][o][0] == '.' ? o * m : -1;
    }
    return g;
}

/* letter c one level up, from the graphs sub[] of the level below */
static G compose(int c, G *sub) {
    G g = {0};
    int cap = 0, S = sub[0].S, base[32][32];
    g.S = S * n;
    for (int i = 0; i < n; i++)
        for (int j = 0; j < n; j++) {
            G *s = &sub[id[(unsigned char)first[c][i][j]]];
            base[i][j] = g.nn;
            for (int e = 0; e < s->ne; e++) addedge(&g, &cap, s->a[e] + g.nn, s->b[e] + g.nn, s->w[e]);
            g.nn += s->nn;
        }
    for (int i = 0; i < n; i++)
        for (int j = 0; j < n; j++) {
            G *s = &sub[id[(unsigned char)first[c][i][j]]];
            for (int o = 0; o < S; o++) {
                if (j + 1 < n) {
                    G *t = &sub[id[(unsigned char)first[c][i][j + 1]]];
                    if (s->port[S + o] >= 0 && t->port[3 * S + o] >= 0)
                        addedge(&g, &cap, s->port[S + o] + base[i][j], t->port[3 * S + o] + base[i][j + 1], 1);
                }
                if (i + 1 < n) {
                    G *t = &sub[id[(unsigned char)first[c][i + 1][j]]];
                    if (s->port[2 * S + o] >= 0 && t->port[o] >= 0)
                        addedge(&g, &cap, s->port[2 * S + o] + base[i][j], t->port[o] + base[i + 1][j], 1);
                }
            }
        }
    g.port = malloc(4 * g.S * sizeof(int));
    for (int k = 0; k < n; k++)
        for (int o = 0; o < S; o++) {
#define P(side, i, j) { G *s = &sub[id[(unsigned char)first[c][i][j]]]; \
            g.port[side * g.S + k * S + o] = s->port[side * S + o] < 0 ? -1 : s->port[side * S + o] + base[i][j]; }
            P(0, 0, k) P(1, k, n - 1) P(2, n - 1, k) P(3, k, 0)
        }
    return g;
}

/* binary heap Dijkstra, sources: left ports, targets: right ports */
static long long dijkstra(G *g) {
    csr(g);
    long long *dist = malloc(g->nn * sizeof(long long));
    long long *hk = malloc((g->ne * 2 + g->nn + 1) * sizeof(long long));
    int *hv = malloc((g->ne * 2 + g->nn + 1) * sizeof(int)), hn = 0;
    for (int x = 0; x < g->nn; x++) dist[x] = -1;
#define PUSH(k, v) { int p = hn++; while (p && hk[(p - 1) / 2] > (k)) hk[p] = hk[(p - 1) / 2], hv[p] = hv[(p - 1) / 2], p = (p - 1) / 2; hk[p] = (k); hv[p] = (v); }
    char *done = calloc(g->nn, 1), *target = calloc(g->nn, 1);
    for (int o = 0; o < g->S; o++) {
        if (g->port[3 * g->S + o] >= 0) PUSH(0, g->port[3 * g->S + o]);
        if (g->port[g->S + o] >= 0) target[g->port[g->S + o]] = 1;
    }
    while (hn) {
        long long k = hk[0];
        int x = hv[0];
        long long lk = hk[--hn];
        int lv = hv[hn], p = 0;
        for (;;) {
            int q = 2 * p + 1;
            if (q >= hn) break;
            if (q + 1 < hn && hk[q + 1] < hk[q]) q++;
            if (hk[q] >= lk) break;
            hk[p] = hk[q]; hv[p] = hv[q]; p = q;
        }
        hk[p] = lk; hv[p] = lv;
        if (done[x]) continue;
        done[x] = 1;
        if (target[x]) return k;
        for (int i = head[x]; i < head[x + 1]; i++) {
            int e = adj[i], y = g->a[e] ^ g->b[e] ^ x;
            if (!done[y]) PUSH(k + g->w[e], y);
        }
    }
    return -1;
}

int main(int argc, char **argv) {
    int K = argc > 1 ? atoi(argv[1]) : 9;
    char line[4096];
    int cur = -1, block = 0, row = 0, inblock = 0, first_room = -1;
    while (fgets(line, sizeof line, stdin)) {
        int len = strcspn(line, "\r\n");
        line[len] = 0;
        if (!strncmp(line, "Room", 4)) {
            char *q = strchr(line, '"');
            id[(unsigned char)q[1]] = cur = L++;
            if (first_room < 0 || q[1] == 'T') first_room = cur;   /* room T, else the first */
            block = 0; inblock = 0;
        } else if (len) {
            if (!inblock) inblock = 1, row = 0, block++;
            if (block == 1) memcpy(first[cur][row], line, len), n = len;
            else memcpy(second[cur][row], line, len), m = len;
            row++;
        } else inblock = 0;
    }
    G lev[64], nxt[64];
    for (int c = 0; c < L; c++) { G t = tile(c); lev[c] = contract(&t); }
    for (int k = 1; k < K; k++) {
        for (int c = 0; c < L; c++) { G t = compose(c, lev); nxt[c] = contract(&t); }
        for (int c = 0; c < L; c++) free(lev[c].a), free(lev[c].b), free(lev[c].w), free(lev[c].port), lev[c] = nxt[c];
    }
    G top = K ? compose(first_room, lev) : lev[first_room];
    printf("%lld\n", dijkstra(&top));
    return 0;
}
