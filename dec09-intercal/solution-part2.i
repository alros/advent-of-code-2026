	PLEASE NOTE advent of code 2026 day 9 part 2: every trace is part of one single circuit
	PLEASE NOTE input: the board on stdin, read one character at a time from the turing tape
	PLEASE NOTE output: the total print time, in decimal

	PLEASE NOTE tile codes: a trace is its connection mask (up 1, right 2, down 4, left 8),
	PLEASE NOTE an obstruction is 0 and a damaged trace is 16.  tables indexed by a code
	PLEASE NOTE use the subscript 'code$#1' (a mingle, never 0).  conditions are 1 or 2 in .5
	PLEASE NOTE and are taken through (9), which resumes .5 levels

	PLEASE NOTE the program works on connections between neighbouring tiles: ,24 sub r c is
	PLEASE NOTE the one right of tile r c, ,25 sub r c the one below.  0 off, 1 unknown,
	PLEASE NOTE 3 on, so the border and the obstructions are off without being set.
	PLEASE NOTE ,26 ,27 sub r c are the row and column of the other end of the path piece
	PLEASE NOTE ending at r c, and .89 counts tiles minus connections on

	DO ,9 <- #1
	DO ,8 <- #1

	PLEASE NOTE ,1 maps a character to its code, ,2 says whether it is a tile at all
	DO ,1 <- #255
	DO ,2 <- #255
	DO ,1 SUB #35 <- #0
	DO ,2 SUB #35 <- #1
	DO ,1 SUB #46 <- #16
	DO ,2 SUB #46 <- #1
	PLEASE DO ,1 SUB #124 <- #5
	DO ,2 SUB #124 <- #1
	DO ,1 SUB #45 <- #10
	DO ,2 SUB #45 <- #1
	DO ,1 SUB #70 <- #6
	DO ,2 SUB #70 <- #1
	PLEASE DO ,1 SUB #55 <- #12
	DO ,2 SUB #55 <- #1
	DO ,1 SUB #76 <- #3
	DO ,2 SUB #76 <- #1
	DO ,1 SUB #74 <- #9
	DO ,2 SUB #74 <- #1

	PLEASE NOTE ,5 lists the six shapes.  ,3 is the print time of a tile, indexed by its
	PLEASE NOTE connections as read from the four around it: up 8, right 2, down 4, left 1
	DO ,5 <- #6
	DO ,5 SUB #1 <- #5
	DO ,5 SUB #2 <- #10
	DO ,5 SUB #3 <- #6
	DO ,5 SUB #4 <- #12
	PLEASE DO ,5 SUB #5 <- #3
	DO ,5 SUB #6 <- #9
	DO ,3 <- #513
	DO ,3 SUB '#12$#1' <- #2
	DO ,3 SUB '#3$#1' <- #3
	DO ,3 SUB '#6$#1' <- #5
	PLEASE DO ,3 SUB '#5$#1' <- #7
	DO ,3 SUB '#10$#1' <- #11
	DO ,3 SUB '#9$#1' <- #13

	PLEASE NOTE ,32 sub side code: what a tile says about its connection on that side
	PLEASE NOTE (1 up, 2 right, 3 down, 4 left): 0 off, 1 unknown (damaged), 3 on
	DO ,32 <- #4 BY #513
	DO ,32 SUB #1 '#16$#1' <- #1
	DO ,32 SUB #2 '#16$#1' <- #1
	PLEASE DO ,32 SUB #3 '#16$#1' <- #1
	DO ,32 SUB #4 '#16$#1' <- #1
	DO .11 <- #1
	DO (20) NEXT

	PLEASE NOTE the four connections of a tile, mingled as '"up$right"$"down$left"', give
	PLEASE NOTE 8 bits: 240 selects the ones on, 15 the ones not off.  ,28 says the tile
	PLEASE NOTE has two on and some unknown (turn them off), ,29 that it has exactly two
	PLEASE NOTE not off and some unknown (turn them on)
	DO ,28 <- #43691
	DO ,29 <- #43691
	DO .11 <- #0
	PLEASE DO (30) NEXT

	PLEASE NOTE read the board: .40 last character, .41 tiles read, .42 height, .43 width,
	PLEASE NOTE .44 tiles in this line, .45 whether this line has tiles; ,11 keeps the codes
	DO .40 <- #0
	DO .41 <- #0
	DO .42 <- #0
	PLEASE DO .43 <- #0
	DO .44 <- #0
	DO .45 <- #0
	DO .89 <- #0
	DO ,11 <- #65535
	DO (110) NEXT
	DO (115) NEXT

	PLEASE NOTE the grid ,12 gets a border of obstructions: rows and columns 2 to h+1, w+1.
	PLEASE NOTE ,13 is i+1 and ,14 is i-1 up to .48 = h+w+20; ,15 marks row h+1,
	PLEASE NOTE ,16 column w+1 and ,18 index 2
	DO .2 <- #2
	DO .1 <- .42
	DO (500) NEXT
	DO .46 <- .3
	DO .1 <- .43
	PLEASE DO (500) NEXT
	DO .47 <- .3
	DO ,12 <- .46 BY .47
	DO ,24 <- .46 BY .47
	DO ,25 <- .46 BY .47
	DO ,26 <- .46 BY .47
	DO ,27 <- .46 BY .47
	DO .1 <- .46
	DO .2 <- .47
	PLEASE DO (500) NEXT
	DO .1 <- .3
	DO .2 <- #16
	DO (500) NEXT
	DO .48 <- .3
	DO ,13 <- .48
	DO ,14 <- .48
	DO .11 <- #1
	PLEASE DO (120) NEXT
	DO ,15 <- .48
	DO ,16 <- .48
	DO ,18 <- .48
	DO .49 <- ,14 SUB .46
	DO .39 <- ,14 SUB .47
	DO ,15 SUB .49 <- #1
	PLEASE DO ,16 SUB .39 <- #1
	DO ,18 SUB #2 <- #1
	DO .41 <- #0
	DO .21 <- #2
	DO (130) NEXT
	DO .21 <- #2
	PLEASE DO (142) NEXT

	PLEASE NOTE apply the two rules, a row-major pass at a time, until a pass changes nothing
	PLEASE DO (151) NEXT

	PLEASE NOTE the sum is a + 1000 b with a the sum of time * (1 + row) and b the sum of
	PLEASE NOTE time * column (0-based).  rows bottom-up: t += row total, a += t;
	PLEASE NOTE columns right to left: b += u, u += column total.  32-bit values are kept
	PLEASE NOTE as two 16-bit halves (odd bits, even bits): t .51 .52  a .53 .54
	PLEASE NOTE u .55 .56  b .57 .58; ,17 holds the column totals
	DO .51 <- #0
	DO .52 <- #0
	DO .53 <- #0
	PLEASE DO .54 <- #0
	DO ,17 <- .48
	DO .21 <- .49
	DO (171) NEXT
	DO .55 <- #0
	DO .56 <- #0
	DO .57 <- #0
	PLEASE DO .58 <- #0
	DO .22 <- .39
	DO (181) NEXT

	PLEASE NOTE decimal: ,22 and ,23 give value mod 10 and value div 10 for 0 to 19.
	PLEASE NOTE the digits of a go to ,20 sub #1, those of b to ,20 sub #2 from the 4th
	PLEASE NOTE (times 1000), and their sum to ,21
	DO ,22 <- #523
	DO ,23 <- #523
	DO .11 <- #0
	DO .12 <- #10
	DO (191) NEXT
	PLEASE DO ,20 <- #2 BY #20
	DO ,21 <- #20
	DO .71 <- #1
	DO .69 <- #1
	DO .61 <- .53
	DO .62 <- .54
	DO (201) NEXT
	DO .71 <- #2
	PLEASE DO .69 <- #4
	DO .61 <- .57
	DO .62 <- .58
	DO (201) NEXT
	DO .69 <- #1
	DO .75 <- #0
	DO .78 <- #1
	DO (211) NEXT
	PLEASE DO (221) NEXT
	DO .1 <- #10
	DO (700) NEXT
	PLEASE GIVE UP

	PLEASE NOTE ------------------------------------------------------------ ,32 for the shapes
