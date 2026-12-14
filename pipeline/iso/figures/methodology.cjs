// Methodology: three steps in order (one, two and three marks), joined by a line; the third, the result, is orange.
const { hero, rr } = require('../flat.cjs');

module.exports = function methodology(id = 'iso-methodology') {
  return hero(id, (F) => {
    const S = 128, y = 144, xs = [64, 256, 448];
    F.fill(rr(208, y + 56, 32, 16, 8), 'ink');
    F.fill(rr(400, y + 56, 32, 16, 8), 'ink');
    xs.forEach((x, i) => {
      F.fill(rr(x, y, S, S, 28), i === 2 ? 'accent' : 'soft');
      const marks = i + 1, w = marks * 24 + (marks - 1) * 12;
      for (let m = 0; m < marks; m++) F.fill(rr(x + (S - w) / 2 + m * 36, y + 52, 24, 24, 12), i === 2 ? 'faint' : 'solid');
      F.fill(rr(x + 16, y + S + 32, 96, 16, 8), 'soft');
      F.fill(rr(x + 16, y + S + 60, 64, 16, 8), 'faint');
    });
  });
};
