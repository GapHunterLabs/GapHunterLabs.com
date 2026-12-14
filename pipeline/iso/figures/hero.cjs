// Home hero: the systems I work on, drawn at their real proportions on one floor line. A workstation (monitor with its
// bezel, chin, neck and base) asks; a rack server (six units, one status light) answers; a RAG store (the source
// documents above the vector database) supplies the context. The retrieved document is the orange piece.
const { hero, rr, disc, notched } = require('../flat.cjs');

// an ellipse, and the body of a cylinder whose top ellipse is at cy0 and bottom ellipse at cy1
const ellipse = (cx, cy, rx, ry) =>
  `M${cx - rx} ${cy}A${rx} ${ry} 0 1 0 ${cx + rx} ${cy}A${rx} ${ry} 0 1 0 ${cx - rx} ${cy}Z`;
const cylinder = (cx, cy0, cy1, rx, ry) =>
  `M${cx - rx} ${cy0}V${cy1}A${rx} ${ry} 0 0 0 ${cx + rx} ${cy1}V${cy0}A${rx} ${ry} 0 0 0 ${cx - rx} ${cy0}Z`;

module.exports = function homeHero(id = 'iso-hero') {
  return hero(id, (F) => {
    F.fill(rr(64, 416, 512, 16, 8), 'soft');                          // the floor line, the bottom of the safe area

    // workstation: x 64-272
    F.fill(rr(64, 176, 208, 152, 16), 'solid');                       // bezel and chin
    F.fill(rr(76, 188, 184, 112, 6), 'faint');                        // screen
    F.fill(rr(152, 328, 32, 64, 0), 'solid');                         // neck
    F.fill(rr(112, 392, 112, 24, 8), 'solid');                        // base, on the floor
    F.fill(rr(92, 204, 112, 20, 10), 'soft');                         // the question
    F.fill(disc(102, 250, 8), 'ink');                                  // the answer, with its lines
    for (const [i, w] of [[0, 128], [1, 112], [2, 80]]) F.fill(rr(120, 238 + i * 20, w, 12, 6), 'soft');

    // rack server: x 320-432
    F.fill(rr(320, 96, 112, 320, 16), 'solid');
    for (let i = 0; i < 6; i++) {
      const y = 112 + i * 48;
      F.fill(rr(332, y, 88, 32, 6), 'soft');
      F.fill(disc(348, y + 16, 5), i === 0 ? 'accent-2' : 'faint');   // one status light is on
      F.fill(rr(364, y + 12, 44, 8, 4), 'faint');
    }

    // RAG store: x 480-576
    F.fill(rr(496, 104, 80, 104, 10), 'faint');                       // source documents
    F.fill(rr(488, 116, 80, 104, 10), 'soft');
    F.fill(notched(480, 128, 80, 104, 10, 24, 'ne'), 'accent');       // the retrieved one
    for (const [i, w] of [[0, 40], [1, 48], [2, 32]]) F.fill(rr(492, 168 + i * 18, w, 8, 4), 'faint');
    F.fill(cylinder(528, 288, 400, 48, 14), 'solid');                 // vector database
    F.fill(ellipse(528, 288, 48, 14), 'soft');
    F.stroke('M482 326A46 14 0 0 0 574 326M482 364A46 14 0 0 0 574 364', 'soft', 3);

    // the path of a question: workstation to server, server to the documents and to the database
    F.stroke('M280 252H312M440 180H472M440 344H472', 'ink', 3, 6);
  });
};
