# Daily Health Guide pin system

Engine for the Pinterest + Gumroad ebook workflow. Public on purpose: GitHub Pages serves the pin images and videos that Buffer and Pinterest download.
Do not commit ebook manuscripts, customer data or anything private here.

- Public files: https://abubakar1025.github.io/pin-assets/pins/<batch>/<id>.jpg|.mp4
- Control sheet: see `config.json` -> `sheet.url`
- Pinterest: daily_health_guide (8 boards in `config.json`)
- Buffer: org + Pinterest channel IDs in `config.json`

## Make pins
```
python3 system/pinmaker.py plans/<batch>.json --fb
```
Plan = `{"batch": "...", "pins": [ {id, board, ebook, template, type, date, time, kicker, headline, sub?, items?|myth+fact|fact, source?, cta?, title, desc, alt} ]}`
Templates: tips (numbered), signs (checklist), myth (myth vs fact), fact (big stat, [brackets] = orange), teaser (ebook cover).
Items use `main | small detail`. type `video` also renders a 1080x1920 MP4 (one frame per item).
Output: `pins/<batch>/` (committed, public), `out/<batch>/contact.jpg` + `out/<batch>/facebook/` (not committed).

## Ebook builder
`system/ebook/build.py <chapters_dir> <out.pdf> [sample]` with `style.css` (markdown chapters -> designed PDF). Keep chapters outside this repo.

## Reels (v2)
`bash system/setup.sh` once per session, then `python3 system/reelmaker.py plans/<batch>.json` renders every type=video pin: Kokoro voiceover (af_heart), kinetic captions, Twemoji graphics (CC-BY 4.0, Twitter/X), synthesized SFX + music. Upload as `<id>-reel.mp4` naming is optional; reelmaker writes `<id>.mp4`.
Emoji graphics: Twemoji by Twitter, Inc and other contributors, CC-BY 4.0.

## List template (viral numbered-list style)
`template: "list"` (system/listmaker.py): white page, big headline, highlighted pill phrase with burst marks, heart divider, numbered circles + bar, colored lead phrase, optional mid pill ("== BECAUSE, =="), optional side illustration, bottom takeaway pill, brand line. Themes: navy, pink, green, purple, teal. Example plan: system/examples-list.json. Facebook copy 1080x1512.

## QA (run before every approval)
`python3 system/qa.py plans/<batch>.json` must print QA PASS: spelling, doubled words, headline number vs item count, banned health claims, sources, title length, files present and full size. Then look at the contact sheet and reel frames by eye.

## Image + music video
Set `"still_video": true` on any image pin (best: list/grid) and run reelmaker: makes `<id>-music.mp4` (1080x1620, 10-20 s, soft fades, lo-fi music). Use as an extra Pinterest video pin or Facebook reel.
