const $ = (id) => document.getElementById(id),
  B = Braille,
  page = B.page(40, 25);
let mode = "eq",
  style = "outline",
  source = null,
  broken = "",
  bySample = false,
  pages = null,
  shown = 0,
  name = "graph",
  timer;
const HINTS = {
  outline: "Traces the edges of each shape.",
  lines: "Keeps a drawn line as one line. Best for diagrams.",
  solid: "Fills the dark areas. Pale colours can disappear.",
  shaded: "Puts more dots where the picture is darker.",
};

const SAMPLES = {
  house(g) {
    g.fillStyle = "#777";
    g.fillRect(110, 190, 280, 200);
    g.fillStyle = "#333";
    g.beginPath();
    g.moveTo(70, 190);
    g.lineTo(250, 50);
    g.lineTo(430, 190);
    g.fill();
    g.fillStyle = "#fff";
    g.fillRect(150, 230, 70, 60);
    g.fillRect(280, 270, 70, 120);
  },
  fish(g) {
    g.fillStyle = "#555";
    g.beginPath();
    g.ellipse(220, 230, 160, 95, 0, 0, 7);
    g.fill();
    g.beginPath();
    g.moveTo(350, 230);
    g.lineTo(470, 130);
    g.lineTo(470, 330);
    g.fill();
    g.fillStyle = "#fff";
    g.beginPath();
    g.arc(130, 205, 18, 0, 7);
    g.fill();
  },
  bars(g) {
    g.fillStyle = "#444";
    [
      [65, 150],
      [165, 260],
      [265, 200],
      [365, 330],
    ].forEach(([x, h]) => g.fillRect(x, 400 - h, 70, h));
    g.fillRect(30, 400, 430, 8);
  },
  triangle(g) {
    g.lineWidth = 9;
    g.lineJoin = "round";
    g.strokeStyle = "#222";
    g.beginPath();
    g.moveTo(50, 380);
    g.lineTo(450, 380);
    g.lineTo(170, 70);
    g.closePath();
    g.moveTo(170, 70);
    g.lineTo(170, 380);
    g.moveTo(170, 345);
    g.lineTo(205, 345);
    g.lineTo(205, 380);
    g.stroke();
  },
};
const BEST = { house: "outline", fish: "outline", bars: "solid", triangle: "lines" };
function sample(key, label) {
  const c = document.createElement("canvas");
  c.width = 500;
  c.height = 450;
  const g = c.getContext("2d");
  g.fillStyle = "#fff";
  g.fillRect(0, 0, 500, 450);
  SAMPLES[key](g);
  setStyle(BEST[key]);
  bySample = true;
  use({ img: c, w: 500, h: 450, url: c.toDataURL(), label, file: key, sample: key });
}
function use(s) {
  source = s;
  broken = "";
  document.querySelectorAll("[data-s]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.s === s.sample));
  $("source").src = s.url;
  $("source").alt = `Your picture: ${s.label}`;
  $("source").hidden = false;
  render();
}

// A light picture on a clear background, like a white logo, would vanish on white paper, so it is turned dark.
function isLightOnClear(img) {
  const c = document.createElement("canvas");
  c.width = c.height = 64;
  const g = c.getContext("2d");
  g.drawImage(img, 0, 0, 64, 64);
  const px = g.getImageData(0, 0, 64, 64).data;
  let light = 0,
    seen = 0;
  for (let i = 0; i < px.length; i += 4) {
    const a = px[i + 3] / 255;
    seen += a;
    light += a * (0.299 * px[i] + 0.587 * px[i + 1] + 0.114 * px[i + 2]);
  }
  return seen < 0.99 * 4096 && light > 200 * seen;
}
let cached = null;
function sheetFrom(source) {
  if (cached && cached.source === source && cached.swap === $("invert").checked) return cached.out; // moving a slider doesn't change the picture
  const { img, w, h } = source;
  const S = B.sheetSize(page),
    c = document.createElement("canvas");
  c.width = S.w;
  c.height = S.h;
  const g = c.getContext("2d", { willReadFrequently: true }),
    k = Math.min(S.w / w, S.h / h);
  const light = isLightOnClear(img);
  g.fillStyle = light ? "#000" : "#fff";
  g.fillRect(0, 0, S.w, S.h);
  g.imageSmoothingQuality = "high";
  const box = [(S.w - w * k) / 2, (S.h - h * k) / 2, w * k, h * k];
  g.drawImage(img, ...box);
  const px = g.getImageData(0, 0, S.w, S.h).data,
    out = new Float32Array(S.w * S.h).fill(255),
    swap = $("invert").checked !== light;
  const x0 = Math.round(box[0]),
    y0 = Math.round(box[1]),
    x1 = Math.min(S.w, Math.round(box[0] + box[2])),
    y1 = Math.min(S.h, Math.round(box[1] + box[3]));
  for (let y = y0; y < y1; y++)
    for (let x = x0; x < x1; x++) {
      const i = y * S.w + x,
        v = 0.299 * px[i * 4] + 0.587 * px[i * 4 + 1] + 0.114 * px[i * 4 + 2];
      out[i] = swap ? 255 - v : v;
    }
  cached = { source, swap: $("invert").checked, out };
  return out;
}

// While someone is typing, the page fades at once but the message waits, so half-typed equations don't raise errors.
function fail(message, field, wait = 700) {
  pages = null;
  clearTimeout(timer);
  $("live").textContent = "";
  $("sheet").classList.add("off");
  $("facts").classList.add("off");
  $("paper").setAttribute("aria-label", "No braille page yet");
  for (const id of ["dat", "png", "copy"]) $(id).disabled = true;
  const tell = () => {
    if (field) $(field).after($("err"));
    else $("pic").append($("err"));
    $("err").textContent = message; // the message sits under the box it is about
    $("facts").textContent = "";
    if (field) {
      $(field).setAttribute("aria-invalid", "true");
      $(field).setAttribute("aria-describedby", "err");
    }
  };
  if (wait && $("err").textContent !== message) timer = setTimeout(tell, wait);
  else tell();
}
let opened = false;
function done(lines, label, axesLast) {
  $("err").textContent = "";
  $("sheet").classList.remove("off");
  $("facts").classList.remove("off");
  $("facts").replaceChildren(
    ...lines.map(([bold, text]) => {
      const p = document.createElement("p");
      if (bold) {
        const b = document.createElement("b");
        b.textContent = bold;
        p.append(b);
      }
      p.append(text);
      return p;
    }),
  );
  for (const id of ["dat", "png", "copy"]) $(id).disabled = false;
  const say = (all) => all.map(([bold, t]) => (bold ? bold + ". " : "") + t).join(" "),
    text = say(lines),
    news = say(axesLast ? lines.slice(0, -1) : lines);
  clearTimeout(timer);
  if (opened)
    timer = setTimeout(() => {
      $("live").textContent = news;
    }, 800); // wait until typing stops, and say nothing on opening
  opened = true;
  labels = [label, "Page 2, the same description in uncontracted braille. " + text];
  turn(pages[shown] ? shown : 0);
}
let labels = [];
function turn(to) {
  shown = to;
  $("pages").hidden = !pages || pages.length < 2;
  [0, 1].forEach((i) => $("p" + i).setAttribute("aria-pressed", i === to));
  $("paper").setAttribute("aria-label", labels[to]);
  repaint();
}
$("p0").onclick = () => pages && turn(0);
$("p1").onclick = () => pages && turn(1);

function render() {
  for (const id of ["e1", "e2"]) {
    $(id).removeAttribute("aria-invalid");
    $(id).removeAttribute("aria-describedby");
  }
  if (mode === "eq") {
    const eqs = [];
    for (const id of ["e1", "e2"]) {
      if (id === "e2" && !$(id).value.trim()) continue;
      try {
        eqs.push(B.parse($(id).value));
      } catch (e) {
        return fail(e.message, id);
      }
    }
    const text = B.describePage(eqs),
      lines = text.split("\n");
    name = "graph";
    pages = [B.cellsOf(B.graph(eqs, page)), ...B.textPages(text, page)];
    return done(
      [...eqs.map((_, i) => [lines[i * 2], lines[i * 2 + 1]]), ...lines.slice(eqs.length * 2).map((l) => ["", l])],
      "Braille graph of " + eqs.map(B.equationText).join(" and "),
      true,
    );
  }
  if (broken) return fail(broken, null, 0);
  if (!source) return sample("house", "House");
  const dots = B.picture(sheetFrom(source), page, style, +$("detail").value),
    count = dots.reduce((s, r) => s + r.reduce((a, b) => a + b, 0), 0);
  name = source.file;
  pages = [B.cellsOf(dots)];
  done(
    [
      [
        "",
        count
          ? `${source.label}, ${STYLE_NAMES[style]} style, ${count} dots.`
          : "This page is blank. Try another style, more detail, or swap light and dark.",
      ],
    ],
    count ? `${source.label} as braille dots, ${STYLE_NAMES[style]} style` : "Blank braille page",
  );
}
const STYLE_NAMES = { outline: "outline", lines: "line art", solid: "solid", shaded: "shaded" };

function paint(c, width) {
  const M = 14,
    W = page.x[page.cols - 1] + 2 * M,
    H = page.y[page.rows - 1] + 2 * M,
    k = width / W;
  c.width = Math.round(width);
  c.height = Math.round(H * k);
  const g = c.getContext("2d");
  g.fillStyle = "#f1e6cb";
  g.fillRect(0, 0, c.width, c.height);
  if (!pages) return;
  const dots = B.dotsOf(pages[shown]),
    r = 0.85 * k,
    dot = (x, y, s, color) => {
      g.fillStyle = color;
      g.beginPath();
      g.arc(x, y, s, 0, 7);
      g.fill();
    };
  dots.forEach((row, i) =>
    row.forEach((on, j) => {
      if (!on) return;
      const x = (page.x[j] + M) * k,
        y = (page.y[i] + M) * k;
      dot(x + r * 0.35, y + r * 0.45, r * 1.05, "#a8956a");
      dot(x, y, r, "#4f3f22");
      dot(x - r * 0.28, y - r * 0.3, r * 0.42, "#8d774a");
    }),
  );
}
const repaint = () => pages && paint($("paper"), $("paper").clientWidth * Math.min(2, devicePixelRatio || 1));

const TABS = [
  ["tabEq", "eq"],
  ["tabPic", "pic"],
];
function show(m, focus) {
  mode = m;
  for (const [tab, panel] of TABS) {
    const on = panel === m;
    $(panel).hidden = !on;
    $(tab).setAttribute("aria-selected", on);
    $(tab).tabIndex = on ? 0 : -1;
    if (on && focus) $(tab).focus();
  }
  $("tune").hidden = m !== "pic";
  render();
}
TABS.forEach(([tab, panel], i) => {
  $(tab).onclick = () => show(panel);
  $(tab).onkeydown = (e) => {
    const to = { ArrowLeft: 1 - i, ArrowRight: 1 - i, Home: 0, End: 1 }[e.key];
    if (to !== undefined) {
      e.preventDefault();
      show(TABS[to][1], true);
    }
  };
});
for (const id of ["e1", "e2"]) $(id).oninput = render;
let slide;
$("detail").oninput = () => {
  clearTimeout(slide);
  slide = setTimeout(render, 120);
};
$("invert").onchange = render;
document.querySelectorAll("[data-s]").forEach((b) => (b.onclick = () => sample(b.dataset.s, b.textContent)));
function setStyle(v) {
  style = v;
  [...$("style").children].forEach((b) => b.setAttribute("aria-pressed", b.dataset.v === v));
  $("detailBox").hidden = v !== "outline";
  $("hint").textContent = HINTS[v];
}
$("style").onclick = (e) => {
  if (e.target.dataset.v) {
    setStyle(e.target.dataset.v);
    bySample = false;
    render();
  }
};

function load(file) {
  if (!file) return;
  const bad = () => {
      broken = `${file.name} isn't a picture I can read. Try a PNG or JPG.`;
      render();
    },
    url = URL.createObjectURL(file),
    img = new Image();
  $("source").hidden = true;
  source = null;
  img.onload = () => {
    if (bySample) setStyle("outline");
    bySample = false;
    return img.naturalWidth
      ? use({
          img,
          w: img.naturalWidth,
          h: img.naturalHeight,
          url,
          label: file.name,
          file: file.name.replace(/\.[^.]+$/, ""),
        })
      : bad();
  }; // a sample's style may not suit someone's own picture
  img.onerror = bad;
  img.src = url;
}
$("file").onchange = (e) => {
  load(e.target.files[0]);
  e.target.value = "";
};
for (const t of ["dragover", "dragleave", "drop"])
  addEventListener(t, (e) => {
    // anywhere on the page will do
    if (!e.dataTransfer || ![...e.dataTransfer.types].includes("Files")) return;
    e.preventDefault();
    $("drop").classList.toggle("over", t === "dragover");
    if (t === "drop") {
      if (mode !== "pic") show("pic");
      load(e.dataTransfer.files[0]);
    }
  });

function save(blob, file) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = file;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  clearTimeout(timer);
  $("live").textContent = "Saving " + file;
}
$("dat").onclick = () => save(new Blob([B.toDat(pages)], { type: "application/octet-stream" }), name + "-braille.dat");
$("png").onclick = () => {
  const c = document.createElement("canvas");
  paint(c, 1600);
  c.toBlob((b) => save(b, `${name}-braille${shown ? "-page-2" : ""}.png`));
};
$("copy").onclick = async () => {
  let ok = true;
  try {
    await navigator.clipboard.writeText(pages.map((p) => B.toUnicode(p).join("\n")).join("\n\n"));
  } catch {
    ok = false;
  }
  $("copy").textContent = ok ? "Copied" : "Copy failed";
  clearTimeout(timer);
  $("live").textContent = $("copy").textContent;
  setTimeout(() => ($("copy").textContent = "Copy as braille text"), 1500);
};
addEventListener("resize", repaint);
setStyle(style);
render();
