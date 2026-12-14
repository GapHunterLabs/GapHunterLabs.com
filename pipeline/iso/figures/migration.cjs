// Spring Boot 4 migration: the stack of an application moved, layer by layer, from the old version to the new one.
const { hero, rr, poly } = require('../flat.cjs');

module.exports = function migration(id = 'iso-migration') {
  return hero(id, (F) => {
    for (let i = 0; i < 3; i++) {
      const y = 140 + i * 72;
      F.fill(rr(64, y, 176, 56, 20), 'soft');                       // before
      F.fill(rr(400, y, 176, 56, 20), i === 0 ? 'accent' : 'solid'); // after
    }
    F.fill(rr(272, 232, 72, 16, 8), 'ink');                          // the move
    F.fill(poly([344, 216], [376, 240], [344, 264]), 'ink');
  });
};
