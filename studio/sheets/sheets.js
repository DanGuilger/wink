// One full printed sheet per skin, drawn on a canvas inside the browser.
//
// The left edge becomes the tail, the right edge the head and the middle line
// the spine. The lower half is the side that faces the camera, so designs that
// need to be read on both wings are drawn once on each half.

const W = 2048;
const H = 1438;

const SANS = '"Schibsted Grotesk"';
const SERIF = "Newsreader";
const HAND = '"Homemade Apple"';
const MUSIC = '"Noto Music"';

/** Deterministic random numbers, so a sheet always comes out the same. */
function dice(seed) {
  return () => {
    seed = (Math.imul(seed ^ (seed >>> 15), 2246822519) + 0x9e3779b9) | 0;
    return ((seed ^ (seed >>> 13)) >>> 0) / 4294967296;
  };
}

function blankSheet(color) {
  const canvas = document.createElement("canvas");
  canvas.width = W;
  canvas.height = H;
  const g = canvas.getContext("2d");
  g.fillStyle = color;
  g.fillRect(0, 0, W, H);
  return g;
}

function line(g, points) {
  g.beginPath();
  for (const [x, y] of points) g.lineTo(x, y);
  g.stroke();
}

function polygon(g, points, { fill, stroke, width = 1 }) {
  g.beginPath();
  for (const [x, y] of points) g.lineTo(x, y);
  g.closePath();
  if (fill) {
    g.fillStyle = fill;
    g.fill();
  }
  if (stroke) {
    g.strokeStyle = stroke;
    g.lineWidth = width;
    g.stroke();
  }
}

function disc(g, x, y, radius, color) {
  g.fillStyle = color;
  g.beginPath();
  g.arc(x, y, radius, 0, 2 * Math.PI);
  g.fill();
}

function ring(g, x, y, radius) {
  g.beginPath();
  g.arc(x, y, radius, 0, 2 * Math.PI);
  g.stroke();
}

function blend(from, to, amount) {
  const rgb = (hex) => [1, 3, 5].map((i) => Number.parseInt(hex.slice(i, i + 2), 16));
  const end = rgb(to);
  return `rgb(${rgb(from).map((v, i) => Math.round(v + (end[i] - v) * amount))})`;
}

/** Loose fibers that keep a pale sheet from looking like plain fill. */
function paperFibers(g, random, color, count) {
  g.save();
  g.strokeStyle = color;
  for (let i = 0; i < count; i++) {
    g.globalAlpha = 0.35 * random();
    g.lineWidth = 0.6 + random();
    const x = random() * W;
    const y = random() * H;
    const angle = random() * 6.3;
    const length = 8 + random() * 34;
    g.beginPath();
    g.moveTo(x, y);
    g.quadraticCurveTo(
      x + Math.cos(angle) * length,
      y + Math.sin(angle) * length,
      x + Math.cos(angle + 0.6) * length * 1.7,
      y + Math.sin(angle + 0.6) * length * 1.7,
    );
    g.stroke();
  }
  g.restore();
}

// The pigeon's outline in a 90 x 68 box, and the folds inside it.
const PIGEON = [
  [0, 58],
  [26, 46],
  [46, 30],
  [56, 12],
  [66, 5],
  [76, 8],
  [80, 15],
  [90, 20],
  [80, 24],
  [78, 36],
  [80, 48],
  [68, 62],
  [50, 68],
  [30, 66],
];
const PIGEON_FOLDS = [
  [1, 12],
  [2, 12],
  [2, 10],
  [3, 9],
  [1, 10],
  [4, 8],
  [3, 8],
  [2, 9],
];

function pigeonAt(x, y, scale, scaleY = scale) {
  return PIGEON.map(([px, py]) => [x + px * scale, y + py * scaleY]);
}

// ------------------------------------------------------------------- newsprint

const STORY = (
  "The bird left before dawn and crossed the city while it slept. It stopped where the news was, " +
  "kept what mattered and dropped the rest. By seven it was home again, with a short letter and " +
  "no noise. Nobody else read it. Nobody else knew it had been written. "
).split(/(?<= )/);

