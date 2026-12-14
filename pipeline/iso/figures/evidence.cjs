// Engineering evidence: rings traced in from the outside to a root cause (the orange quarter disc), and the public
// source that backs it (a card with its lines). Every finding links to something anyone can open.
const { fitHero, rr, quarter, band } = require('../flat.cjs');

module.exports = function evidence(id = 'iso-evidence') {
  return fitHero(id, [64, 32, 544, 416], (F) => {
    const cx = 64, cy = 448;                            // the rings open up and to the right from the bottom-left
    F.fill(band(cx, cy, 336, 416, 270, 360), 'faint');
    F.fill(band(cx, cy, 224, 320, 270, 360), 'soft');
    F.fill(band(cx, cy, 112, 208, 270, 360), 'solid');
    F.fill(quarter(cx, cy, 96, 'ne'), 'accent');
    // the source: a card in the free corner
    F.fill(rr(448, 48, 160, 128, 24), 'solid');
    F.fine((g) => {
      for (const [i, w] of [[0, 96], [1, 64], [2, 80]]) g.fill(rr(472, 76 + i * 28, w, 12, 6), 'faint');
    });
  });
};
