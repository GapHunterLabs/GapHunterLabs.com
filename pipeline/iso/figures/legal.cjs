// Privacy, terms and EULA: a document with its sections, sealed with the quarter disc of the mark in the notched corner.
const { hero, rr, quarter, notched } = require('../flat.cjs');

module.exports = function legal(id = 'iso-legal') {
  return hero(id, (F) => {
    F.fill(notched(176, 48, 288, 384, 32, 96, 'se'), 'soft');
    F.fill(quarter(464, 432, 80, 'nw'), 'accent');
    F.fill(rr(208, 84, 160, 24, 12), 'solid');
    const rows = [[132, 'faint', 224], [156, 'faint', 192], [196, 'solid', 112], [228, 'faint', 224], [252, 'faint', 176],
                  [292, 'solid', 96], [324, 'faint', 160], [348, 'faint', 112]];
    F.fine((g) => {
      for (const [y, p, w] of rows) g.fill(rr(208, y, w, p === 'solid' ? 16 : 12, 6), p);
    });
  });
};
