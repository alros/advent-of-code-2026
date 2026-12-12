/* Readable version of solution-part1.c (same algorithm, same output).
 *
 * usage: plain-part1 [K [-v]] < input   K = expansions of the letter T (default 9: room T's map,
 *                                        expanded 8 more times; the first room if there is no T)
 *                                        -v prints the size of the graphs of every level
 *
 * Every block "letter c expanded k times, then drawn with the second maps" is a square of
 * S = m * n^k cells.  Its paths can only reach the outside through its open border cells, so
 * it is summarised as a small weighted graph: the open border cells ("ports") plus the junctions
 * of its corridors, with the corridors contracted into weighted edges.  A piece of the block that
 * touches the border only once is useless (a path would have to leave where it came in), so it is
 * dropped with its port: the ports are a sparse, sorted list.  A block of level k+1 is n*n copies
 * of level-k graphs glued along ports with the same offset, contracted again.  The answer is a
 * multi-source Dijkstra from the left ports of the top block to its right ports.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef long long ll;
typedef struct {
    int nn, ne, np;      /* nodes, edges, ports */
    int *a, *b;          /* edge list */
    ll *w;
    int *ps, *pn;        /* port: side (0 top,1 right,2 bottom,3 left), node, offset along the */
    ll *po;              /* side; sorted by (side, offset) */
    ll S;                /* side in cells */
    int ce, cp;          /* capacities */
} G;

static int n, m, L, verbose;
static char first[64][32][32], second[64][32][32];
static int id[256];

static void addedge(G *g, int u, int v, ll w) {
    if (g->ne == g->ce) {
        g->ce = g->ce * 2 + 16;
        g->a = realloc(g->a, g->ce * sizeof(int));
        g->b = realloc(g->b, g->ce * sizeof(int));
        g->w = realloc(g->w, g->ce * sizeof(ll));
    }
    g->a[g->ne] = u; g->b[g->ne] = v; g->w[g->ne] = w; g->ne++;
}

static void addport(G *g, int side, ll off, int node) {
    if (g->np == g->cp) {
        g->cp = g->cp * 2 + 16;
        g->ps = realloc(g->ps, g->cp * sizeof(int));
        g->pn = realloc(g->pn, g->cp * sizeof(int));
        g->po = realloc(g->po, g->cp * sizeof(ll));
    }
    g->ps[g->np] = side; g->po[g->np] = off; g->pn[g->np] = node; g->np++;
}

static void release(G *g) {
    free(g->a); free(g->b); free(g->w); free(g->ps); free(g->pn); free(g->po);
    memset(g, 0, sizeof *g);
}

/* CSR adjacency: head[x]..head[x+1] in adj (edge ids) */
static int *head, *adj;
static void csr(G *g) {
    head = calloc(g->nn + 2, sizeof(int));
    adj = malloc((2 * (size_t)g->ne + 1) * sizeof(int));
    for (int e = 0; e < g->ne; e++) head[g->a[e] + 2]++, head[g->b[e] + 2]++;
    for (int x = 0; x <= g->nn; x++) head[x + 1] += head[x];
    for (int e = 0; e < g->ne; e++) adj[head[g->a[e] + 1]++] = e, adj[head[g->b[e] + 1]++] = e;
}

static int find(int *up, int x) {
    while (up[x] != x) x = up[x] = up[up[x]];
    return x;
}

/* prune dead ends (non-port leaves, repeatedly); keep ports and junctions (degree >= 3); replace
 * chains of degree-2 nodes by one edge; drop isolated cycles; then drop the components with fewer
 * than 2 ports */
