// Sponsors: a slab of work held up by two pillars, and the orange arch between them: the support that keeps the work
// independent.
const { Figure, rr, band } = require('../flat.cjs');

module.exports = function sponsors(id = 'iso-sponsors') {
  const F = new Figure({ id, w: 640, h: 480 });
  F.fill(rr(96, 96, 448, 112, 32), 'solid');            // the work
  F.fill(rr(96, 224, 80, 224, 32), 'soft');             // pillars, one slot below the slab
  F.fill(rr(464, 224, 80, 224, 32), 'soft');
  F.fill(band(320, 448, 64, 128, 180, 360), 'accent');  // the arch: 16 from each pillar (176 + 16 = 320 - 128)
  F.fine((g) => {
    for (const [i, w] of [[0, 160], [1, 96]]) g.fill(rr(128, 128 + i * 28, w, 14, 7), 'faint');
  });
  return F.svg();
};
