// Services: engineering (a gear, with the orange hub) and what it delivers: a written report.
const { hero, rr, ring, disc } = require('../flat.cjs');

module.exports = function services(id = 'iso-services') {
  return hero(id, (F) => {
    const cx = 216, cy = 240;
    for (let k = 0; k < 8; k++) {                              // eight teeth, from radius 96 to 144
      F.fill(rr(cx - 22, cy - 144, 44, 56, 10), 'solid', ` transform="rotate(${k * 45} ${cx} ${cy})"`);
    }
    F.fill(ring(cx, cy, 48, 112), 'solid');
    F.fill(disc(cx, cy, 32), 'accent');                        // the hub, one slot inside the ring
    F.fill(rr(384, 96, 192, 288, 24), 'soft');                 // the report
    F.fill(rr(408, 128, 112, 20, 10), 'solid');
    F.fine((g) => {
      for (const [i, w] of [[0, 144], [1, 128], [2, 144], [3, 96], [5, 136], [6, 112]]) {
        g.fill(rr(408, 176 + i * 28, w, 12, 6), 'faint');
      }
    });
  });
};
