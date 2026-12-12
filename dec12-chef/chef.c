/* chef.c — an interpreter for Chef (David Morgan-Mar), written from the specification at
 * https://www.dangermouse.net/esoteric/chef.html and https://esolangs.org/wiki/Chef
 *
 * usage: chef recipe.chef < numbers
 *
 * Where the specification is silent, this interpreter (and chef.py, which behaves the same) does:
 *  - values are 64-bit integers; Divide is integer division (truncated, as in C);
 *  - Take reads the next whitespace-separated integer from stdin; at end of input it reads 0;
 *  - Serves / Refrigerate print dry values as decimal numbers with no separator and liquid
 *    values as characters (UTF-8);
 *  - Add dry ingredients pushes the sum of the dry ingredients;
 *  - an auxiliary recipe's first mixing bowl is pushed, bottom first, onto the caller's first
 *    mixing bowl (so it keeps its order);
 *  - the past tense at the end of a loop must start with the loop verb (minus a final 'e'),
 *    e.g. Baste ... basted, Wrap ... wrapped.
 */
#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>

typedef long long ll;
typedef struct { ll v; char liq; } val;
typedef struct { val *a; int n, cap; } stk;

enum { TAKE, PUT, FOLD, ADD, REMOVE, COMBINE, DIVIDE, ADDDRY, LIQ, LIQBOWL, STIR, STIRING, MIX,
       CLEAN, POUR, LOOP, ENDLOOP, SETASIDE, SERVE, REFRIG };

typedef struct { int op, ing, a, b; ll n; int jump; char *verb; } stmt;
typedef struct { char *name; ll v; int defined; char liq, dry; } ingr;
typedef struct {
    char *title;
    ingr *ing; int ning;
    stmt *st; int nst;
    int serves;
} recipe;

static recipe *R; static int NR;

static void die(const char *m, const char *s) { fprintf(stderr, "chef: %s%s%s\n", m, s ? ": " : "", s ? s : ""); exit(1); }

static char *trim(char *s) {
    while (isspace((unsigned char)*s)) s++;
    char *e = s + strlen(s);
    while (e > s && isspace((unsigned char)e[-1])) *--e = 0;
    return s;
}
static int starts(const char *s, const char *p) { return !strncmp(s, p, strlen(p)); }

/* ---------- parsing ---------- */
static int find_ing(recipe *r, const char *name) {
    for (int i = 0; i < r->ning; i++) if (!strcmp(r->ing[i].name, name)) return i;
    die("unknown ingredient", name); return -1;
}
static int find_recipe(const char *t) {
    for (int i = 0; i < NR; i++) if (!strcasecmp(R[i].title, t)) return i;
    die("unknown recipe", t); return -1;
}

static void parse_ingredient(recipe *r, char *line) {
    static const char *dry[] = {"g", "kg", "pinch", "pinches", 0};
    static const char *liq[] = {"ml", "l", "dash", "dashes", 0};
    static const char *any[] = {"cup", "cups", "teaspoon", "teaspoons", "tablespoon", "tablespoons", 0};
    ingr g = {0};
    char *p = trim(line), *q;
    if (isdigit((unsigned char)*p) || (*p == '-' && isdigit((unsigned char)p[1]))) {
        g.v = strtoll(p, &q, 10); g.defined = 1; p = trim(q);
    }
    int heaped = 0;
    if (starts(p, "heaped ") || starts(p, "level ")) { heaped = 1; p = trim(strchr(p, ' ')); }
    char word[64]; int k = 0;
    while (p[k] && !isspace((unsigned char)p[k]) && k < 63) word[k] = p[k], k++;
    word[k] = 0;
    int found = 0;
    if (p[k]) {
        for (int i = 0; dry[i]; i++) if (!strcmp(word, dry[i])) g.dry = 1, found = 1;
        for (int i = 0; liq[i]; i++) if (!strcmp(word, liq[i])) g.liq = 1, found = 1;
        for (int i = 0; any[i]; i++) if (!strcmp(word, any[i])) found = 1;
    }
    if (heaped) g.dry = 1;
    if (found) p = trim(p + k);
    g.name = strdup(p);
    for (int i = 0; i < r->ning; i++)       /* redeclaration replaces */
        if (!strcmp(r->ing[i].name, g.name)) { r->ing[i] = g; return; }
    r->ing = realloc(r->ing, (r->ning + 1) * sizeof(ingr));
    r->ing[r->ning++] = g;
}

