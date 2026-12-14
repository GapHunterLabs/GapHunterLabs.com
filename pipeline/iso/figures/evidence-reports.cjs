// Hero of the open-source security reports page: the drawing of its evidence thumbnail (thumb-security.cjs), at the size of the safe area.
const { thumbAsHero } = require('../flat.cjs');
const { draw, box } = require('./thumb-security.cjs');

module.exports = function evidenceReports(id = 'iso-evidence-reports') {
  return thumbAsHero(id, draw, box);
};
