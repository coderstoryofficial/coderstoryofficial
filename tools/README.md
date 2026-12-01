# Tools

Everything the profile page needs is already in `README.md` and `assets/`. These tools are only for
changing it.

## Change the wording or look of an image

The images in `assets/` are drawn by `tools/build.py`. Each image has its own function there
(`hero`, `heading`, `build_cards`, `story`, `stack`, `link`, `footer`). Edit the text in the
function, then draw everything again:

```bash
tools/.venv/bin/python tools/build.py
```

```bash
tools/.venv/bin/python tools/check.py
```

`check.py` confirms the rules the page keeps: brand colours only, no outside files, no scripts,
a still version for visitors who turn motion off, every image used, and only the allowed links.

### First-time setup on a new computer

```bash
python3 -m venv tools/.venv && tools/.venv/bin/pip install -r tools/requirements.txt
```

The generator turns text into outlines, so it needs the brand font files in `tools/fonts/`
(they are not stored in this repository):

| File | Typeface |
| --- | --- |
| `SourceSerif4-Black.otf` | Source Serif 4 Black |
| `source-serif-4-latin-wght-italic.woff2` | Source Serif 4 Variable Italic (used at weight 900) |
| `SourceCodePro-Regular.otf` | Source Code Pro Regular |
| `SourceCodePro-Bold.otf.woff2` | Source Code Pro Bold |

Both families are free under the SIL Open Font License.

## Preview the page before pushing

```bash
node tools/preview.mjs
```

This writes `preview/index.html` (GitHub renders the Markdown, so it needs the `gh` command, signed in).
Serve the `preview` folder with any static server and open it. The buttons at the top switch between
GitHub's dark and light themes.

## Latest videos

`scripts/update-videos.mjs` reads the channel's public YouTube feed and rewrites the part of
`README.md` between the two `VIDEOS` markers. GitHub runs it once a day
(`.github/workflows/latest-videos.yml`). To run it by hand:

```bash
node scripts/update-videos.mjs
```

```bash
node --test scripts/update-videos.test.mjs
```
