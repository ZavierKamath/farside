// Validate the player's actual flight or pair of paths, not just one known solution.
function flight([lane, goal, sky, budget], plan) {
  let moved = false,
    score = 0,
    used = 0;
  const path = [lane];
  if (!Array.isArray(plan)) return { path };
  for (let i = 0; i < sky.length; i++) {
    const n = plan[i],
      change = lane !== n;
    if (!Number.isInteger(n) || n < 0 || n > 2 || Math.abs(n - lane) > 1 || (change && moved)) break;
    const cell = sky[i][n];
    path.push(n);
    if (!cell) return { path, used, hit: true };
    used += cell[0] + Number(change);
    score += cell[1];
    if (used > budget) return { path, used, hit: true };
    moved = change;
    lane = n;
  }
  const complete = path.length === sky.length + 1 && plan.length === sky.length && lane === goal;
  return { path, score, used, complete };
}
function steerPath([lane, wind, gates], commands) {
  const path = [lane],
    turns = [];
  if (!Array.isArray(commands)) return { path, turns };
  for (let i = 0; i < wind.length; i++) {
    if (![-1, 0, 1].includes(commands[i])) break;
    const h = lane + commands[i];
    if (h < 0 || h > 2) break;
    lane = h + wind[i][h];
    if (lane < 0 || lane > 2) break;
    path.push(lane);
    turns.push(h);
    if (gates[i] != null && gates[i] !== lane) return { path, turns };
  }
  return { path, turns, complete: path.length === wind.length + 1 && commands.length === wind.length };
}
function arrivals(links, paths) {
  if (!Array.isArray(paths) || paths.length !== 2) return null;
  const sails = new Set(),
    times = [];
  for (const p of paths) {
    if (!Array.isArray(p) || p[0] !== 7 || p.at(-1) !== 0) return null;
    let t = 0;
    for (let j = 1; j < p.length; j++) {
      const id = p[j];
      if (id === 7 || sails.has(id) || (!id && j !== p.length - 1)) return null;
      if (id) sails.add(id);
      const link = links.find(([a, b]) => a === p[j - 1] && b === id);
      if (!link || t > link[3]) return null;
      t = Math.max(link[2], t) + link[4];
    }
    times.push(t);
  }
  return times;
}
function valid(i, { args, expected }, answer) {
  switch (i) {
    case 3:
      return !!steerPath(args, answer).complete;
    case 4:
      return (
        Array.isArray(answer) &&
        answer.length === 2 &&
        answer.every((n, k) => Number.isFinite(n) && Math.abs(n - expected[k]) <= 0.0001)
      );
    case 5: {
      const f = flight(args, answer);
      return !!f.complete && f.score === expected;
    }
    case 8: {
      const t = arrivals(args[0], answer);
      return !!t && Math.max(...t) === expected;
    }
    default:
      return JSON.stringify(answer) === JSON.stringify(expected);
  }
}
if (typeof module !== 'undefined') module.exports = { flight, steerPath, arrivals, valid };
