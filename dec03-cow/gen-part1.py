#!/usr/bin/env python3
"""Generates squares-part1.cow, the COW program that counts the squares in a map.

COW has no comments, macros or names, so the program is written here with a
few helpers (move to a cell, loops, copy through the MMM register) and printed
as pure moo code.

Usage: python3 gen-part1.py > squares-part1.cow

Tape layout
  cells 0..15   globals: WP (row stride = width + 1), K (square size),
                C (loop counter), RUN (main loop flag)
  cells 16..31  frame -1: all zero, its M cell stops the walks back to the start
  cells 32..    one 16 cell frame per char of the map ('\\n' included)

Frame fields
  M  1 if the frame is still in the active region
  S  1 if the frame is a line separator ('\\n')
  G  1 if the char is '#'
  H  G shifted K columns left     H[r][c] = G[r][c+K]   (0 past the row end)
  V  G shifted K rows up          V[r][c] = G[r+K][c]
  D  G shifted K rows and columns D[r][c] = G[r+K][c+K]
  C  squares found with this frame as top left corner
  P  1 for every char of the map (never cleared)
  A  running sum of C for the final total
  T U W X  temporaries

Algorithm: for K = 1, 2, ...
  shift V up one row (WP passes of a one frame shift)
  drop the bottom row of the active region (no square of size >= K starts there)
  shift H one column, copy V to D and shift D K columns
  C += G and H and V and D in every active frame
until the active region is empty, then print the sum of all C.
"""

F = 16          # frame size
BASE = 32       # first frame
SENT = 16       # M cell of frame -1
G_WP, G_K, G_C, G_RUN = 0, 1, 2, 3
M, S, G, H, V, D, C, P, A, T, U, W, X = range(13)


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
        """dst = src through the register (dst is overwritten, src unchanged)"""
        self.mv(src)
        self.emit('MMM')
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

    def walk_back(self):
        """from the M cell of a frame go back to frame -1:  <F [<F]"""
        self.mv(M - F)
        self.rebase(-F)
        self.begin(M)
        self.mv(M - F)
        self.rebase(-F)
        self.end(M)
        self.pos = SENT

    def frames(self, body, ret):
        """run body on every active frame, from a global cell back to global cell ret"""
        self.mv(BASE + M)
        self.pos = M
        self.begin(M)
        body()
        self.mv(F + M)
        self.rebase(F)
        self.end(M)
        self.walk_back()
        self.mv(ret)

    def m_minus_s(self):
        """T = M - S in the current frame (1 only for an active non separator frame)"""
        self.copy(M, T)
        self.copy(S, X)
        self.begin(X)
        self.zero()
        self.mv(T)
        self.add(-1)
        self.end(X)

    # frame bodies -------------------------------------------------------

    def shift(self, field, sep):
        """field = field of the next frame; with sep the separators are forced to 0"""
        def body():
            self.mv(F + field)
            self.emit('MMM')
            self.zero()
            self.mv(field)
            self.emit('MMM')
            if sep:
                self.copy(S, T)
                self.begin(T)
                self.zero()
                self.mv(field)
                self.zero()
                self.end(T)
        return body

    def copy_body(self, *pairs):
        def body():
            for src, dst in pairs:
                self.copy(src, dst)
        return body

    def accumulate(self):
        """C += G and H and V and D"""
        fields = [G, H, V, D]
        for f in fields:
            self.copy(f, T)
            self.begin(T)
            self.zero()
        self.mv(C)
        self.add(1)
        for _ in fields:
            self.end(T)

    def clear_frame(self):
        for f in (M, S, G, H, V, D):
            self.mv(f)
            self.zero()

    def drop_last_row(self, ret):
        self.mv(BASE + M)            # walk to the first inactive frame: [>F]
        self.pos = M
        self.begin(M)
        self.mv(F + M)
        self.rebase(F)
        self.end(M)
        self.mv(M - F)               # last active frame
        self.rebase(-F)
        self.copy(S, T)              # if it is a separator drop it
        self.begin(T)
        self.zero()
        self.clear_frame()
        self.mv(T - F)
        self.rebase(-F)
        self.end(T)
        self.m_minus_s()             # drop chars until the previous separator
        self.begin(T)
        self.zero()
        self.clear_frame()
        self.mv(T - F)
        self.rebase(-F)
        self.m_minus_s()
        self.end(T)
        self.mv(M)                   # back to frame -1: [<F]
        self.begin(M)
        self.mv(M - F)
        self.rebase(-F)
        self.end(M)
        self.pos = SENT
        self.mv(ret)

    # program ------------------------------------------------------------

    def read_input(self):
        """one frame per char until EOF"""
        self.mv(BASE + U)
        self.pos = U
        self.add(1)
        self.begin(U)
        self.zero()
        self.mv(T)
        self.emit('Moo')
        self.copy(T, W)
        self.begin(W)                # not EOF
        self.zero()
        for f in (M, P):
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
        self.mv(F + W)
        self.rebase(F)
        self.end(W)
        self.end(U)
        self.mv(M)
        self.walk_back()

    def row_stride(self):
        """WP = number of frames up to the first separator, included"""
        self.mv(BASE + U)
        self.pos = U
        self.add(1)
        self.m_minus_s()
        self.begin(T)
        self.zero()
        self.mv(U)
        self.emit('MMM')
        self.zero()
        self.mv(F + U)
        self.emit('MMM')
        self.add(1)
        self.rebase(F)
        self.m_minus_s()
        self.end(T)
        self.mv(U)
        self.emit('MMM')
        self.zero()
        self.mv(M)
        self.walk_back()
        self.mv(G_WP)
        self.emit('MMM')

    def program(self):
        self.read_input()
        self.frames(self.copy_body((G, H), (G, V)), G_RUN)
        self.row_stride()
        self.copy(BASE + M, G_RUN)
        self.begin(G_RUN)
        self.mv(G_K)
        self.add(1)
        self.copy(G_WP, G_C)
        self.begin(G_C)
        self.add(-1)
        self.frames(self.shift(V, False), G_C)
        self.end(G_C)
        self.drop_last_row(G_RUN)
        self.frames(self.shift(H, True), G_RUN)
        self.frames(self.copy_body((V, D)), G_RUN)
        self.copy(G_K, G_C)
        self.begin(G_C)
        self.add(-1)
        self.frames(self.shift(D, True), G_C)
        self.end(G_C)
        self.frames(self.accumulate, G_RUN)
        self.copy(BASE + M, G_RUN)
        self.end(G_RUN)
        # total: A[i+1] = A[i] + C[i] over all the chars of the map
        self.mv(BASE + P)
        self.pos = P
        self.begin(P)
        self.begin(C)
        self.add(-1)
        self.mv(A)
        self.add(1)
        self.end(C)
        self.copy(A, F + A)
        self.mv(F + P)
        self.rebase(F)
        self.end(P)
        self.mv(A)
        self.emit('OOM')


def main():
    cow = Cow()
    cow.program()
    ops = cow.out
    for i in range(0, len(ops), 20):
        print(' '.join(ops[i:i + 20]))


if __name__ == '__main__':
    main()