/* "[the] [Nth] mixing bowl" / "baking dish" at s; returns index (0-based), default 0 */
static int ordinal(const char *s) {
    while (*s == ' ') s++;
    if (starts(s, "the ")) s += 4;
    if (isdigit((unsigned char)*s)) return atoi(s) - 1;
    return 0;
}

static void add_stmt(recipe *r, stmt s) {
    r->st = realloc(r->st, (r->nst + 1) * sizeof(stmt));
    r->st[r->nst++] = s;
}

static char *between(const char *s, const char *a, const char *b) {   /* text after a, before b */
    const char *p = s + strlen(a), *e = b ? strstr(p, b) : p + strlen(p);
    if (!e) e = p + strlen(p);
    char *t = strndup(p, e - p);
    return trim(t);
}

static void parse_stmt(recipe *r, char *s, int *loopstack, int *nloop) {
    stmt t = {0};
    s = trim(s);
    if (!*s) return;
    char *u;
    if (starts(s, "Take ")) { t.op = TAKE; t.ing = find_ing(r, between(s, "Take ", " from refrigerator")); }
    else if (starts(s, "Put ")) { t.op = PUT; t.ing = find_ing(r, between(s, "Put ", " into ")); t.a = ordinal(strstr(s, " into ") + 6); }
    else if (starts(s, "Fold ")) { t.op = FOLD; t.ing = find_ing(r, between(s, "Fold ", " into ")); t.a = ordinal(strstr(s, " into ") + 6); }
    else if (starts(s, "Add dry ingredients")) { t.op = ADDDRY; u = strstr(s, " to "); t.a = u ? ordinal(u + 4) : 0; }
    else if (starts(s, "Add ")) { t.op = ADD; u = strstr(s, " to "); t.ing = find_ing(r, between(s, "Add ", u ? " to " : 0)); t.a = u ? ordinal(u + 4) : 0; }
    else if (starts(s, "Remove ")) { t.op = REMOVE; u = strstr(s, " from "); t.ing = find_ing(r, between(s, "Remove ", u ? " from " : 0)); t.a = u ? ordinal(u + 6) : 0; }
    else if (starts(s, "Combine ")) { t.op = COMBINE; u = strstr(s, " into "); t.ing = find_ing(r, between(s, "Combine ", u ? " into " : 0)); t.a = u ? ordinal(u + 6) : 0; }
    else if (starts(s, "Divide ")) { t.op = DIVIDE; u = strstr(s, " into "); t.ing = find_ing(r, between(s, "Divide ", u ? " into " : 0)); t.a = u ? ordinal(u + 6) : 0; }
    else if (starts(s, "Liquefy contents of") || starts(s, "Liquify contents of")) { t.op = LIQBOWL; t.a = ordinal(s + 19); }
    else if (starts(s, "Liquefy ") || starts(s, "Liquify ")) { t.op = LIQ; t.ing = find_ing(r, trim(s + 8)); }
    else if (starts(s, "Stir ") && strstr(s, " minutes")) {
        t.op = STIR; u = strstr(s, " for ");
        if (!u) die("bad Stir", s);
        t.a = starts(s, "Stir for") ? 0 : ordinal(s + 5);
        t.n = atoll(u + 5);
    }
    else if (starts(s, "Stir ")) { t.op = STIRING; t.ing = find_ing(r, between(s, "Stir ", " into ")); t.a = ordinal(strstr(s, " into ") + 6); }
    else if (starts(s, "Mix")) { t.op = MIX; t.a = ordinal(s + 3); }
    else if (starts(s, "Clean ")) { t.op = CLEAN; t.a = ordinal(s + 6); }
    else if (starts(s, "Pour contents of")) { t.op = POUR; t.a = ordinal(s + 16); t.b = ordinal(strstr(s, " into ") + 6); }
    else if (!strcmp(s, "Set aside")) t.op = SETASIDE;
    else if (starts(s, "Serve with ")) { t.op = SERVE; t.verb = strdup(trim(s + 11)); }
    else if (starts(s, "Refrigerate")) { t.op = REFRIG; u = strstr(s, " for "); t.n = u ? atoll(u + 5) : 0; }
    else if ((u = strstr(s, " until "))) {
        t.op = ENDLOOP;
        char *v = trim(u + 7);
        if (!*nloop) die("until without loop", s);
        int start = loopstack[--*nloop];
        char *verb = r->st[start].verb;
        size_t vl = strlen(verb);
        if (vl > 1 && verb[vl - 1] == 'e') vl--;
        if (strncasecmp(v, verb, vl)) die("loop verbs do not match", s);
        char *sp = strchr(s, ' ');
        *u = 0;
        if (sp && sp < u) { char *x = trim(sp); if (starts(x, "the ")) x += 4; if (*x) t.ing = find_ing(r, trim(x)) + 1; }
        t.jump = start;
        r->st[start].jump = r->nst;
    }
    else {
        char *sp = strstr(s, " the ");
        if (!sp) die("cannot parse statement", s);
        t.op = LOOP; t.verb = strndup(s, sp - s); t.ing = find_ing(r, trim(sp + 5));
        loopstack[(*nloop)++] = r->nst;
    }
    add_stmt(r, t);
}

