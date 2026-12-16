<p align="center"><img src="docs/img/banner.svg" alt="Regime Radar: what kind of market are we in today?" width="100%"></p>

<p align="center">
<img alt="Python 3.12" src="https://img.shields.io/badge/python-3.12-0F3D2E?style=flat-square">
<img alt="DuckDB" src="https://img.shields.io/badge/features-DuckDB%20SQL-5B6CFF?style=flat-square">
<img alt="scikit-learn" src="https://img.shields.io/badge/model-Gaussian%20mixture-0F7A5A?style=flat-square">
<img alt="Streamlit" src="https://img.shields.io/badge/app-Streamlit-E5007D?style=flat-square">
<img alt="Tests" src="https://img.shields.io/badge/tests-9%20passing-0F3D2E?style=flat-square">
<a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-5B6CFF?style=flat-square"></a>
</p>

**Regime Radar reads the Indian market's mood every day.** It pulls free market data, builds features with SQL window functions, sorts every trading day into one of four regimes, and then checks, honestly, what Nifty 50 did next.

> Educational project. Not investment advice. The backtest shows a rebound pattern, not a trading edge.

<p align="center"><img src="docs/img/today.png" alt="The Today view: the latest regime, a confidence ring and six key numbers" width="100%"></p>

<p align="center"><img src="docs/img/splash.gif" alt="The splash screen: five bars rise, then the name and credit appear" width="520"><br><sub>The splash screen on load.</sub></p>

## At a glance

| | |
| --- | --- |
| **Trading days classified** | 4,103 (5 Apr 2010 to 16 Dec 2026) |
| **Price rows stored** | 38,031 across 9 series |
| **Features per day** | 8, all from DuckDB window functions |
| **Regimes** | 4, fitted on 2010-2018 only |
| **Out-of-sample days** | everything after 31 Dec 2018 |
| **Latest reading (16 Dec 2026)** | Choppy / transition, 70% sure |
| **Tests** | 9, including a no-look-ahead check |

*Numbers are from the latest run of the model and move as new data arrives.*

## How it works

```mermaid
flowchart LR
    A[Yahoo Finance<br/>9 daily series] --> B{Validate}
    B -->|drop bad rows<br/>flag jumps over 25%| C[(prices.parquet)]
    F[ECB rates via Frankfurter] -.cross-check USD/INR.-> B
    C --> D[DuckDB SQL<br/>8 rolling features]
    D --> E[Gaussian mixture<br/>fitted on 2010 to 2018]
    E --> G[Name the 4 regimes<br/>by fixed rules]
    G --> H[Out-of-sample backtest<br/>bootstrap 90% interval]
    G --> I[Streamlit dashboard]
    H --> I
    J[GitHub Actions<br/>weekday refresh] --> A
```

### How regimes get their names

Cluster numbers are random, so names come from each cluster's average, checked in this order:

```mermaid
flowchart TD
    S[4 clusters, training-period averages] --> R1{Highest volatility?}
    R1 -->|yes| N1[High-volatility stress]
    R1 -->|no| R2{Lowest volatility<br/>and positive 20-day return?}
    R2 -->|yes| N2[Calm uptrend]
    R2 -->|no| R3{Most negative<br/>20-day return?}
    R3 -->|yes| N3[Grinding down]
    R3 -->|no| N4[Choppy / transition]
```

If a rule cannot decide (a tie), the model falls back to generic names rather than guess.

## The four regimes

| Regime | What it means | Days | Share |
| --- | --- | ---: | ---: |
| 🟢 **Calm uptrend** | Prices drifting up with low volatility. | 1,441 | 35% |
| ⚪ **Choppy / transition** | Mixed signals. The market is between moods. | 568 | 14% |
| 🔵 **Grinding down** | Soft and uneasy: prices slipping, some stress. | 1,617 | 39% |
| 🔴 **High-volatility stress** | Big swings and high fear. | 477 | 12% |

A label describes the average of its group, not every day in it. On a given day the label can look odd next to the raw numbers, which is why the dashboard shows both.

## The dashboard

