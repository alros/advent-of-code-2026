#!/usr/bin/env python3
"""Animation of the part 1 algorithm: what it explores at every step, drawn on the final map.

usage: animate-part1.py [file] [-k K] [-o out.html]     (default: input.txt, K=1, animation.html)

It runs the same algorithm as plain-part1.c (blocks summarised as contracted graphs of ports and
junctions, glued level by level, then a multi-source Dijkstra from the left ports to the right
ports of the top block), but every contracted edge remembers its corridor of cells, so each step
of the Dijkstra can be drawn on the fully expanded map.

The page starts from the final map (walls red, background white).  Every step pops one node from
the heap and paints gray the corridors it relaxes; dead ends and pieces of blocks that touch their
border only once were pruned during contraction, so they are never explored and stay white.  When
a right port is popped, the shortest path is painted red and the animation stops.

The real K is 9 (a side of ~6e12 cells): only small K can be drawn.  The side is m * n**K cells
(K=1: 361 for the real input, K=2: 6859, already a very large canvas)."""
import base64
import heapq
import importlib.util
import json
import os
import sys

_spec = importlib.util.spec_from_file_location(
    'reference', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reference-part1.py'))
_ref = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_ref)
parse, solve = _ref.parse, _ref.solve


class G:
    """nodes: cell positions (y, x) in the block; edges: (a, b, w, path from a to b);
    ports: (side, offset, node) sorted by side then offset; S: side in cells."""

    def __init__(self, S):
        self.pos, self.edges, self.ports, self.S = [], [], [], S


def contract(g):
    nn = len(g.pos)
    adj = [[] for _ in range(nn)]
    for e, (a, b, _, _) in enumerate(g.edges):
        adj[a].append(e)
        adj[b].append(e)
    isport = [False] * nn
    for _, _, x in g.ports:
        isport[x] = True
    deg = [len(adj[x]) for x in range(nn)]
    dead = [False] * len(g.edges)
    queue = [x for x in range(nn) if deg[x] == 1 and not isport[x]]
    while queue:                              # prune dead ends, repeatedly
        x = queue.pop()
        for e in adj[x]:
            if dead[e]:
                continue
            a, b = g.edges[e][:2]
            y = a ^ b ^ x
            dead[e] = True
            deg[x] -= 1
            deg[y] -= 1
            if deg[y] == 1 and not isport[y]:
                queue.append(y)
    nid, r_pos = [-1] * nn, []
    for x in range(nn):
        if isport[x] or deg[x] >= 3:
            nid[x] = len(r_pos)
            r_pos.append(g.pos[x])
    r_edges = []

    def walk(e, x):                           # path of edge e from its end x
        a, _, w, p = g.edges[e]
        return (p if a == x else p[::-1]), w

    for x in range(nn):                       # every chain of degree-2 nodes becomes one edge
        if nid[x] < 0:
            continue
        for e in adj[x]:
            if dead[e]:
                continue
            a, b = g.edges[e][:2]
            y = a ^ b ^ x
            path, w = walk(e, x)
            path = list(path)
            while nid[y] < 0:
                e = next(f for f in adj[y] if not dead[f] and f != e)
                p, w2 = walk(e, y)
                path += p[1:]
                w += w2
                a, b = g.edges[e][:2]
                y = a ^ b ^ y
            if x < y:
                r_edges.append((nid[x], nid[y], w, path))
    up = list(range(len(r_pos)))              # drop components with fewer than 2 ports

    def find(x):
        while up[x] != x:
            up[x] = up[up[x]]
            x = up[x]
        return x

    for a, b, _, _ in r_edges:
        up[find(a)] = find(b)
    cnt = [0] * len(r_pos)
    for _, _, x in g.ports:
        cnt[find(nid[x])] += 1
    q = G(g.S)
    keep = [-1] * len(r_pos)
    for x in range(len(r_pos)):
        if cnt[find(x)] >= 2:
            keep[x] = len(q.pos)
            q.pos.append(r_pos[x])
    q.edges = [(keep[a], keep[b], w, p) for a, b, w, p in r_edges if keep[a] >= 0]
    q.ports = [(s, o, keep[nid[x]]) for s, o, x in g.ports if keep[nid[x]] >= 0]
    return q


