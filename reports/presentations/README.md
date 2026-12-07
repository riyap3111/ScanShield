# In-class presentation

`NetSentries_ScanShield_Presentation.pptx` — 15 slides, built for a 10–12 minute talk.
Every slide leads with a picture; the speaker notes carry the words.

The cartoons are the spine of the talk: a corridor of doors stands in for the ports on a
machine, the red figure is the scanner trying each handle, and the figure with the shield
is ScanShield. The same metaphor runs from slide 2 through slide 9, so the evasion story
and the fix land without a single extra definition.

| Slide | What it answers |
|------:|-----------------|
| 1 | Who we are, what this is |
| 2–3 | What the problem is, and why it is hard |
| 4–6 | What we built, the data behind it, what it keys on |
| 7–9 | How well it works, on new days, and under deliberate evasion |
| 10–12 | Responsible use, the response playbook, the demo |
| 13–15 | What we promised vs. delivered, honest limits, close |

The five animated GIFs play by themselves in slideshow view (PowerPoint and Keynote). In
editing view you only see the first frame — that is normal, press **Play** to check them.

## Rebuilding

```bash
npm install pptxgenjs                                  # once
python3 assets/make_cartoons.py                        # redraw the GIFs and stills
NODE_PATH="$PWD/node_modules" node build_presentation.js \
    NetSentries_ScanShield_Presentation.pptx
python3 animate_presentation.py NetSentries_ScanShield_Presentation.pptx
```

`build_presentation.js` writes the deck. `animate_presentation.py` adds the slide
transitions and the staggered entrance builds afterwards, because pptxgenjs writes
neither and python-pptx has no API for either — both are injected into the packed slide
XML directly. `assets/make_cartoons.py` draws every cartoon with Pillow, so the artwork
is reproducible and carries no licence questions.

Every number in the deck comes from `outputs/`, and `assets/` also holds the demo
screenshots captured from the running dashboard, as the brief's backup plan requires.

## Demo

Live: `streamlit run dashboard/app.py`. Backup: the dashboard screenshot on slide 12, plus
`assets/demo_alert_ports.jpg`.

`assets/03_shield.gif` is a spare — the same corridor, with ScanShield spotting the scanner
and raising an alert. Drop it in if the live demo has to be abandoned entirely.