<table>
<tr>
<td width="50%"><img src="docs/img/history.png" alt="History: Nifty 50 with regime shading"><br><b>History.</b> Nifty 50 since 2010, shaded by regime, with a range slider.</td>
<td width="50%"><img src="docs/img/correlations.png" alt="Correlations: rolling 60-day lines"><br><b>Correlations.</b> How closely Nifty moves with USD/INR and the S&amp;P 500.</td>
</tr>
<tr>
<td width="50%"><img src="docs/img/backtest.png" alt="Backtest table"><br><b>Backtest.</b> What happened after each regime, against all days.</td>
<td width="50%"><img src="docs/img/method.png" alt="Method and limits"><br><b>Method &amp; limits.</b> Six plain-English cards on how it works.</td>
</tr>
</table>

Light theme, a left rail on desktop that becomes a top bar on phones, a splash screen, and motion that switches off for anyone who prefers reduced motion.

<p align="center"><img src="docs/img/mobile.png" alt="The dashboard on a phone" width="260"></p>

## What the backtest found

Only days after 31 Dec 2018 count, the period the model never saw. Each row compares Nifty's average forward return with the average over all days. The interval is a 90% bootstrap (1,000 resamples). "Clear of zero" means the interval excludes zero.

| Regime | Ahead | Days | Avg return | Share up | vs all days | 90% interval | Clear of zero? |
| --- | ---: | ---: | ---: | ---: | ---: | --- | :---: |
| Calm uptrend | 5 d | 716 | +0.10% | 51.7% | -0.16% | -0.30% to -0.03% | yes |
| Choppy / transition | 5 d | 241 | +0.58% | 61.4% | +0.32% | +0.05% to +0.58% | yes |
| Grinding down | 5 d | 774 | +0.22% | 57.1% | -0.03% | -0.20% to +0.12% | no |
| High-volatility stress | 5 d | 225 | +0.52% | 59.6% | +0.27% | -0.25% to +0.73% | no |
| Calm uptrend | 20 d | 715 | +0.06% | 59.9% | -0.97% | -1.27% to -0.62% | yes |
| Choppy / transition | 20 d | 239 | +2.08% | 72.0% | +1.05% | +0.59% to +1.50% | yes |
| Grinding down | 20 d | 762 | +1.08% | 57.3% | +0.06% | -0.27% to +0.40% | no |
| High-volatility stress | 20 d | 225 | +2.79% | 72.4% | +1.76% | +0.98% to +2.53% | yes |

**The honest reading.** After high-volatility days, Nifty's next 20 trading days were higher on average than after a typical day. That is a rebound pattern, not a trading signal. It rests on a handful of stress episodes in a mostly rising market, and neighbouring days share most of their window, so the intervals are too narrow. Nothing here shows a reliable edge in direction.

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
├── assets/
│   └── favicon.png           # Browser tab icon
├── data/
│   └── prices.parquet        # Stored daily market prices
├── docs/img/                 # README banner and screenshots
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
├── .streamlit/config.toml    # Light theme
├── app.py                    # Streamlit dashboard
├── LICENSE                   # MIT
├── NOTES.md                  # Research notes and latest data warnings
├── PLAN.md                   # Project plan and decisions
├── pyproject.toml             # Project metadata and dependencies
└── uv.lock                    # Locked dependency versions
```

## Data refresh automation

The GitHub Actions workflow in `.github/workflows/update.yml` runs on a weekday schedule and can also be triggered manually from the Actions tab. It installs the project dependencies, runs the update module, and commits changes to `data/prices.parquet` and `NOTES.md` when either file changes.

The workflow depends on external data availability and GitHub Actions permissions. A scheduled run does not guarantee that a provider has published new market data.

## License

Released under the [MIT License](LICENSE).

## Author

**Built by [Nikhil Chandwani](https://github.com/iamnikhil-adev)**

[LinkedIn](https://www.linkedin.com/in/nikhil-chandwani/) · [Instagram](https://www.instagram.com/i.am.nikhil._/) · [chandwani.n.m@gmail.com](mailto:chandwani.n.m@gmail.com)

---

*Regime Radar is an independent educational project. Market data may be delayed, incomplete or inaccurate. Nothing in this repository should be interpreted as financial advice or a recommendation to buy or sell any security.*

<p align="center">Built by <a href="https://github.com/iamnikhil-adev"><b>Nikhil Chandwani</b></a> · <a href="https://www.linkedin.com/in/nikhil-chandwani/">LinkedIn</a> · <a href="https://www.instagram.com/i.am.nikhil._/">Instagram</a> · <a href="mailto:chandwani.n.m@gmail.com">Email</a></p>
