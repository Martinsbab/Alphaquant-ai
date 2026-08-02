"""
AlphaQuant AI - Top-level Market Structure Package Alias
"""

from alphaquant.domain.services.market_structure import (
    BOSDetector,
    CHOCHDetector,
    FairValueGapDetector,
    LiquiditySweepDetector,
    OrderBlockDetector,
    SwingDetector,
)

__all__ = [
    "SwingDetector",
    "BOSDetector",
    "CHOCHDetector",
    "OrderBlockDetector",
    "FairValueGapDetector",
    "LiquiditySweepDetector",
]
