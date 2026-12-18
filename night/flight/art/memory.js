// Zavier's recorder. Keep both exposures registered down to the scratches.
var drawSend = (() => {
  let frame, p;
  // The sail first takes up slack, runs through the light and pulls taut.
  // Leave time for the eye to find the print after the moving edge has gone.
  const sail = [
    [0, 143], [1.02, 143], [1.38, 147], [1.82, 171], [2.38, 247],
    [3.12, 383], [3.77, 484], [4.41, 565], [4.95, 611], [5.36, 624],
    [5.56, 625], [5.91, 620], [6.28, 618], [6.87, 619]
  ];
  const rake = [
    [0, .59], [1.25, .59], [2.5, .622], [4.1, .72], [5.75, .758],
    [6.18, .751], [6.92, .74]
  ];
  const lamp = [
    [0, 0], [.31, 0], [.34, .81], [.42, .8], [.45, .09], [.52, .03],
    [.56, 1], [.73, .96], [.77, .16], [.92, 0], [1.14, 0], [1.2, 1],
    [1.34, .96], [1.41, .72], [1.49, .85], [1.75, .82]
  ];
  function pose(keys, t) {
    for (let i = 1; i < keys.length; i++) {
      const [b, finish] = keys[i];
      if (t <= b) {
        const [a, start] = keys[i-1];
        return start + (finish-start) * Math.max(0, (t-a)/(b-a));
      }
    }
    return keys[keys.length-1][1];
  }

  return function drawSend(c, t, art) {
    if (!frame) {
      frame = document.createElement('canvas');
      frame.width = 960;
      frame.height = 540;
      p = frame.getContext('2d');
    }
    p.drawImage(art['memory-sun'], 0, 0);
    // Project the hem and its narrow shadow onto the metal.
    const edge = pose(sail,t);
    const slope = pose(rake,t), dx = 461 / (1 + slope*slope);
    const x = edge - 444;
    const beam = p.createLinearGradient(x, 0, x + dx, -dx * slope);
    for (const [at, a] of [
      [0,0], [.072,.04], [.087,.45], [.105,.21], [.119,.12],
      [.15,.63], [.19,.78], [.24,.87], [.49,1], [.84,1],
      [.905,.95], [.942,.77], [.963,.19], [.984,.04], [1,0]
    ]) beam.addColorStop(at, 'rgba(0,0,0,' + a + ')');
    p.globalCompositeOperation = 'destination-in';
    p.fillStyle = beam;
    p.fillRect(0, 0, 960, 540);
    p.globalCompositeOperation = 'destination-over';
    p.drawImage(art['memory-shade'], 0, 0);
    p.globalCompositeOperation = 'lighter';
    p.globalAlpha = pose(lamp, t);
    p.drawImage(art['memory-lamp'], 156, 220);
    p.globalAlpha = 1;
    p.globalCompositeOperation = 'source-over';
    c.save();
    c.imageSmoothingEnabled = false;
    c.drawImage(frame, 0, 0, 1920, 1080);
    c.restore();
  };
})();
