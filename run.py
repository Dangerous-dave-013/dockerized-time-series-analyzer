import argparse
import json
import logging
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml


def setup_logging(log_file: str) -> logging.Logger:
    """Configure logging to both file and stdout."""
    logger = logging.getLogger("mlops_pipeline")
    logger.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s",
                                  datefmt="%Y-%m-%d %H:%M:%S")

    file_handler = logging.FileHandler(log_file, mode="w")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    return logger


def load_config(config_path: str) -> dict:
    """Load and validate the YAML configuration file."""
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(path, "r") as f:
        config = yaml.safe_load(f)

    if config is None:
        raise ValueError("Config file is empty")

    required_keys = {"seed", "window", "version"}
    missing = required_keys - set(config.keys())
    if missing:
        raise ValueError(f"Missing config keys: {missing}")

    if not isinstance(config["seed"], int):
        raise ValueError("Config 'seed' must be an integer")
    if not isinstance(config["window"], int) or config["window"] < 1:
        raise ValueError("Config 'window' must be a positive integer")
    if not isinstance(config["version"], str):
        raise ValueError("Config 'version' must be a string")

    return config


def load_data(input_path: str) -> pd.DataFrame:
    """Load and validate the input CSV file."""
    path = Path(input_path)
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    try:
        df = pd.read_csv(path)
    except pd.errors.ParserError as e:
        raise ValueError(f"Invalid CSV format: {e}")

    if df.empty:
        raise ValueError("Input file is empty (no rows)")

    if "close" not in df.columns:
        raise ValueError(f"Missing required 'close' column. Found columns: {list(df.columns)}")

    return df


def compute_rolling_mean(df: pd.DataFrame, window: int) -> pd.Series:
    """Calculate rolling mean on the close column."""
    return df["close"].rolling(window=window, min_periods=window).mean()


def generate_signals(close: pd.Series, rolling_mean: pd.Series) -> pd.Series:
    """Generate binary signals: 1 if close > rolling_mean, else 0."""
    signals = (close > rolling_mean).astype(int)
    signals[rolling_mean.isna()] = 0
    return signals


def write_metrics(output_path: str, metrics: dict):
    """Write metrics dictionary to a JSON file."""
    with open(output_path, "w") as f:
        json.dump(metrics, f, indent=2)


def write_error_output(output_path: str, version: str, error_message: str):
    """Write error output JSON."""
    error_metrics = {
        "version": version,
        "status": "error",
        "error_message": error_message,
    }
    with open(output_path, "w") as f:
        json.dump(error_metrics, f, indent=2)


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description="MLOps Pipeline: Signal Generation")
    parser.add_argument("--input", required=True, help="Path to input CSV file")
    parser.add_argument("--config", required=True, help="Path to YAML config file")
    parser.add_argument("--output", required=True, help="Path for output metrics JSON")
    parser.add_argument("--log-file", required=True, help="Path for log file")
    return parser.parse_args()


def main():
    args = parse_args()
    logger = setup_logging(args.log_file)
    start_time = time.time()
    version = "v1"  

    try:
        logger.info("Job started")

        config = load_config(args.config)
        seed = config["seed"]
        window = config["window"]
        version = config["version"]
        logger.info(f"Config loaded: seed={seed}, window={window}, version={version}")

        np.random.seed(seed)

        df = load_data(args.input)
        rows_processed = len(df)
        logger.info(f"Data loaded: {rows_processed} rows")

        rolling_mean = compute_rolling_mean(df, window)
        logger.info(f"Rolling mean calculated with window={window}")

        signals = generate_signals(df["close"], rolling_mean)
        logger.info("Signals generated")

        signal_rate = round(float(signals.mean()), 4)
        elapsed_ms = round((time.time() - start_time) * 1000)

        logger.info(f"Metrics: signal_rate={signal_rate}, rows_processed={rows_processed}")

        metrics = {
            "version": version,
            "rows_processed": rows_processed,
            "metric": "signal_rate",
            "value": signal_rate,
            "latency_ms": elapsed_ms,
            "seed": seed,
            "status": "success",
        }

        write_metrics(args.output, metrics)
        logger.info(f"Job completed successfully in {elapsed_ms}ms")

        print(json.dumps(metrics, indent=2))
        sys.exit(0)

    except Exception as e:
        elapsed_ms = round((time.time() - start_time) * 1000)
        logger.error(f"Job failed: {e}")
        write_error_output(args.output, version, str(e))
        sys.exit(1)


if __name__ == "__main__":
    main()
