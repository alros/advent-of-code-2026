#!/usr/bin/env python3
"""Generates squares-part2.cow: counts the squares in a map, rotated ones included.

Usage: python3 gen-part2.py > squares-part2.cow

A square fits in a box of size a + b (a >= 1, b >= 0) with one corner on each
side. From its top corner (r, c) the other corners are
  right  (r + b,     c + a)
  bottom (r + a + b, c + a - b)
  left   (r + a,     c - b)
The loops are: a outside, b inside, so that every shifted copy of the grid only
moves forward (down or right) one step at a time.

Tape layout
  cells 0..15   globals: WP (row stride = width + 1), A, C (loop counter),
                RUNA, RUNB (loop flags), Q16 Q4 Q1 (WP = 16 Q16 + 4 Q4 + Q1),
                temporaries
  cells 16..35  frame -1: all zero, stops the walks back to the start
  cells 36..    one 20 cell frame per char of the map ('\\n' included)

Frame fields
  MA  1 in the region of the a loop: rows that can hold a top corner, 0..H-1-a
  M   1 in the region of the b loop: rows 0..H-1-a-b
  S   1 if the frame is a line separator ('\\n')
  G   1 if the char is '#'
  BH  G[r][c+a]               (0 past the row end)
  BV  G[r+a][c]
  R   right corner   G[r+b][c+a]
  L   left corner    G[r+a][c-b]
  B   bottom corner  G[r+a+b][c+a-b]
  C   squares found with this frame as top corner
  P   1 for every char of the map (never cleared)
  Y   running sum of C for the final total
  T U W X  temporaries

Program
  read the map, BH = BV = G, a = 0
  repeat: a += 1 (shift BH one column, BV one row, drop the last MA row)
          M = MA, R = BH, L = BV, B = BV shifted a columns left
          repeat: C += G and R and L and B
                  shift R and B one row up, drop the last M row
                  shift L and B one column right
          until the M region is empty
  until the MA region is empty
  print the sum of all C
"""

F = 20          # frame size
SENT = 16       # frame -1
BASE = SENT + F  # first frame
G_WP, G_A, G_C, G_RUNA, G_RUNB = 0, 1, 2, 3, 4
G_Q16, G_Q4, G_Q1, G_T1, G_T2, G_T3 = 5, 6, 7, 8, 9, 10
# a row shift is WP one frame shifts, done as WP = 16 * Q16 + 4 * Q4 + Q1 passes
# that move the values 16, 4 and 1 frames (a longer move costs the same)
ROW_STEPS = ((16, G_Q16), (4, G_Q4), (1, G_Q1))
(MA, M, S, G, BH, BV, R, L, B, C, P, Y, T, U, W, X) = range(16)


