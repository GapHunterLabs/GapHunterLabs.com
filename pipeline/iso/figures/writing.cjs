// Blog: a page of a case, built like the mark. Its top corner is the notch, the orange quarter disc fits in it, and the
// lines below are the write-up.
const { fitHero, rr, quarter, notched } = require('../flat.cjs');

module.exports = function writing(id = 'iso-writing') {
  return fitHero(id, [160, 32, 320, 416], (F) => {
    const x = 160, y = 32, w = 320, h = 416;
    F.fill(notched(x, y, w, h, 32, 112, 'ne'), 'soft');
    F.fill(quarter(x + w, y, 96, 'sw'), 'accent');
    F.fill(rr(x + 40, y + 48, 160, 32, 16), 'solid');                       // title
    const lines = [[0, 240], [1, 208], [2, 232], [3, 168], [5, 224], [6, 192], [7, 120]];
    F.fine((g) => {
      for (const [i, lw] of lines) g.fill(rr(x + 40, y + 120 + i * 32, lw, 14, 7), 'faint');
    });
  });
};
