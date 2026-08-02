"""
Unit tests for LabelGenerator service and look-ahead bias prevention.
"""

import numpy as np
import pandas as pd
import pytest

from alphaquant.domain.services.label_generator import LabelGenerator


@pytest.fixture
def sample_ohlcv_dataframe() -> pd.DataFrame:
    dates = pd.date_range("2026-08-01", periods=100, freq="1D")
    np.random.seed(42)
    close = 100.0 + np.cumsum(np.random.normal(0, 1, 100))
    high = close + np.random.uniform(0.5, 2.0, 100)
    low = close - np.random.uniform(0.5, 2.0, 100)
    open_p = close + np.random.uniform(-0.5, 0.5, 100)
    volume = np.random.uniform(1000, 5000, 100)

    return pd.DataFrame(
        {
            "open": open_p,
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
        },
        index=dates,
    )


class TestLabelGenerator:
    def test_calculate_future_returns(self, sample_ohlcv_dataframe: pd.DataFrame) -> None:
        generator = LabelGenerator(default_horizons=[5, 10, 20, 50])
        returns_df = generator.calculate_future_returns(sample_ohlcv_dataframe)

        assert isinstance(returns_df, pd.DataFrame)
        assert "future_return_5" in returns_df.columns
        assert "future_return_10" in returns_df.columns
        assert "future_return_20" in returns_df.columns
        assert "future_return_50" in returns_df.columns

        # Verify exact return calculation at index 0 for horizon 5
        c0 = sample_ohlcv_dataframe["close"].iloc[0]
        c5 = sample_ohlcv_dataframe["close"].iloc[5]
        expected_ret5 = (c5 - c0) / c0
        assert returns_df["future_return_5"].iloc[0] == pytest.approx(expected_ret5)

    def test_calculate_mfe_mae(self, sample_ohlcv_dataframe: pd.DataFrame) -> None:
        generator = LabelGenerator()
        mfe_mae_df = generator.calculate_mfe_mae(sample_ohlcv_dataframe, horizon=10, position_side="LONG")

        assert isinstance(mfe_mae_df, pd.DataFrame)
        assert "mfe_10" in mfe_mae_df.columns
        assert "mae_10" in mfe_mae_df.columns

        valid_mfe = mfe_mae_df["mfe_10"].dropna()
        valid_mae = mfe_mae_df["mae_10"].dropna()
        # For Long, MFE measures highest high in future, MAE measures lowest low in future
        assert (valid_mfe >= -0.5).all()
        assert (valid_mae >= -0.5).all()

    def test_calculate_tp_sl_hits(self, sample_ohlcv_dataframe: pd.DataFrame) -> None:
        generator = LabelGenerator()
        hits_df = generator.calculate_tp_sl_hits(
            sample_ohlcv_dataframe, horizon=10, tp_pct=0.02, sl_pct=0.01, position_side="LONG"
        )

        assert isinstance(hits_df, pd.DataFrame)
        assert "hit_tp_10" in hits_df.columns
        assert "hit_sl_10" in hits_df.columns
        assert "first_hit_10" in hits_df.columns

        valid_hits = hits_df["first_hit_10"].isin(["TP", "SL", "NONE"])
        assert valid_hits.all()

    def test_generate_all_labels_and_trim_lookahead_tail(self, sample_ohlcv_dataframe: pd.DataFrame) -> None:
        generator = LabelGenerator(default_horizons=[5, 10, 20, 50])
        labels_df = generator.generate_all_labels(
            sample_ohlcv_dataframe,
            horizons=[5, 10, 20, 50],
            trim_incomplete_tail=True,
        )

        # 100 rows minus max horizon (50) = 50 rows remaining
        assert len(labels_df) == 50
        assert "future_return_50" in labels_df.columns
        assert "mfe_50" in labels_df.columns
        assert "hit_tp_50" in labels_df.columns
        # None of the trimmed rows should contain NaNs due to incomplete forward windows
        assert not labels_df["future_return_50"].isnull().any()