function newsprint() {
  const ink = "#1A1E26";
  const g = blankSheet("#F1ECE1");
  let word = 0;

  const rule = (x, y, width, height) => {
    g.fillStyle = ink;
    g.fillRect(x, y, width, height);
  };
  const headline = (text, x, baseline, size) => {
    g.fillStyle = ink;
    g.font = `700 ${size}px ${SERIF}`;
    g.fillText(text, x, baseline);
  };
  const column = (x, top, bottom, width) => {
    g.font = `400 25px ${SERIF}`;
    g.fillStyle = "#3A3F49";
    for (let y = top; y < bottom; y += 31) {
      let text = "";
      while (g.measureText(text + STORY[word % STORY.length]).width < width) {
        text += STORY[word++ % STORY.length];
      }
      g.fillText(text, x, y);
    }
  };
  const columns = (top, bottom) => {
    for (let i = 0; i < 4; i++) column(43 + i * 350, top, bottom, 318);
  };

  g.textAlign = "center";
  headline("The Daily Wink", 734, 205, 190);
  rule(43, 267, 1381, 6);
  g.font = `italic 400 33px ${SERIF}`;
  g.fillText("Delivered by hand. Read by one person.", 734, 313);
  rule(43, 331, 1381, 3);
  g.textAlign = "left";
  headline("Pigeon comes back", 43, 448, 138);
  headline("with only what matters", 43, 572, 118);
  columns(645, 1000);
  rule(43, 1014, 1381, 3);
  headline("City slept through it", 43, 1106, 92);
  columns(1160, 1410);

  // The right side stays quiet: it becomes the neck and the head.
  rule(1460, 43, 3, 1352);
  headline("Weather", 1496, 100, 64);
  g.font = `italic 400 35px ${SERIF}`;
  g.fillText("Clear, good for flying", 1496, 150);
  column(1496, 205, 650, 240);
  column(1496, 885, 1400, 240);
  return g;
}

// --------------------------------------------------------------------- airmail

function airmail() {
  const red = "#CC2A20";
  const blue = "#1F3C9A";
  const cream = "#F4EAD5";
  const border = 74;
  const g = blankSheet(cream);
  paperFibers(g, dice(5), "#B9A27C", 900);

  g.save();
  g.beginPath();
  g.rect(0, 0, W, H);
  g.rect(border, border, W - 2 * border, H - 2 * border);
  g.clip("evenodd");
  for (let i = -16; i < 40; i++) {
    const x = i * 88;
    const lean = H * 0.45;
    const stripe = [
      [x, 0],
      [x + 52, 0],
      [x + 52 - lean, H],
      [x - lean, H],
    ];
    polygon(g, stripe, { fill: i % 2 ? red : blue });
  }
  g.restore();

  g.strokeStyle = "#CDB892";
  g.lineWidth = 5;
  line(g, [
    [border, border],
    [W * 0.46, H * 0.5],
    [W - border, border],
  ]);

  for (const [top, labelDrop] of [
    [H / 2, 0],
    [0, 10],
  ]) {
    g.save();
    g.translate(0, top);
    airmailLabel(g, 130, 130 + labelDrop, blue, cream);
    airmailAddress(g);
    airmailStamp(g, 1390, 130, red, "WINK");
    airmailStamp(g, 1640, 130, blue, "POST");
    airmailPostmark(g);
    g.restore();
  }
  return g;
}

function airmailLabel(g, x, y, color, paper) {
  g.fillStyle = color;
  g.fillRect(x, y, 400, 128);
  g.fillStyle = paper;
  g.font = `700 50px ${SANS}`;
  g.fillText("AIR MAIL", x + 28, y + 60);
  g.font = `italic 400 40px ${SERIF}`;
  g.fillText("by pigeon", x + 28, y + 106);
}

function airmailAddress(g) {
  g.fillStyle = "#22305E";
  g.font = `58px ${HAND}`;
  g.strokeStyle = "#C9B48E";
  g.lineWidth = 3;
  ["To the reader", "Third window,", "the one still lit"].forEach((text, i) => {
    const y = 250 + i * 118;
    g.fillText(text, 620, y);
    line(g, [
      [610, y + 22],
      [1250, y + 22],
    ]);
  });
}

function airmailStamp(g, x, y, color, word) {
  const [width, height] = [210, 258];
  g.fillStyle = "#FFFBF0";
  g.fillRect(x, y, width, height);
  for (let i = 0; i <= 10; i++) {
    for (const edge of [y, y + height]) disc(g, x + i * 21, edge, 6.5, "#F4EAD5");
  }
  for (let i = 0; i <= 12; i++) {
    for (const edge of [x, x + width]) disc(g, edge, y + i * 21.5, 6.5, "#F4EAD5");
  }
  g.fillStyle = color;
  g.fillRect(x + 22, y + 22, 166, 214);
  polygon(g, pigeonAt(x + 32, y + 62, 1.5), { fill: "#FFFBF0" });
  g.font = `700 34px ${SANS}`;
  g.fillText(word, x + 34, y + 222);
}

