"""
preview.py - put sticker SVGs side by side on a dotted canvas and rasterize to PNG,
so you can look at the result before you hand it over.

    python3 preview.py a.svg b.svg c.svg -o /tmp/stickers-preview.png

Rasterizer, first one found: cairosvg (Python), rsvg-convert, inkscape,
headless Chrome/Chromium/Edge, macOS Quick Look (qlmanage). If none exists, the
composite SVG is still written next to the PNG path; open it in a browser.
"""
import argparse
import glob
import math
import os
import re
import shutil
import subprocess
import tempfile

CELL = 360


def compose(files):
    cols = min(len(files), max(1, math.ceil(math.sqrt(len(files)))))
    rows = math.ceil(len(files) / cols)
    W, H = cols * CELL, rows * CELL
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
           '<defs><pattern id="pv-dots" width="30" height="30" patternUnits="userSpaceOnUse">'
           '<circle cx="15" cy="15" r="2" fill="#DDDDDD"/></pattern></defs>',
           f'<rect width="{W}" height="{H}" fill="#FFFFFF"/><rect width="{W}" height="{H}" fill="url(#pv-dots)"/>']
    for i, f in enumerate(files):
        s = open(f).read()
        vb = re.search(r'viewBox="([^"]+)"', s)[1]
        inner = re.sub(r"^.*?<svg[^>]*>", "", s.strip(), count=1, flags=re.S).rsplit("</svg>", 1)[0]
        inner = re.sub(r"<title>.*?</title>", "", inner, flags=re.S)
        x, y = (i % cols) * CELL, (i // cols) * CELL
        out.append(f'<svg x="{x + 30}" y="{y + 30}" width="{CELL - 60}" height="{CELL - 60}" viewBox="{vb}">{inner}</svg>')
    out.append("</svg>")
    return "\n".join(out), W, H


def find_chrome():
    names = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge"]
    for n in names:
        if shutil.which(n):
            return shutil.which(n)
    for p in ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              "/Applications/Chromium.app/Contents/MacOS/Chromium",
              "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"]:
        if os.path.exists(p):
            return p
    return None


def rasterize(svg_path, png_path, W, H):
    try:
        import cairosvg  # type: ignore
        cairosvg.svg2png(url=svg_path, write_to=png_path)
        return "cairosvg"
    except Exception:
        pass
    if shutil.which("rsvg-convert"):
        if subprocess.run(["rsvg-convert", "-o", png_path, svg_path]).returncode == 0:
            return "rsvg-convert"
    if shutil.which("inkscape"):
        if subprocess.run(["inkscape", svg_path, "--export-type=png", f"--export-filename={png_path}"],
                          capture_output=True).returncode == 0:
            return "inkscape"
    chrome = find_chrome()
    if chrome:
        html = svg_path[:-4] + ".html"
        open(html, "w").write(f'<html><body style="margin:0">{open(svg_path).read()}</body></html>')
        r = subprocess.run([chrome, "--headless", "--disable-gpu", f"--screenshot={png_path}",
                            f"--window-size={W},{H}", "file://" + os.path.abspath(html)], capture_output=True)
        if r.returncode == 0 and os.path.exists(png_path):
            return "chrome"
    if shutil.which("qlmanage"):
        tmp = tempfile.mkdtemp()
        subprocess.run(["qlmanage", "-t", "-s", str(max(W, H)), "-o", tmp, svg_path], capture_output=True)
        made = glob.glob(os.path.join(tmp, "*.png"))
        if made:
            shutil.move(made[0], png_path)
            return "qlmanage"
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("svgs", nargs="+")
    ap.add_argument("-o", "--out", default=os.path.join(tempfile.gettempdir(), "sticker-preview.png"))
    a = ap.parse_args()
    svg, W, H = compose(a.svgs)
    svg_path = os.path.splitext(a.out)[0] + ".svg"
    open(svg_path, "w").write(svg)
    tool = rasterize(svg_path, a.out, W, H)
    if tool:
        print(f"preview: {a.out} (via {tool})")
    else:
        print(f"no rasterizer found; open {svg_path} in a browser to look at the stickers")


if __name__ == "__main__":
    main()
