// Evidence thumbnail, third-party plugin audits: a checklist of three rows; the last check is the open finding.
const { Figure, rr } = require('../flat.cjs');

module.exports = function thumbAudits(id = 'iso-thumb-audits') {
  const F = new Figure({ id, w: 256, h: 256 });
  const rows = [[0, 'solid', 144], [1, 'solid', 112], [2, 'accent', 128]];
  for (const [i, mark, w] of rows) {
    const y = 32 + i * 72;
    F.fill(rr(24, y, 48, 48, 12), mark);
    F.fill(rr(88, y + 12, w, 24, 12), 'soft');
  }
  return F.svg();
};