function airmailPostmark(g) {
  g.save();
  g.globalAlpha = 0.78;
  g.strokeStyle = "#2B2B38";
  g.fillStyle = "#2B2B38";
  g.lineWidth = 6;
  g.translate(1400, 370);
  g.rotate(-0.2);
  ring(g, 0, 0, 112);
  ring(g, 0, 0, 78);
  g.textAlign = "center";
  g.font = `700 34px ${SANS}`;
  g.fillText("07:00", 0, 2);
  g.font = `500 24px ${SANS}`;
  g.fillText("HOME", 0, 34);
  for (let i = 0; i < 5; i++) {
    const wave = [];
    for (let x = 118; x < 440; x += 8) wave.push([x, -56 + i * 28 + Math.sin(x / 22) * 9]);
    line(g, wave);
  }
  g.restore();
}

// --------------------------------------------------------------------- plumage

function plumage() {
  const g = blankSheet("#6C7585");
  const random = dice(9);
  const tones = [
    [0, "#59616F"],
    [0.12, "#8B93A1"],
    [0.34, "#BCC2CC"],
    [0.6, "#A9B0BC"],
    [0.74, "#59637A"],
    [1, "#3C4557"],
  ];
  const toneAt = (u) => {
    const i = tones.findIndex(([end], k) => k > 0 && u <= end);
    const [start, from] = tones[i - 1];
    const [end, to] = tones[i];
    const uneven = (random() - 0.5) * 0.22;
    return blend(from, to, Math.min(1, Math.max(0, (u - start) / (end - start) + uneven)));
  };

  const half = 46;
  for (let row = 0, x = -60; x < W + 160; row++, x += 58) {
    for (let y = -half * 2 + (row % 2) * half; y < H + half * 2; y += half * 2) {
      feather(g, x, y, half, toneAt(Math.min(1, Math.max(0, x / W))));
    }
  }
  return g;
}

/** A single feather, its round tip pointing to the tail. */
function feather(g, x, y, half, color) {
  g.beginPath();
  g.moveTo(x + 130, y - half);
  g.lineTo(x + 20, y - half);
  g.quadraticCurveTo(x - 46, y - half * 0.72, x - 52, y);
  g.quadraticCurveTo(x - 46, y + half * 0.72, x + 20, y + half);
  g.lineTo(x + 130, y + half);
  g.closePath();
  g.fillStyle = color;
  g.fill();
  g.strokeStyle = "rgba(20,25,38,.42)";
  g.lineWidth = 4;
  g.stroke();

  g.save();
  g.clip();
  g.strokeStyle = "rgba(255,255,255,.22)";
  g.lineWidth = 2;
  for (let barb = -6; barb <= 6; barb++) {
    line(g, [
      [x + 60, y + barb * 2],
      [x - 50, y + barb * 8.5],
    ]);
  }
  g.strokeStyle = "rgba(20,25,38,.35)";
  g.lineWidth = 3;
  line(g, [
    [x + 60, y],
    [x - 48, y],
  ]);
  g.restore();
}

// --------------------------------------------------------------------- lacquer

function lacquer() {
  const g = blankSheet("#0C0E15");
  const radius = 84;
  const gold = g.createLinearGradient(0, 0, W, H);
  ["#8A6523", "#E8C66B", "#B98A35", "#F3DC94", "#8A6523"].forEach((color, i) => {
    gold.addColorStop(i / 4, color);
  });
  for (let row = 0, y = 0; y < H + radius * 3; row++, y += radius / 2) {
    for (let x = (row % 2) * radius - radius; x < W + radius; x += radius * 2) {
      g.beginPath();
      g.arc(x, y, radius, Math.PI, 0);
      g.closePath();
      g.fillStyle = row % 3 === 0 ? "#151A28" : "#0C0E15";
      g.fill();
      g.strokeStyle = gold;
      for (const [scale, width] of [
        [1, 5],
        [0.72, 3],
        [0.46, 3],
        [0.2, 3],
      ]) {
        g.lineWidth = width;
        g.beginPath();
        g.arc(x, y, radius * scale, Math.PI, 0);
        g.stroke();
      }
    }
  }
  return g;
}