(19)	DO FORGET #1
(20)	DO .12 <- ,5 SUB .11
	DO .13 <- '.12$#1'
	DO .14 <- .12~#1
	DO ,32 SUB #1 .13 <- '.14$.14'
	PLEASE DO .14 <- .12~#2
	DO ,32 SUB #2 .13 <- '.14$.14'
	DO .14 <- .12~#4
	DO ,32 SUB #3 .13 <- '.14$.14'
	DO .14 <- .12~#8
	PLEASE DO ,32 SUB #4 .13 <- '.14$.14'
	DO .1 <- .11
	DO .2 <- #1
	DO (500) NEXT
	DO .11 <- .3
	DO .6 <- '?.11$#7'~'#0$#65535'
	PLEASE DO .5 <- '?"'.6~.6'~#1"$#1'~#3
	DO (21) NEXT
	DO (19) NEXT
(21)	DO (9) NEXT
	DO RESUME #2

	PLEASE NOTE ------------------------------------------------------------ ,28 and ,29
	PLEASE NOTE for every 8-bit .11: .12 .13 the connections on / not off, .14 .15 as
	PLEASE NOTE 2^count-1 (so 3 means exactly two), .16 "two on", .17 "two not off"
(29)	DO FORGET #1
(30)	DO .12 <- .11~#240
	DO .13 <- .11~#15
	DO .14 <- .12~.12
	DO .15 <- .13~.13
	PLEASE DO .17 <- '?"'.14~#4'$#1"'~#1
	DO .16 <- '&"'.14~#2'$.17"'~#1
	DO .17 <- '?"'.15~#4'$#1"'~#1
	DO .17 <- '&"'.15~#2'$.17"'~#1
	DO .18 <- '?".16$#1"'~#1
	PLEASE DO ,29 SUB '.11$#1' <- '&".17$.18"'~#1
	DO ,28 SUB '.11$#1' <- '&"'.15~#4'$.16"'~#1
	DO .1 <- .11
	DO .2 <- #1
	DO (500) NEXT
	PLEASE DO .11 <- .3
	DO .5 <- '?"'.11~#256'$#2"'~#3
	DO (31) NEXT
	DO (29) NEXT
