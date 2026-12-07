# In-class presentation

`NetSentries_ScanShield_Presentation.pptx` — 24 slides, built for a 10-12 minute talk.
Speaker notes on every slide carry the timing cue and who is speaking.

## Rebuilding

```bash
npm install pptxgenjs                     # once
NODE_PATH="$PWD/node_modules" node build_presentation.js
python animate_presentation.py ../../reports/presentations/NetSentries_ScanShield_Presentation.pptx
```

`build_presentation.js` writes the deck. `animate_presentation.py` adds the slide
transitions and the staggered entrance builds afterwards, because pptxgenjs writes
neither and python-pptx has no API for either — both are injected into the packed slide
XML directly.

Every number in the deck comes from `outputs/`; the figures are the committed ones under
`outputs/figures/`, and `assets/` holds the demo screenshots captured from the running
dashboard as the backup the brief asks for.

## Demo

Live: `streamlit run dashboard/app.py`. Backup: slides 21-22 carry the screenshots.
