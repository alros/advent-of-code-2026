# Advent of Code 2026 — Day 1, Part 2
# Find the 3 least common ids and multiply them together.
# 
# Run from this folder:  uiua run part2.ua
# Expects the puzzle input in input.txt (one id per line).

# Split text on newlines and parse each line as a number
Parse ← ⊜⋕⊸≠@\n

# counts of each unique id (°⊚⊛ = occurrences per classify index, same order as ◴)
# sort unique ids by count ascending, take the bottom 3, multiply
Solve ← /×↙3⊏⍏⊃(°⊚⊛|◴)

┌─╴test
  ⍤"test failed" ≍193050 Solve Parse &fras "test.txt"
└─╴

&p Solve Parse &fras "input.txt"