static G contract(G *g) {
    csr(g);
    int *nid = malloc(g->nn * sizeof(int)), *isport = calloc(g->nn, sizeof(int));
    int *deg = malloc(g->nn * sizeof(int)), *queue = malloc(g->nn * sizeof(int)), qn = 0;
    char *dead = calloc(g->ne + 1, 1);
    for (int i = 0; i < g->np; i++) isport[g->pn[i]] = 1;
    for (int x = 0; x < g->nn; x++)
        if ((deg[x] = head[x + 1] - head[x]) == 1 && !isport[x]) queue[qn++] = x;
    while (qn) {
        int x = queue[--qn];
        for (int i = head[x]; i < head[x + 1]; i++) {
            int e = adj[i], y = g->a[e] ^ g->b[e] ^ x;
            if (dead[e]) continue;
            dead[e] = 1; deg[x]--;
            if (--deg[y] == 1 && !isport[y]) queue[qn++] = y;
        }
    }
    G r = {0};
    for (int x = 0; x < g->nn; x++) nid[x] = (isport[x] || deg[x] >= 3) ? r.nn++ : -1;
    for (int x = 0; x < g->nn; x++) {
        if (nid[x] < 0) continue;
        for (int i = head[x]; i < head[x + 1]; i++) {
            int e = adj[i], y = g->a[e] ^ g->b[e] ^ x;
            ll w = g->w[e];
            if (dead[e]) continue;
            while (nid[y] < 0) {         /* y has exactly 2 live edges: take the other one */
                int j = head[y];
                while (dead[adj[j]] || adj[j] == e) j++;
                e = adj[j]; w += g->w[e]; y = g->a[e] ^ g->b[e] ^ y;
            }
            if (x < y) addedge(&r, nid[x], nid[y], w);
        }
    }
    free(deg); free(queue); free(dead);
    free(head); free(adj); free(isport);
    /* components and their port counts */
    int *up = malloc(r.nn * sizeof(int)), *cnt = calloc(r.nn, sizeof(int)), *keep = malloc(r.nn * sizeof(int));
    for (int x = 0; x < r.nn; x++) up[x] = x;
    for (int e = 0; e < r.ne; e++) up[find(up, r.a[e])] = find(up, r.b[e]);
    for (int i = 0; i < g->np; i++) cnt[find(up, nid[g->pn[i]])]++;
    G q = {0};
    for (int x = 0; x < r.nn; x++) keep[x] = cnt[find(up, x)] >= 2 ? q.nn++ : -1;
    for (int e = 0; e < r.ne; e++)
        if (keep[r.a[e]] >= 0) addedge(&q, keep[r.a[e]], keep[r.b[e]], r.w[e]);
    for (int i = 0; i < g->np; i++)
        if (keep[nid[g->pn[i]]] >= 0) addport(&q, g->ps[i], g->po[i], keep[nid[g->pn[i]]]);
    q.S = g->S;
    free(up); free(cnt); free(keep); free(nid);
    release(&r); release(g);
    return q;
}

/* level 0: the cells of the second map of letter c */
static G tile(int c) {
    G g = {0};
    g.S = m;
    g.nn = m * m;
    for (int y = 0; y < m; y++)
        for (int x = 0; x < m; x++) {
            if (second[c][y][x] != '.') continue;
            if (x + 1 < m && second[c][y][x + 1] == '.') addedge(&g, y * m + x, y * m + x + 1, 1);
            if (y + 1 < m && second[c][y + 1][x] == '.') addedge(&g, y * m + x, y * m + x + m, 1);
        }
    for (int o = 0; o < m; o++) if (second[c][0][o] == '.') addport(&g, 0, o, o);
    for (int o = 0; o < m; o++) if (second[c][o][m - 1] == '.') addport(&g, 1, o, o * m + m - 1);
    for (int o = 0; o < m; o++) if (second[c][m - 1][o] == '.') addport(&g, 2, o, (m - 1) * m + o);
    for (int o = 0; o < m; o++) if (second[c][o][0] == '.') addport(&g, 3, o, o * m);
    return g;
}

/* ports of side s of g: [*lo, *hi) */
static void sideports(G *g, int s, int *lo, int *hi) {
    int i = 0;
    while (i < g->np && g->ps[i] < s) i++;
    *lo = i;
    while (i < g->np && g->ps[i] == s) i++;
    *hi = i;
}

