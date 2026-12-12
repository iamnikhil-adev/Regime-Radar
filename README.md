# Regime Radar

**A daily market-regime dashboard for the Indian market, built with Python, DuckDB SQL, scikit-learn and Streamlit.**

Regime Radar studies the market's changing behaviour by grouping historical trading days into four interpretable regimes. It combines price trends, volatility, India VIX, currency movements and cross-market relationships to provide context for the current Nifty 50 environment.

The project also evaluates what happened after each regime in a strictly out-of-sample period. The goal is to explore market behaviour transparently—not to generate buy/sell calls or claim a predictive trading edge.

---

## What it does

- **Daily market snapshot** — identifies the latest Nifty 50 regime and shows the model's assignment confidence.
- **Plain-English context** — explains recent Nifty returns, volatility, drawdown, India VIX and USD/INR movement.
- **Historical regime map** — overlays regime periods on the Nifty 50 history.
- **Cross-market correlations** — tracks rolling relationships between Nifty and USD/INR, and Nifty and the S&P 500.
- **Out-of-sample analysis** — compares Nifty forward returns over 5 and 20 trading days across regimes against the all-days baseline.
- **Data checks** — flags unusually large daily price moves and cross-checks recent USD/INR data against ECB reference rates where available.
- **Automated refresh** — a GitHub Actions workflow checks for updated market data on weekdays and commits changed data and generated warnings.

## Market regimes

The model groups days into four labels based on the average characteristics of each cluster:

| Regime | Plain-English interpretation |
| --- | --- |
| Calm uptrend | Prices drifting up with relatively low volatility. |
| Choppy / transition | Mixed signals; the market is between moods. |
| Grinding down | Prices slipping, with some market stress. |
| High-volatility stress | Large swings and elevated volatility. |

These labels are descriptive summaries of clusters learned during the training period. A label is not a forecast, and an individual day may not match every part of its regime's typical profile.

## Dashboard

The Streamlit app is organised into five views:

| View | What you'll find |
| --- | --- |
| **Today** | Latest regime, assignment confidence, key market metrics and a plain-English summary. |
| **History** | Nifty 50 history with coloured regime periods and an interactive date range. |
| **Correlations** | Rolling 60-day Nifty/USD-INR and Nifty/S&P 500 correlations. |
| **Backtest** | Forward 5- and 20-trading-day returns by regime, compared with the all-days average. |
| **Method & limits** | Data, feature engineering, model choices and known limitations. |

## Methodology

### 1. Data collection

