#!/usr/bin/env python3
"""Turn a photo into a portrait written entirely in code.

Usage:  python3 ascii_art.py [photo.png] [columns]

Every cell of the picture is a character of source code; the photo lives only
in the colour of each character. Writes next to this script:
  art.txt     the wall of code (plain text, no colour)
  art.png     the portrait as a still image
  index.html  the animated page
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "photo.png"
COLS = int(sys.argv[2]) if len(sys.argv) > 2 else 200
CELL = 0.6  # width / height of one monospace character cell
FONT = "/System/Library/Fonts/Menlo.ttc"

# The text the portrait is written in (spaces removed so no cell is ever empty).
CODE = "".join("""
def portrait(you):
    for row in you:
        for pixel in row:
            yield code[next(i) % len(code)], colour(pixel)
while True:
    draw(portrait(you)); love(you)
print(*portrait(open("you.png")), sep="")
""".split())

GAMMA = 0.7             # below 1 brightens midtones: thin glyphs on black read darker than the photo
FLOOR = 0.15            # how much the darkest areas are lifted so their code still shows
TINT = (165, 120, 140)  # colour the shadows are lifted towards


def convert(path, cols):
    img = Image.open(path).convert("RGB")
    rows = round(cols * img.height / img.width * CELL)
    small = img.resize((cols, rows), Image.LANCZOS)
    small = ImageOps.autocontrast(small, cutoff=0.5, preserve_tone=True)
    small = ImageEnhance.Color(small).enhance(1.9)
    small = ImageEnhance.Contrast(small).enhance(1.08)
    px = small.load()
    lines, colors, i = [], [], 0
    for y in range(rows):
        line, crow = [], []
        for x in range(cols):
            line.append(CODE[i % len(CODE)])
            i += 1
            crow.append("%02x%02x%02x" % tuple(
                min(255, round(255 * (v / 255) ** GAMMA * (1 - FLOOR) + t * FLOOR)) for v, t in zip(px[x, y], TINT)))
        lines.append("".join(line))
        colors.append("".join(crow))
    hide(lines, colors)
    return lines, colors


SECRET = "#i.love(you)"  # written once, over the heart
SECRET_AT = (0.60, 0.69)  # where it sits, as a fraction of width and height
SECRET_GLOW = 0.4        # how far its colour leans towards warm white (0 = invisible)


def hide(lines, colors):
    y = round(len(lines) * SECRET_AT[1])
    x = round(len(lines[0]) * SECRET_AT[0]) - len(SECRET) // 2
    lines[y] = lines[y][:x] + SECRET + lines[y][x + len(SECRET):]
    row = colors[y]
    for i in range(x, x + len(SECRET)):
        r, g, b = (int(row[i * 6 + k:i * 6 + k + 2], 16) for k in (0, 2, 4))
        warm = (255, 238, 228)
        mixed = "%02x%02x%02x" % tuple(round(v + (w - v) * SECRET_GLOW) for v, w in zip((r, g, b), warm))
        row = row[:i * 6] + mixed + row[i * 6 + 6:]
    colors[y] = row


def render_png(lines, colors, out, size=12):
    try:
        font = ImageFont.truetype(FONT, size, index=1)  # Menlo Bold
    except OSError:
        font = ImageFont.load_default()
    cw, ch, pad = size * CELL, size, 60
    im = Image.new("RGB", (round(cw * len(lines[0])) + 2 * pad, round(ch * len(lines)) + 2 * pad), "#0b0709")
    d = ImageDraw.Draw(im)
    for y, line in enumerate(lines):
        for x, char in enumerate(line):
            d.text((pad + x * cw, pad + y * ch), char, font=font, fill="#" + colors[y][x * 6:x * 6 + 6])
    im.save(out)


PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Portrait in code</title>
<style>
  html, body { margin: 0; height: 100%; overflow: hidden; color: #e9dcd6; }
  body { background: radial-gradient(ellipse at 50% 42%, #24121c 0, #120a10 45%, #07050a 100%);
         display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 2.2vh;
         font-family: "Didot", "Bodoni 72", "Playfair Display", Georgia, serif; }
  #frame { position: relative; overflow: hidden; border-radius: 4px; cursor: zoom-in; background: #0b0709;
           box-shadow: 0 0 0 1px rgba(232, 190, 160, .28), 0 0 0 7px #0b0709, 0 0 0 8px rgba(232, 190, 160, .14),
                       0 30px 90px rgba(0, 0, 0, .7), 0 0 120px rgba(200, 110, 140, .16); }
  #frame.zoom { cursor: zoom-out; }
  canvas { display: block; width: 100%; height: 100%; transition: transform .7s cubic-bezier(.2, .8, .2, 1); will-change: transform; }
  #cap { text-align: center; line-height: 1.5; }
  #cap .t { font-size: clamp(17px, 2.6vh, 26px); font-style: italic; letter-spacing: .04em; color: #f3e3d8; }
  #cap .s { font: 10.5px Menlo, Consolas, monospace; letter-spacing: .28em; text-transform: uppercase; color: #b79a94; margin-top: 4px; }
  #cap button { font: inherit; letter-spacing: inherit; text-transform: inherit; color: #e8be9f; background: none; border: 0; padding: 0 2px; cursor: pointer; }
  #cap button:hover { color: #fff; }
  #cap i { font-style: normal; opacity: .45; margin: 0 .5em; }
</style>
</head>
<body>
<div id="frame"><canvas id="c"></canvas></div>
<div id="cap">
  <div class="t">Portrait in code</div>
  <div class="s"><span id="count"></span> characters<i>/</i><button id="mode">colour</button><i>/</i><button id="replay">replay</button></div>
</div>
<script>
var LINES = __LINES__, COLORS = __COLORS__;
(function () {
  var rows = LINES.length, cols = LINES[0].length, FS = 10, CW = FS * __CELL__;
  var W = Math.round(cols * CW), H = rows * FS;
  var FONT = "bold " + FS + 'px Menlo, Consolas, "DejaVu Sans Mono", monospace';
  var frame = document.getElementById("frame"), canvas = document.getElementById("c"), ctx = canvas.getContext("2d");
  canvas.width = W; canvas.height = H;
  document.getElementById("count").textContent = (rows * cols).toLocaleString();

  function sheet() { var c = document.createElement("canvas"); c.width = W; c.height = H;
    var x = c.getContext("2d"); x.font = FONT; x.textBaseline = "top"; return x; }

  // ---- palettes: the photo's own colours, a rose-gold duotone, and ivory ----
  function lum(h) { return (parseInt(h.substr(0, 2), 16) * .299 + parseInt(h.substr(2, 2), 16) * .587 + parseInt(h.substr(4, 2), 16) * .114) / 255; }
  var STOPS = [[38, 18, 30], [122, 52, 78], [226, 142, 160], [255, 226, 200], [255, 248, 240]];
  function rose(v) { var p = Math.min(.9999, v) * (STOPS.length - 1), i = p | 0, f = p - i, a = STOPS[i], b = STOPS[i + 1];
    return "rgb(" + Math.round(a[0] + (b[0] - a[0]) * f) + "," + Math.round(a[1] + (b[1] - a[1]) * f) + "," + Math.round(a[2] + (b[2] - a[2]) * f) + ")"; }
  var MODES = ["colour", "rosé", "ivory"], mode = 0, arts = {};
  function art(m) {
    if (arts[m]) return arts[m];
    var x = sheet();
    for (var y = 0; y < rows; y++) for (var c = 0; c < cols; c++) {
      var hex = COLORS[y].substr(c * 6, 6), v = lum(hex);
      x.fillStyle = m === 0 ? "#" + hex : m === 1 ? rose(Math.pow(v, .9)) : "rgba(244,236,226," + (0.1 + 0.9 * v) + ")";
      x.fillText(LINES[y][c], c * CW, y * FS);
    }
    return arts[m] = x.canvas;
  }

  // ---- undecoded state: a few sheets of dim, shuffled code to flicker between ----
  var flat = LINES.join(""), noise = [];
  for (var n = 0; n < 3; n++) {
    var x = sheet(); x.fillStyle = "rgba(214,160,170,.2)";
    for (var y = 0; y < rows; y++) for (var c = 0; c < cols; c++)
      x.fillText(flat[(Math.random() * flat.length) | 0], c * CW, y * FS);
    noise.push(x.canvas);
  }

  function fit() {
    var s = Math.min((window.innerHeight * .84 - 40) / H, (window.innerWidth - 40) / W);
    frame.style.width = W * s + "px"; frame.style.height = H * s + "px";
  }
  window.addEventListener("resize", fit); fit();

  var DUR = 5.2, BAND = 150, t0 = null;
  function ease(p) { return p < .5 ? 2 * p * p : 1 - Math.pow(-2 * p + 2, 2) / 2; }
  function frameFn(ts) {
    if (t0 === null) t0 = ts;
    var t = (ts - t0) / 1000, p = Math.min(1, t / DUR), a = art(mode);
    ctx.globalCompositeOperation = "source-over";
    ctx.clearRect(0, 0, W, H);
    if (p < 1) {
      var edge = ease(p) * (H + BAND);
      ctx.save(); ctx.beginPath(); ctx.rect(0, edge, W, H); ctx.clip();          // still undecoded below the edge
      ctx.drawImage(noise[((t * 14) | 0) % noise.length], 0, 0); ctx.restore();
      ctx.save(); ctx.beginPath(); ctx.rect(0, 0, W, edge); ctx.clip();          // decoded above it
      ctx.drawImage(a, 0, 0); ctx.restore();
      ctx.globalCompositeOperation = "source-atop";                              // freshly decoded code glows, then cools
      var g = ctx.createLinearGradient(0, edge - BAND, 0, edge);
      g.addColorStop(0, "rgba(255,236,220,0)"); g.addColorStop(.85, "rgba(255,236,220,.75)"); g.addColorStop(1, "rgba(255,255,255,1)");
      ctx.fillStyle = g; ctx.fillRect(0, edge - BAND, W, BAND);
      ctx.globalCompositeOperation = "source-over";
      var l = ctx.createLinearGradient(0, edge - 14, 0, edge + 14);
      l.addColorStop(0, "rgba(255,200,180,0)"); l.addColorStop(.5, "rgba(255,225,205,.55)"); l.addColorStop(1, "rgba(255,200,180,0)");
      ctx.fillStyle = l; ctx.fillRect(0, edge - 14, W, 28);
    } else {
      ctx.drawImage(a, 0, 0);
      // a slow sheen crosses the finished portrait now and then
      var q = ((t - DUR) % 9) / 3.2;
      if (q < 1) {
        var cx = -W * .6 + q * (W * 2.2), s = ctx.createLinearGradient(cx - 260, 0, cx + 260, 520);
        s.addColorStop(0, "rgba(255,240,228,0)"); s.addColorStop(.5, "rgba(255,240,228,.34)"); s.addColorStop(1, "rgba(255,240,228,0)");
        ctx.globalCompositeOperation = "source-atop"; ctx.fillStyle = s; ctx.fillRect(0, 0, W, H);
      }
    }
    requestAnimationFrame(frameFn);
  }
  requestAnimationFrame(frameFn);

  document.getElementById("replay").onclick = function () { t0 = null; };
  document.getElementById("mode").onclick = function () { mode = (mode + 1) % MODES.length; this.textContent = MODES[mode]; };

  // click to step closer and read the code; move to look around
  function origin(e) { var r = frame.getBoundingClientRect();
    canvas.style.transformOrigin = ((e.clientX - r.left) / r.width * 100) + "% " + ((e.clientY - r.top) / r.height * 100) + "%"; }
  frame.addEventListener("click", function (e) {
    if (frame.classList.toggle("zoom")) { origin(e); canvas.style.transform = "scale(3.2)"; } else canvas.style.transform = "";
  });
  frame.addEventListener("pointermove", function (e) { if (frame.classList.contains("zoom")) origin(e); });
})();
</script>
</body>
</html>
"""


def main():
    lines, colors = convert(SRC, COLS)
    (HERE / "art.txt").write_text("\n".join(lines) + "\n", encoding="utf8")
    render_png(lines, colors, HERE / "art.png")
    page = (PAGE.replace("__LINES__", json.dumps(lines)).replace("__COLORS__", json.dumps(colors))
            .replace("__CELL__", str(CELL)))
    (HERE / "index.html").write_text(page, encoding="utf8")
    print(f"{len(lines[0])} x {len(lines)} = {len(lines) * len(lines[0]):,} characters -> art.txt, art.png, index.html")


if __name__ == "__main__":
    main()