// ------------------------------------------------------------------------- map

function map() {
  const street = "#FBF6EA";
  const g = blankSheet(street);
  cityBlocks(g, dice(21), street);

  const riverAt = (x) => H * 0.3 + Math.sin(x / 250) * 120 + Math.sin(x / 90) * 18 + x * 0.2;
  const river = [];
  for (let x = -50; x <= W + 50; x += 20) river.push([x, riverAt(x)]);
  for (const [color, width] of [
    [street, 150],
    ["#8FBFCB", 122],
    ["#A9D0D9", 60],
  ]) {
    g.strokeStyle = color;
    g.lineWidth = width;
    line(g, river);
  }
  g.save();
  g.font = `italic 400 52px ${SERIF}`;
  g.fillStyle = "#2F6C7B";
  g.translate(880, 520);
  g.rotate(0.1);
  g.fillText("River", 0, 0);
  g.restore();

  g.font = `500 34px ${SANS}`;
  for (const [name, x, y] of [
    ["North roofs", 260, 170],
    ["Old post office", 1160, 250],
    ["Station", 520, 900],
    ["Market", 980, 1160],
    ["Clock tower", 1380, 1010],
    ["Home", 250, 1290],
  ]) {
    g.fillStyle = "rgba(251,246,234,.92)";
    g.fillRect(x - 12, y - 34, g.measureText(name).width + 24, 48);
    g.fillStyle = "#5A4A38";
    g.fillText(name, x, y);
  }

  flight(g, H * 0.84, 60);
  flight(g, H * 0.2, -60);
  return g;
}

function cityBlocks(g, random, street) {
  const cell = 104;
  const gap = 11;
  const warp = ([x, y]) => [
    x + 46 * Math.sin(y / 260 + x / 700) + 22 * Math.sin(y / 95),
    y + 40 * Math.sin(x / 310) + 18 * Math.sin(x / 120 + 1),
  ];
  const halfway = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
  for (let i = -1; i < W / cell + 1; i++) {
    for (let j = -1; j < H / cell + 1; j++) {
      const left = i * cell + gap + (i % 4 === 0 ? 10 : 0);
      const top = j * cell + gap + (j % 4 === 0 ? 10 : 0);
      const [right, bottom] = [(i + 1) * cell, (j + 1) * cell];
      const block = [
        [left, top],
        [right, top],
        [right, bottom],
        [left, bottom],
      ].map(warp);
      const kind = random();
      const park = kind > 0.9;
      polygon(g, block, { fill: park ? "#B9CFA0" : kind > 0.5 ? "#E9DDC6" : "#E2D3B8" });
      if (!park && random() > 0.45) {
        const [a, b, c, d] = random() > 0.5 ? [0, 1, 3, 2] : [1, 2, 0, 3];
        g.strokeStyle = street;
        g.lineWidth = 7;
        line(g, [halfway(block[a], block[b]), halfway(block[c], block[d])]);
      }
    }
  }
}

function flight(g, y, homeOffset) {
  const color = "#E8491B";
  const [home, stop] = [
    [210, y + homeOffset],
    [1330, y - 90],
  ];
  g.strokeStyle = color;
  g.lineWidth = 12;
  g.setLineDash([30, 20]);
  g.beginPath();
  g.moveTo(...home);
  g.bezierCurveTo(600, y - 190, 900, y + 160, ...stop);
  g.stroke();
  g.setLineDash([]);
  for (const [x, at] of [home, stop]) {
    disc(g, x, at, 26, color);
    disc(g, x, at, 11, "#FBF6EA");
  }
}

// ------------------------------------------------------------------- blueprint

function blueprint() {
  const chalk = (alpha) => `rgba(232,241,255,${alpha})`;
  const g = blankSheet("#1D4E9E");
  const glow = g.createRadialGradient(W / 2, H / 2, 200, W / 2, H / 2, 1300);
  glow.addColorStop(0, "rgba(70,130,215,.45)");
  glow.addColorStop(1, "rgba(10,30,80,.45)");
  g.fillStyle = glow;
  g.fillRect(0, 0, W, H);

  for (let i = 0; i * 32 < W; i++) {
    const strong = i % 4 === 0;
    g.strokeStyle = chalk(strong ? 0.34 : 0.13);
    g.lineWidth = strong ? 3 : 2;
    const at = i * 32;
    line(g, [
      [at, 0],
      [at, H],
    ]);
    if (at < H) {
      line(g, [
        [0, at],
        [W, at],
      ]);
    }
  }
  for (const top of [800, 100]) blueprintDrawing(g, 150, top, chalk);
  return g;
}

