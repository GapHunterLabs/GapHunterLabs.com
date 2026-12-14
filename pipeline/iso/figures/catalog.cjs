// Catalog: an IDE window with its modules, one empty slot, and the plugin (orange) on its way into that slot.
const { hero, rr } = require('../flat.cjs');

module.exports = function catalog(id = 'iso-catalog') {
  return hero(id, (F) => {
    F.fill(rr(64, 64, 320, 368, 24), 'soft');                // the window
    for (const x of [88, 112, 136]) F.fill(rr(x, 88, 14, 14, 7), 'faint');
    F.fill(rr(88, 136, 128, 128, 20), 'solid');               // the modules already in it
    F.fill(rr(232, 136, 128, 128, 20), 'faint');
    F.fill(rr(88, 280, 128, 128, 20), 'faint');
    F.stroke('M252 280H340A20 20 0 0 1 360 300V388A20 20 0 0 1 340 408H252A20 20 0 0 1 232 388V300A20 20 0 0 1 252 280Z',
             'ink', 3, 8);                                    // the empty slot
    F.stroke('M420 324L400 344L420 364', 'ink', 6);           // in it goes
    F.fill(rr(432, 280, 128, 128, 20), 'accent');             // the plugin
    F.fine((g) => {
      for (const [i, w] of [[0, 72], [1, 88], [2, 56]]) g.fill(rr(108, 168 + i * 24, w, 12, 6), 'soft');
    });
  });
};
