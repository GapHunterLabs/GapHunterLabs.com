// Hero of the JetBrains Platform tickets page: the drawing of its evidence thumbnail (thumb-tickets.cjs), at the size of the safe area.
const { thumbAsHero } = require('../flat.cjs');
const { draw, box } = require('./thumb-tickets.cjs');

module.exports = function evidenceTickets(id = 'iso-evidence-tickets') {
  return thumbAsHero(id, draw, box);
};