def tile(wall):
    m = len(wall)
    g = G(m)
    g.pos = [(y, x) for y in range(m) for x in range(m)]
    for y in range(m):
        for x in range(m):
            if wall[y][x] != '.':
                continue
            if x + 1 < m and wall[y][x + 1] == '.':
                g.edges.append((y * m + x, y * m + x + 1, 1, [(y, x), (y, x + 1)]))
            if y + 1 < m and wall[y + 1][x] == '.':
                g.edges.append((y * m + x, y * m + x + m, 1, [(y, x), (y + 1, x)]))
    for side, cells in enumerate((
            [(0, o) for o in range(m)], [(o, m - 1) for o in range(m)],
            [(m - 1, o) for o in range(m)], [(o, 0) for o in range(m)])):
        g.ports += [(side, o, y * m + x) for o, (y, x) in enumerate(cells) if wall[y][x] == '.']
    return g


def compose(letters, sub):
    n, S = len(letters), next(iter(sub.values())).S
    g, base = G(S * n), {}
    for i in range(n):
        for j in range(n):
            s, dy, dx = sub[letters[i][j]], i * S, j * S
            base[i, j] = len(g.pos)
            g.pos += [(y + dy, x + dx) for y, x in s.pos]
            g.edges += [(a + base[i, j], b + base[i, j], w, [(y + dy, x + dx) for y, x in p])
                        for a, b, w, p in s.edges]

    def side(i, j, sd):
        return {o: x + base[i, j] for s, o, x in sub[letters[i][j]].ports if s == sd}

    for i in range(n):                        # glue equal offsets of touching sides
        for j in range(n):
            for (i2, j2, s1, s2) in ((i, j + 1, 1, 3), (i + 1, j, 2, 0)):
                if i2 < n and j2 < n:
                    A, B = side(i, j, s1), side(i2, j2, s2)
                    for o in sorted(A.keys() & B.keys()):
                        g.edges.append((A[o], B[o], 1, [g.pos[A[o]], g.pos[B[o]]]))
    for sd in range(4):
        for k in range(n):
            i = 0 if sd == 0 else n - 1 if sd == 2 else k
            j = n - 1 if sd == 1 else 0 if sd == 3 else k
            g.ports += [(sd, o + k * S, x) for o, x in sorted(side(i, j, sd).items())]
    return g


def dijkstra(g):
    """returns the steps (one per heap pop: the cells of the corridors relaxed), the distance and
    the cells of the shortest path"""
    adj = [[] for _ in g.pos]
    for e, (a, b, _, _) in enumerate(g.edges):
        adj[a].append(e)
        adj[b].append(e)
    heap, parent = [], {}
    sources = sorted({x for s, _, x in g.ports if s == 3})
    targets = {x for s, _, x in g.ports if s == 1}
    for x in sources:
        heapq.heappush(heap, (0, x, -1, x))
    steps = [[g.pos[x] for x in sources]]     # step 0: the left ports
    done = set()
    while heap:
        d, x, e, frm = heapq.heappop(heap)
        if x in done:
            continue
        done.add(x)
        parent[x] = (e, frm)
        if x in targets:
            path = [g.pos[x]]
            while parent[x][0] >= 0:
                e, y = parent[x]
                p = g.edges[e][3]
                p = p if g.edges[e][0] == y else p[::-1]
                path = p[:-1] + path
                x = y
            return steps, d, path
        cells = []
        for e in adj[x]:
            a, b, w, p = g.edges[e]
            y = a ^ b ^ x
            if y not in done:
                heapq.heappush(heap, (d + w, y, e, x))
                cells += p
        steps.append(cells)
    return steps, -1, []


PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Dec 12 – what the search explores</title>
<style>
body{margin:0;font:14px system-ui,sans-serif;background:#fff;color:#222;display:flex;
     flex-direction:column;align-items:center;gap:10px;padding:16px}
