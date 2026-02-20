# MLOps Pipeline: Signal Generation from OHLCV Data

A deterministic, containerized MLOps pipeline that computes rolling mean signals from cryptocurrency OHLCV data. Designed for reproducibility, structured logging, and machine-readable metrics output.

## Project Structure

```
.
├── run.py             # Main pipeline script
├── config.yaml        # Configuration (seed, window, version)
├── data.csv           # Input OHLCV dataset (10,000 rows)
├── requirements.txt   # Python dependencies
├── Dockerfile         # Container definition
├── metrics.json       # Example output metrics
├── run.log            # Example execution log
└── README.md          # This file
```

## Dataset

`data.csv` contains 10,000 rows of synthetic BTC/USD OHLCV data generated using Geometric Brownian Motion to simulate realistic cryptocurrency price movement. It covers hourly candles from `2020-01-01` onwards, starting at ~$7,200.

Since the `data.csv` file was not provided even after requesting with the team, if any custom data.csv is to be tested simply replace the file and re-run — the pipeline will work with any CSV that has a `close` column.

Required columns: `timestamp`, `open`, `high`, `low`, `close`, `volume_btc`, `volume_usd`

## Dependencies

- **Python 3.9+**
- pandas==2.1.4
- numpy==1.26.2
- pyyaml==6.0.1

## Setup Instructions

```bash
# Install dependencies
pip install -r requirements.txt
```

## Local Execution

```bash
# Run locally
python run.py --input data.csv --config config.yaml \
    --output metrics.json --log-file run.log
```

## Docker Instructions

```bash
# Build the Docker image
docker build -t mlops-task .

# Run the container
docker run --rm mlops-task
```

## Expected Output

Upon successful execution, `metrics.json` will contain:

```json
{
  "version": "v1",
  "rows_processed": 10000,
  "metric": "signal_rate",
  "value": 0.4954,
  "latency_ms": 127,
  "seed": 42,
  "status": "success"
}
```

> Note: `latency_ms` varies per run; all other fields are deterministic.

## Configuration

`config.yaml` controls pipeline behavior:

| Field   | Description                        |
|---------|------------------------------------|
| seed    | Random seed for reproducibility    |
| window  | Rolling mean window size           |
| version | Pipeline version tag               |

## What It Does

1. Loads 10,000 rows of BTC price data from `data.csv`
2. Calculates a rolling average of the closing price — for every row, it looks at the last 5 closing prices and averages them
3. Generates a signal for each row:
   - `1` = current price is **above** the 5-period average (bullish)
   - `0` = current price is **below or equal** to the average (bearish)
4. Counts how many `1`s there are out of 10,000 rows — that's the `signal_rate` (e.g. `0.4954` means ~49.5% of candles were bullish)
5. Writes the results to `metrics.json` and logs everything to `run.log`

## Pipeline Steps

1. **Config Loading** - Reads and validates `config.yaml`
2. **Seed Setting** - Sets `numpy.random.seed(seed)` for reproducibility
3. **Data Ingestion** - Loads CSV, validates `close` column exists
4. **Rolling Mean** - Computes rolling mean on `close` with configured window
5. **Signal Generation** - Produces binary signal (1 if close > rolling mean, else 0)
6. **Metrics Output** - Writes signal rate and metadata to JSON
7. **Logging** - Full execution trace written to log file

## Error Handling

The pipeline handles these error scenarios gracefully:
- Missing input file
- Invalid CSV format
- Empty input file
- Missing required columns
- Invalid configuration file
