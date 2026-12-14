// Plugin updates: the plugin on the old platform version (light) carried over (the orange arc) to the new one.
const { hero, rr, band, poly } = require('../flat.cjs');

module.exports = function updates(id = 'iso-updates') {
  return hero(id, (F) => {
    F.fill(rr(64, 224, 192, 192, 32), 'soft');                // before
    F.fill(rr(384, 224, 192, 192, 32), 'solid');              // after
    F.fill(band(320, 176, 96, 128, 180, 360), 'accent');      // carried over
    F.fill(poly([400, 176], [464, 176], [432, 208]), 'accent');
    for (const [x, p] of [[64, 'faint'], [384, 'soft']]) {
      F.fill(rr(x + 32, 264, 96, 16, 8), p);
      F.fill(rr(x + 32, 296, 128, 16, 8), p);
      F.fill(rr(x + 32, 328, 72, 16, 8), p);
    }
  });
};
