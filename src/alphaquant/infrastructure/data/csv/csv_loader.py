"""
AlphaQuant AI - CSV Loader Engine

Production-grade CSV ingestion loader supporting raw CSV parsing, delimiter auto-detection,
validation, automated cleaning, and conversion to ORM/Domain MarketCandle entities.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import List, Optional, Tuple, Union
import io
import logging
import pandas as pd

from alphaquant.infrastructure.data.csv.cleaner import CSVDataCleaner
from alphaquant.infrastructure.data.csv.validator import CSVDataValidator, IngestionValidationReport
from alphaquant.infrastructure.persistence.database.market_data_models import MarketCandle
from alphaquant.shared.utils import TIMEZONE_UTC, parse_datetime

logger = logging.getLogger(__name__)


@dataclass
class CSVLoaderConfig:
    """
    Configuration options for CSV file loading and ingestion pipeline.
    """

    symbol: str = "UNKNOWN"
    exchange: str = "NASDAQ"
    interval: str = "1d"
    source_tz: str = "UTC"
    target_tz: str = TIMEZONE_UTC
    delimiter: Optional[str] = None  # None for auto-detection
    encoding: str = "utf-8"
    auto_clean: bool = True
    fill_gaps: bool = False
    timestamp_col: str = "timestamp"


class CSVLoader:
    """
    CSV Loader and Ingestion Manager.
    """

    def __init__(
        self,
        validator: Optional[CSVDataValidator] = None,
        cleaner: Optional[CSVDataCleaner] = None,
    ) -> None:
        self.validator = validator or CSVDataValidator()
        self.cleaner = cleaner or CSVDataCleaner()

    def detect_delimiter(self, source: Union[str, Path, io.IOBase]) -> str:
        """
        Auto-detect CSV delimiter (comma, tab, semicolon, pipe).

        Args:
            source: File path, path object, or string buffer.

        Returns:
            Detected delimiter character (default: ',').
        """
        sample = ""
        if isinstance(source, (str, Path)):
            path = Path(source)
            if path.exists():
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    sample = "".join([f.readline() for _ in range(5)])
        elif isinstance(source, io.IOBase):
            pos = source.tell()
            sample = source.read(2048)  # type: ignore[assignment]
            source.seek(pos)

        if "\t" in sample:
            return "\t"
        if ";" in sample:
            return ";"
        if "|" in sample:
            return "|"
        return ","

    def load_raw_csv(
        self,
        source: Union[str, Path, io.IOBase],
        delimiter: Optional[str] = None,
        encoding: str = "utf-8",
    ) -> pd.DataFrame:
        """
        Read raw CSV file into a pandas DataFrame.

        Args:
            source: Path to file or StringIO buffer.
            delimiter: Specific delimiter string or None for auto-detect.
            encoding: Text encoding.

        Returns:
            Raw pandas DataFrame.
        """
        delim = delimiter or self.detect_delimiter(source)
        logger.info(f"Reading CSV data using delimiter '{delim}'")
        df = pd.read_csv(source, sep=delim, encoding=encoding)
        return df

    def load_ohlcv(
        self,
        source: Union[str, Path, io.IOBase],
        config: Optional[CSVLoaderConfig] = None,
    ) -> Tuple[pd.DataFrame, IngestionValidationReport]:
        """
        Load, validate, clean, and process OHLCV data from CSV.

        Args:
            source: File path or buffer.
            config: Optional CSVLoaderConfig options.

        Returns:
            Tuple of (cleaned_pd_DataFrame, IngestionValidationReport).
        """
        cfg = config or CSVLoaderConfig()

        # 1. Load Raw CSV
        df_raw = self.load_raw_csv(source, delimiter=cfg.delimiter, encoding=cfg.encoding)

        # 2. Standardize column names
        df = self.cleaner.standardize_columns(df_raw)

        # 3. Add symbol column if missing
        if "symbol" not in df.columns:
            df["symbol"] = cfg.symbol
        if "exchange" not in df.columns:
            df["exchange"] = cfg.exchange

        # 4. Initial Validation
        report = self.validator.run_full_validation(df, interval=cfg.interval)

        # 5. Cleaning Pipeline
        if cfg.auto_clean:
            df = self.cleaner.run_pipeline(
                df,
                interval=cfg.interval,
                source_tz=cfg.source_tz,
                fill_gaps=cfg.fill_gaps,
            )

        logger.info(f"Successfully ingested {len(df)} OHLCV rows for symbol '{cfg.symbol}'")
        return df, report

    def load_candles(
        self,
        source: Union[str, Path, io.IOBase],
        config: Optional[CSVLoaderConfig] = None,
    ) -> List[MarketCandle]:
        """
        Load CSV data and instantiate a list of domain/ORM MarketCandle entities.

        Args:
            source: File path or buffer.
            config: Optional CSVLoaderConfig options.

        Returns:
            List of validated MarketCandle ORM instances.
        """
        cfg = config or CSVLoaderConfig()
        df, _ = self.load_ohlcv(source, config=cfg)

        candles: List[MarketCandle] = []
        for _, row in df.iterrows():
            candle = MarketCandle(
                symbol=str(row.get("symbol", cfg.symbol)).upper(),
                exchange=str(row.get("exchange", cfg.exchange)).upper(),
                interval=cfg.interval,
                timestamp=parse_datetime(row["timestamp"], tz=cfg.target_tz),
                open=Decimal(str(row["open"])),
                high=Decimal(str(row["high"])),
                low=Decimal(str(row["low"])),
                close=Decimal(str(row["close"])),
                volume=Decimal(str(row["volume"])),
                quote_volume=Decimal(str(row.get("quote_volume", 0.0))),
                vwap=Decimal(str(row["vwap"])) if "vwap" in row and pd.notnull(row["vwap"]) else None,
                trades_count=int(row["trades_count"]) if "trades_count" in row and pd.notnull(row["trades_count"]) else None,
                is_final=True,
            )
            candles.append(candle)

        logger.info(f"Constructed {len(candles)} MarketCandle ORM entities")
        return candles


__all__ = [
    "CSVLoaderConfig",
    "CSVLoader",
]
