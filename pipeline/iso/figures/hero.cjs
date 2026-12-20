// Home hero: a layered inspection module. The machined block is the client's code base, the three glass plates are
// inspection layers (syntax tree, dependency graph, running threads) and orange marks only the defect. The drawing is
// generated outside this repo from a shared isometric primitive library and committed as hero.source.svg.
const fs = require('fs');
const path = require('path');

module.exports = function homeHero(id = 'iso-hero') {
  const svg = fs.readFileSync(path.join(__dirname, 'hero.source.svg'), 'utf8').trim();
  return svg.split('iso-hero-').join(`${id}-`);
};