function blueprintDrawing(g, x, y, chalk) {
  const white = "#F2F7FF";
  const scale = 7.4;
  const at = (px, py) => [x + px * scale, y + py * scale];
  const outline = pigeonAt(x, y, scale);
  polygon(g, outline, { fill: "rgba(255,255,255,.07)", stroke: white, width: 7 });
  g.strokeStyle = chalk(0.75);
  g.lineWidth = 3;
  for (const [a, b] of PIGEON_FOLDS) line(g, [outline[a], outline[b]]);
  g.strokeStyle = chalk(0.6);
  g.setLineDash([16, 12]);
  ring(g, ...at(70, 15), 100);
  ring(g, ...at(58, 48), 190);
  g.setLineDash([]);

  const [left, right, level] = [x, x + 90 * scale, y + 560];
  g.strokeStyle = chalk(0.9);
  g.lineWidth = 4;
  line(g, [
    [left, level],
    [right, level],
  ]);
  for (const end of [left, right]) {
    line(g, [
      [end, level - 18],
      [end, level + 18],
    ]);
  }
  g.fillStyle = white;
  g.font = `500 32px ${SANS}`;
  g.textAlign = "center";
  g.fillText("33 cm", (left + right) / 2, level - 16);
  g.textAlign = "left";

  g.font = `700 52px ${SANS}`;
  g.fillText("PIGEON, MODEL W", 930, y + 110);
  g.font = `500 34px ${SANS}`;
  const notes = [
    "Folded from one sheet",
    "Range: home",
    "Payload: what matters",
    "Noise: none",
  ];
  for (const [i, note] of notes.entries()) g.fillText(note, 930, y + 176 + i * 54);
  for (let i = 0; i < 4; i++) {
    const [left, top] = [950 + i * 130, y + 420];
    const fold = [
      [left, top + 90],
      [left + 100, top + 90 - i * 18],
      [left + 50 + i * 12, top - i * 8],
    ];
    polygon(g, fold, { stroke: white, width: 4 });
  }
}

// ------------------------------------------------------------------ star chart

function starChart() {
  const gold = "#F0CF85";
  const g = blankSheet("#101B45");
  const random = dice(77);
  const night = g.createLinearGradient(0, H, W, 0);
  night.addColorStop(0, "#0C1538");
  night.addColorStop(0.5, "#1B2A66");
  night.addColorStop(1, "#0C1538");
  g.fillStyle = night;
  g.fillRect(0, 0, W, H);

  g.save();
  g.translate(W * 0.46, H * 0.5);
  g.strokeStyle = "rgba(240,207,133,.5)";
  g.lineWidth = 3;
  for (let i = 1; i < 9; i++) ring(g, 0, 0, i * 150);
  for (let i = 0; i < 24; i++) {
    const [x, y] = [Math.cos((i * Math.PI) / 12), Math.sin((i * Math.PI) / 12)];
    line(g, [
      [x * 150, y * 150],
      [x * 1400, y * 1400],
    ]);
  }
  g.restore();

  for (let i = 0; i < 900; i++) {
    const size = random() ** 5 * 7 + 1.3;
    g.globalAlpha = 0.5 + random() * 0.5;
    const color = random() > 0.8 ? gold : "#EAF0FF";
    disc(g, random() * W, random() * H, size, color);
  }
  g.globalAlpha = 1;

  const simplified = (_, i) => i !== 5 && i !== 7;
  for (const top of [800, 90]) {
    const dove = pigeonAt(170, top, 6.2, 6.6).filter(simplified);
    constellation(g, [...dove, dove[0]], "Columba", 210, top + 120, gold);
  }
  for (const down of [0, 700]) {
    const lower = ([x, y]) => [x, y + down];
    const letter = [
      [900, 160],
      [1030, 260],
      [1180, 210],
      [1290, 340],
      [1220, 470],
    ].map(lower);
    const home = [
      [1480, 180],
      [1600, 320],
      [1760, 250],
      [1850, 420],
    ].map(lower);
    constellation(g, letter, "The Letter", 930, 420 + down, gold);
    constellation(g, home, "Home", 1600, 470 + down, gold);
  }
  return g;
}