(31)	DO (9) NEXT
	DO RESUME #2

	PLEASE NOTE ------------------------------------------------------------ reading
(109)	DO FORGET #1
(110)	DO WRITE IN ,9
	DO .1 <- ,9 SUB #1
	PLEASE DO .5 <- '?"'.1~#256'$#2"'~#3
	DO (111) NEXT
	DO (112) NEXT
	DO (109) NEXT
(111)	DO (9) NEXT
	DO RESUME #2
(112)	DO .2 <- .40
	DO (500) NEXT
	DO .40 <- .3~#255
	PLEASE DO .6 <- ,2 SUB .40
	DO .5 <- '?".6$#2"'~#3
	DO (113) NEXT
	DO .6 <- '?.40$#10'~'#0$#65535'
	DO .5 <- '?"'.6~.6'~#1"$#1'~#3
	DO (114) NEXT
	PLEASE DO RESUME #1
(113)	DO (9) NEXT
	DO .1 <- .41
	DO .2 <- #1
	DO (500) NEXT
	DO .41 <- .3
	DO ,11 SUB .41 <- ,1 SUB .40
	PLEASE DO .1 <- .44
	DO (500) NEXT
	DO .44 <- .3
	DO .45 <- #1
	DO .6 <- ,1 SUB .40
	DO .2 <- '.6~.6'~#1
	PLEASE DO .1 <- .89
	DO (500) NEXT
	DO .89 <- .3
	DO RESUME #1
(114)	DO (9) NEXT
	DO (115) NEXT
	PLEASE DO .44 <- #0
	DO .45 <- #0
	DO RESUME #1
(115)	DO .5 <- '?".45$#2"'~#3
	DO (116) NEXT
	DO RESUME #1
(116)	DO (9) NEXT
	PLEASE DO .1 <- .42
	DO .2 <- #1
	DO (500) NEXT
	DO .42 <- .3
	DO .43 <- .44
	DO RESUME #1

	PLEASE NOTE ------------------------------------------------------------ ,13 and ,14
(119)	DO FORGET #1
(120)	DO .1 <- .11
	DO .2 <- #1
	DO (500) NEXT
	PLEASE DO ,13 SUB .11 <- .3
	DO ,14 SUB .3 <- .11
	DO .11 <- .3
	DO .6 <- '?.11$.48'~'#0$#65535'
	DO .5 <- '?"'.6~.6'~#1"$#1'~#3
	PLEASE DO (121) NEXT
	DO (119) NEXT
(121)	DO (9) NEXT
	DO RESUME #2

	PLEASE NOTE ------------------------------------------------------------ filling ,12
	PLEASE NOTE each tile also starts as its own path piece, and gets its connections to the
	PLEASE NOTE left and up: off if either tile says off, on if one says on, else unknown.
	PLEASE NOTE the pieces are only joined afterwards, by (142), when every connection exists
(129)	DO FORGET #1
(130)	DO .22 <- #2
	DO .27 <- ,14 SUB .21
	DO (133) NEXT
	DO .6 <- ,15 SUB .21
	PLEASE DO .5 <- '?".6$#2"'~#3
	DO .21 <- ,13 SUB .21
	DO (131) NEXT
	DO (129) NEXT
(131)	DO (9) NEXT
	DO RESUME #2