/* glue side s1 of block A (node base ba) to side s2 of block B (base bb): same offsets */
static void glue(G *out, G *A, int s1, int ba, G *B, int s2, int bb) {
    int i, ie, j, je;
    sideports(A, s1, &i, &ie);
    sideports(B, s2, &j, &je);
    while (i < ie && j < je) {
        if (A->po[i] < B->po[j]) i++;
        else if (A->po[i] > B->po[j]) j++;
        else addedge(out, A->pn[i++] + ba, B->pn[j++] + bb, 1);
    }
}

/* letter c one level up, from the graphs sub[] of the level below */
static G compose(int c, G *sub) {
    G g = {0};
    int base[32][32];
    ll S = sub[0].S;
    g.S = S * n;
#define SUB(i, j) (&sub[id[(unsigned char)first[c][i][j]]])
    for (int i = 0; i < n; i++)
        for (int j = 0; j < n; j++) {
            G *s = SUB(i, j);
            base[i][j] = g.nn;
            for (int e = 0; e < s->ne; e++) addedge(&g, s->a[e] + g.nn, s->b[e] + g.nn, s->w[e]);
            g.nn += s->nn;
        }
    for (int i = 0; i < n; i++)
        for (int j = 0; j < n; j++) {
            if (j + 1 < n) glue(&g, SUB(i, j), 1, base[i][j], SUB(i, j + 1), 3, base[i][j + 1]);
            if (i + 1 < n) glue(&g, SUB(i, j), 2, base[i][j], SUB(i + 1, j), 0, base[i + 1][j]);
        }
    for (int side = 0; side < 4; side++)
        for (int k = 0; k < n; k++) {
            int i = side == 0 ? 0 : side == 2 ? n - 1 : k, j = side == 1 ? n - 1 : side == 3 ? 0 : k, lo, hi;
            G *s = SUB(i, j);
            sideports(s, side, &lo, &hi);
            for (int p = lo; p < hi; p++) addport(&g, side, s->po[p] + k * S, s->pn[p] + base[i][j]);
        }
    return g;
}

/* binary heap Dijkstra, sources: left ports, targets: right ports */
static ll dijkstra(G *g) {
    csr(g);
    size_t cap = 2 * (size_t)g->ne + g->np + 1;
    ll *hk = malloc(cap * sizeof(ll));
    int *hv = malloc(cap * sizeof(int)), hn = 0;
    char *done = calloc(g->nn, 1), *target = calloc(g->nn, 1);
#define PUSH(k, v) { int p = hn++; while (p && hk[(p - 1) / 2] > (k)) hk[p] = hk[(p - 1) / 2], hv[p] = hv[(p - 1) / 2], p = (p - 1) / 2; hk[p] = (k); hv[p] = (v); }
    for (int i = 0; i < g->np; i++) {
        if (g->ps[i] == 3) PUSH(0, g->pn[i]);
        if (g->ps[i] == 1) target[g->pn[i]] = 1;
    }
    while (hn) {
        ll k = hk[0], lk = hk[--hn];
        int x = hv[0], lv = hv[hn], p = 0;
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

static void stats(int k, G *lev) {
    long nn = 0, ne = 0, np = 0;
    int maxp = 0;
    for (int c = 0; c < L; c++) {
        nn += lev[c].nn; ne += lev[c].ne; np += lev[c].np;
        if (lev[c].np > maxp) maxp = lev[c].np;
    }
    fprintf(stderr, "level %d: %ld nodes, %ld edges, %ld ports (max %d per block)\n", k, nn, ne, np, maxp);
}

int main(int argc, char **argv) {
    int K = argc > 1 ? atoi(argv[1]) : 9;
    verbose = argc > 2;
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
    if (verbose) stats(0, lev);
    for (int k = 1; k < K; k++) {
        for (int c = 0; c < L; c++) { G t = compose(c, lev); nxt[c] = contract(&t); }
        for (int c = 0; c < L; c++) release(&lev[c]), lev[c] = nxt[c];
        if (verbose) stats(k, lev);
    }
    G top = K ? compose(first_room, lev) : lev[first_room];
    printf("%lld\n", dijkstra(&top));
    return 0;
}