static void parse(char *text) {
    /* split into paragraphs on blank lines */
    char **par = 0; int np = 0;
    char *p = text;
    while (*p) {
        while (*p == '\n' || *p == '\r') p++;
        if (!*p) break;
        char *st = p;
        for (;;) {
            char *nl = strchr(p, '\n');
            if (!nl) { p += strlen(p); break; }
            char *q = nl + 1;
            while (*q == ' ' || *q == '\t' || *q == '\r') q++;
            if (*q == '\n' || !*q) { *nl = 0; p = q; break; }
            p = nl + 1;
        }
        par = realloc(par, (np + 1) * sizeof(char *));
        par[np++] = st;
    }
    int i = 0;
    while (i < np) {
        recipe r = {0};
        char *t = trim(par[i++]);
        char *dot = strchr(t, '.'); if (dot) *dot = 0;
        r.title = strdup(trim(t));
        while (i < np && !starts(trim(par[i]), "Ingredients.") && !starts(trim(par[i]), "Method.")) {
            char *x = trim(par[i]);
            if (starts(x, "Cooking time") || starts(x, "Pre-heat")) { i++; continue; }
            i++;                         /* comment paragraph */
        }
        if (i < np && starts(trim(par[i]), "Ingredients.")) {
            char *x = trim(par[i++]) + 12;
            char *line = strtok(x, "\n");
            while (line) { if (*trim(line)) parse_ingredient(&r, line); line = strtok(0, "\n"); }
        }
        while (i < np && (starts(trim(par[i]), "Cooking time") || starts(trim(par[i]), "Pre-heat"))) i++;
        if (i >= np || !starts(trim(par[i]), "Method.")) die("missing Method in recipe", r.title);
        char *m = trim(par[i++]) + 7;
        for (char *c = m; *c; c++) if (*c == '\n' || *c == '\r' || *c == '\t') *c = ' ';
        int loopstack[256], nloop = 0;
        char *s = m;
        for (;;) {
            char *e = strchr(s, '.');
            if (!e) { if (*trim(s)) die("statement without full stop", s); break; }
            *e = 0;
            parse_stmt(&r, s, loopstack, &nloop);
            s = e + 1;
        }
        if (nloop) die("unterminated loop in", r.title);
        if (i < np && starts(trim(par[i]), "Serves ")) r.serves = atoi(trim(par[i++]) + 7);
        R = realloc(R, (NR + 1) * sizeof(recipe));
        R[NR++] = r;
    }
    for (int k = 0; k < NR; k++)
        for (int j = 0; j < R[k].nst; j++) {
            stmt *t = &R[k].st[j];
            if (t->op == SERVE) t->a = find_recipe(t->verb);
            if (t->op == SETASIDE) {     /* jump to the end of the innermost enclosing loop */
                int depth = 0, e = j + 1;
                for (; e < R[k].nst; e++) {
                    if (R[k].st[e].op == LOOP) depth++;
                    else if (R[k].st[e].op == ENDLOOP) { if (!depth) break; depth--; }
                }
                if (e >= R[k].nst) die("Set aside outside a loop in", R[k].title);
                t->jump = e;
            }
        }
}

