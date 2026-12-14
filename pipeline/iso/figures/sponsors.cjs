// Sponsors: a heart (orange) resting on the row of modules it keeps going: the free tools and the reports.
const { hero, rr, disc } = require('../flat.cjs');

module.exports = function sponsors(id = 'iso-sponsors') {
  return hero(id, (F) => {
    // heart: a square turned 45 degrees and two discs on its upper edges
    const cx = 320, cy = 220, s = 160, half = s / 2, k = Math.SQRT1_2 * half;
    F.fill(rr(cx - half, cy - half, s, s, 0), 'accent', ` transform="rotate(45 ${cx} ${cy})"`);
    F.fill(disc(cx - k, cy - k, half), 'accent');
    F.fill(disc(cx + k, cy - k, half), 'accent');
    // the work it supports: four modules, one slot apart, on the floor of the safe area
    const tiles = ['solid', 'soft', 'solid', 'soft'];
    tiles.forEach((p, i) => F.fill(rr(64 + i * 132, 368, 116, 64, 20), p));
  });
};
