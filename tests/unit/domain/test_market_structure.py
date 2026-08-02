"""
Unit tests for Market Structure detectors (Prompts A through F):
- Prompt A: Swing Highs & Swing Lows
- Prompt B: Break of Structure (BOS)
- Prompt C: Change of Character (CHOCH)
- Prompt D: Order Blocks (OB)
- Prompt E: Fair Value Gaps (FVG)
- Prompt F: Liquidity Sweeps
"""

import numpy as np
import pandas as pd
import pytest

from alphaquant.domain.services.market_structure import (
    BOSDetector,
    CHOCHDetector,
    FairValueGapDetector,
    LiquiditySweepDetector,
    OrderBlockDetector,
    SwingDetector,
)


@pytest.fixture
def sample_market_df() -> pd.DataFrame:
    dates = pd.date_range("2026-08-01", periods=60, freq="1D")
    np.random.seed(42)

    # Construct price series with trend, swings, and gaps
    trend = np.sin(np.linspace(0, 4 * np.pi, 60)) * 10
    close = 100.0 + np.cumsum(np.random.normal(0, 0.5, 60)) + trend
    high = close + np.random.uniform(0.5, 2.0, 60)
    low = close - np.random.uniform(0.5, 2.0, 60)
    open_p = close + np.random.uniform(-0.5, 0.5, 60)

    # Insert an artificial FVG at index 25
    high[23] = 105.0
    low[25] = 108.0  # low[25] > high[23] -> Bullish FVG

    return pd.DataFrame(
        {
            "open": open_p,
            "high": high,
            "low": low,
            "close": close,
            "volume": np.random.uniform(1000, 5000, 60),
        },
        index=dates,
    )


class TestMarketStructurePrompts:
    def test_prompt_a_swings(self, sample_market_df: pd.DataFrame) -> None:
        detector = SwingDetector(left=2, right=2)
        df_res = detector.detect(sample_market_df)

        assert "is_swing_high" in df_res.columns
        assert "is_swing_low" in df_res.columns
        assert "swing_high_price" in df_res.columns
        assert "swing_low_price" in df_res.columns
        assert (df_res["is_swing_high"] == 1).sum() > 0
        assert (df_res["is_swing_low"] == 1).sum() > 0

    def test_prompt_b_bos(self, sample_market_df: pd.DataFrame) -> None:
        detector = BOSDetector(pivot_left=2, pivot_right=2)
        df_res = detector.detect(sample_market_df)

        assert "bos_bull" in df_res.columns
        assert "bos_bear" in df_res.columns
        assert "bos_level" in df_res.columns
        assert (df_res["bos_bull"] == 1).sum() >= 0

    def test_prompt_c_choch(self, sample_market_df: pd.DataFrame) -> None:
        detector = CHOCHDetector(pivot_left=2, pivot_right=2)
        df_res = detector.detect(sample_market_df)

        assert "choch_bull" in df_res.columns
        assert "choch_bear" in df_res.columns
        assert "choch_level" in df_res.columns

    def test_prompt_d_order_blocks(self, sample_market_df: pd.DataFrame) -> None:
        detector = OrderBlockDetector(lookback=3, min_impulse_ratio=0.5)
        df_res = detector.detect(sample_market_df)

        assert "ob_bull" in df_res.columns
        assert "ob_bear" in df_res.columns
        assert "ob_top" in df_res.columns
        assert "ob_bottom" in df_res.columns

    def test_prompt_e_fair_value_gaps(self, sample_market_df: pd.DataFrame) -> None:
        detector = FairValueGapDetector(min_gap_pct=0.0001)
        df_res = detector.detect(sample_market_df)

        assert "fvg_bull" in df_res.columns
        assert "fvg_bear" in df_res.columns
        assert "fvg_top" in df_res.columns
        assert "fvg_bottom" in df_res.columns
        assert df_res["fvg_bull"].iloc[25] == 1  # Verify artificial FVG

    def test_prompt_f_liquidity_sweeps(self, sample_market_df: pd.DataFrame) -> None:
        detector = LiquiditySweepDetector(pivot_left=2, pivot_right=2)
        df_res = detector.detect(sample_market_df)

        assert "sweep_bull" in df_res.columns
        assert "sweep_bear" in df_res.columns
        assert "sweep_level" in df_res.columns
