// Services: fixed scope, written deliverables. Three bars that grow step by step (scope, work, report), and the
// orange quarter disc of the mark in the corner they leave free.
const { Figure, rr, quarter } = require('../flat.cjs');

module.exports = function services(id = 'iso-services') {
  const F = new Figure({ id, w: 640, h: 480 });
  const x = 64, H = 80, G = 16;
  const bars = [[96, 256, 'soft'], [96 + H + G, 368, 'soft'], [96 + 2 * (H + G), 480, 'solid']];
  for (const [y, w, p] of bars) F.fill(rr(x, y, w, H, 24), p);
  F.fill(quarter(576, 64, 160, 'sw'), 'accent');
  F.fine((g) => {
    // the report: lines on the last bar
    g.fill(rr(x + 32, 96 + 2 * (H + G) + 24, 160, 12, 6), 'faint');
    g.fill(rr(x + 32, 96 + 2 * (H + G) + 44, 96, 12, 6), 'faint');
  });
  return F.svg();
};