Daily adjusted closing prices are collected with [yfinance](https://github.com/ranaroussi/yfinance). The configured instruments are:

| Series | Yahoo Finance symbol |
| --- | --- |
| Nifty 50 | `^NSEI` |
| S&P 500 | `^GSPC` |
| India VIX | `^INDIAVIX` |
| Gold futures | `GC=F` |
| Crude oil futures | `CL=F` |
| USD/INR | `INR=X` |
| EUR/USD | `EURUSD=X` |
| Nifty IT | `^CNXIT` |
| Nifty Pharma | `^CNXPHARMA` |

The data is stored in long format (`date`, `ticker`, `close`) in `data/prices.parquet`. The configured history begins on 1 January 2010. The Nifty 50 trading calendar is used as the date spine; other markets are forward-filled for at most three rows to accommodate different market holidays.

The update process removes missing and non-positive prices, resolves duplicate date/ticker rows, and flags unusually large one-day moves. Flagged observations are **kept** rather than silently discarded. USD/INR is compared with [Frankfurter](https://www.frankfurter.app/) ECB reference-rate data over the latest 60 available days when the service is reachable.

### 2. Feature engineering with DuckDB

The SQL pipeline in `sql/features.sql` builds one feature row per Nifty trading day:

- 20-trading-day Nifty return
- 20-day annualised realised volatility
- Drawdown from the rolling 60-day high
- India VIX level
- 20-day USD/INR change
- 60-day Nifty/USD-INR correlation
- 60-day Nifty/S&P 500 correlation
- 20-day gold return

Rolling features are only emitted once their full observation window is available. Forward Nifty returns over 5 and 20 trading days are also calculated for evaluation; **they are not model inputs**.

### 3. Regime classification

The model uses a scikit-learn `GaussianMixture` with four components and full covariance. A `StandardScaler` and the mixture model are fitted only on observations dated on or before **31 December 2018**. The fitted model is then applied to the full feature history.

Regime names are assigned from cluster averages in the training period using fixed rules, rather than relying on arbitrary cluster IDs. The dashboard also reports the maximum cluster probability as the model's assignment confidence.

### 4. Out-of-sample evaluation

The out-of-sample period starts after **31 December 2018**. For each regime, the backtest reports Nifty forward returns over 5 and 20 trading days, including:

- Number of observations
- Mean and median forward return
- Share of positive forward returns
- All-days mean return as a baseline
- Difference from the all-days mean
- A 90% bootstrap interval based on 1,000 resamples

The app also exposes in-sample results separately for context. They are not the primary evaluation because the model was fitted using those observations.

## Important limitations

- **Not investment advice.** Regime Radar is an educational research project, not a trading system or investment recommendation.
- **No demonstrated trading edge.** Differences in historical forward returns do not establish that a regime can predict future returns or be used profitably.
- **Overlapping windows.** Adjacent observations share much of their 5- or 20-day forward-return window. The bootstrap intervals do not account for this dependence and may be too narrow.
- **One market and one model fit.** The analysis focuses on Nifty 50 and the model is fitted once on data through 2018; it is not retrained every day.
- **Cluster labels are approximate.** Labels describe training-period cluster averages. Today's actual feature values may differ from those averages.
- **Free data can be delayed or incorrect.** Yahoo Finance and external reference-rate services may change, omit or revise observations. Data checks reduce some risks but do not guarantee accuracy.
- **Historical results are not forecasts.** Market structure and relationships can change; past patterns may not repeat.

For the project's implementation decisions, current data warnings and additional discussion of results, see [NOTES.md](NOTES.md) and [PLAN.md](PLAN.md).

## Tech stack

- **Python 3.12**
- **Streamlit** — interactive dashboard
- **Pandas / PyArrow** — data handling and Parquet storage
- **DuckDB** — SQL-based feature engineering
- **scikit-learn** — scaling and Gaussian Mixture clustering
- **Plotly** — interactive charts
- **yfinance / Requests** — market data retrieval and reference-rate checks
- **uv** — Python dependency and environment management
- **GitHub Actions** — scheduled weekday data updates
- **pytest** — automated tests

## Getting started

### Prerequisites

- Python 3.12
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Git

### 1. Clone the repository

```bash
git clone https://github.com/iamnikhil-adev/regime-radar.git
cd regime-radar
```

### 2. Install dependencies

```bash
uv sync
```

### 3. Run the dashboard

```bash
uv run streamlit run app.py
```

Streamlit will print a local URL (typically http://localhost:8501) to open in your browser.

The repository includes a Parquet dataset at `data/prices.parquet`, so you can run the dashboard without first downloading the full history again.

### Refresh market data manually

To download and validate the latest available data, update the Parquet dataset and refresh the generated data-warning section in `NOTES.md`:

```bash
uv run python -m regime_radar.update
```

This command requires network access to the configured data sources. It keeps the existing dataset if the download fails or a required series is missing.

### Run tests

```bash
uv run pytest
```

## Repository structure

```text
regime-radar/
├── .github/
│   └── workflows/
│       └── update.yml        # Scheduled weekday data refresh
├── data/
│   └── prices.parquet        # Stored daily market prices
├── regime_radar/
│   ├── config.py             # Paths, tickers and model settings
│   ├── fetch.py              # Downloading and validating market data
│   ├── update.py             # Data update entry point
│   ├── features.py           # DuckDB feature pipeline
│   ├── regimes.py            # Scaling, clustering and regime labels
│   └── backtest.py           # Forward-return evaluation
├── sql/
│   └── features.sql          # Rolling and forward feature calculations
├── tests/                    # Unit tests
├── app.py                    # Streamlit dashboard
├── NOTES.md                  # Research notes and latest data warnings
├── PLAN.md                   # Project plan and decisions
├── pyproject.toml             # Project metadata and dependencies
└── uv.lock                    # Locked dependency versions
```

## Data refresh automation

The GitHub Actions workflow in `.github/workflows/update.yml` runs on a weekday schedule and can also be triggered manually from the Actions tab. It installs the project dependencies, runs the update module, and commits changes to `data/prices.parquet` and `NOTES.md` when either file changes.

The workflow depends on external data availability and GitHub Actions permissions. A scheduled run does not guarantee that a provider has published new market data.

## Author

**Nikhil Chandwani**

- GitHub: [@iamnikhil-adev](https://github.com/iamnikhil-adev)

---

*Regime Radar is an independent educational project. Market data may be delayed, incomplete or inaccurate. Nothing in this repository should be interpreted as financial advice or a recommendation to buy or sell any security.*
