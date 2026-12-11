# AgriAI: Agricultural Decision Support 🌾

![ci](https://github.com/codewithashish25/Agriculture-AI-Decision-Support/actions/workflows/ci.yml/badge.svg)

A web app that helps farmers make four everyday decisions with machine learning:

| Module | Question it answers | Model |
|---|---|---|
| 🌱 **Crop recommendation** | What should I plant on this soil, in this climate? | Random Forest |
| 🍃 **Disease detection** | What's wrong with this leaf? (with a Grad-CAM heatmap of where the model looked) | MobileNetV2, transfer learning |
| 📈 **Yield prediction** | How much will this crop yield in my district? | Random Forest |
| 💰 **Market price** | What will this commodity sell for at my mandi? | XGBoost |

It's a **FastAPI** backend serving the four models, with a **Next.js + TypeScript** frontend.

<!-- Screenshots: add docs/screenshots/*.png and uncomment
![Home](docs/screenshots/home.png)
-->

---

## Results

Every number below comes from the `metrics.json` file the training run wrote, and the app's **Methodology** page shows the same files. The evaluation is deliberately stricter than a plain random split, because a random split overstates how these models do on new data.

| Module | How it was tested | Result |
|---|---|---|
| Crop recommendation | 5-fold stratified cross-validation, 2,200 rows, 22 crops | **99.5%** accuracy (±0.3%). With 10% noise added to the inputs: 96.1% |
| Yield prediction | **Temporal holdout:** trained on 1997–2011, tested on 2012–2020 | **R² 0.846**, MAE 1.35 t/ha (random split would give 0.955) |
| Yield prediction | **Unseen districts:** 20% of districts held out completely | R² 0.839 |
| Market price | **Temporal holdout:** tested on the 90 days after the training data | **R² 0.850**, MAE ₹601/quintal (random split would give 0.910) |
| Disease detection | **Cross-dataset:** run unchanged on 2,920 real field photos from PlantDoc | **15.8%** top-1, 36.1% top-3 |

### What the results mean

- **Crop:** the 22 crops in this dataset are well separated, so high accuracy is expected rather than remarkable. The noise test is the more informative number.
- **Yield and price:** testing on *later* years than the model was trained on is the honest test for time-series data. The random-split figures are shown only for comparison.
- **Disease:** the model was trained on PlantVillage, which contains single leaves photographed on plain backgrounds. Real field photos (cluttered, several leaves, natural light) are very different, and the cross-dataset score shows that gap directly. To avoid confident wrong answers, the app rejects photos that don't look like a leaf (a vegetation check) or where the model isn't confident.

### Limitations

- The yield data ends in 2015, and tree models can't extrapolate, so yield estimates describe conditions up to 2015.
- The disease model needs retraining on real field images before it's reliable outside studio-style photos.
- Price data covers 2023–2026 and 15 commodities.

---

## Running it locally

**Requires:** Python 3.12, Node.js 20+, and [Git LFS](https://git-lfs.com) (the trained models are stored with it).

### 1. Get the code and models

```bash
git lfs install
git clone https://github.com/codewithashish25/Agriculture-AI-Decision-Support.git
```

See [Models](#models) if you'd rather skip the large yield model.

### 2. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
uvicorn app.main:app --port 8000
```

The API docs are at http://localhost:8000/docs.

### 3. Frontend

```bash
cd frontend
npm install
copy .env.local.example .env.local     # macOS/Linux: cp
npm run dev
```

Open http://localhost:3000.

**On Windows**, once both are set up, `start-agriai.bat` starts both servers and opens the browser for you. See [docs/launcher.md](docs/launcher.md).

---

## Models

Trained models live in `backend/app/models/<module>/` and are stored with **Git LFS**.

| File | Size |
|---|---|
| `crop_recommendation/crop_model.pkl` | 11 MB |
| `disease/disease_model.h5` | 23 MB |
| `market_price/price_model.pkl` | 29 MB |
| `yield_prediction/yield_model.pkl` | **~2 GB** (being reduced, see below) |

To clone **without** the large yield model:

```bash
GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/codewithashish25/Agriculture-AI-Decision-Support.git
cd Agriculture-AI-Decision-Support
git lfs pull --exclude="backend/app/models/yield_prediction/yield_model.pkl"
```

(On Windows PowerShell, run `$env:GIT_LFS_SKIP_SMUDGE=1` first, then `git clone ...`.)

The app works without any model it can't find: that page shows a message, and `/status` reports it as unavailable.

The models were saved with **scikit-learn 1.9.0**, **XGBoost 3.4.1** and **Keras 3.13**, so `requirements.txt` pins those versions.

---

## Project structure

```
backend/
  app/
    main.py            FastAPI app, CORS, loads models at startup
    config.py          model file paths
    routers/           one file per module: /predict/<module>, /options/<module>
    services/          prediction logic for each model
    schemas/           request and response types (Pydantic)
    models/            trained models + metrics.json (Git LFS)
  plantdoc_eval.py     cross-dataset evaluation of the disease model
  tests/               API tests (pytest)
training/              scripts that train all four models (see training/README.md)
frontend/
  app/                 one page per module + methodology page
  components/          sidebar, form fields, notices
  lib/api.ts           typed API client
  types/               TypeScript types matching the API
start-agriai.bat       Windows launcher
stop-agriai.bat        frees ports 8000 and 3000
```

## API

| Method | Path | What it does |
|---|---|---|
| GET | `/health` | Is the API up? |
| GET | `/status` | Which models are available |
| GET | `/metrics` | Evaluation results for every model |
| POST | `/predict/crop` | Recommend crops from soil and climate |
| POST | `/predict/disease` | Diagnose a leaf photo (multipart upload) |
| GET / POST | `/options/yield`, `/predict/yield` | Dropdown values, yield estimate |
| GET / POST | `/options/price`, `/predict/price` | Dropdown values, price estimate |

## Tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest -q
```

Tests that need a model skip themselves when that model isn't downloaded. GitHub Actions runs the backend and training tests and builds the frontend on every push.

## Data sources

Download links and retraining steps are in [training/README.md](training/README.md).

- Crop recommendation: Kaggle crop recommendation dataset (2,200 rows, 22 crops)
- Disease detection: PlantVillage (training), PlantDoc (field evaluation)
- Yield prediction: India Agriculture Crop Production, 1997–2020
- Market price: Agmarknet daily mandi prices, 2023–2026