canvas{image-rendering:pixelated;border:1px solid #ccc;max-width:96vw;max-height:80vh}
.bar{display:flex;gap:12px;align-items:center;flex-wrap:wrap;justify-content:center}
button{font:inherit;padding:4px 12px}
#info{font-variant-numeric:tabular-nums;min-width:26em;text-align:center}
</style></head><body>
<div class="bar"><b>Dec 12, part 1</b><span>__TITLE__</span></div>
<canvas id="c"></canvas>
<div class="bar">
 <button id="play">Pause</button><button id="step">Step</button><button id="restart">Restart</button>
 <label>speed <input id="speed" type="range" min="0" max="12" value="__SPEED__"></label>
 <span id="info"></span>
</div>
<script>
const D = __DATA__;
const WALL = [214, 40, 40], EXPLORED = [160, 160, 160], BG = [255, 255, 255], PATH = [140, 0, 0];
const W = D.side, cv = document.getElementById('c'), cx = cv.getContext('2d');
const scale = Math.max(1, Math.floor(900 / W));
cv.width = cv.height = W;
cv.style.width = cv.style.height = (W * scale) + 'px';
const img = cx.createImageData(W, W), px = img.data;
const walls = atob(D.walls);
function paint(i, c) { px[4*i] = c[0]; px[4*i+1] = c[1]; px[4*i+2] = c[2]; px[4*i+3] = 255; }
let k, timer = null, solved;
function reset() {
  for (let i = 0; i < W * W; i++)
    paint(i, (walls.charCodeAt(i >> 3) >> (i & 7)) & 1 ? WALL : BG);
  k = 0; solved = false; cx.putImageData(img, 0, 0); show();
}
function show() {
  const msg = !solved ? 'exploring…' : D.dist < 0 ? 'no path' : `solved: shortest path ${D.dist} steps`;
  document.getElementById('info').textContent =
    `step ${k} / ${D.steps.length}  ·  ${msg}`;
}
function advance() {
  if (solved) return false;
  if (k < D.steps.length) { for (const i of D.steps[k++]) paint(i, EXPLORED); }
  else { for (const i of D.path) paint(i, PATH); solved = true; }
  return true;
}
function tick() {
  const v = +document.getElementById('speed').value, n = Math.max(1, Math.round(2 ** (v - 3)));
  for (let j = 0; j < n && advance(); j++);
  cx.putImageData(img, 0, 0); show();
  if (solved) stop();
}
function start() { if (!timer && !solved) { timer = setInterval(tick, 1000 / 30); } label(); }
function stop() { clearInterval(timer); timer = null; label(); }
function label() { document.getElementById('play').textContent = timer ? 'Pause' : 'Play'; }
document.getElementById('play').onclick = () => timer ? stop() : start();
document.getElementById('step').onclick = () => { stop(); advance(); cx.putImageData(img, 0, 0); show(); };
document.getElementById('restart').onclick = () => { stop(); reset(); setTimeout(start, 600); };
reset(); setTimeout(start, 800);   // first show the final map for a moment
</script></body></html>
"""


def main():
    args = sys.argv[1:]
    K, out = 1, 'animation.html'
    if '-k' in args:
        i = args.index('-k')
        K = int(args[i + 1])
        del args[i:i + 2]
    if '-o' in args:
        i = args.index('-o')
        out = args[i + 1]
        del args[i:i + 2]
    name = args[0] if args else 'input.txt'
    rooms, order = parse(open(name).read())
    first = {c: v[0] for c, v in rooms.items()}
    start = 'T' if 'T' in rooms else order[0]
    lev = {c: contract(tile(v[1])) for c, v in rooms.items()}
    for _ in range(1, K):
        lev = {c: contract(compose(first[c], lev)) for c in rooms}
    top = compose(first[start], lev) if K else lev[start]
    steps, dist, path = dijkstra(top)

    # the final map, really expanded (that is why K must be small)
    grid = [start]
    for _ in range(K):
        grid = [''.join(first[c][r] for c in row) for row in grid for r in range(len(first[row[0]]))]
    second = {c: v[1] for c, v in rooms.items()}
    grid = [''.join(second[c][r] for c in row) for row in grid for r in range(len(second[row[0]]))]
    W = len(grid)
    assert W == top.S
    for (y1, x1), (y2, x2) in zip(path, path[1:]):     # the path is a real walk on open cells
        assert abs(y1 - y2) + abs(x1 - x2) == 1 and grid[y1][x1] == grid[y2][x2] == '.'
    assert not path or (path[0][1] == 0 and path[-1][1] == W - 1 and len(path) - 1 == dist)
    if W <= 2000:
        assert dist == solve(rooms, order, K), 'disagrees with the brute force'

    bits = bytearray((W * W + 7) // 8)
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch != '.':
                bits[(y * W + x) >> 3] |= 1 << ((y * W + x) & 7)
    data = {
        'side': W, 'dist': dist,
        'walls': base64.b64encode(bytes(bits)).decode(),
        'steps': [sorted({y * W + x for y, x in s}) for s in steps],
        'path': [y * W + x for y, x in path],
    }
    title = f'{name}, K={K}: {W}×{W} cells, {len(steps)} Dijkstra steps, answer {dist}'
    speed = max(0, min(12, (len(steps) // 300).bit_length() + 3))
    html = (PAGE.replace('__TITLE__', title).replace('__SPEED__', str(speed))
            .replace('__DATA__', json.dumps(data, separators=(',', ':'))))
    with open(out, 'w') as f:
        f.write(html)
    print(f'{out}: {title}', file=sys.stderr)


if __name__ == '__main__':
    main()
