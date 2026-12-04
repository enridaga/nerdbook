%% All of Me (Gerald Marks, Seymour Simons), key C.
%% Melody and rhythm from the typeset lead sheet (Swing, quarter = 126, key C), bar by bar;
%% chords: main changes from the ChordSheet chart
%% (https://static.chordsheet.com/public/WEYUOK.pdf).
\version "2.24.0"

tonic = c

melody = \fixed c' {
  \key c \major \time 4/4
  \section "A"
  c'4 g8 e~ e2~ | e2 \tuplet 3/2 { c'4 d' c' } | b4 gis8 e~ e2 | R1 | \break
  a4 g8 e~ e2~ | e4 dis \tuplet 3/2 { e4 bes a } | g2 f~ | f1 | \bar "||" \break
  \section "B"
  e4 ees8 d~ d2~ | d2 \tuplet 3/2 { e4 gis b } | d'4. c'8~ c'2~ | c'1 | \break
  b4 bes8 a~ a2~ | a2 \tuplet 3/2 { a4 d' b } | a1 | b1 | \bar "||" \break
  \section "A"
  c'4 g8 e~ e2~ | e2 \tuplet 3/2 { c'4 d' c' } | b4 gis8 e~ e2~ | e2 r2 | \break
  a4 g8 e~ e2~ | e4 dis \tuplet 3/2 { e4 bes a } | g2 f~ | f1 | \bar "||" \break
  \section "C"
  d'2 c'4 b | d'2. c'4 | b2 e4 g | b2. a4 | \break
  c'2 a4 c' | e'2 e' | c'1 | R1 | \bar "|."
}

harmonyA = \chordmode {
  c1:6 | s1 | e:7 | s1 |
  a1:7 | s1 | d:m7 | s1 |
}

harmony = \chordmode {
  \key c \major
  % A
  \harmonyA
  % B
  e1:7 | s1 | a:m7 | s1 |
  d1:7 | s1 | d:m7 | g:7 |
  % A
  \harmonyA
  % C
  f1 | fis:m7.5- | c:6.9 | a:7 |
  d1:m7 | g:7 | c2 a:7 | d:m7 g:7 |
}
