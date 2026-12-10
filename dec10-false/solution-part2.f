{ Advent of Code, December 10, part 2, in FALSE.  One instruction sequence drives every robot of
  a region at once (a robot facing a wall stays put); print the product over the regions of the
  shortest sequence after which every robot stands on a shelter.

  A region is three big integers with one bit per tile, as in part 1: g walkable, r robots,
  s shelters; the tile above P is P/q, below P*q, left P/2, right P*2.  Every robot lives in its
  own maze; all of them get a box of the same size (u rows of w tiles, R = u*w local positions,
  the largest maze's height and width), and local masks with bit l = local position l.

  Few robots (at most 2, or R^k <= 2^24): breadth-first search over the joint state, a whole
  level at a time.  The joint state "robot i at l_i" is bit sum l_i*R^i, so a set of states is
  one integer, and an instruction is, per robot, A = F & J_i, F = (F - A) | A*2^(step*R^i).

  More robots: IDA*.  A depth-first search with a budget B, cut where depth + h > B, B raised
  until a solution appears.  h is the largest exact answer over the pairs of robots (a sequence
  that solves all robots solves every pair, so h never overestimates, and it is tight).  For each
  pair, a backward search from the goal over the R*R pair states, again on bits (preimage of a
  move: ((X op M) & C) | (X & ~C)), gives the balls Ball(0..L): pair states at most r steps from
  done.  A state at depth d survives iff every pair's bit P_i*S_j lies in Ball(min(B-d, L)),
  where P_i = 2^l_i and S_j = 2^(R*l_j) are carried by the search for each robot.

  Stack (nothing else is on it, so every entry is read with pick at a computed depth):
    6 per robot      c_up c_down c_left c_right shelter start      (local masks)
    3                2^w 2^R 2^(R*w)
    BFS:   6 per robot   J_up J_down J_left J_right 2^(R^i) 2^(w*R^i)    (joint masks)
    IDA*: 10 per robot   the local masks as digit 0 (4 moves, shelter) and as digit 1 of a pair
          L+1 per pair   Ball(0) .. Ball(L)
          then the search: per level the state (P_i S_i per robot) and the direction counter.
  Errors: two robots in one maze (1).

  Variables: g r s q h  region, m product, c error;  functions f finish region, y end of line,
  z new region, b maze and box of robot a, x local mask, t stretch, p preimage, d search step,
  r (inside f) pair ball step;  everything else is scratch. }

{ b: maze of robot a -> v, its box: first row k, rows l, first column j, columns e }
[ a;v: [v;$2*|v;2/|v;q;*|v;q;/|g;& $v;=~ \v:][]#
  v;r;& a;=~[1c:]?
  1_k: 0e: 1h: 0o:
  [v;h;/0=~][ v;h;/q;1-& $0=~[ k;0>~[e;k:]? e;l: o;|o: 0]? % h;q;*h: e;1+e: ]#
  l;k;-1+l:
  0j: [o;1&0=][o;2/o: j;1+j:]#
  0e: [o;0=~][o;2/o: e;1+e:]#
]b:

{ x: ( Y -- L )  the box (base o = 2^(top-left tile), u rows, k = 2^w-1) of region mask Y,
  as a local mask with row stride w }
[ 0e: 0l: o;h: 1j:
  [u;l;>][ $h;/k;& j;* e;+e:  h;q;*h:  j;k;1+*j:  l;1+l: ]#
  % e;
]x:

{ t: ( m -- m' )  bit l of m becomes bit l*D (e = 2^D) }
[ 0j: 1s:
  [$0=~][ $1&[s;j;+j:]? 2/ s;e;*s: ]#
  % j;
]t:

{ p: ( X C M -- X' )  preimage of X under one robot's move in direction o (C: it can move,
  M: the shift; odd directions multiply, so their preimage divides) }
[ 2ø\ o;1&[/]? o;1&0=[*]? 1ø& @@ ~& | ]p:

{ d: one node of the IDA* search: the state is on top, a = stack height, h = depth,
  q = budget, n robots, l = L, u = found.  6n: index of the constants, 16n+3: of the balls }
[ 1_s: 0i:
  [n;i;>][ n;i;-1-2*1+ø  i;6*4+ a;\-ø  &0=[0s:]?  i;1+i: ]#
  s;[1_u:]?
  s;~[
    q;h;- $l;>[%l;]? w:
    0s: 0k: 0i:
    [n;1-i;>][
      i;1+j:
      [n;j;>][
        n;i;-1-2*1+ø  n;j;-1-2*1+ø  *
        n;16*3+ k;l;1+*+ w;+  a;\-ø
        &0=[1_s:]?
        k;1+k: j;1+j:
      ]#
      i;1+i:
    ]#
    s;~[
      0
      [4 1ø> u;0=&][
        $o: 0v: 0i:
        [n;i;>][
          n;2*ø
          i;6*o;+ a;2+i;2*+1-\-ø
          1ø&0=~ $w: [1_v:]?
          w;[ o;1>[2]? o;1>~[n;6* a;1+i;2*+\-ø]? o;1&[*]? o;1&0=[/]? ]?
          n;2*ø
          w;[ o;1>[n;6*1+ a;2+i;2*+\-ø]? o;1>~[n;6*2+ a;2+i;2*+\-ø]? o;1&[*]? o;1&0=[/]? ]?
          i;1+i:
        ]#
        v;[ a;n;2*1++a: h;1+h: d;! h;1-h: a;n;2*1+-a: ]?
        n;2*[$0>][1-\%]#%
        1+
      ]#
      %
    ]?
  ]?
]d:

{ f: finish a region (stack empty on entry and exit) }
[
  { robots, and the largest maze: u rows, w columns }
  r;i: 0n: 0u: 0w:
  [i;0=~][ i;$_&a: i;a;-i: b;! l;u;>[l;u:]? e;w;>[e;w:]? n;1+n: ]#

  { 6 local masks per robot }
  r;i:
  [i;0=~][
    i;$_&a: i;a;-i: b;!
    1o: [k;0>][o;q;*o: k;1-k:]# [j;0>][o;2*o: j;1-j:]#
    1k: w;[$0>][1- k;2*k:]#% k;1-k:
    g;q;*g;&v;&x;!  g;q;/g;&v;&x;!  g;2*g;&v;&x;!  g;2/g;&v;&x;!  s;v;&x;!  a;x;!
  ]#

  { constants 2^w 2^R 2^(Rw); g: breadth-first (few robots) or IDA* }
  u;w;*r:
  1 w;[$0>][1-\2*\]#%
  1 r;[$0>][1-\2*\]#% $e:
  1 w;[$0>][1-\e;*\]#%
  n;2>~ 1 n;[$0>][1-\r;*\]#% 16777216>~ | g:

  g;[
    { 2^(R^k), then per robot the joint masks; u goal states, v start state }
    n;6*2+h:
    2e: n;[$0>][1- 1 r;[$0>][1-\e;*\]#% e:]#%
    e;1-a:
    a;u: 1v: 2e: 0i:
    [n;i;>][
      1 r;[$0>][1-\e;*\]#% l:
      e;1-k:  a;l;1-/o:
      h;4-ø t;! k;*o;* u;&u:
      h;5-ø t;! v;*v:
      h;ø t;!k;*o;*  h;ø t;!k;*o;*  h;ø t;!k;*o;*  h;ø t;!k;*o;*
      e;
      1 w;[$0>][1-\e;*\]#%
      l;e: i;1+i:
    ]#
    { the search: s frontier, v visited, h steps }
    v;s: 0h:
    [s;u;&0= s;0=~ &][
      0o: 0l:
      [4l;>][
        s;k: 0i:
        [n;i;>][
          n;6*1- i;6*- l;- ø k;& w:
          n;6*1- i;6*- 5 l;2/- - ø j:
          k;w;- l;1&[w;j;*]? l;1&0=[w;j;/]? | k:
          i;1+i:
        ]#
        o;k;|o: l;1+l:
      ]#
      o;v;~& $s: v;|v: h;1+h:
    ]#
    s;0=[2c:]?
    m;h;*m:
    n;12*3+[$0>][1-\%]#%
  ]?

  g;~[
    { per robot: local masks as digit 0 (times o) and as digit 1 (stretched, times k) of a pair }
    1 r;[$0>][1-\e;*\]#% 1- e;1-/o:
    e;1-k: 0i:
    [n;i;>][
      n;6*2+ i;4*+ h:
      h;ø o;*  h;ø o;*  h;ø o;*  h;ø o;*  h;ø o;*
      h;5+ø t;!k;*  h;5+ø t;!k;*  h;5+ø t;!k;*  h;5+ø t;!k;*  h;5+ø t;!k;*
      i;1+i:
    ]#
    n;16*3+a:

    { r: one step of the backward pair search on v (pair i j) }
    [ 0s: 0o:
      [4o;>][
        v;
        n;6*3+ j;10*+ 5+ o;+ a;\-ø
        o;1>[n;6*1+ a;1+\-ø]? o;1>~[n;6*2+ a;1+\-ø]?
        p;!
        n;6*3+ i;10*+ o;+ a;\-ø
        o;1>[2]? o;1>~[n;6* a;1+\-ø]?
        p;!
        s;|s: o;1+o:
      ]#
      v;s;|v:
    ]r:

    { L: the most steps any pair needs before its ball stops growing }
    0l: 0i:
    [n;1-i;>][
      i;1+j:
      [n;j;>][
        n;6*3+ i;10*+ 4+ a;1-\-ø  n;6*3+ j;10*+ 9+ a;\-ø  & v:
        0k: [v;w: r;! v;w;=~][k;1+k:]#
        k;l;>[k;l:]?
        j;1+j:
      ]#
      i;1+i:
    ]#
    { the balls }
    0i:
    [n;1-i;>][
      i;1+j:
      [n;j;>][
        n;6*3+ i;10*+ 4+ a;1-\-ø  n;6*3+ j;10*+ 9+ a;\-ø  & v:
        0k: [k;l;>~][ v; a;1+a: r;! k;1+k: ]#
        j;1+j:
      ]#
      i;1+i:
    ]#
    { the start state, then IDA* with q = 0, 1, 2, ... }
    0i:
    [n;i;>][ i;6*5+ a;1-\-ø $t;! a;2+a: i;1+i: ]#
    0h: 0u: 0q:
    [u;0=][ d;! u;0=[q;1+q:]? ]#
    m;q;*m:
    a;[$0>][1-\%]#%
  ]?
  z;!
]f:

{ z: start a new region }
[0g: 0r: 0s: 0h: 1w: 1k: 0l:]z:

{ y: end of a line: a blank line ends the region (flag o), otherwise move to the next row }
[ l;0=a:
  a;[h;0=~[1_o:]?]?
  a;~[h;0=[k;2*q:]? h;1+h: w;q;*$w:k: 0l:]?
]y:

1m: 0c: 0o: z;!
[^$e: 1_=~][
  e;13=~[
    e;10=[y;!]?
    e;10=~[
      e;'.= e;'@=| e;'S=| [g;k;|g:]?
      e;'@=[r;k;|r:]?
      e;'S=[s;k;|s:]?
      k;2*k: l;1+l:
    ]?
  ]?
  o;[f;! 0o:]?
]#
y;! h;0=~[f;!]?
c;1=["error: two robots share a maze"]?
c;2=["error: the robots can never all reach a shelter"]?
c;0=[m;.]?
10,