/* ---------- running ---------- */
static void push(stk *s, val x) {
    if (s->n == s->cap) { s->cap = s->cap * 2 + 16; s->a = realloc(s->a, s->cap * sizeof(val)); }
    s->a[s->n++] = x;
}
static stk *grow(stk **b, int *nb, int k) {
    if (k >= *nb) { *b = realloc(*b, (k + 1) * sizeof(stk)); memset(*b + *nb, 0, (k + 1 - *nb) * sizeof(stk)); *nb = k + 1; }
    return &(*b)[k];
}
static ll readnum(void) {
    ll x;
    if (scanf("%lld", &x) == 1) return x;
    return 0;
}
static void putval(val x) {
    if (!x.liq) { printf("%lld", x.v); return; }
    unsigned c = (unsigned)x.v;
    if (c < 0x80) putchar(c);
    else if (c < 0x800) putchar(0xC0 | c >> 6), putchar(0x80 | (c & 63));
    else if (c < 0x10000) putchar(0xE0 | c >> 12), putchar(0x80 | (c >> 6 & 63)), putchar(0x80 | (c & 63));
    else putchar(0xF0 | c >> 18), putchar(0x80 | (c >> 12 & 63)), putchar(0x80 | (c >> 6 & 63)), putchar(0x80 | (c & 63));
}
static void serve_dishes(stk *d, int nd, int k) {
    for (int i = 0; i < k && i < nd; i++)
        while (d[i].n) putval(d[i].a[--d[i].n]);
}

