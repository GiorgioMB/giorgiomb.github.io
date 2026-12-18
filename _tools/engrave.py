#!/usr/bin/env python3
"""Engrave the portrait.

    python3 _tools/engrave.py photo.jpg

Turns a head-and-shoulders photograph on a plain wall into the portrait in the margin of the home
page: lines whose width follows the tone of the photograph, bowed a little over the head and
shoulders, crossed by a second set in the darkest places, with the bust fading out at the bottom.
It writes three files into assets/treatise/:

    portrait.svg       black-line engraving, the shadows drawn in ink, for the light theme
    portrait-dark.svg  white-line engraving, the lights drawn in ink, for the dark theme
    portrait.jpg       the photograph itself, cropped to match, for the schema.org description

The two SVGs are used as CSS masks over the page's ink colour, so the portrait follows the theme
the way the plates do. A dark page cannot simply invert the light engraving, which would show a
negative; the dark version draws the lights instead, as a wood engraver cutting white lines would.

The photograph should have a plain, light, even background, which the script cuts away (GrabCut,
seeded from a smooth model of the wall). The crop is found from the head; --crop x0 y0 x1 y1 sets
it by hand. After running it, update the ?v= fingerprints of the two SVGs in treatise.min.css.

Not part of the deploy: it needs numpy and opencv-python (pip install numpy opencv-python).
"""
import argparse
import os

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "treatise")
WIDTH = 176  # CSS px of the portrait on the page (11rem)

LIGHT = dict(mode="shadows", gamma=1.7, floor=0.0, shirt=0.35)
DARK = dict(mode="lights", gamma=1.3, floor=0.07, shirt=0.0)


# ---------- cutting the sitter from the wall ----------