(132)	DO FORGET #1
(133)	DO .1 <- .41
	PLEASE DO .2 <- #1
	DO (500) NEXT
	DO .41 <- .3
	DO .30 <- ,11 SUB .41
	DO ,12 SUB .21 .22 <- .30
	DO ,26 SUB .21 .22 <- .21
	PLEASE DO ,27 SUB .21 .22 <- .22
	DO .25 <- ,14 SUB .22
	DO .81 <- ,12 SUB .21 .25
	DO .11 <- ,32 SUB #2 '.81$#1'
	DO .12 <- ,32 SUB #4 '.30$#1'
	PLEASE DO (140) NEXT
	DO ,24 SUB .21 .25 <- .96
	PLEASE DO .83 <- ,12 SUB .27 .22
	DO .11 <- ,32 SUB #3 '.83$#1'
	DO .12 <- ,32 SUB #1 '.30$#1'
	DO (140) NEXT
	DO ,25 SUB .27 .22 <- .96
	DO .6 <- ,16 SUB .22
	DO .5 <- '?".6$#2"'~#3
	PLEASE DO .22 <- ,13 SUB .22
	DO (134) NEXT
	DO (132) NEXT
(134)	DO (9) NEXT
	DO RESUME #2
	PLEASE NOTE ------------------------------------------------------------ joining
	PLEASE NOTE once every connection exists: (800) for each one that is on, right and down
(141)	DO FORGET #1
(142)	DO .22 <- #2
	DO .28 <- ,13 SUB .21
	PLEASE DO (145) NEXT
	DO .6 <- ,15 SUB .21
	DO .5 <- '?".6$#2"'~#3
	DO .21 <- ,13 SUB .21
	DO (143) NEXT
	PLEASE DO (141) NEXT
(143)	DO (9) NEXT
	DO RESUME #2
(144)	DO FORGET #1
(145)	DO .26 <- ,13 SUB .22
	DO .6 <- ,24 SUB .21 .22
	PLEASE DO .6 <- '?.6$#3'~'#0$#65535'
	DO .5 <- '?"'.6~.6'~#1"$#1'~#3
	DO (147) NEXT
	DO .6 <- ,25 SUB .21 .22
	DO .6 <- '?.6$#3'~'#0$#65535'
	PLEASE DO .5 <- '?"'.6~.6'~#1"$#1'~#3
	DO (148) NEXT
	DO .6 <- ,16 SUB .22
	DO .5 <- '?".6$#2"'~#3
	DO .22 <- .26
	PLEASE DO (146) NEXT
	DO (144) NEXT
(146)	DO (9) NEXT
	DO RESUME #2
(147)	DO (9) NEXT
	DO .91 <- .21
	PLEASE DO .92 <- .22
	DO .93 <- .21
	DO .94 <- .26
	DO .95 <- #0
	DO (800) NEXT
	PLEASE DO RESUME #1
(148)	DO (9) NEXT
	DO .91 <- .21
	DO .92 <- .22
	DO .93 <- .28
	PLEASE DO .94 <- .22
	DO .95 <- #1
	DO (800) NEXT
	DO RESUME #1

	PLEASE NOTE (140): .96 <- what two tiles saying .11 and .12 make of their connection
(140)	DO .14 <- 'V.11$.12'~'#0$#65535'
	DO .15 <- '.11~.11'~#1
	DO .16 <- '.12~.12'~#1
	DO .17 <- '&".15$.16"'~#1
	PLEASE DO .18 <- '.17$.17'
	DO .96 <- '&.14$.18'~'#0$#65535'
	DO RESUME #1

	PLEASE NOTE ------------------------------------------------------------ the rules
	PLEASE NOTE .29 is set when a pass changes something; .27 .28 rows above and below,
	PLEASE NOTE .25 .26 columns left and right; .81 to .84 the connections up right down
	PLEASE NOTE left of the tile, .85 those mingled
(150)	DO FORGET #1
(151)	DO .29 <- #0
	DO .21 <- #2
	DO (154) NEXT
	PLEASE DO .5 <- '?".29$#1"'~#3
	DO (152) NEXT
	DO (150) NEXT
(152)	DO (9) NEXT
	DO RESUME #2
(153)	DO FORGET #1
(154)	DO .27 <- ,14 SUB .21
	DO .28 <- ,13 SUB .21
	PLEASE DO .22 <- #2
	DO (157) NEXT
	DO .6 <- ,15 SUB .21
	DO .5 <- '?".6$#2"'~#3
	DO .21 <- ,13 SUB .21
	DO (155) NEXT
	PLEASE DO (153) NEXT