static void run(int ri, stk **pb, int *pnb, stk **pd, int *pnd) {
    recipe *r = &R[ri];
    ingr *ing = malloc(r->ning * sizeof(ingr) + 1);
    memcpy(ing, r->ing, r->ning * sizeof(ingr));
    stmt *st = r->st;
    for (int pc = 0; pc < r->nst; pc++) {
        stmt *t = &st[pc];
        stk *b;
        switch (t->op) {
        case TAKE: ing[t->ing].v = readnum(); ing[t->ing].defined = 1; break;
        case PUT:
            if (!ing[t->ing].defined) die("undefined ingredient", ing[t->ing].name);
            push(grow(pb, pnb, t->a), (val){ing[t->ing].v, ing[t->ing].liq}); break;
        case FOLD:
            b = grow(pb, pnb, t->a);
            if (!b->n) die("Fold from an empty mixing bowl", ing[t->ing].name);
            b->n--; ing[t->ing].v = b->a[b->n].v; ing[t->ing].liq = b->a[b->n].liq; ing[t->ing].defined = 1; break;
        case ADD: case REMOVE: case COMBINE: case DIVIDE:
            b = grow(pb, pnb, t->a);
            if (!b->n) die("arithmetic on an empty mixing bowl", ing[t->ing].name);
            if (!ing[t->ing].defined) die("undefined ingredient", ing[t->ing].name);
            {
                ll *x = &b->a[b->n - 1].v, y = ing[t->ing].v;
                if (t->op == ADD) *x += y;
                else if (t->op == REMOVE) *x -= y;
                else if (t->op == COMBINE) *x *= y;
                else { if (!y) die("division by zero", ing[t->ing].name); *x /= y; }
            }
            break;
        case ADDDRY: {
            ll s = 0;
            for (int i = 0; i < r->ning; i++) if (ing[i].dry && ing[i].defined) s += ing[i].v;
            push(grow(pb, pnb, t->a), (val){s, 0}); break;
        }
        case LIQ: ing[t->ing].liq = 1; break;
        case LIQBOWL: b = grow(pb, pnb, t->a); for (int i = 0; i < b->n; i++) b->a[i].liq = 1; break;
        case STIR: case STIRING: {
            b = grow(pb, pnb, t->a);
            ll k = t->op == STIR ? t->n : ing[t->ing].v;
            if (b->n && k > 0) {
                if (k > b->n - 1) k = b->n - 1;
                val top = b->a[b->n - 1];
                memmove(b->a + b->n - k, b->a + b->n - 1 - k, k * sizeof(val));
                b->a[b->n - 1 - k] = top;
            }
            break;
        }
        case MIX:
            b = grow(pb, pnb, t->a);
            for (int i = b->n - 1; i > 0; i--) { int j = rand() % (i + 1); val x = b->a[i]; b->a[i] = b->a[j]; b->a[j] = x; }
            break;
        case CLEAN: grow(pb, pnb, t->a)->n = 0; break;
        case POUR: {
            b = grow(pb, pnb, t->a);
            stk *d = grow(pd, pnd, t->b);
            for (int i = 0; i < b->n; i++) push(d, b->a[i]);
            break;
        }
        case LOOP:
            if (!ing[t->ing].defined) die("undefined ingredient", ing[t->ing].name);
            if (!ing[t->ing].v) pc = t->jump;
            break;
        case ENDLOOP:
            if (t->ing) ing[t->ing - 1].v--;
            pc = t->jump - 1;
            break;
        case SETASIDE: pc = t->jump; break;
        case SERVE: {
            int nb = *pnb, nd = *pnd;
            stk *cb = calloc(nb + 1, sizeof(stk)), *cd = calloc(nd + 1, sizeof(stk));
            for (int i = 0; i < nb; i++) { cb[i].n = cb[i].cap = (*pb)[i].n; cb[i].a = malloc(cb[i].n * sizeof(val) + 1); memcpy(cb[i].a, (*pb)[i].a, cb[i].n * sizeof(val)); }
            for (int i = 0; i < nd; i++) { cd[i].n = cd[i].cap = (*pd)[i].n; cd[i].a = malloc(cd[i].n * sizeof(val) + 1); memcpy(cd[i].a, (*pd)[i].a, cd[i].n * sizeof(val)); }
            run(t->a, &cb, &nb, &cd, &nd);
            stk *first = grow(pb, pnb, 0);
            if (nb) for (int i = 0; i < cb[0].n; i++) push(first, cb[0].a[i]);
            for (int i = 0; i < nb; i++) free(cb[i].a);
            for (int i = 0; i < nd; i++) free(cd[i].a);
            free(cb); free(cd);
            break;
        }
        case REFRIG:
            if (t->n) serve_dishes(*pd, *pnd, (int)t->n);
            free(ing);
            return;
        }
    }
    if (ri == 0 && r->serves) serve_dishes(*pd, *pnd, r->serves);
    free(ing);
}

int main(int argc, char **argv) {
    if (argc < 2) die("usage: chef recipe.chef < numbers", 0);
    FILE *f = fopen(argv[1], "rb");
    if (!f) die("cannot open", argv[1]);
    fseek(f, 0, SEEK_END); long len = ftell(f); fseek(f, 0, SEEK_SET);
    char *text = malloc(len + 1);
    if (fread(text, 1, len, f) != (size_t)len) die("cannot read", argv[1]);
    text[len] = 0; fclose(f);
    parse(text);
    stk *b = 0, *d = 0; int nb = 0, nd = 0;
    run(0, &b, &nb, &d, &nd);
    return 0;
}
