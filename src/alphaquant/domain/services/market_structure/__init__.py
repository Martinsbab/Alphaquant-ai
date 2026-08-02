"""
AlphaQuant AI - Market Structure Package

Market structure detectors for:
- Prompt A: Swings (Swing Highs & Swing Lows)
- Prompt B: BOS (Break of Structure)
- Prompt C: CHOCH (Change of Character)
- Prompt D: Order Blocks (Bullish & Bearish OB)
- Prompt E: Fair Value Gaps (Bullish & Bearish FVG)
- Prompt F: Liquidity Sweeps (Buy-side & Sell-side Liquidity Hunts)
"""

from alphaquant.domain.services.market_structure.bos import BOSDetector
from alphaquant.domain.services.market_structure.choch import CHOCHDetector
from alphaquant.domain.services.market_structure.fvg import FairValueGapDetector
from alphaquant.domain.services.market_structure.liquidity_sweeps import LiquiditySweepDetector
from alphaquant.domain.services.market_structure.order_blocks import OrderBlockDetector
from alphaquant.domain.services.market_structure.swings import SwingDetector

__all__ = [
    "SwingDetector",
    "BOSDetector",
    "CHOCHDetector",
    "OrderBlockDetector",
    "FairValueGapDetector",
    "LiquiditySweepDetector",
]
