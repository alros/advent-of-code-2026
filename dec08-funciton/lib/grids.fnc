


         ╔═════╤═══════════════════════════════════════════╗
         ║  ▦  │  Turn input string into grid              ║
         ╟─────┴───────────────────────────────────────────╢
         ║  Takes an input string s, consisting of equal-  ║
         ║  length lines separated by newlines, assumes    ║
         ║  it’s a w×h grid of characters, and returns     ║
         ║  the flattened grid, w, and h.                  ║
         ╟─────────────────────────────────────────────────╢
         ║  Fails if lines are of different lengths.       ║
         ╚═════════════════════════════════════════════════╝
                          ╔════╗ ┌───╖ ╓───╖
                          ║ 10 ╟─┤ ǁ ╟─╢ ▦ ║
                          ╚════╝ ╘═╤═╝ ╙───╜
                      ┌────────────┴─────────┐
                 ┌────┴──────┐       ╔═══╗ ┌─┴─╖ ┌─┐
               ┌─┴─╖       ┌─┴─╖     ║ 0 ╟─┤   ╟─┴─┘
               │ ʝ ╟──┘    │ ɕ ║     ╚═══╝ └─┬─╜
               ╘═╤═╝       ╘═╤═╝           ┌─┴─╖
               ╔═╧═╗         │             │ ℓ ║
               ║ 0 ║                       ╘═╤═╝
               ╚═══╝                       ──┘