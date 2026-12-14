// Dependency and CI/CD security: a dependency tree; one package three levels down is the vulnerable one (orange).
const { hero, rr } = require('../flat.cjs');

module.exports = function dependencies(id = 'iso-dependencies') {
  return hero(id, (F) => {
    F.stroke('M320 128V160H192V192M320 160H448V192M192 256V288H112V320M192 288H250V320M448 256V288H390V320M448 288H528V320',
             'ink', 4);
    F.fill(rr(256, 64, 128, 64, 20), 'solid');                // the project
    F.fill(rr(128, 192, 128, 64, 20), 'soft');                // its dependencies
    F.fill(rr(384, 192, 128, 64, 20), 'soft');
    const leaves = [[64, 'faint'], [202, 'faint'], [342, 'accent'], [480, 'faint']];   // and theirs
    for (const [x, p] of leaves) F.fill(rr(x, 320, 96, 64, 20), p);
  });
};
