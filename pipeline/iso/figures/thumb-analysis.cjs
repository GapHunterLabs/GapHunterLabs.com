// Evidence thumbnail, plugin case studies: a 3 x 3 grid of modules where one is the finding (orange).
// draw() is shared with the hero of the case studies page (evidence-analysis.cjs).
const { Figure, rr } = require('../flat.cjs');

function draw(F) {
  const S = 64, G = 16, o = 16;
  for (let r = 0; r < 3; r++) {
    for (let c = 0; c < 3; c++) {
      const p = r === 1 && c === 2 ? 'accent' : (r + c) % 2 ? 'faint' : 'soft';
      F.fill(rr(o + c * (S + G), o + r * (S + G), S, S, 16), p);
    }
  }
}

module.exports = function thumbAnalysis(id = 'iso-thumb-analysis') {
  const F = new Figure({ id, w: 256, h: 256 });
  draw(F);
  return F.svg();
};
module.exports.draw = draw;
module.exports.box = [16, 16, 224, 224];   // what the pieces cover
