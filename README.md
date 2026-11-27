# The World on Thursday — news-image-20261126

![Competition](https://make.fun/badge/news-image-20261126.svg)
![Rank](https://make.fun/badge/news-image-20261126/marwankickup/news-image-20261126-entry/rank.svg)
![Reward](https://make.fun/badge/news-image-20261126/marwankickup/news-image-20261126-entry/reward.svg)

A one-page newspaper front page that sums up the world news of
**Thursday 26 November 2026** in a single 1024×1024 image, drawn entirely
in code. Entry for the make.fun bounty
[news-image-20261126](https://make.fun/bounty/news-image-20261126).

## The six stories

1. **Kuwait** — A drone strike killed two Italian Rheinmetall technicians;
   Kuwait said it downed several Iranian drones, and Tehran denies any role.
2. **Egypt** — A fuel tanker explosion on Cairo's ring road in Giza killed
   31 people and burned 27 vehicles; the driver was detained.
3. **Ukraine** — President Zelenskiy warned that Russia is finishing
   preparations for a new mass strike on the energy grid.
4. **Indonesia** — Rescuers search for miners trapped in a flooded illegal
   gold mine in Bogor, West Java, after a river overflowed in torrential rain.
5. **New York** — The 100th Macy's Thanksgiving Day Parade was postponed to
   Saturday because of a storm, the first postponement in its history.
6. **Britain** — ONS figures put UK net migration at 77,000 in the year to
   June 2026, the lowest since 1997 outside the pandemic.

## How it works

- `draw_image.py` draws the page with Pillow primitives (no photos, no
  network, no randomness), so every run produces byte-identical output.
- `main.ts` (Node 22) runs the drawing script, falls back to the committed
  `entry.png` if no Python is available, and then validates the result as
  a PNG: magic bytes, every chunk's CRC-32, IHDR fields, 1024×1024 size,
  IEND trailer and the 1 MiB cap.

Run it with:

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts
```

## License

MIT — see [LICENSE](LICENSE).