class Cow:
    def __init__(self):
        self.out = []
        self.pos = 0  # absolute in global code, offset in the current frame inside walks

    def emit(self, *ops):
        self.out.extend(ops)

    def mv(self, target):
        d = target - self.pos
        self.emit(*(['moO'] * d if d > 0 else ['mOo'] * -d))
        self.pos = target

    def add(self, n):
        self.emit(*(['MoO'] * n if n > 0 else ['MOo'] * -n))

    def zero(self):
        self.emit('OOO')

    def copy(self, src, dst):
        """dst = src through the register"""
        self.mv(src)
        self.emit('MMM')
        self.mv(dst)
        self.emit('MMM')

    def move(self, src, dst):
        """dst = src, src = 0"""
        self.mv(src)
        self.emit('MMM')
        self.zero()
        self.mv(dst)
        self.emit('MMM')

    def begin(self, at):
        self.mv(at)
        self.emit('MOO')

    def end(self, at):
        self.mv(at)
        self.emit('moo')

    def rebase(self, delta):
        """the pointer moved to another frame: keep using frame relative offsets"""
        self.pos -= delta

    # walking the frames -------------------------------------------------

    def enter(self, field):
        """from a global cell to field of frame 0"""
        self.mv(BASE + field)
        self.pos = field

    def leave(self, field, ret):
        """from field of frame -1 to the global cell ret"""
        self.pos = SENT + field
        self.mv(ret)

    def step(self, frames, field):
        """move to field of the frame `frames` away"""
        self.mv(frames * F + field)
        self.rebase(frames * F)

    def walk(self, mark, direction):
        """[>F] or [<F] on the mark field"""
        self.begin(mark)
        self.step(direction, mark)
        self.end(mark)

    def frames(self, mark, body, ret):
        """body on every frame of the region of mark, front to back"""
        self.enter(mark)
        self.begin(mark)
        body()
        self.step(1, mark)
        self.end(mark)
        self.step(-1, mark)
        self.walk(mark, -1)
        self.leave(mark, ret)

    def frames_back(self, mark, body, ret):
        """body on every frame of the region of mark, back to front"""
        self.enter(mark)
        self.walk(mark, 1)
        self.step(-1, mark)
        self.begin(mark)
        body()
        self.step(-1, mark)
        self.end(mark)
        self.leave(mark, ret)

    def repeat(self, counter_src, action):
        """run action (global code ending on G_C) counter_src times"""
        self.copy(counter_src, G_C)
        self.begin(G_C)
        self.add(-1)
        action()
        self.end(G_C)

    def mark_minus_s(self, mark):
        """T = mark - S (1 only for a frame of the region that is not a separator)"""
        self.copy(mark, T)
        self.copy(S, X)
        self.begin(X)
        self.zero()
        self.mv(T)
        self.add(-1)
        self.end(X)

    # frame bodies -------------------------------------------------------

    def clear_if_sep(self, *fields):
        self.copy(S, T)
        self.begin(T)
        self.zero()
        for f in fields:
            self.mv(f)
            self.zero()
        self.end(T)

    def shift_left(self, *fields, sep, dist=1):
        """field = field of the frame dist frames ahead"""
        def body():
            for f in fields:
                self.move(dist * F + f, f)
            if sep:
                self.clear_if_sep(*fields)
        return body

    def shift_right(self, *fields):
        """field = field of the previous frame (use with frames_back), separators forced to 0"""
        def body():
            for f in fields:
                self.move(f - F, f)
            self.clear_if_sep(*fields)
        return body

    def set_body(self, *pairs):
        """dst = src, or dst = 1 when src is None"""
        def body():
            for src, dst in pairs:
                if src is None:
                    self.mv(dst)
                    self.zero()
                    self.add(1)
                else:
                    self.copy(src, dst)
        return body

    def accumulate(self):
        """C += G and R and L and B"""
        fields = [G, L, R, B]
        for f in fields:
            self.copy(f, T)
            self.begin(T)
            self.zero()
        self.mv(C)
        self.add(1)
        for _ in fields:
            self.end(T)

    def drop_last_row(self, mark, fields, ret):
        """remove the last row (and its separator) from the region of mark, zeroing fields"""
        def clear():
            for f in (mark,) + fields:
                self.mv(f)
                self.zero()
        self.enter(mark)
        self.walk(mark, 1)
        self.step(-1, T)             # last frame of the region
        self.copy(S, T)              # drop it if it is a separator
        self.begin(T)
        self.zero()
        clear()
        self.step(-1, T)
        self.end(T)
        self.mark_minus_s(mark)      # drop chars until the previous separator
        self.begin(T)
        self.zero()
        clear()
        self.step(-1, T)
        self.mark_minus_s(mark)
        self.end(T)
        self.mv(mark)
        self.walk(mark, -1)
        self.leave(mark, ret)

    def shift_rows(self, mark, fields, ret):
        """fields of the region of mark shifted one row up (WP frames)"""
        for dist, count in ROW_STEPS:
            self.repeat(count, lambda: self.frames(
                mark, self.shift_left(*fields, sep=False, dist=dist), G_C))
        self.mv(ret)

    def divide(self, src, d, quot, rem):
        """quot = src // d, rem = src % d (src >= 0, cleared)"""
        self.begin(src)
        self.add(-1)
        self.mv(rem)
        self.add(1)
        self.copy(rem, G_T1)         # G_T2 = 1 if rem == d
        self.mv(G_T1)
        self.add(-d)
        self.mv(G_T2)
        self.add(1)
        self.begin(G_T1)
        self.zero()
        self.mv(G_T2)
        self.add(-1)
        self.end(G_T1)
        self.begin(G_T2)             # then rem = 0, quot += 1
        self.zero()
        self.mv(rem)
        self.zero()
        self.mv(quot)
        self.add(1)
        self.end(G_T2)
        self.end(src)

    # program ------------------------------------------------------------

    def read_input(self):
        """one frame per char until EOF"""
        self.enter(U)
        self.add(1)
        self.begin(U)
        self.zero()
        self.mv(T)
        self.emit('Moo')
        self.copy(T, W)
        self.begin(W)                # not EOF
        self.zero()
        for f in (MA, M, P):
            self.mv(f)
            self.add(1)
        for delta, flag in ((10, S), (25, G)):  # '\n' = 10, '#' = 35
            self.mv(T)
            self.add(-delta)
            self.copy(T, X)
            self.mv(U)
            self.add(1)
            self.begin(X)
            self.zero()
            self.mv(U)
            self.add(-1)
            self.end(X)
            self.begin(U)
            self.zero()
            self.mv(flag)
            self.add(1)
            self.end(U)
        self.mv(T)
        self.zero()
        self.mv(F + U)               # continue on the next frame
        self.add(1)
        self.step(1, W)
        self.end(W)
        self.end(U)
        self.mv(M)
        self.step(-1, M)
        self.walk(M, -1)
        self.leave(M, G_RUNA)

    def row_stride(self):
        """WP = number of frames up to the first separator, included"""
        self.enter(U)
        self.add(1)
        self.mark_minus_s(M)
        self.begin(T)
        self.zero()
        self.move(U, F + U)
        self.add(1)
        self.rebase(F)
        self.mark_minus_s(M)
        self.end(T)
        self.mv(U)
        self.emit('MMM')
        self.zero()
        self.mv(M)
        self.step(-1, M)
        self.walk(M, -1)
        self.leave(M, G_WP)
        self.emit('MMM')
        self.copy(G_WP, G_T3)
        self.divide(G_T3, 16, G_Q16, G_C)
        self.divide(G_C, 4, G_Q4, G_Q1)

    def next_a(self):
        """a += 1: BH one column left, BV one row up, drop the last MA row"""
        self.mv(G_A)
        self.add(1)
        self.frames(MA, self.shift_left(BH, sep=True), G_RUNA)
        self.shift_rows(MA, (BV,), G_RUNA)
        self.drop_last_row(MA, (M, BH, BV, R, L, B), G_RUNA)

    def b_loop(self):
        self.frames(MA, self.set_body((None, M), (BH, R), (BV, L), (BV, B)), G_RUNB)
        self.repeat(G_A, lambda: self.frames(M, self.shift_left(B, sep=True), G_C))
        self.copy(BASE + M, G_RUNB)
        self.begin(G_RUNB)
        self.frames(M, self.accumulate, G_RUNB)
        self.shift_rows(M, (R, B), G_RUNB)
        self.drop_last_row(M, (R, L, B), G_RUNB)
        self.frames_back(M, self.shift_right(L, B), G_RUNB)
        self.copy(BASE + M, G_RUNB)
        self.end(G_RUNB)

    def program(self):
        self.read_input()
        self.frames(MA, self.set_body((G, BH), (G, BV)), G_RUNA)
        self.row_stride()
        self.next_a()
        self.copy(BASE + MA, G_RUNA)
        self.begin(G_RUNA)
        self.b_loop()
        self.next_a()
        self.copy(BASE + MA, G_RUNA)
        self.end(G_RUNA)
        # total: Y[i+1] = Y[i] + C[i] over all the chars of the map
        self.enter(P)
        self.begin(P)
        self.begin(C)
        self.add(-1)
        self.mv(Y)
        self.add(1)
        self.end(C)
        self.copy(Y, F + Y)
        self.step(1, P)
        self.end(P)
        self.mv(Y)
        self.emit('OOM')


def main():
    cow = Cow()
    cow.program()
    ops = cow.out
    for i in range(0, len(ops), 20):
        print(' '.join(ops[i:i + 20]))


if __name__ == '__main__':
    main()