(155)	DO (9) NEXT
	DO RESUME #2
(156)	DO FORGET #1
(157)	DO .25 <- ,14 SUB .22
	DO .81 <- ,25 SUB .27 .22
	DO .82 <- ,24 SUB .21 .22
	DO .83 <- ,25 SUB .21 .22
	PLEASE DO .84 <- ,24 SUB .21 .25
	DO .85 <- '".81$.82"$".83$.84"'
	DO .86 <- '.85$#1'
	DO .6 <- ,28 SUB .86
	DO .5 <- '?".6$#2"'~#3
	PLEASE DO (159) NEXT
	DO .6 <- ,29 SUB .86
	DO .5 <- '?".6$#2"'~#3
	DO (160) NEXT
	DO .6 <- ,16 SUB .22
	PLEASE DO .5 <- '?".6$#2"'~#3
	DO .22 <- ,13 SUB .22
	DO (158) NEXT
	DO (156) NEXT
(158)	DO (9) NEXT
	DO RESUME #2
(159)	DO (9) NEXT
	PLEASE DO .6 <- .81~#2
	DO ,25 SUB .27 .22 <- '.6$.6'
	DO .6 <- .82~#2
	DO ,24 SUB .21 .22 <- '.6$.6'
	DO .6 <- .83~#2
	PLEASE DO ,25 SUB .21 .22 <- '.6$.6'
	DO .6 <- .84~#2
	DO ,24 SUB .21 .25 <- '.6$.6'
	DO .29 <- #1
	DO RESUME #1
(160)	DO (9) NEXT
	PLEASE DO .29 <- #1
	DO .26 <- ,13 SUB .22
	DO .6 <- '?.81$#1'~'#0$#65535'
	DO .5 <- '?"'.6~.6'~#1"$#1'~#3
	DO (161) NEXT
	PLEASE DO .6 <- '?.82$#1'~'#0$#65535'
	DO .5 <- '?"'.6~.6'~#1"$#1'~#3
	DO (162) NEXT
	DO .6 <- '?.83$#1'~'#0$#65535'
	DO .5 <- '?"'.6~.6'~#1"$#1'~#3
	PLEASE DO (163) NEXT
	DO .6 <- '?.84$#1'~'#0$#65535'
	DO .5 <- '?"'.6~.6'~#1"$#1'~#3
	DO (164) NEXT
	DO RESUME #1
(161)	DO (9) NEXT
	PLEASE DO .91 <- .27
	DO .92 <- .22
	DO .93 <- .21
	DO .94 <- .22
	DO .95 <- #1
	PLEASE DO (800) NEXT
	DO RESUME #1
(162)	DO (9) NEXT
	DO .91 <- .21
	DO .92 <- .22
	PLEASE DO .93 <- .21
	DO .94 <- .26
	DO .95 <- #0
	DO (800) NEXT
	DO RESUME #1
(163)	DO (9) NEXT
	PLEASE DO .91 <- .21
	DO .92 <- .22
	DO .93 <- .28
	DO .94 <- .22
	DO .95 <- #1
	PLEASE DO (800) NEXT
	DO RESUME #1
(164)	DO (9) NEXT
	DO .91 <- .21
	DO .92 <- .25
	PLEASE DO .93 <- .21
	DO .94 <- .22
	DO .95 <- #0
	DO (800) NEXT
	DO RESUME #1

	PLEASE NOTE ------------------------------------------------------------ connecting
	PLEASE NOTE (800): turn on the connection between tile .91 .92 and tile .93 .94 below
	PLEASE NOTE (.95 = 1) or right of it (.95 = 0).  the pieces ending there are joined:
	PLEASE NOTE their far ends .101 .102 and .103 .104 become partners, and unless this is
	PLEASE NOTE nearly the last connection, the one between those two ends (if they are
	PLEASE NOTE neighbours) is turned off, or it would close a loop too early
(800)	DO STASH .1 + .2 + .3 + .5 + .6 + .101 + .102 + .103 + .104
	DO .5 <- '?".95$#1"'~#3
	PLEASE DO (801) NEXT
	DO .5 <- '?".95$#2"'~#3
	DO (802) NEXT
	DO .1 <- .89
	DO .2 <- #65535
	PLEASE DO (500) NEXT
	DO .89 <- .3
	DO .101 <- ,26 SUB .91 .92
	DO .102 <- ,27 SUB .91 .92
	DO .103 <- ,26 SUB .93 .94
	PLEASE DO .104 <- ,27 SUB .93 .94
	DO ,26 SUB .101 .102 <- .103
	DO ,27 SUB .101 .102 <- .104
	DO ,26 SUB .103 .104 <- .101
	DO ,27 SUB .103 .104 <- .102
	PLEASE DO .6 <- .89~#65534
	DO .5 <- '?"'.6~.6'~#1"$#2'~#3
	DO (803) NEXT
	DO RETRIEVE .1 + .2 + .3 + .5 + .6 + .101 + .102 + .103 + .104
	DO RESUME #1
