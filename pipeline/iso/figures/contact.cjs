// Contact: a conversation. Your message (graphite) and my answer (orange), each with a quarter disc of the mark as its
// tail.
const { hero, rr, quarter } = require('../flat.cjs');

module.exports = function contact(id = 'iso-contact') {
  return hero(id, (F) => {
    F.fill(rr(64, 64, 320, 160, 32), 'solid');
    F.fill(quarter(112, 224, 48, 'se'), 'solid');
    F.fill(rr(256, 256, 320, 128, 32), 'accent');
    F.fill(quarter(528, 384, 48, 'sw'), 'accent');
    for (const [i, w] of [[0, 224], [1, 192], [2, 128]]) F.fill(rr(96, 100 + i * 32, w, 16, 8), 'faint');
    for (const [i, w] of [[0, 208], [1, 144]]) F.fill(rr(288, 292 + i * 32, w, 16, 8), 'faint');
  });
};