function constellation(g, points, name, x, y, color) {
  g.strokeStyle = color;
  g.lineWidth = 5;
  line(g, points);
  points.forEach(([sx, sy], i) => {
    const size = i % 3 ? 20 : 32;
    const star = Array.from({ length: 8 }, (_, k) => {
      const reach = k % 2 ? size * 0.32 : size;
      const angle = (k * Math.PI) / 4 - Math.PI / 2;
      return [sx + Math.cos(angle) * reach, sy + Math.sin(angle) * reach];
    });
    polygon(g, star, { fill: "#FFE9B8" });
  });
  g.fillStyle = color;
  g.font = `italic 400 46px ${SERIF}`;
  g.fillText(name, x, y);
}

// ----------------------------------------------------------------- sheet music

const STAFF_GAP = 19;

function sheetMusic() {
  const ink = "#1E1B22";
  const g = blankSheet("#F6EEDC");
  const random = dice(14);
  paperFibers(g, random, "#C4AE86", 700);
  for (let row = 0; row < 8; row++) {
    const top = 80 + row * 172;
    const bass = row % 2 === 1;
    g.strokeStyle = ink;
    g.fillStyle = ink;
    g.lineWidth = 3.4;
    for (let i = 0; i < 5; i++) {
      line(g, [
        [56, top + i * STAFF_GAP],
        [W - 56, top + i * STAFF_GAP],
      ]);
    }
    for (let bar = 0; bar <= 6; bar++) {
      const x = 56 + (bar * (W - 112)) / 6;
      line(g, [
        [x, top],
        [x, top + 4 * STAFF_GAP],
      ]);
    }
    g.font = `88px ${MUSIC}`;
    g.fillText(bass ? "\u{1D122}" : "\u{1D11E}", 70, top + STAFF_GAP * (bass ? 3.4 : 3.5));
    melody(g, random, top, ink);

    const direction = { 0: "Lightly, as if nobody were listening", 4: "Home, and softly" }[row];
    if (direction) {
      g.font = `italic 400 40px ${SERIF}`;
      g.fillText(direction, 400, top - 24);
    }
  }
  return g;
}

function melody(g, random, top, ink) {
  let step = 4;
  let x = 220;
  while (x < W - 120) {
    const count = random() > 0.45 ? 4 : 2;
    const notes = [];
    for (let i = 0; i < count; i++) {
      step = Math.max(-1, Math.min(8, step + Math.round((random() - 0.5) * 5)));
      notes.push([x + i * 50, top + (4 - step / 2) * STAFF_GAP]);
    }
    beamedNotes(g, notes, top, ink);
    x += count * 50 + 34 + random() * 40;
  }
}

function beamedNotes(g, notes, top, ink) {
  const heights = notes.map(([, y]) => y);
  const middle = heights.reduce((sum, y) => sum + y, 0) / notes.length;
  const up = middle > top + 2 * STAFF_GAP;
  const beam = up ? Math.min(...heights) - 66 : Math.max(...heights) + 66;
  const slope = (heights.at(-1) - heights[0]) * 0.22;
  const side = up ? 12 : -12;
  g.lineWidth = 4;
  notes.forEach(([x, y], i) => {
    g.save();
    g.translate(x, y);
    g.rotate(-0.35);
    g.beginPath();
    g.ellipse(0, 0, 14, 10, 0, 0, 2 * Math.PI);
    g.fill();
    g.restore();
    line(g, [
      [x + side, y],
      [x + side, beam + slope * (i / (notes.length - 1) - 0.5)],
    ]);
  });
  const [first, last] = [notes[0][0] + side, notes.at(-1)[0] + side];
  for (let i = 0; i < (notes.length === 4 ? 2 : 1); i++) {
    const y = beam + (up ? 17 : -17) * i;
    const bar = [
      [first, y - slope / 2],
      [last, y + slope / 2],
      [last, y + slope / 2 + 10],
      [first, y - slope / 2 + 10],
    ];
    polygon(g, bar, { fill: ink });
  }
}

// ----------------------------------------------------------------------------

window.sheets = {
  newsprint,
  airmail,
  plumage,
  lacquer,
  map,
  blueprint,
  "star-chart": starChart,
  "sheet-music": sheetMusic,
};
