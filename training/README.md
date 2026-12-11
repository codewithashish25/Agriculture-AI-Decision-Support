# Training

The code that produced the four models in `backend/app/models/`. Run these to
retrain from scratch; every script writes its model files **and** the
`metrics.json` the Methodology page shows.

The original training folder was lost in Dec 2026. These scripts were
recovered from the September 2026 development session, so they are the same
code that trained the deployed models, with three exceptions:

- `src/crop_recommendation/utils.py`, `src/market_price/utils.py` and
  `prepare_market_data.py` are rewrites (the originals never left the old
  laptop). `prepare_market_data.py` replaces `combine_market_data.py` and
  `filter_market_data.py`.
- `src/yield_prediction/train.py` no longer hard-codes "2015" as the last test
  year in `metrics.json`; it reads it from the data.

## Folder layout

```
training/
  eval_common.py                 shared metrics and target encoding
  prepare_market_data.py         raw Agmarknet files -> data/market_prices.csv
  build_price_hierarchy.py       state -> district -> market map for the price page
  disease_finetune_colab.py      disease model, two-phase fine-tuning (Colab GPU)
  src/crop_recommendation/       train.py, utils.py
  src/yield_prediction/          train.py, utils.py
  src/market_price/              train.py, utils.py
  data/                          datasets go here (not committed)
  models/                        trained output lands here (not committed)
```

## 1. Set up (once)

Use the same versions as the backend, or the saved models won't load there.

```
cd training
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## 2. Download the datasets into `training/data/`

| Module | Dataset | Save as |
|---|---|---|
| Crop | [Crop Recommendation Dataset](https://www.kaggle.com/datasets/atharvaingle/crop-recommendation-dataset) (Kaggle) | `data/Crop_recommendation.csv` |
| Yield | [India Agriculture Crop Production 1997–2020](https://www.kaggle.com/datasets/pyatakov/india-agriculture-crop-production) (Kaggle) | `data/India Agriculture Crop Production.csv` |
| Price | Agmarknet daily mandi prices: [data.gov.in](https://www.data.gov.in/resource/variety-wise-daily-market-prices-data-commodity) or [agmarknet.gov.in](https://agmarknet.gov.in) | any CSVs in `data/raw_prices/` |
| Disease | [PlantVillage](https://www.kaggle.com/datasets/abdallahalidev/plantvillage-dataset) (Kaggle, use the `color` folder) | in Colab |
| Disease (field test) | [PlantDoc](https://github.com/pratikkayal/PlantDoc-Dataset) (GitHub) | anywhere |

The yield loader also accepts the older 1997–2015 file (`crop_production.csv`).

## 3. Train

Run from `training/` with the venv active. Start with crop: it takes seconds,
so a path problem shows up straight away.

```
python src\crop_recommendation\train.py
python src\yield_prediction\train.py

python prepare_market_data.py --raw data\raw_prices
python build_price_hierarchy.py
python src\market_price\train.py
```

Price is the slow one (about 4 million rows). Each script prints its
evaluation, the old random-split score for comparison, and feature
importance.

What each script evaluates:

| Module | Protocol |
|---|---|
| Crop | 5-fold stratified cross-validation, plus a noise stress test |
| Yield | Train ≤ 2011, test 2012 onwards; 20% of districts held out; random split for comparison only |
| Price | Last 90 days held out; random split for comparison only |
| Disease | Two-phase fine-tuning on PlantVillage; PlantDoc field photos as an independent test (`backend/plantdoc_eval.py`) |

## 4. Put the new models in the app

Copy each module folder from `training\models\` into `backend\app\models\`:

```
robocopy models\crop_recommendation ..\backend\app\models\crop_recommendation /E
robocopy models\yield_prediction    ..\backend\app\models\yield_prediction /E
robocopy models\market_price        ..\backend\app\models\market_price /E
```

Then restart the backend. If a retrained model turns out worse, the old one is
still in Git: `git checkout -- backend/app/models/<module>`.

## Disease model (Colab)

Open a GPU notebook, download PlantVillage with the Kaggle API, set
`DATA_DIR` at the top of `disease_finetune_colab.py` to the `color` folder,
and run it. Download `disease_model.h5`, `class_names.json` and `metrics.json`
from `/content/out` into `backend\app\models\disease\`. Then measure field
accuracy:

```
cd backend
python plantdoc_eval.py --data "path\to\PlantDoc-Dataset"
```

## Tests

`pytest training/tests` checks the two data loaders that were rewritten: date
parsing, column-name matching, unit filtering and year parsing.
