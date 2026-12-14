// Evidence thumbnail, platform tickets: a ticket and its stub, one slot apart; the stub is the orange piece.
// draw() is shared with the hero of the tickets page (evidence-tickets.cjs).
const { Figure, rr } = require('../flat.cjs');

function draw(F) {
  F.fill(rr(16, 64, 160, 128, 24), 'solid');
  F.fill(rr(192, 64, 48, 128, 24), 'accent');
  for (const [i, w] of [[0, 96], [1, 112], [2, 64]]) F.fill(rr(40, 92 + i * 28, w, 14, 7), 'faint');
}

module.exports = function thumbTickets(id = 'iso-thumb-tickets') {
  const F = new Figure({ id, w: 256, h: 256 });
  draw(F);
  return F.svg();
};
module.exports.draw = draw;
module.exports.box = [16, 64, 224, 128];   // what the pieces cover
