# Advent of Code 2026 — Day 1
# Find the 3 most common ids and multiply them together.
# 
# Run from this folder:  uiua run part1.ua
# Expects the puzzle input in input.txt (one id per line).

# Split text on newlines and parse each line as a number
Parse ← ⊜⋕⊸≠@\n

# counts of each unique id (°⊚⊛ = occurrences per classify index, same order as ◴)
# sort unique ids by count descending, take the top 3, multiply
Solve ← /×↙3⊏⍖⊃(°⊚⊛|◴)

┌─╴test
  ⍤"test failed" ≍186276 Solve Parse &fras "test.txt"
└─╴

&p Solve Parse &fras "input.txt"
