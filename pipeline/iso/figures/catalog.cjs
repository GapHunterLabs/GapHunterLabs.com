// Catalog: four pieces of one kit, each a primitive of the mark (a module, a quarter disc, an arch, a notched module).
// Many small tools built the same way; the orange one is the piece that fills a gap.
const { Figure, rr, quarter, band, notched } = require('../flat.cjs');

module.exports = function catalog(id = 'iso-catalog') {
  const F = new Figure({ id, w: 640, h: 480 });
  const S = 208, G = 16, x0 = 104, y0 = 24;
  const [x1, y1] = [x0 + S + G, y0 + S + G];
  F.fill(rr(x0, y0, S, S, 32), 'solid');
  F.fill(quarter(x1, y0 + S, S, 'ne'), 'accent');
  F.fill(band(x0 + S / 2, y1 + S, S / 4, S / 2, 180, 360), 'soft');
  F.fill(notched(x1, y1, S, S, 32, S / 2, 'nw'), 'soft');
  F.fine((g) => {
    // content lines on the first module
    for (const [i, w] of [[0, 112], [1, 144], [2, 80]]) g.fill(rr(x0 + 32, y0 + 56 + i * 32, w, 16, 8), 'ink');
  });
  return F.svg();
};
