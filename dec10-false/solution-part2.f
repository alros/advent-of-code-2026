{ Advent of Code, December 10, part 2, in FALSE.  One instruction sequence drives every robot of
  a region at once (a robot facing a wall stays put); print the product over the regions of the
  shortest sequence after which every robot stands on a shelter.

  Breadth-first search over the joint state of the robots, a whole level at a time, in bits.
  As in part 1, a region is three big integers with one bit per tile (g walkable, r robots,
  s shelters), the tile above P is P/q, below P*q, left P/2, right P*2.
  Robot i only ever moves inside its own maze, so it gets that maze's bounding box: h_i rows
  of w_i tiles, R_i = h_i*w_i local positions.  The joint state "robot i at local position l_i
  for every i" is the single bit 2^(sum l_i*D_i), D_i = R_0*...*R_(i-1), of a space of
  Dk = R_0*...*R_(k-1) bits, so a SET of joint states is one big integer.  One instruction,
  say right, applied to a set F: for every robot, A = F & J_i (the states where robot i has a
  free tile on its right), F = (F - A) | A*2^D_i (or: two states can merge into one, when a
  robot blocked by a wall is caught up).  A level of the search is four such sweeps.

  Stack layout (nothing else is kept on the stack while it is in use, so the depth of every
  entry is known and read with pick):
    record 1, per robot, from the box: c_up c_down c_left c_right shelters start w R
                                       (local masks, bit l = local position l)
    record 2, per robot, in joint space: J_up J_down J_left J_right 2^D_i 2^(w_i*D_i)
  Errors: two robots in one maze (the puzzle does not say what a collision does), or no
  sequence at all.

  Variables: g r s q h  region, m product, c error;  functions f finish region, y end of line,
  z new region, x local mask, t stretch, j joint mask;  everything else is scratch. }

{ x: ( Y -- L )  bits of the box (base a = 2^(top-left tile), l rows, u columns, e = 2^u-1)
  of the region mask Y, as a local mask with row stride u }
[ 0n: 0k: a;o: 1w:
  [l;k;>][ $o;/e;& w;* n;+n:  o;q;*o:  w;e;1+*w:  k;1+k: ]#
  % n;
]x:

{ t: ( m -- m' )  bit l of m becomes bit l*D (e = 2^D) }
[ 0w: 1l:
  [$0=~][ $1&[l;w;+w:]? 2/ l;e;*l: ]#
  % w;
]t:

{ j: ( m -- J )  the joint states whose digit i is in local mask m: stretch, then fill every
  value of the lower digits (k = 2^D_i - 1) and of the higher ones (o = (2^Dk-1)/(2^D_(i+1)-1)) }
[ t;! k;* o;* ]j:

{ f: finish a region (stack empty on entry and exit) }
[
  { pass 1: per robot, flood its maze, find the box, push record 1 }
  r;p: 0i: 1d:
  [p;0=~][
    p;$_&b: p;b;-p:
    b;v: [v;$2*|v;2/|v;q;*|v;q;/|g;& $v;=~ \v:][]#
    v;r;& b;=~[1c:]?
    1a: 0e: 1_k: 0l: 0w:
    [h;e;>][ v;a;/q;1-& $0=~[ k;0>~[e;k:]? e;l: w;|w: 0]? % a;q;*a: e;1+e: ]#
    0o: [w;1&0=][w;2/w: o;1+o:]#
    0u: [w;0=~][w;2/w: u;1+u:]#
    l;k;-1+l:
    1a: [k;0>][a;q;*a: k;1-k:]# [o;0>][a;2*a: o;1-o:]#
    1e: u;[$0>][1- e;2*e:]#% e;1-e:
    g;q;*g;& v;& x;!   g;q;/g;& v;& x;!   g;2*g;& v;& x;!   g;2/g;& v;& x;!
    s;v;& x;!  b;x;!  u;  l;u;*
    i;1+i:
  ]#
  i;n:

  { 2^Dk, by raising 2 to each R_i in turn }
  2e: 0i:
  [n;i;>][ n;8* i;8*- 8- ø w: 1[w;0=~][e;* w;1-w:]# e: i;1+i: ]#
  e;1-a:

  { pass 2: record 2 per robot; u = goal states, v = start state }
  a;u: 1v: 2e: 0i:
  [n;i;>][
    n;8* i;2*- 1- b:
    b;7-ø w: 1[w;0=~][e;* w;1-w:]# p:
    e;1-k:  a;p;1-/o:
    b;4-ø j;! u;&u:
    b;5-ø t;! v;*v:
    b;ø j;!  b;ø j;!  b;ø j;!  b;ø j;!
    e;
    b;1-ø w: 1[w;0=~][e;* w;1-w:]#
    p;e: i;1+i:
  ]#

  { the search: p frontier, v visited, d steps }
  v;p: 0d:
  [p;u;&0= p;0=~ &][
    0o: 0l:
    [4l;>][
      p;k: 0i:
      [n;i;>][
        n;6*1- i;6*- l;- ø k;& w:
        n;6*1- i;6*- 5 l;2/- - ø b:
        k;w;- l;1&[w;b;*]? l;1&0=[w;b;/]? | k:
        i;1+i:
      ]#
      o;k;|o: l;1+l:
    ]#
    o;v;~& $p: v;|v: d;1+d:
  ]#
  p;0=[2c:]?
  m;d;*m:
  n;14*[$0=~][1-\%]#%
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
