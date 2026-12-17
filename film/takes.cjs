// Programs typed during the walkthrough. Only the starting drafts ship in the game.
const start = [
  `function clean(readings) {
  let total = 0
  for (const n of readings) total += n
  return Math.round(total / readings.length)
}`,
  `function align(base, shot) {
  return base[0] - shot[0]
}`,
  `function track(frames) {
  const first = frames[0][0]
  return [first, 0]
}`,
  `function steer(start, wind, gates) {
  return wind.map(() => 0)
}`,
  `function shutter(samples) {
  const clear = samples.filter(
    ([t, x]) => Math.abs(x) <= 2
  )
  if (!clear.length) return [0, 0]
  return [clear[0][0], clear.at(-1)[0]]
}`,
  `function fly(start, goal, sky, budget) {
  let lane = start
  return sky.map(column => {
    let best = -1
    let next = lane
    for (let i = 0; i < 3; i++) {
      if (Math.abs(i - lane) > 1) continue
      if (column[i]?.[1] > best) {
        best = column[i][1]
        next = i
      }
    }
    return lane = next
  })
}`,
  `function unpack(first, packets) {
  return packets
    .sort((a, b) => a.id - b.id)
    .flatMap(p => p.bytes)
}`,
  `function repair(data, checks) {
  for (const [ids, xor] of checks) {
    const gaps = ids.filter(i => data[i] == null)
    if (gaps.length === 1) {
      data[gaps[0]] = ids.reduce(
        (x, i) => x ^ data[i], xor
      )
    }
  }
  return data
}`,
  `function route(links) {
  const paths = []
  const visited = new Set()
  function visit(at, time, path) {
    if (visited.has(at) || paths.length === 2) return
    if (at) visited.add(at)
    if (at === 0) {
      paths.push(path)
      return
    }
    for (const [a,b,lo,hi,d] of links) {
      if (a !== at || path.includes(b)) continue
      if (time > hi) continue
      visit(b, Math.max(lo,time)+d, [...path,b])
    }
  }
  visit(7, 0, [7])
  return paths.slice(0, 2)
}`,
];
const end = [
  `function clean(readings) {
  readings.sort((a, b) => a - b)
  let best = []
  let left = 0
  for (let i = 0; i < readings.length; i++) {
    while (readings[i] - readings[left] > 2)
      left++
    if (i - left + 1 > best.length)
      best = readings.slice(left, i + 1)
  }
  const sum = best.reduce((a, b) => a + b)
  return Math.round(sum / best.length)
}`,
  `function align(base, shot) {
  const votes = new Map()
  for (const a of base) {
    for (const b of shot) {
      const dx = a - b
      votes.set(dx, (votes.get(dx) || 0) + 1)
    }
  }
  return [...votes].sort(
    (a, b) => b[1] - a[1]
  )[0][0]
}`,
  `function track(frames) {
  const sky = frames.map(f => new Set(f))
  for (let i = 0; i < 2; i++) {
    for (let j = i + 1; j < 3; j++) {
      for (const a of sky[i]) {
        for (const b of sky[j]) {
          const step = (b - a) / (j - i)
          if (!step || step % 1) continue
          const x = a - step * i
          let misses = 0
          for (let k = 0; k < sky.length; k++) {
            if (!sky[k].has(x + k * step))
              misses++
            if (misses > 1) break
          }
          if (misses < 2) return [x, step]
        }
      }
    }
  }
}`,
  `function steer(start, wind, gates) {
  let paths = new Map([[start, []]])
  for (const [i, gust] of wind.entries()) {
    const next = new Map()
    for (const [lane, path] of paths) {
      for (const move of [-1, 0, 1]) {
        const h = lane + move
        if (h < 0 || h > 2) continue
        const end = h + gust[h]
        if (end < 0 || end > 2) continue
        if (gates[i] != null && gates[i] !== end)
          continue
        next.set(end, [...path, move])
      }
    }
    paths = next
  }
  return paths.values().next().value
}`,
  `function shutter(samples) {
  let best = [0, 0], start = null
  for (let i = 1; i < samples.length; i++) {
    const [t, x] = samples[i-1]
    const [u, y] = samples[i]
    if (Math.min(x, y) > 2 || Math.max(x, y) < -2) {
      start = null
      continue
    }
    const cross = z => t + (z-x)*(u-t)/(y-x)
    if (start == null)
      start = Math.abs(x) <= 2 ? t :
        cross(2 * Math.sign(x))
    const end = Math.abs(y) <= 2 ? u :
      cross(2 * Math.sign(y))
    if (end-start > best[1]-best[0]+1e-9)
      best = [start, end]
    if (end < u) start = null
  }
  return best
}`,
  `function fly(start, goal, sky, budget) {
  const memo = new Map()
  function best(i, h, left, moved) {
    if (i === sky.length)
      return h === goal ? [0, []] : null
    const key = [i, h, left, moved].join()
    if (memo.has(key)) return memo.get(key)
    let win = null
    for (const n of [h-1, h, h+1]) {
      const cell = sky[i][n], turn = n !== h
      if (!cell || (moved && turn)) continue
      const [cost, points] = cell
      const fuel = left - cost - Number(turn)
      if (fuel < 0) continue
      const tail = best(i+1, n, fuel, turn)
      if (!tail) continue
      const score = points + tail[0]
      if (!win || score > win[0])
        win = [score, [n, ...tail[1]]]
    }
    memo.set(key, win)
    return win
  }
  return best(0, start, budget, false)[1]
}`,
  `function unpack(first, packets) {
  const strips = new Map()
  for (const {id, bytes, sum} of packets) {
    const total = bytes.reduce((a, b) => a+b, 0)
    if (total % 256 !== sum) continue
    const index = (id - first + 256) % 256
    strips.set(index, bytes)
  }
  return Array.from(
    {length: strips.size},
    (_, i) => strips.get(i)
  ).flat()
}`,
  `function repair(data, checks) {
  const basis = new Map()
  for (const [ids, xor] of checks) {
    let mask = 0n, value = xor
    for (const i of ids) {
      if (data[i] == null) mask ^= 1n << BigInt(i)
      else value ^= data[i]
    }
    while (mask) {
      const bit = mask & -mask
      if (!basis.has(bit)) {
        basis.set(bit, [mask, value])
        break
      }
      const [row, b] = basis.get(bit)
      mask ^= row
      value ^= b
    }
  }
  for (let i = data.length-1; i >= 0; i--) {
    if (data[i] != null) continue
    const [row, b] = basis.get(1n << BigInt(i))
    data[i] = b
    for (let j = i+1; j < data.length; j++)
      if (row >> BigInt(j) & 1n) data[i] ^= data[j]
  }
  return data
}`,
  `function route(links) {
  const queue = [[0, [7]]]
  const seen = new Map()
  for (const [time, path] of queue) {
    const at = path.at(-1)
    if (!seen.has(at)) seen.set(at, [])
    const here = seen.get(at)
    const used = v => path.includes(v)
    if (here.some(([t, p]) =>
      t <= time && p.every(used))) continue
    here.push([time, path])
    if (!at) continue
    for (const [a,b,lo,hi,d] of links) {
      if (a !== at || used(b) || time > hi)
        continue
      const eta = Math.max(time, lo) + d
      queue.push([eta, [...path, b]])
    }
  }
  const paths = seen.get(0)
  paths.sort(([a], [b]) => a - b)
  const earlier = []
  for (const [, a] of paths) {
    const used = new Set(a.slice(1, -1))
    for (const b of earlier) {
      if (b.some(v => used.has(v))) continue
      return [a, b]
    }
    earlier.push(a)
  }
}`,
];
const greedy = end[8]
  .replace('  const earlier = []\n', '')
  .replace('b of earlier', '[, b] of paths')
  .replace('    earlier.push(a)\n', '');
module.exports = { start, end, greedy };
