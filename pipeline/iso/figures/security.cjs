// Security: a lock drawn with the mark. The shackle is an arch, the body is the notched module, and the orange quarter
// disc closes the corner: nothing leaves the machine.
const { fitHero, rr, quarter, band, notched } = require('../flat.cjs');

module.exports = function security(id = 'iso-security') {
  return fitHero(id, [176, 96, 288, 360], (F) => {
    const bx = 176, by = 232, bw = 288, bh = 224;
    F.fill(band(320, by - 16, 72, 120, 180, 360), 'soft');      // shackle, one slot above the body
    F.fill(notched(bx, by, bw, bh, 32, 112, 'se'), 'solid');
    F.fill(quarter(bx + bw, by + bh, 96, 'nw'), 'accent');
    F.fine((g) => {
      g.fill(rr(bx + 56, by + 56, 48, 48, 24), 'faint');       // keyhole
      g.fill(rr(bx + 72, by + 96, 16, 56, 8), 'faint');
    });
  });
};
