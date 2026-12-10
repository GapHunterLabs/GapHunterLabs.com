// Home hero background: the module grid every figure is built on (one line every 32 units), very faint.
const { Figure } = require('../flat.cjs');

module.exports = function grid(id = 'iso-grid') {
  const W = 1152, H = 704, M = 32;
  const F = new Figure({ id, w: W, h: H });
  let d = '';
  for (let x = 0; x <= W; x += M) d += `M${x} 0V${H}`;
  for (let y = 0; y <= H; y += M) d += `M0 ${y}H${W}`;
  F.stroke(d, 'line', 1);
  return F.svg();
};
