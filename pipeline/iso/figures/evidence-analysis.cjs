// Hero of the plugin case studies page: the drawing of its evidence thumbnail (thumb-analysis.cjs), at the size of the safe area.
const { thumbAsHero } = require('../flat.cjs');
const { draw, box } = require('./thumb-analysis.cjs');

module.exports = function evidenceAnalysis(id = 'iso-evidence-analysis') {
  return thumbAsHero(id, draw, box);
};