(801)	DO (9) NEXT
	PLEASE DO ,24 SUB .91 .92 <- #3
	DO RESUME #1
(802)	DO (9) NEXT
	DO ,25 SUB .91 .92 <- #3
	DO RESUME #1
(803)	DO (9) NEXT
	PLEASE DO .6 <- '?.101$.103'~'#0$#65535'
	DO .5 <- '?"'.6~.6'~#1"$#1'~#3
	DO (804) NEXT
	DO .6 <- '?.102$.104'~'#0$#65535'
	DO .5 <- '?"'.6~.6'~#1"$#1'~#3
	PLEASE DO (807) NEXT
	DO RESUME #1
	PLEASE NOTE same row: is one end just right of the other
(804)	DO (9) NEXT
	DO .6 <- ,13 SUB .102
	DO .6 <- '?.6$.104'~'#0$#65535'
	PLEASE DO .5 <- '?"'.6~.6'~#1"$#1'~#3
	DO (805) NEXT
	DO .6 <- ,13 SUB .104
	DO .6 <- '?.6$.102'~'#0$#65535'
	DO .5 <- '?"'.6~.6'~#1"$#1'~#3
	PLEASE DO (806) NEXT
	DO RESUME #1
(805)	DO (9) NEXT
	DO .6 <- ,24 SUB .101 .102
	DO .6 <- .6~#2
	DO ,24 SUB .101 .102 <- '.6$.6'
	PLEASE DO RESUME #1
(806)	DO (9) NEXT
	DO .6 <- ,24 SUB .101 .104
	DO .6 <- .6~#2
	DO ,24 SUB .101 .104 <- '.6$.6'
	DO RESUME #1
	PLEASE NOTE same column: is one end just below the other
(807)	DO (9) NEXT
	DO .6 <- ,13 SUB .101
	PLEASE DO .6 <- '?.6$.103'~'#0$#65535'
	DO .5 <- '?"'.6~.6'~#1"$#1'~#3
	DO (808) NEXT
	DO .6 <- ,13 SUB .103
	DO .6 <- '?.6$.101'~'#0$#65535'
	PLEASE DO .5 <- '?"'.6~.6'~#1"$#1'~#3
	DO (809) NEXT
	DO RESUME #1
(808)	DO (9) NEXT
	DO .6 <- ,25 SUB .101 .102
	PLEASE DO .6 <- .6~#2
	DO ,25 SUB .101 .102 <- '.6$.6'
	DO RESUME #1
(809)	DO (9) NEXT
	DO .6 <- ,25 SUB .103 .102
	DO .6 <- .6~#2
	PLEASE DO ,25 SUB .103 .102 <- '.6$.6'
	DO RESUME #1

	PLEASE NOTE ------------------------------------------------------------ row sums
	PLEASE NOTE .60 is the total of the row; a tile's shape comes from its connections
(170)	DO FORGET #1
(171)	DO .60 <- #0
	DO .27 <- ,14 SUB .21
	PLEASE DO .22 <- #2
	DO (174) NEXT
	DO .31 <- .51
	DO .32 <- .52
	DO .33 <- .60~#43690
	DO .34 <- .60~#21845
	PLEASE DO (520) NEXT
	DO .51 <- .31
	DO .52 <- .32
	DO .33 <- .31
	DO .34 <- .32
	DO .31 <- .53
	PLEASE DO .32 <- .54
	DO (520) NEXT
	DO .53 <- .31
	DO .54 <- .32
	DO .6 <- ,18 SUB .21
	DO .5 <- '?".6$#2"'~#3
	PLEASE DO .21 <- ,14 SUB .21
	DO (172) NEXT
	DO (170) NEXT
(172)	DO (9) NEXT
	DO RESUME #2
