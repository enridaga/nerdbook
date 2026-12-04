%% A Foggy Day (George Gershwin), key F.
%% Melody and rhythm read from the handwritten lead sheet (key F), bar by bar;
%% chords: main changes from the iReal Pro chart. On the lead sheet the A is written
%% once, with B and C as 1st and 2nd endings: written out here as A B A C.
\version "2.24.0"

tonic = f

melodyA = \fixed c' {
  r4 c c c | ees2. ees4 | d4 d2. | a1 | \break
  r4 f f f | aes2. aes4 | g2. g4 | d'1 | \bar "||" \break
}

melody = \fixed c' {
  \key f \major \time 4/4
  \section "A"
  \melodyA
  \section "B"
  r4 e' e' e' | c'4 c'2. | a2. a4 | f1 | \break
  r4 a a a | c'4 c'2 c'4 | a2. a4 | d1 | \bar "||" \break
  \section "A"
  \melodyA
  \section "C"
  f'2 f'4 f' | d'2. d'4 | c'2 c' | a2 a4 bes | \break
  c'4 f g bes | a4 f g bes | a2 f' | f2 g | \break
  f1~ | f2. r4 | \bar "|."
  \hiddenBars 2 35
}

harmonyA = \chordmode {
  f1:maj7 | fis:dim7 | g:m7 | c:7 |
  f1:maj7 | d:m7.5- | g:7 | c:7 |
}

harmony = \chordmode {
  \key f \major
  % A
  \harmonyA
  % B
  f1:maj7 | c2:m7 f:7 | bes1:maj7 | ees:7 |
  a1:m7 | d:7 | g:7 | c:7 |
  % A
  \harmonyA
  % C
  c1:m7 | f:7 | bes:maj7 | ees:7 |
  f2:6 g:m7 | a:m7 bes:m6 | a:m7 d:7 | g:m7 c:7 |
  f1:6 | g2:m7 c:7 |
  \hiddenChords 2
}
