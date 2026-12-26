// Browser version of the braille_figures Python package. Graphs and text come out identical (see tests).
// Pictures follow the same steps, but browsers resize images in their own way. That moves a few dots in the
// outline, line art and solid styles, and changes the dot pattern in the shaded style.
(function (root) {
  const DOT = 2.5,
    CELL = 6,
    LINE = 10;
  const ASCII = " A1B'K2L@CIF/MSP\"E3H9O6R^DJG>NTQ,*5<-U8V.%[$+X!&;:4\\0Z7(_?W]#Y)=";
  const range = (n, f) => Array.from({ length: n }, (_, i) => f(i));
  const page = (cells = 40, lines = 25) => ({
    cells,
    lines,
    rows: lines * 3,
    cols: cells * 2,
    x: range(cells * 2, (c) => (c >> 1) * CELL + (c % 2) * DOT),
    y: range(lines * 3, (r) => Math.floor(r / 3) * LINE + (r % 3) * DOT),
  });
  const grid = (p) => range(p.rows, () => new Uint8Array(p.cols));
  const nearest = (a, v) => {
    const gap = a.map((x) => Math.abs(x - v)),
      min = Math.min(...gap);
    return gap.findIndex((g) => g <= min + 1e-9);
  };

  const cellsOf = (dots) =>
    range(dots.length / 3, (r) =>
      range(dots[0].length / 2, (c) => {
        let v = 0;
        for (let k = 0; k < 6; k++) if (dots[r * 3 + (k % 3)][c * 2 + (k > 2 ? 1 : 0)]) v |= 1 << k;
        return v;
      }),
    );
  const dotsOf = (cells) =>
    range(cells.length * 3, (r) =>
      range(cells[0].length * 2, (c) => (cells[Math.floor(r / 3)][c >> 1] >> ((r % 3) + (c % 2) * 3)) & 1),
    );
  const toAscii = (cells) => cells.map((row) => row.map((v) => ASCII[v]).join(""));
  const toUnicode = (cells) => cells.map((row) => row.map((v) => String.fromCharCode(0x2800 + v)).join(""));
  const toDat = (pages) =>
    pages
      .map(
        (p) =>
          toAscii(p)
            .map((l) => l + "\r\n")
            .join("") + "\f",
      )
      .join("");

  const cell = (...d) => d.reduce((s, x) => s | (1 << (x - 1)), 0);
  const LET = Object.fromEntries([..."abcdefghijklmnopqrstuvwxyz"].map((c) => [c, ASCII.indexOf(c.toUpperCase())]));
  const DIG = Object.fromEntries([..."1234567890"].map((c, i) => [c, "abcdefghij"[i]]));
  const NUM = cell(3, 4, 5, 6);
  const SYM = {
    " ": [0],
    "~": [0],
    ",": [cell(2)],
    ".": [cell(2, 5, 6)],
    ":": [cell(2, 5)],
    "-": [cell(3, 6)],
    "+": [cell(5), cell(2, 3, 5)],
    "−": [cell(5), cell(3, 6)],
    "=": [cell(5), cell(2, 3, 5, 6)],
    "(": [cell(5), cell(1, 2, 6)],
    ")": [cell(5), cell(3, 4, 5)],
    "²": [cell(3, 5), NUM, LET.b],
  };
  function textToCells(text) {
    const out = [];
    let num = false;
    for (const ch of text) {
      const low = ch.toLowerCase();
      if (DIG[ch]) {
        if (!num) out.push(NUM);
        out.push(LET[DIG[ch]]);
        num = true;
      } else if (ch === "." && num) out.push(cell(2, 5, 6));
      else if (low in LET) {
        if (num && low <= "j") out.push(cell(5, 6));
        if (ch !== low) out.push(cell(6));
        out.push(LET[low]);
        num = false;
      } else if (SYM[ch]) {
        out.push(...SYM[ch]);
        num = false;
      } else throw new Error(`no braille for ${ch}`);
    }
    return out;
  }
  // A centred title, a blank line, then each line of text. An equation is only broken if it is longer than a whole line.
  function textPages(text, p, title = "Graph description") {
    const head = textToCells(title),
      rows = [[...range(Math.floor((p.cells - head.length) / 2), () => 0), ...head], []];
    for (const paragraph of text.split("\n")) {
      let line = [];
      for (const word of words(paragraph, p.cells - 2)) {
        if (line.length && line.length + 1 + word.length > p.cells) {
          rows.push(line);
          line = [0, 0, ...word];
        } else line = line.length ? [...line, 0, ...word] : word;
      }
      rows.push(line);
    }
    const pages = [];
    for (let s = 0; s < rows.length; s += p.lines)
      pages.push(range(p.lines, (i) => range(p.cells, (k) => (rows[s + i] || [])[k] || 0)));
    return pages;
  }
  const words = (text, longest) =>
    text
      .replace(/ ([=+−]) /g, "~$1~")
      .split(/\s+/)
      .flatMap((w) => {
        const c = textToCells(w);
        return c.length <= longest ? [c] : w.split("~").map(textToCells);
      });

  function parse(text) {
    const low = text.toLowerCase();
    if (/sin|cos|tan|sqrt|log|ln|exp|abs|√/.test(low))
      throw new Error("Only straight lines and quadratics work, for example y = x^2 - 4.");
    if (low.includes("/")) throw new Error("Write fractions as decimals, for example y = 0.5x + 3.");
    if (/[(){}[\]]/.test(low.replace(/^\s*f\(x\)/, "")))
      throw new Error("Brackets aren't supported yet. Multiply them out first, for example y = x^2 - 4x + 4.");
    if (/[\dx²]\s+[\dx]/.test(low)) throw new Error(`I can't read "${text.trim()}". Put + or - between the parts.`);
    const s = low
      .replace(/²/g, "^2")
      .replace(/[−–]/g, "-")
      .replace(/[*\s]/g, "")
      .replace(/^(y|f\(x\))=/, "");
    if (!s) throw new Error("Type an equation, for example y = 2x + 1.");
    const c = { "x^2": 0, x: 0, n: 0 },
      re = /([+-]?)(\d*\.?\d*)(x\^2|x)?/y;
    let pos = 0;
    while (pos < s.length) {
      re.lastIndex = pos;
      const m = re.exec(s);
      if (!m[0] || (!m[2] && !m[3]) || m[2] === "." || (pos && !m[1]))
        throw new Error(`I can't read "${text.trim()}". Try y = 2x + 1 or y = x^2 - 4.`);
      const size = m[2] ? +m[2] : 1;
      if (size && !(size >= 0.001 && size <= 1000)) throw new Error("Use numbers from 0.001 to 1000.");
      c[m[3] || "n"] += m[1] === "-" ? -size : size;
      pos = re.lastIndex;
    }
    return [c["x^2"], c.x, c.n].map((v) => (round(v, 4) ? Math.sign(v) * round(v, 4) : 0));
  }
  const NAMES = "PQRSTUVW"; // A would be a single dot in braille, easy to mistake for part of a curve
  const ZERO = 5e-9; // typed numbers have at most 4 decimals, so a discriminant that isn't zero is at least 1e-8
  const round = (v, places) => Math.floor(Math.abs(v) * 10 ** places + 0.5 + 1e-9) / 10 ** places;
  // Small numbers keep more decimals, so 0.001 never turns into 0.
  const n = (v, places = Math.abs(v) >= 0.1 ? 2 : 4) => {
    const size = round(v, places);
    return (v < 0 && size ? "−" : "") + size.toFixed(places).replace(/\.?0+$/, "");
  };
  const about = (...v) =>
    v.some((x) => Math.abs(Math.abs(x) - round(x, Math.abs(x) >= 0.1 ? 2 : 4)) > 1e-7) ? "about " : "";
  function describe(eq, limit = 10) {
    if (!isVisible(eq, limit)) return describe(eq, Infinity) + " All of it is off this graph.";
    const [a, b, c] = eq,
      off = (...v) => (Math.max(...v.map(Math.abs)) > limit ? " (off this graph)" : ""),
      at = (v, places) => about(v) + n(v, places) + off(v);
    if (a) {
      const vx = -b / (2 * a),
        vy = c - (b * b) / (4 * a),
        D = b * b - 4 * a * c;
      let t = `Curve opens ${a > 0 ? "up" : "down"}. Turning point at ${about(vx, vy)}x = ${n(vx)}, y = ${n(vy)}${off(vx, vy)}. `;
      if (D > ZERO) {
        const r = [(-b - Math.sqrt(D)) / (2 * a), (-b + Math.sqrt(D)) / (2 * a)].sort((p, q) => p - q);
        t += `Crosses the x axis at ${at(r[0])} and ${at(r[1])}. `;
      } else t += D >= -ZERO ? `Touches the x axis at ${at(vx)}. ` : "Never crosses the x axis. ";
      return t + `Crosses the y axis at ${at(c, 4)}.`;
    }
    if (b)
      return `Straight line going ${b > 0 ? "up" : "down"}, slope ${n(b, 4)}. Crosses the x axis at ${at(-c / b)}. Crosses the y axis at ${at(c, 4)}.`;
    return c ? `Flat line at y = ${n(c, 4)}.` : "Flat line along the x axis.";
  }
  function equationText(eq) {
    const parts = [];
    eq.forEach((v, i) => {
      const power = ["x²", "x", ""][i];
      if (!v && (power || eq.some(Boolean))) return;
      const size = n(Math.abs(v), 4),
        sign = parts.length ? (v < 0 ? " − " : " + ") : v < 0 ? "−" : "";
      parts.push(sign + (size === "1" && power ? "" : size) + power);
    });
    return "y = " + parts.join("");
  }
  function isVisible([a, b, c], limit = 10) {
    if (limit === Infinity) return true;
    const xs = [-limit, limit];
    if (a && Math.abs(b / (2 * a)) <= limit) xs.push(-b / (2 * a));
    const ys = xs.map((x) => a * x * x + b * x + c);
    return Math.min(...ys) <= limit && Math.max(...ys) >= -limit;
  }
  function describeMeeting(first, second, limit = 10) {
    const [a, b, c] = first.map((v, i) => v - second[i]),
      D = b * b - 4 * a * c;
    let xs = [];
    if (Math.abs(a) < 1e-9 && Math.abs(b) < 1e-9)
      return Math.abs(c) < 1e-9 ? "Both equations give the same graph." : "The graphs never meet.";
    if (Math.abs(a) < 1e-9) xs = [-c / b];
    else if (D > ZERO) xs = [(-b - Math.sqrt(D)) / (2 * a), (-b + Math.sqrt(D)) / (2 * a)].sort((p, q) => p - q);
    else if (D >= -ZERO) xs = [-b / (2 * a)];
    const points = xs.map((x) => {
      const y = first[0] * x * x + first[1] * x + first[2];
      return (
        `at ${about(x, y)}x = ${n(x)}, y = ${n(y)}` +
        (Math.max(Math.abs(x), Math.abs(y)) > limit ? " (off this graph)" : "")
      );
    });
    return points.length ? `The graphs meet ${points.join(" and ")}.` : "The graphs never meet.";
  }
  const describePage = (eqs, limit = 10) =>
    [
      ...eqs.flatMap((e, i) => [(eqs.length > 1 ? NAMES[i] + ": " : "") + equationText(e), describe(e, limit)]),
      ...(eqs.length === 2 ? [describeMeeting(...eqs, limit)] : []),
      `Axes run from ${n(-limit)} to ${limit}, one tick every 2. The axes are dotted lines, with a 10 at the ends marked x and y. The graphs are solid lines.`,
    ].join("\n");
  function graph(eqs, p, limit = 10) {
    const ox = p.x[p.cols - 1] / 2,
      oy = p.y[p.rows - 1] / 2,
      k = Math.min(ox, oy) / limit,
      r0 = nearest(p.y, oy),
      c0 = nearest(p.x, ox);
    const X = p.x.map((v) => (v - p.x[c0]) / k),
      Y = p.y.map((v) => (p.y[r0] - v) / k),
      d = grid(p),
      curves = [],
      ok = (v) => Math.abs(v) <= limit + 1e-9;
    X.forEach((x, j) => ok(x) && j % 2 === c0 % 2 && (d[r0][j] = 1));
    Y.forEach((y, i) => ok(y) && i % 3 !== 1 && (d[i][c0] = 1));
    d[r0][c0] = 1;
    for (let u = -limit + (limit % 2); u <= limit; u += 2)
      if (u) {
        const j = nearest(X, u),
          i = nearest(Y, u);
        for (const o of [-1, 0, 1]) {
          d[Math.min(p.rows - 1, Math.max(0, r0 + o))][j] = 1;
          d[i][Math.min(p.cols - 1, Math.max(0, c0 + o))] = 1;
        }
      }
    for (const [a, b, c] of eqs) {
      const curve = grid(p);
      curves.push(curve);
      const slope = (x) => 2 * a * x + b;
      X.forEach((x, j) => {
        const y = a * x * x + b * x + c;
        if (ok(x) && Math.abs(slope(x)) <= 1 && Math.abs(y) <= limit) curve[nearest(Y, y)][j] = 1;
      });
      Y.forEach((y, i) => {
        if (!ok(y)) return;
        const q = c - y,
          D = b * b - 4 * a * q;
        const xs = !a
          ? b
            ? [-q / b]
            : []
          : D < 0
            ? []
            : [(-b - Math.sqrt(D)) / (2 * a), (-b + Math.sqrt(D)) / (2 * a)];
        xs.forEach((x) => {
          if (Math.abs(slope(x)) > 1 && Math.abs(x) <= limit) curve[i][nearest(X, x)] = 1;
        });
      });
    }
    for (const c of curves) add(d, c);
    addLabels(d, curves, r0, c0, nearest(Y, limit), nearest(X, limit), String(limit), p);
    return d;
  }
  const add = (d, more, row = 0, col = 0) =>
    more.forEach((r, i) =>
      r.forEach((v, j) => {
        if (v) d[row + i][col + j] = 1;
      }),
    );
  // x, y and the scale at the positive ends of the axes, and P, Q, ... beside the curves if there is more than one.
  function addLabels(d, curves, r0, c0, topRow, rightCol, number, p) {
    const busy = grid(p);
    for (const c of curves) add(busy, c); // the axes may be close to a label, curves may not
    const line = Math.floor(r0 / 3),
      col = c0 >> 1,
      top = Math.floor(topRow / 3),
      end = rightCol >> 1,
      size = textToCells(number).length;
    const list = (a, b, f) => a.flatMap((i) => b.map((s) => f(i, s)));
    label(
      d,
      busy,
      "y",
      list([0, 1, 2], [2, -2, 3, -3], (i, s) => [top + i, col + s]),
    );
    label(
      d,
      busy,
      number,
      list([0, 1, 2], [-1 - size, 2, -2 - size, 3], (i, s) => [top + i, col + s]),
    );
    label(
      d,
      busy,
      "x",
      list([0, 1, 2], [-1, 1], (i, s) => [line + s, end - i]),
    );
    label(
      d,
      busy,
      number,
      list([0, 1, 2, 3], [1, -1], (i, s) => [line + s, end - size + 1 - i]),
    );
    if (curves.length > 1)
      curves.forEach((curve, k) => {
        const at = [],
          far = ([i, j]) => Math.max(Math.abs(i - r0), Math.abs(j - c0)),
          others = grid(p);
        curve.forEach((row, i) =>
          row.forEach((v, j) => {
            if (v) at.push([i, j]);
          }),
        );
        at.sort((a, b) => far(b) - far(a) || b[1] - a[1] || a[0] - b[0]);
        for (const c of curves) if (c !== curve) add(others, c);
        const spots = list(
          at,
          [
            [0, 2],
            [0, -3],
            [-1, 1],
            [1, 1],
            [-1, -2],
            [1, -2],
          ],
          ([i, j], [down, across]) => [Math.floor(i / 3) + down, (j >> 1) + across],
        );
        label(
          d,
          d.map((row) => row.slice()),
          NAMES[k],
          spots,
          others,
        );
      });
  }
  // Write a label in the first spot with a clear cell on each side, and add it to the dots that later labels avoid.
  function label(d, busy, text, spots, others) {
    const cells = textToCells(text),
      n = cells.length,
      lines = d.length / 3,
      width = d[0].length / 2;
    const near = (g, i, j, up, side) =>
      g
        .slice(Math.max(0, i - up) * 3, (i + up + 1) * 3)
        .some((row) => row.slice(Math.max(0, j - side) * 2, (j + n + side) * 2).some(Boolean));
    for (const strict of [true, false])
      for (const [i, j] of spots) {
        if (i < 0 || i >= lines || j < 0 || j + n > width) continue;
        if (
          others
            ? near(busy, i, j, 0, 1) || (strict && near(others, i, j, 1, 3))
            : strict
              ? near(busy, i, j, 1, 1)
              : near(busy, i, j, 0, 0)
        )
          continue;
        add(d, dotsOf([cells]), i * 3, j * 2);
        add(busy, dotsOf([cells]), i * 3, j * 2);
        return;
      }
  }

  // ---------- pictures ----------
  const PX = 4,
    CROSSING = 1.2 * PX; // how much line must cross a dot's patch of paper to raise it, so clipped corners don't
  const edges = (c) => [c[0] - 1.25, ...c.slice(1).map((v, i) => (v + c[i]) / 2), c[c.length - 1] + 1.25];
  function sheetSize(p) {
    const x = edges(p.x),
      y = edges(p.y);
    return {
      w: Math.floor((x[p.cols] - x[0]) * PX),
      h: Math.floor((y[p.rows] - y[0]) * PX),
      cols: x.map((v) => Math.round((v - x[0]) * PX)),
      rows: y.map((v) => Math.round((v - y[0]) * PX)),
    };
  }
  function blocks(a, S, how) {
    return range(S.rows.length - 1, (r) =>
      range(S.cols.length - 1, (c) => {
        let sum = 0,
          cnt = 0;
        for (let y = S.rows[r]; y < Math.min(S.h, S.rows[r + 1]); y++)
          for (let x = S.cols[c]; x < Math.min(S.w, S.cols[c + 1]); x++) {
            const v = a[y * S.w + x];
            sum += v;
            cnt++;
          }
        return how === "sum" ? sum : cnt ? sum / cnt : 0;
      }),
    );
  }
  function blur(a, w, h, sigma) {
    const R = Math.ceil(sigma * 3),
      K = range(2 * R + 1, (i) => Math.exp(-((i - R) ** 2) / (2 * sigma * sigma))),
      s = K.reduce((p, q) => p + q),
      out = new Float32Array(a.length),
      t = new Float32Array(a.length);
    const cl = (v, m) => (v < 0 ? 0 : v >= m ? m - 1 : v);
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++) {
        let v = 0;
        for (let i = -R; i <= R; i++) v += K[i + R] * a[y * w + cl(x + i, w)];
        t[y * w + x] = v / s;
      }
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++) {
        let v = 0;
        for (let i = -R; i <= R; i++) v += K[i + R] * t[cl(y + i, h) * w + x];
        out[y * w + x] = v / s;
      }
    return out;
  }
  function otsu(a) {
    const H = new Float64Array(256);
    a.forEach((v) => H[Math.round(v)]++);
    let sum = 0;
    H.forEach((c, i) => (sum += c * i));
    let w0 = 0,
      s0 = 0,
      best = -1,
      at = 127;
    for (let i = 0; i < 256; i++) {
      w0 += H[i];
      if (!w0) continue;
      const w1 = a.length - w0;
      if (!w1) break;
      s0 += i * H[i];
      const v = w0 * w1 * (s0 / w0 - (sum - s0) / w1) ** 2;
      if (v > best) {
        best = v;
        at = i;
      }
    }
    return at;
  }
  function canny(a, w, h, low, high) {
    const mag = new Float32Array(w * h),
      dir = new Uint8Array(w * h),
      out = new Uint8Array(w * h),
      stack = [];
    for (let y = 1; y < h - 1; y++)
      for (let x = 1; x < w - 1; x++) {
        const i = y * w + x,
          g = (o) => a[i + o];
        const gx = g(1 - w) + 2 * g(1) + g(1 + w) - g(-1 - w) - 2 * g(-1) - g(-1 + w),
          gy = g(w - 1) + 2 * g(w) + g(w + 1) - g(-w - 1) - 2 * g(-w) - g(-w + 1);
        mag[i] = Math.abs(gx) + Math.abs(gy);
        dir[i] = Math.round(((Math.atan2(gy, gx) + Math.PI) / Math.PI) * 4) % 4;
      }
    const step = [1, w + 1, w, w - 1];
    for (let y = 1; y < h - 1; y++)
      for (let x = 1; x < w - 1; x++) {
        const i = y * w + x,
          m = mag[i],
          s = step[dir[i]];
        if (m > low && m > mag[i - s] && m >= mag[i + s]) {
          out[i] = 1;
          if (m > high) {
            out[i] = 2;
            stack.push(i);
          }
        }
      }
    while (stack.length) {
      const i = stack.pop();
      for (const o of [-w - 1, -w, -w + 1, -1, 1, w - 1, w, w + 1])
        if (out[i + o] === 1) {
          out[i + o] = 2;
          stack.push(i + o);
        }
    }
    return out.map((v) => (v === 2 ? 1 : 0));
  }
  // Zhang-Suen thinning: wear every stroke down to a line one pixel wide. Only pixels near a change are checked.
  function thin(mask, w, h) {
    const W = w + 2,
      f = new Uint8Array(W * (h + 2)),
      checked = new Uint8Array(f.length),
      queued = new Uint32Array(f.length),
      around = [-W, 1 - W, 1, W + 1, W, W - 1, -1, -W - 1];
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) f[(y + 1) * W + x + 1] = mask[y * w + x] ? 1 : 0;
    let active = [];
    f.forEach((v, i) => {
      if (v && around.some((o) => !f[i + o])) active.push(i);
    });
    for (let pass = 1; active.length; pass++) {
      const gone = [],
        next = [];
      for (const i of active) {
        const p = around.map((o) => f[i + o]),
          count = p.reduce((a, b) => a + b, 0),
          [n, , e, , s, , west] = p;
        let steps = 0;
        for (let k = 0; k < 8; k++) if (!p[k] && p[(k + 1) % 8]) steps++;
        const side = pass % 2 ? !(n && e && s) && !(e && s && west) : !(n && e && west) && !(n && s && west);
        if (count >= 2 && count <= 6 && steps === 1 && side) gone.push(i);
        else if (++checked[i] < 2) {
          next.push(i);
          queued[i] = pass;
        }
      }
      for (const i of gone) f[i] = 0;
      for (const i of gone)
        for (const o of around)
          if (f[i + o]) {
            checked[i + o] = 0;
            if (queued[i + o] !== pass) {
              next.push(i + o);
              queued[i + o] = pass;
            }
          }
      active = next;
    }
    const out = new Uint8Array(w * h);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) out[y * w + x] = f[(y + 1) * W + x + 1];
    return out;
  }
  // sheet: grayscale pixels (0-255) laid out at sheetSize(page), picture centred on white
  function picture(sheet, p, style = "outline", detail = 0.5) {
    const S = sheetSize(p),
      d = grid(p);
    if (style === "shaded") {
      const a = blocks(sheet, S, "mean");
      for (let r = 0; r < p.rows; r++)
        for (let c = 0; c < p.cols; c++) {
          const on = a[r][c] < 128,
            e = a[r][c] - (on ? 0 : 255);
          d[r][c] = on ? 1 : 0;
          for (const [dr, dc, f] of [
            [0, 1, 7],
            [1, -1, 3],
            [1, 0, 5],
            [1, 1, 1],
          ])
            if (a[r + dr] && a[r + dr][c + dc] !== undefined) a[r + dr][c + dc] += (e * f) / 16;
        }
      return d;
    }
    const smooth = blur(sheet, S.w, S.h, PX * 0.6),
      raise = (m, need) =>
        m.forEach((row, r) =>
          row.forEach((v, c) => {
            if (v >= need) d[r][c] = 1;
          }),
        );
    if (style === "outline") {
      const high = 30 + (1 - detail) * 170;
      raise(blocks(canny(smooth, S.w, S.h, high * 0.4, high), S, "sum"), CROSSING);
      return d;
    }
    const t = otsu(smooth),
      dark = Uint8Array.from(smooth, (v) => (v <= t ? 1 : 0));
    raise(blocks(thin(dark, S.w, S.h), S, "sum"), CROSSING);
    if (style === "solid") raise(blocks(dark, S, "mean"), 0.5); // the thinned lines above stop thin strokes from vanishing
    return d;
  }

  const api = {
    page,
    cellsOf,
    dotsOf,
    toAscii,
    toUnicode,
    toDat,
    textToCells,
    textPages,
    parse,
    describe,
    describePage,
    equationText,
    isVisible,
    graph,
    sheetSize,
    picture,
    ASCII,
  };
  if (typeof module !== "undefined") module.exports = api;
  else root.Braille = api;
})(this);
