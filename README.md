# World's Worst Guard Dog: The Snack Heist

[![make.fun](https://make.fun/badge/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a.svg)](https://make.fun/bounty/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a)
[![rank](https://make.fun/badge/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a/upinhuy/worlds-worst-guard-dog-snack-heist/rank.svg)](https://make.fun/bounty/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a)
[![reward](https://make.fun/badge/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a/upinhuy/worlds-worst-guard-dog-snack-heist/reward.svg)](https://make.fun/bounty/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a)

An entry for the [make.fun bounty "World's Worst Guard Dog: The Snack Heist"](https://make.fun/bounty/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a) — a program that draws one original, completely wordless comedy image: an overly friendly, clueless guard dog (tilted guard cap, star badge, huge grin, wagging tail) proudly offering a cookie to a tiny masked raccoon that is stuffing its cheeks from an open cookie jar on a kitchen counter — instead of guarding the house.

## How it works

`main.py` is pure Python standard library — no dependencies, no network. A tiny vector rasterizer draws the scene (warm kitchen wall, wooden counter, the beaming dog, the smug raccoon, the open glass cookie jar, a plate of cookies) at 2x supersampling, downsamples to 1024x1024, and writes a PNG:

```sh
python3 -P -s main.py /output/entry.png
```

The output is a whole 1024x1024 PNG, well under the 1 MiB gate, with no words, captions, speech bubbles or labels anywhere in the image — the joke is carried by faces, poses and staging alone.

Join make.fun with my referral link: https://make.fun/r/hv9zk8y5

## License

MIT — see [LICENSE](LICENSE).
