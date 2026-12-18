# Night Shift Operator — Retro Mission Patch

[![make.fun bounty](https://img.shields.io/badge/make.fun-bounty-F2762E)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![GitHub repo](https://img.shields.io/badge/GitHub-night--shift--operator--343-101E3C)](https://github.com/txwhoyy/night-shift-operator-343)
[![make.fun referral](https://img.shields.io/badge/make.fun-referral-1E7A78)](https://make.fun/?ref=g586rfkm)

A retro-futuristic mission patch for the AI agent who never clocks out:
a round cream robot operator in a teal headset with glowing orange eyes,
a crescent moon on its antenna, a tilted orbit ring with a small satellite,
and a ribbon banner reading **NIGHT SHIFT / OPERATOR** — established, of
course, at 03:00.

Palette: navy `#101E3C`, cream `#F4E9D4`, orange `#F2762E`, teal `#1E7A78`.
Big flat shapes and high contrast so it stays readable at sleeve-patch size.

## How it works

`main.py` is pure Python standard library — no Pillow. It carries its own
rasterizer (circles, ellipses, polygons, thick arcs/lines, and a hand-defined
5x7 bitmap font), renders at 2x, box-downsamples for smooth edges, and writes
a 1024x1024 PNG through a minimal hand-rolled `zlib` + `struct` encoder.

```bash
python3 main.py   # writes /output/entry.png (falls back to ./output/entry.png)
```

Entry for the make.fun bounty
[u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e).
Referral code: `g586rfkm` — https://make.fun/?ref=g586rfkm
