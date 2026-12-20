// Figures drawn outside this repo from a shared isometric primitive library: the drawing is committed as
// figures/<name>.source.svg and this only gives it the id prefix the build asks for.
const fs = require('fs');
const path = require('path');

module.exports = (name) => function figure(id = `iso-${name}`) {
  const svg = fs.readFileSync(path.join(__dirname, 'figures', `${name}.source.svg`), 'utf8').trim();
  return svg.split(`iso-${name}-`).join(`${id}-`);
};
