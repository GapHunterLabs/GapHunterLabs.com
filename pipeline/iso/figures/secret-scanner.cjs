// secret-scanner-cli: a key crossed by the scan line (orange). The key is cut where the line passes: it is caught
// before it goes further.
const { hero, rr, ring } = require('../flat.cjs');

module.exports = function secretScanner(id = 'iso-secret-scanner') {
  return hero(id, (F) => {
    F.fill(ring(152, 240, 32, 80), 'solid');                  // the bow
    F.fill(rr(248, 224, 88, 32, 16), 'solid');                // the shaft, before the line
    F.fill(rr(392, 224, 152, 32, 16), 'solid');               // and after it
    F.fill(rr(464, 240, 24, 64, 8), 'solid');                 // the bit
    F.fill(rr(512, 240, 24, 48, 8), 'solid');
    F.fill(rr(352, 96, 24, 288, 12), 'accent');               // the scan line
  });
};
