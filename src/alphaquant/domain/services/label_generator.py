"""
AlphaQuant AI - Label Generator Service

Production-grade quantitative target label generation service for machine learning models.
Generates:
- Future Returns (5, 10, 20, 50 bars horizon)
- Maximum Favorable Excursion (MFE)
- Maximum Adverse Excursion (MAE)
- Take Profit (Hit TP) & Stop Loss (Hit SL) binary targets
Includes strict look-ahead bias prevention and incomplete tail trimming.
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple
import logging
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


class LabelGenerator:
    """
    Service for generating quantitative machine learning target labels from price data.

    Prevents look-ahead bias by strictly isolating future target calculations
    to forward windows [t+1, t+H] and trimming unobservable trailing horizon bars.
    """

    def __init__(
        self,
        default_horizons: Sequence[int] = (5, 10, 20, 50),
        default_tp_pct: float = 0.02,
        default_sl_pct: float = 0.01,
    ) -> None:
        self.default_horizons = list(default_horizons)
        self.default_tp_pct = default_tp_pct
        self.default_sl_pct = default_sl_pct

    def calculate_future_returns(
        self,
        df: pd.DataFrame,
        horizons: Optional[Sequence[int]] = None,
        price_col: str = "close",
    ) -> pd.DataFrame:
        """
        Calculate forward percentage returns for specified horizon bars.

        Formula:
            Future_Return_k = (Price_{t+k} - Price_t) / Price_t

        Args:
            df: Input DataFrame containing price_col.
            horizons: Sequence of forward bar horizons (e.g., 5, 10, 20, 50).
            price_col: Price column name (default: 'close').

        Returns:
            DataFrame containing 'future_return_5', 'future_return_10', etc.
        """
        if price_col not in df.columns:
            raise KeyError(f"Price column '{price_col}' not found in DataFrame")

        target_horizons = list(horizons) if horizons is not None else self.default_horizons
        price = df[price_col]
        returns_df = pd.DataFrame(index=df.index)

        for h in target_horizons:
            if h <= 0:
                raise ValueError(f"Horizon must be a positive integer, got {h}")
            future_price = price.shift(-h)
            returns_df[f"future_return_{h}"] = (future_price - price) / price

        return returns_df

    def calculate_mfe_mae(
        self,
        df: pd.DataFrame,
        horizon: int = 20,
        position_side: str = "LONG",
        high_col: str = "high",
        low_col: str = "low",
        close_col: str = "close",
    ) -> pd.DataFrame:
        """
        Calculate Maximum Favorable Excursion (MFE) and Maximum Adverse Excursion (MAE).

        Formulas for LONG:
            MFE_t = (Max(High_{t+1:t+H}) - Close_t) / Close_t
            MAE_t = (Close_t - Min(Low_{t+1:t+H})) / Close_t

        Formulas for SHORT:
            MFE_t = (Close_t - Min(Low_{t+1:t+H})) / Close_t
            MAE_t = (Max(High_{t+1:t+H}) - Close_t) / Close_t

        Args:
            df: DataFrame containing high, low, close columns.
            horizon: Forward lookahead window H.
            position_side: 'LONG' or 'SHORT'.
            high_col: High price column.
            low_col: Low price column.
            close_col: Close price column.

        Returns:
            DataFrame containing 'mfe_{horizon}' and 'mae_{horizon}'.
        """
        for col in [high_col, low_col, close_col]:
            if col not in df.columns:
                raise KeyError(f"Column '{col}' not found in DataFrame")

        high = df[high_col]
        low = df[low_col]
        close = df[close_col]

        # Shift forward by 1 bar to start lookahead window at t+1 (no current bar leakage)
        # Using rolling window over inverted series to look into the future
        indexer = pd.api.indexers.FixedForwardWindowIndexer(window_size=horizon)
        
        future_max_high = high.shift(-1).rolling(window=indexer, min_periods=horizon).max()
        future_min_low = low.shift(-1).rolling(window=indexer, min_periods=horizon).min()

        side_upper = position_side.upper()
        if side_upper == "LONG":
            mfe = (future_max_high - close) / close
            mae = (close - future_min_low) / close
        elif side_upper == "SHORT":
            mfe = (close - future_min_low) / close
            mae = (future_max_high - close) / close
        else:
            raise ValueError(f"Invalid position_side '{position_side}', must be 'LONG' or 'SHORT'")

        res_df = pd.DataFrame(
            {
                f"mfe_{horizon}": mfe,
                f"mae_{horizon}": mae,
            },
            index=df.index,
        )
        return res_df

    def calculate_tp_sl_hits(
        self,
        df: pd.DataFrame,
        horizon: int = 20,
        tp_pct: Optional[float] = None,
        sl_pct: Optional[float] = None,
        position_side: str = "LONG",
        high_col: str = "high",
        low_col: str = "low",
        close_col: str = "close",
    ) -> pd.DataFrame:
        """
        Calculate binary targets indicating whether Take Profit (TP) or Stop Loss (SL)
        target level was hit first within forward horizon H.

        Args:
            df: DataFrame containing high, low, close columns.
            horizon: Forward window H.
            tp_pct: Take Profit percentage (e.g. 0.02 = +2%).
            sl_pct: Stop Loss percentage (e.g. 0.01 = -1%).
            position_side: 'LONG' or 'SHORT'.
            high_col: High price column.
            low_col: Low price column.
            close_col: Close price column.

        Returns:
            DataFrame containing 'hit_tp', 'hit_sl', and 'first_hit' ('TP', 'SL', 'NONE').
        """
        for col in [high_col, low_col, close_col]:
            if col not in df.columns:
                raise KeyError(f"Column '{col}' not found in DataFrame")

        target_tp = tp_pct if tp_pct is not None else self.default_tp_pct
        target_sl = sl_pct if sl_pct is not None else self.default_sl_pct

        highs = df[high_col].values
        lows = df[low_col].values
        closes = df[close_col].values
        n = len(df)

        hit_tp = np.zeros(n, dtype=int)
        hit_sl = np.zeros(n, dtype=int)
        first_hit = np.full(n, "NONE", dtype=object)

        side_upper = position_side.upper()

        for i in range(n - horizon):
            entry_price = closes[i]

            if side_upper == "LONG":
                tp_price = entry_price * (1.0 + target_tp)
                sl_price = entry_price * (1.0 - target_sl)
            else:
                tp_price = entry_price * (1.0 - target_tp)
                sl_price = entry_price * (1.0 + target_sl)

            # Evaluate forward bars [i+1 : i+1+horizon]
            for step in range(1, horizon + 1):
                curr_high = highs[i + step]
                curr_low = lows[i + step]

                tp_reached = (curr_high >= tp_price) if side_upper == "LONG" else (curr_low <= tp_price)
                sl_reached = (curr_low <= sl_price) if side_upper == "LONG" else (curr_high >= sl_price)

                if tp_reached and sl_reached:
                    # Both hit in same bar -> conservative: consider SL hit
                    hit_sl[i] = 1
                    first_hit[i] = "SL"
                    break
                elif tp_reached:
                    hit_tp[i] = 1
                    first_hit[i] = "TP"
                    break
                elif sl_reached:
                    hit_sl[i] = 1
                    first_hit[i] = "SL"
                    break

        # Incomplete tail is set to 0/NONE
        res_df = pd.DataFrame(
            {
                f"hit_tp_{horizon}": hit_tp,
                f"hit_sl_{horizon}": hit_sl,
                f"first_hit_{horizon}": first_hit,
            },
            index=df.index,
        )

        return res_df

    def generate_all_labels(
        self,
        df: pd.DataFrame,
        horizons: Optional[Sequence[int]] = None,
        tp_pct: Optional[float] = None,
        sl_pct: Optional[float] = None,
        position_side: str = "LONG",
        trim_incomplete_tail: bool = True,
    ) -> pd.DataFrame:
        """
        Generate complete quantitative label dataset (Future Returns 5/10/20/50, MFE, MAE, Hit TP, Hit SL).

        Args:
            df: Input OHLCV DataFrame.
            horizons: Target horizons (default: 5, 10, 20, 50).
            tp_pct: Take profit percentage decimal.
            sl_pct: Stop loss percentage decimal.
            position_side: 'LONG' or 'SHORT'.
            trim_incomplete_tail: If True, drops unobservable trailing rows at the end of the series
                                  where future lookahead extends beyond current dataset length.

        Returns:
            DataFrame containing all target label columns.
        """
        target_horizons = list(horizons) if horizons is not None else self.default_horizons
        max_horizon = max(target_horizons)

        label_frames: List[pd.DataFrame] = []

        # 1. Future Returns (5, 10, 20, 50)
        returns_df = self.calculate_future_returns(df, horizons=target_horizons)
        label_frames.append(returns_df)

        # 2. MFE & MAE for key horizons
        for h in target_horizons:
            mfe_mae_df = self.calculate_mfe_mae(df, horizon=h, position_side=position_side)
            label_frames.append(mfe_mae_df)

            tp_sl_df = self.calculate_tp_sl_hits(df, horizon=h, tp_pct=tp_pct, sl_pct=sl_pct, position_side=position_side)
            label_frames.append(tp_sl_df)

        labels_df = pd.concat(label_frames, axis=1)

        # 3. Look-Ahead Bias Prevention: Trim incomplete tail
        if trim_incomplete_tail and len(labels_df) > max_horizon:
            labels_df = labels_df.iloc[:-max_horizon]
            logger.info(f"Trimmed trailing {max_horizon} incomplete rows to prevent look-ahead bias")

        return labels_df


__all__ = ["LabelGenerator"]
