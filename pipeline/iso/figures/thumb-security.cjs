// Evidence thumbnail, open-source security reports: the lock of the security page, reduced to three pieces.
const { Figure, quarter, band, notched } = require('../flat.cjs');

module.exports = function thumbSecurity(id = 'iso-thumb-security') {
  const F = new Figure({ id, w: 256, h: 256 });
  F.fill(band(128, 104, 32, 64, 180, 360), 'soft');
  F.fill(notched(48, 120, 160, 120, 24, 64, 'se'), 'solid');
  F.fill(quarter(208, 240, 48, 'nw'), 'accent');
  return F.svg();
};