(173)	DO FORGET #1
(174)	DO .25 <- ,14 SUB .22
	DO .81 <- ,25 SUB .27 .22
	DO .82 <- ,24 SUB .21 .22
	PLEASE DO .83 <- ,25 SUB .21 .22
	DO .84 <- ,24 SUB .21 .25
	DO .85 <- '".81$.82"$".83$.84"'
	DO .30 <- .85~#240
	PLEASE DO .2 <- ,3 SUB '.30$#1'
	DO .1 <- .60
	DO (500) NEXT
	DO .60 <- .3
	DO .1 <- ,17 SUB .22
	DO (500) NEXT
	PLEASE DO ,17 SUB .22 <- .3
	DO .6 <- ,16 SUB .22
	DO .5 <- '?".6$#2"'~#3
	DO .22 <- ,13 SUB .22
	DO (175) NEXT
	DO (173) NEXT
(175)	DO (9) NEXT
	PLEASE DO RESUME #2

	PLEASE NOTE ------------------------------------------------------------ column sums
(180)	DO FORGET #1
(181)	DO .31 <- .57
	DO .32 <- .58
	DO .33 <- .55
	DO .34 <- .56
	PLEASE DO (520) NEXT
	DO .57 <- .31
	DO .58 <- .32
	DO .60 <- ,17 SUB .22
	DO .31 <- .55
	DO .32 <- .56
	PLEASE DO .33 <- .60~#43690
	DO .34 <- .60~#21845
	DO (520) NEXT
	DO .55 <- .31
	DO .56 <- .32
	DO .6 <- ,18 SUB .22
	PLEASE DO .5 <- '?".6$#2"'~#3
	DO .22 <- ,14 SUB .22
	DO (182) NEXT
	DO (180) NEXT
(182)	DO (9) NEXT
	DO RESUME #2

	PLEASE NOTE ------------------------------------------------------------ ,22 and ,23
(190)	DO FORGET #1
(191)	DO ,22 SUB '.11$#1' <- .11
	DO ,22 SUB '.12$#1' <- .11
	PLEASE DO ,23 SUB '.12$#1' <- #1
	DO .1 <- .11
	DO .2 <- #1
	DO (500) NEXT
	DO .11 <- .3
	DO .1 <- .12
	PLEASE DO (500) NEXT
	DO .12 <- .3
	DO .6 <- '?.11$#10'~'#0$#65535'
	DO .5 <- '?"'.6~.6'~#1"$#1'~#3
	DO (192) NEXT
	DO (190) NEXT
(192)	DO (9) NEXT
	PLEASE DO RESUME #2

	PLEASE NOTE ------------------------------------------------------------ digits
	PLEASE NOTE of the 32-bit halves .61 .62 into ,20 sub .71, from index .69
(200)	DO FORGET #1
(201)	DO (600) NEXT
	DO ,20 SUB .71 .69 <- .63
	DO .69 <- ,13 SUB .69
	DO .6 <- 'V.61$.62'~'#0$#65535'
	PLEASE DO .5 <- '?"'.6~.6'~#1"$#1'~#3
	DO (202) NEXT
	DO (200) NEXT
(202)	DO (9) NEXT
	DO RESUME #2

	PLEASE NOTE ------------------------------------------------------------ adding digits
	PLEASE NOTE .75 carry, .78 the highest non-zero digit
(210)	DO FORGET #1
(211)	DO .1 <- ,20 SUB #1 .69
	DO .2 <- ,20 SUB #2 .69
	PLEASE DO (500) NEXT
	DO .1 <- .3
	DO .2 <- .75
	DO (500) NEXT
	DO .76 <- '.3$#1'
	DO .77 <- ,22 SUB .76
	PLEASE DO ,21 SUB .69 <- .77
	DO .75 <- ,23 SUB .76
	DO .5 <- '?"'.77~.77'~#1"$#2'~#3
	DO (213) NEXT
	DO .6 <- '?.69$#20'~'#0$#65535'
	DO .5 <- '?"'.6~.6'~#1"$#1'~#3
	PLEASE DO .69 <- ,13 SUB .69
	DO (212) NEXT
	DO (210) NEXT
(212)	DO (9) NEXT
	DO RESUME #2
(213)	DO (9) NEXT
	DO .78 <- .69
	PLEASE DO RESUME #1

	PLEASE NOTE ------------------------------------------------------------ printing digits
(220)	DO FORGET #1
(221)	DO .1 <- ,21 SUB .78
	DO .2 <- #48
	DO (500) NEXT
	DO .1 <- .3
	PLEASE DO (700) NEXT
	DO .6 <- '?.78$#1'~'#0$#65535'
	DO .5 <- '?"'.6~.6'~#1"$#1'~#3
	DO .78 <- ,14 SUB .78
	DO (222) NEXT
	PLEASE DO (220) NEXT
(222)	DO (9) NEXT
	DO RESUME #2

	PLEASE NOTE ------------------------------------------------------------ library
