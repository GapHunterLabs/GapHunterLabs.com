// Evidence thumbnail, third-party plugin audits: a checklist of three rows; the last check is the open finding.
// draw() is shared with the hero of the plugin audits page (evidence-audits.cjs).
const { Figure, rr } = require('../flat.cjs');

function draw(F) {
  const rows = [[0, 'solid', 144], [1, 'solid', 112], [2, 'accent', 128]];
  for (const [i, mark, w] of rows) {
    const y = 32 + i * 72;
    F.fill(rr(24, y, 48, 48, 12), mark);
    F.fill(rr(88, y + 12, w, 24, 12), 'soft');
  }
}

module.exports = function thumbAudits(id = 'iso-thumb-audits') {
  const F = new Figure({ id, w: 256, h: 256 });
  draw(F);
  return F.svg();
};
module.exports.draw = draw;
module.exports.box = [24, 32, 208, 192];   // what the pieces cover
