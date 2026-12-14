// Hero of the third-party plugin audits page: the drawing of its evidence thumbnail (thumb-audits.cjs), at the size of the safe area.
const { thumbAsHero } = require('../flat.cjs');
const { draw, box } = require('./thumb-audits.cjs');

module.exports = function evidenceAudits(id = 'iso-evidence-audits') {
  return thumbAsHero(id, draw, box);
};
