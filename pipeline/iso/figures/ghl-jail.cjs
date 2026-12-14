// ghl-jail: a sandbox. The process (orange) sits inside a thick wall; what it tries to reach stops short of the wall.
const { hero, rr } = require('../flat.cjs');

module.exports = function ghlJail(id = 'iso-ghl-jail') {
  return hero(id, (F) => {
    F.fill(rr(112, 56, 416, 368, 40), 'solid');               // the wall
    F.fill(rr(144, 88, 352, 304, 24), 'faint');               // the inside
    F.fill(rr(256, 176, 128, 128, 24), 'accent');             // the process
    F.fill(rr(192, 232, 40, 16, 8), 'ink');                    // reaching out, and stopped
    F.fill(rr(408, 232, 40, 16, 8), 'ink');
    F.fill(rr(312, 120, 16, 40, 8), 'ink');
    F.fill(rr(312, 320, 16, 40, 8), 'ink');
  });
};
