# Unstuck.fm

**An explainable hybrid recommender for music discovery using metadata and audio features.**

Live at: [unstuck.blizztr.com](https://unstuck.blizztr.com)

![Controls tab](docs/controls.png)
![Player tab](docs/player.png)

Unstuck.fm is a transparent next-track music recommender. Rather than hiding its
behaviour behind a black-box feed, it exposes the basis of each recommendation
and lets the listener influence how the next track should relate to the current
one.

## Features

- Two-stage genre navigation: stay close to the current genre, or drift toward related genres based on shared tags
- Hybrid similarity scoring across metadata, timbre, rhythm, and energy
- Live recommendation summary revealing the logic behind every track transition
- Custom layered SVG waveform, generated per track
- Listening history with the ability to revisit and replay past recommendations

## Project Aim

Unstuck.fm investigates how a music recommender can help listeners move beyond
repetitive listening patterns while still preserving continuity,
interpretability, and user agency. The implemented system combines a two-stage
genre navigation policy, weighted hybrid similarity scoring, user-adjustable
recommendation controls, and a recommendation summary shown directly in the
interface.

## The Dataset

### Sources and Licensing

The dataset draws from openly licensed music sources, primarily Jamendo and
the Internet Archive / Netlabels. Every track is released under a Creative
Commons license, and the original license type, license URL, and source are
preserved per track in `dataset.json`. Attribution for each track is shown in
the Player's track information popover.

### Genres and Scale

The dataset contains 207 tracks across 8 genres: ambient, house, folk, jazz,
rock, electronic, techno, and drum and bass.

## How It Works

The recommender is content-based and uses a hybrid similarity model.

### Genre Navigation

Each recommendation step first decides whether to stay within the current
genre or drift toward a related one. This decision is weighted by a
genre-closeness matrix, computed from the Jaccard similarity of tag sets
shared between genres. Genres with more overlapping tags are more likely
drift targets. The strength of this stay/drift behaviour is controlled by the
Genre Navigation slider.

### Similarity Scoring

Once a target genre is chosen, candidate tracks within it are ranked using
four weighted similarity components: metadata similarity from tag overlap,
timbre similarity from MFCC and delta-MFCC vectors, rhythm similarity from
tempo and beat-interval vectors, and energy similarity from RMS-based energy
vectors. These features are extracted offline using librosa, normalised at
runtime against precomputed global statistics, and combined into a single
hybrid score that determines the final ranking.

## Using Unstuck.fm

### The Player

The Player shows the current track's artwork, title, and artist alongside
a custom waveform with click-to-seek and drag scrubbing. Below the waveform, the recommendation summary traces the full path
from your controls to the final track selection: the weighting applied,
the genre decision, and how each similarity component scored.

### Controls

The Controls tab lets you adjust how the next track is chosen. A Genre Preset sets
the starting genre. The Genre Navigation slider controls how likely the
system is to stay within that genre or drift to a related one. The
Similarity Preferences sliders (Energy, Tags, Rhythm, and Timbre) adjust
how much each dimension influences which track comes next. The Surprise
toggle introduces more varied selection from the top-ranked candidates rather
than always picking the closest match.

### History

The History view shows the sequence of tracks played during the session,
allowing past recommendations to be revisited, selected, and replayed.

### About

The About tab explains the project's rationale, recommendation logic, and
open music sources in plain language.

## Tech Stack

### Backend
- Python
- Flask

### Frontend
- React
- Vite
- JavaScript / JSX
- CSS

### Audio Feature Extraction and Similarity
- NumPy
- librosa

## Repository Structure

```text
unstuck.fm/
├── backend/
│   ├── mir/
│   │   └── normaliser.py
│   ├── loaders.py
│   ├── selection.py
│   ├── server.py
│   ├── similarity.py
│   └── utils.py
├── data/
│   ├── datasets/
│   ├── eval_outputs/
│   ├── features/
│   ├── manifests/
│   └── peaks/
├── docs/
├── frontend/
│   ├── src/
│   ├── package.json
│   └── vite.config.js
├── scripts/
│   ├── evaluation/
│   ├── pipeline/
│   ├── prototype/
│   └── waveform/
├── .gitignore
├── dataset.json
├── DATASET_VERSION.txt
├── LICENSE
├── README.md
├── requirements-dev.txt
├── requirements-eval.txt
└── requirements.txt
```

`backend/` contains only the files needed to run the Flask app — this is what
gets deployed. `data/features/` and `data/peaks/` each contain one
subfolder/file per track (207 of each). `scripts/` contains the pipeline used
to add new tracks, the evaluation tools used to produce the results in
`data/eval_outputs/`, and earlier prototype-stage files kept for reference.

## Running Locally

### Setup

```bash
git clone https://github.com/blizztr/unstuck.fm
cd unstuck.fm

python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # macOS / Linux

pip install -r requirements.txt

cd frontend
npm install
cd ..
```

### Run

Use two terminals — one for the Flask backend, one for the React frontend.

**Terminal 1 — backend** (from the project root):
```bash
python backend/server.py
```

**Terminal 2 — frontend**:
```bash
cd frontend
npm run dev
```

Then open the local frontend URL shown by Vite, typically
`http://localhost:5173/`.

### Requirements Files

`requirements.txt` — the minimal runtime dependencies (Flask, flask-cors,
numpy) used by the deployed backend.

`requirements-dev.txt` — a snapshot of the full local development
environment, including the plotting and evaluation libraries used by the
scripts in `scripts/`.

`requirements-eval.txt` — dependencies for feature extraction and evaluation
on a separate machine used during development.

## Adding New Tracks

1. Add the track's metadata to `dataset.json` and update `DATASET_VERSION.txt`
2. Cache the audio with `scripts/pipeline/cache_audio_from_csv.py`
3. Extract MIR features with the `extract_*_from_cache.py` scripts
4. Refit the three normalisers — `fit_normaliser.py`, `fit_rhythm_normaliser.py`, `fit_energy_normaliser.py`
5. Generate waveform peaks with `scripts/pipeline/generate_peaks.py --track_id <id>`

All pipeline scripts are run from the project root, for example:

```bash
python scripts/pipeline/generate_peaks.py --track_id 1393688
```

Some Internet Archive tracks use M4A/MP4 container audio, so `ffmpeg` should
be installed and available on your system PATH for feature extraction and
waveform generation. This is not required for running the main application
with the committed `dataset.json`, feature files, and peaks files.

## API Overview

- `/api/tracks`
- `/api/play_first`
- `/api/next_track`
- `/api/peaks/<track_id>`

## Technical References

1. Davis, S. and Mermelstein, P. (1980) "Comparison of parametric representations for monosyllabic word recognition in continuously spoken sentences," *IEEE Transactions on Acoustics, Speech, and Signal Processing*, 28(4), pp. 357-366.
2. Jaccard, P. (1901) "Étude comparative de la distribution florale dans une portion des Alpes et des Jura," *Bulletin de la Société Vaudoise des Sciences Naturelles*, 37, pp. 547-579.
3. McFee, B. et al. (2015) "librosa: Audio and Music Signal Analysis in Python," *Proceedings of the 14th Python in Science Conference*, pp. 18-25.

## License

The code in this repository is licensed under the MIT License — see [LICENSE](LICENSE).

The music dataset consists of tracks sourced from Jamendo and the Internet
Archive, each under their own Creative Commons license. Original licensing
and attribution for each track is preserved in `dataset.json` and displayed
per track in the Player's track information popover.
