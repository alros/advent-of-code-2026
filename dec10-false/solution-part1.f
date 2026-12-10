{ Advent of Code, December 10, part 1, in FALSE.  Reads the map on stdin, prints the product
  over the regions of the fewest instructions that bring every robot onto a shelter.

  Memory: FALSE has 26 variables and a stack that cannot be written below the top, so each
  region lives in three big integers, one bit per tile: g = walkable tiles, r = robots,
  s = shelters.  A tile is the power of two P = 2^(row*stride+col), its neighbours are
  P*2, P/2, P*q, P/q with q = 2^stride; stride is the first row's length plus one.

  Method: robots are interchangeable, and the mazes are trees, so the minimum is the sum over
  the edges of |robots - shelters| on the far side of the edge: that many robots must cross it,
  and they never need to cross it both ways.  A recursive depth-first search per component
  returns robots - shelters of each subtree and adds |that| to t.  v holds the visited tiles;
  meeting a visited tile that is not the parent means a cycle (c), a non-zero total for a
  component means robots and shelters do not pair up (u); both make the program print an error. }

{ x: ( parent P bal N -- parent P bal' )  visit neighbour N of tile P }
[ n:
  n;3ø=~ n;g;&0=~ &              { N is not where we came from, and walkable }
  $ n;v;&0=~ & [1_c:]?           { ... and already visited: a cycle }
  n;v;&0= & [1ø n; d;! +]?       { ... and new: add the balance of its subtree }
]x:

{ d: ( parent P -- bal )  search the subtree at P, return robots - shelters in it }
[ v;1ø|v:
  $r;&0=~ 1ø s;&0=~ -            { -1 for a robot, +1 for a shelter }
  1ø2*x;! 1ø2/x;! 1øq;*x;! 1øq;/x;!
  $$0>~[_]? t;+t:                { the edge to the parent is crossed |bal| times }
  \%\%
]d:

{ z: start a new region }
[0g: 0r: 0s: 0h: 1w: 1k: 0l:]z:

{ f: finish a region: search every component holding a robot or a shelter, multiply into m }
[ 0t: 0v: 1p:
  [g;p;/0=~][
    p;r;s;|&0=~ p;v;&0= & [0 p; d;! 0=~[1_u:]?]?
    p;2*p:
  ]#
  m;t;*m: z;!
]f:

{ y: end of a line: a blank line closes the region, otherwise move to the next row }
[ l;0=a:
  a;[h;0=~[f;!]?]?
  a;~[h;0=[k;2*q:]? h;1+h: w;q;*$w:k: 0l:]?
]y:

1m: 0c: 0u: z;!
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
]#
y;! h;0=~[f;!]?
c;["error: a maze has a cycle"]?
u;["error: robots and shelters do not pair up"]?
c;u;|0=[m;.]?
10,