def cut_out(im):
    """Alpha in [0, 1]: 1 on the sitter, 0 on the wall."""
    h, w = im.shape[:2]
    lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32)
    corners = np.concatenate([lab[:h // 12, :w // 12].reshape(-1, 3), lab[:h // 12, -w // 12:].reshape(-1, 3)])
    wall = np.linalg.norm(lab - np.median(corners, axis=0), axis=2) < 12
    # the wall shades gently, so model it as a quadratic surface fitted to the pixels that are clearly wall
    ys, xs = np.nonzero(wall[::4, ::4])
    ys, xs = ys * 4, xs * 4
    norm = np.array([1, w, h, w * w, h * h, w * h], np.float64)
    terms = lambda x, y: np.stack([np.ones_like(x), x, y, x * x, y * y, x * y], -1).astype(np.float64) / norm
    Y, X = np.mgrid[0:h, 0:w]
    T = terms(X, Y)
    model = np.stack([T @ np.linalg.lstsq(terms(xs, ys), lab[ys, xs, c], rcond=None)[0] for c in range(3)], -1)
    d = np.linalg.norm(lab - model, axis=2)
    # GrabCut, seeded: sure wall where close to the model and connected to the border, sure sitter where far from it
    near = (d < 10).astype(np.uint8)
    _, lbl = cv2.connectedComponents(near)
    edge = np.setdiff1d(np.unique(np.concatenate([lbl[0], lbl[-1], lbl[:, 0], lbl[:, -1]])), [0])
    sure_wall = np.isin(lbl, edge)
    gc = np.full((h, w), cv2.GC_PR_FGD, np.uint8)
    gc[(d < 22) & ~sure_wall] = cv2.GC_PR_BGD
    gc[sure_wall] = cv2.GC_BGD
    gc[d > 45] = cv2.GC_FGD
    small, gcs = cv2.resize(im, (w // 2, h // 2)), cv2.resize(gc, (w // 2, h // 2), interpolation=cv2.INTER_NEAREST)
    cv2.grabCut(small, gcs, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
    fg = cv2.resize(np.isin(gcs, [cv2.GC_FGD, cv2.GC_PR_FGD]).astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST)
    # the largest piece, with its holes filled
    _, lbl, st, _ = cv2.connectedComponentsWithStats(fg)
    fg = (lbl == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
    _, lbl = cv2.connectedComponents(1 - fg)
    edge = np.setdiff1d(np.unique(np.concatenate([lbl[0], lbl[-1], lbl[:, 0], lbl[:, -1]])), [0])
    fg = (~np.isin(lbl, edge)).astype(np.uint8)
    # a soft edge, so stray hairs fade instead of being cut
    ramp = np.clip((d - 8) / 30, 0, 1)
    soft = cv2.GaussianBlur(fg.astype(np.float32), (0, 0), 1.5)
    return np.clip(np.maximum(soft * (0.35 + 0.65 * ramp), np.where(cv2.dilate(fg, np.ones((9, 9))) > 0, ramp, 0)), 0, 1)


def find_crop(alpha):
    """A 4:5 crop around the head: a little room above the hair, the head about three quarters of the width."""
    h, w = alpha.shape
    m = alpha > 0.5
    rows = np.nonzero(m.any(axis=1))[0]
    top = rows[0]
    head = m[top: top + int(0.35 * h)]
    cols = np.nonzero(head.any(axis=0))[0]
    cx, hw = (cols[0] + cols[-1]) / 2, cols[-1] - cols[0]
    cw = min(w, int(1.32 * hw))
    ch = min(h, int(cw * 1.25))
    cw = int(ch / 1.25)
    x0 = int(np.clip(cx - cw / 2, 0, w - cw))
    y0 = int(np.clip(top - 0.03 * ch, 0, h - ch))
    return x0, y0, x0 + cw, y0 + ch


# ---------- the engraving ----------

def tone(im):
    """Lightness, with local contrast and smoothed skin; and a weight that is 1 on a blue or navy shirt."""
    lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB)
    L = cv2.createCLAHE(clipLimit=1.6, tileGridSize=(6, 6)).apply(lab[:, :, 0])
    L = cv2.bilateralFilter(L, 9, 30, 9)
    blue = np.clip((128 - cv2.GaussianBlur(lab[:, :, 2].astype(np.float32), (0, 0), 6)) / 8, 0, 1)
    return L.astype(np.float32) / 255, blue


def stripes(phi, spacing, cover):
    """Ink of a set of lines, the level sets of phi every `spacing` px, each cover*spacing wide."""
    dist = np.abs(np.mod(phi / spacing, 1.0) - 0.5) * spacing
    return np.clip(0.5 * cover * spacing - dist + 0.5, 0, 1)


def engrave(t, alpha, blue, out_w, mode, gamma, floor, shirt, lines=95, theta=(22, -48), bulge=0.9, cross=0.62, fade=(0.72, 1.0)):
    h0, w0 = t.shape
    out_h = round(h0 * out_w / w0)
    size = (out_w, out_h)
    t, alpha, blue = (cv2.resize(x, size, interpolation=cv2.INTER_AREA) for x in (t, alpha, blue))
    t = t + (1 - t) * shirt * blue                   # dodge the shirt, so the face leads
    Y, X = np.mgrid[0:out_h, 0:out_w].astype(np.float32)
    alpha = alpha * np.clip((fade[1] - Y / out_h) / (fade[1] - fade[0]), 0, 1) ** 1.2
    dome = cv2.distanceTransform((alpha > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    dome = cv2.GaussianBlur(dome, (0, 0), out_w / 18)
    dome = np.sqrt(dome / (dome.max() + 1e-6))
    s = out_w / lines
    a1, a2 = np.radians(theta[0]), np.radians(theta[1])
    phi1 = -X * np.sin(a1) + Y * np.cos(a1) - bulge * s * 6 * dome
    phi2 = -X * np.sin(a2) + Y * np.cos(a2) - bulge * s * 4 * dome
    if mode == "shadows":
        D = (1 - t) ** gamma * alpha
    else:
        D = t ** gamma * alpha + floor * (alpha > 0.5)
    c1 = np.clip(D / 0.72, 0, 1) * 0.92
    c2 = np.clip((D - cross) / (1 - cross), 0, 1) * 0.7
    return np.maximum(stripes(phi1, s, c1), stripes(phi2, s, c2))


def to_svg(ink, grid=4):
    """The ink traced as filled outlines, on integer coordinates `grid` times finer than a CSS px."""
    h, w = ink.shape
    W = WIDTH * grid
    k = W / w
    H = round(h * k)
    cs, _ = cv2.findContours((ink > 0.5).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    parts = []
    for c in cs:
        if cv2.contourArea(c) * k * k < 0.6:
            continue
        p = np.round(cv2.approxPolyDP(c, 0.9, True)[:, 0, :] * k).astype(int)
        p = p[np.r_[True, np.any(p[1:] != p[:-1], axis=1)]]
        if len(p) < 3:
            continue
        parts.append(f"M{p[0, 0]} {p[0, 1]}l" + " ".join(f"{x} {y}" for x, y in np.diff(p, axis=0)) + "z")
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"><path d="{"".join(parts).replace(" -", "-")}"/></svg>\n'


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("photo")
    ap.add_argument("--crop", type=int, nargs=4, metavar=("X0", "Y0", "X1", "Y1"))
    args = ap.parse_args()
    im = cv2.imread(args.photo)
    if im is None:
        raise SystemExit(f"engrave: cannot read {args.photo}")
    alpha = cut_out(im)
    x0, y0, x1, y1 = args.crop or find_crop(alpha)
    print(f"engrave: crop {x0} {y0} {x1} {y1}")
    crop, alpha = im[y0:y1, x0:x1], alpha[y0:y1, x0:x1]
    t, blue = tone(crop)
    for name, kw in (("portrait.svg", LIGHT), ("portrait-dark.svg", DARK)):
        ink = engrave(t, alpha, blue, WIDTH * 16, **kw)   # drawn at 16x, then traced
        with open(os.path.join(OUT, name), "w") as f:
            f.write(to_svg(ink))
        print(f"engrave: wrote assets/treatise/{name} ({os.path.getsize(os.path.join(OUT, name)) // 1024} KB)")
    photo = cv2.resize(crop, (600, 750), interpolation=cv2.INTER_AREA)
    cv2.imwrite(os.path.join(OUT, "portrait.jpg"), photo, [cv2.IMWRITE_JPEG_QUALITY, 85, cv2.IMWRITE_JPEG_PROGRESSIVE, 1])
    print("engrave: wrote assets/treatise/portrait.jpg")


if __name__ == "__main__":
    main()
