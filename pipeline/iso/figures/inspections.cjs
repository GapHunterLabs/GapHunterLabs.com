// Custom plugins and inspections: a lens over the code, and the line it flags (orange).
const { hero, rr, ring } = require('../flat.cjs');

module.exports = function inspections(id = 'iso-inspections') {
  return hero(id, (F) => {
    const rows = [[88, 272], [128, 208], [168, 304], [208, 240], [248, 288], [288, 176], [328, 256], [368, 200]];
    for (const [y, w] of rows) F.fill(rr(64, y, w, 16, 8), 'faint');
    F.fill(rr(288, 208, 128, 16, 8), 'accent');               // the flagged line, inside the lens
    F.fill(ring(352, 216, 80, 112), 'solid');                 // the lens
    F.stroke('M444 308L540 404', 'solid', 40);                // the handle
  });
};
