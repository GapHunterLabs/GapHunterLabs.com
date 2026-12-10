// Evidence thumbnail, plugin case studies: a 3 x 3 grid of modules where one is the finding (orange).
const { Figure, rr } = require('../flat.cjs');

module.exports = function thumbAnalysis(id = 'iso-thumb-analysis') {
  const F = new Figure({ id, w: 256, h: 256 });
  const S = 64, G = 16, o = 16;
  for (let r = 0; r < 3; r++) {
    for (let c = 0; c < 3; c++) {
      const p = r === 1 && c === 2 ? 'accent' : (r + c) % 2 ? 'faint' : 'soft';
      F.fill(rr(o + c * (S + G), o + r * (S + G), S, S, 16), p);
    }
  }
  return F.svg();
};