(9)	DO RESUME .5

	PLEASE NOTE (500): .3 <- .1 + .2 (16 bits, wrapping)
(500)	DO STASH .1 + .2 + .4 + .5
	DO (501) NEXT
	DO .3 <- .1
	PLEASE DO RETRIEVE .1 + .2 + .4 + .5
	DO RESUME #1
(502)	DO FORGET #1
(501)	DO .4 <- '&.1$.2'~'#0$#65535'
	DO .1 <- '?.1$.2'~'#0$#65535'
	DO .2 <- '.4$#0'~'#32767$#1'
	PLEASE DO .5 <- '?"'.2~.2'~#1"$#1'~#3
	DO (503) NEXT
	DO (502) NEXT
(503)	DO (9) NEXT
	DO RESUME #2

	PLEASE NOTE (520): .31 .32 += .33 .34, 32-bit numbers as halves: odd bits, even bits.
	PLEASE NOTE the carry of an even bit goes to the odd half, that of an odd bit to the
	PLEASE NOTE even half shifted left.  .33 .34 are lost
(520)	DO STASH .5 + .6 + .35 + .36
	PLEASE DO (521) NEXT
	DO RETRIEVE .5 + .6 + .35 + .36
	DO RESUME #1
(522)	DO FORGET #1
(521)	DO .35 <- '&.31$.33'~'#0$#65535'
	DO .36 <- '&.32$.34'~'#0$#65535'
	PLEASE DO .31 <- '?.31$.33'~'#0$#65535'
	DO .32 <- '?.32$.34'~'#0$#65535'
	DO .33 <- .36
	DO .34 <- '.35$#0'~'#32767$#1'
	DO .6 <- 'V.33$.34'~'#0$#65535'
	PLEASE DO .5 <- '?"'.6~.6'~#1"$#1'~#3
	DO (523) NEXT
	DO (522) NEXT
(523)	DO (9) NEXT
	DO RESUME #2

	PLEASE NOTE (600): divide the halves .61 .62 by 10, remainder .63.  long division,
	PLEASE NOTE one bit at a time from the top: odd half then even half, mask .64
(600)	DO STASH .5 + .6 + .64 + .65 + .66 + .67 + .68
	DO .63 <- #0
	DO .64 <- #32768
	PLEASE DO .65 <- #0
	DO .66 <- #0
	DO (601) NEXT
	DO .61 <- .65
	DO .62 <- .66
	PLEASE DO RETRIEVE .5 + .6 + .64 + .65 + .66 + .67 + .68
	DO RESUME #1
(602)	DO FORGET #1
(601)	DO .67 <- .61~.64
	DO .63 <- '.63$.67'~'#32767$#1'
	DO .68 <- '.63$#1'
	PLEASE DO .67 <- ,23 SUB .68
	DO .63 <- ,22 SUB .68
	DO .65 <- '.65$.67'~'#32767$#1'
	DO .67 <- .62~.64
	DO .63 <- '.63$.67'~'#32767$#1'
	PLEASE DO .68 <- '.63$#1'
	DO .67 <- ,23 SUB .68
	DO .63 <- ,22 SUB .68
	DO .66 <- '.66$.67'~'#32767$#1'
	DO .64 <- .64~#65534
	PLEASE DO .5 <- '?"'.64~.64'~#1"$#1'~#3
	DO (603) NEXT
	DO (602) NEXT
(603)	DO (9) NEXT
	DO RESUME #2

	PLEASE NOTE (700): print the character .1.  the tape wants (last - reversed) mod 256,
	PLEASE NOTE .70 is the last reversed character, .72 the reversed bits of .1
(700)	DO STASH .1 + .2 + .3 + .5 + .73 + .74
	DO .72 <- #0
	DO .73 <- #1
	PLEASE DO (701) NEXT
	DO .1 <- .70
	DO .2 <- '?.72$#255'~'#0$#65535'
	DO (500) NEXT
	DO .1 <- .3
	DO .2 <- #1
	PLEASE DO (500) NEXT
	DO ,8 SUB #1 <- .3~#255
	DO READ OUT ,8
	DO .70 <- .72
	DO RETRIEVE .1 + .2 + .3 + .5 + .73 + .74
	PLEASE DO RESUME #1
(702)	DO FORGET #1
(701)	DO .74 <- .1~.73
	DO .72 <- '.72$.74'~'#32767$#1'
	DO .73 <- '.73$#0'~'#32767$#1'
	PLEASE DO .5 <- '?"'.73~#256'$#2"'~#3
	DO (703) NEXT
	DO (702) NEXT
(703)	DO (9) NEXT
	DO RESUME #2

