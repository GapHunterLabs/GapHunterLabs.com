// Plugin performance audit: a gauge in three bands; the needle points at the slow zone (orange).
const { hero, rr, band, disc } = require('../flat.cjs');

module.exports = function performance(id = 'iso-performance') {
  return hero(id, (F) => {
    const cx = 320, cy = 392;
    F.fill(band(cx, cy, 168, 248, 180, 236), 'soft');
    F.fill(band(cx, cy, 168, 248, 242, 298), 'soft');
    F.fill(band(cx, cy, 168, 248, 304, 360), 'accent');
    F.fill(rr(cx - 10, cy - 152, 20, 152, 10), 'solid', ` transform="rotate(45 ${cx} ${cy})"`);   // the needle
    F.fill(disc(cx, cy, 36), 'solid');
  });
};
