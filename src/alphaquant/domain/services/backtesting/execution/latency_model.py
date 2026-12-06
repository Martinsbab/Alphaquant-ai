"""
AlphaQuant AI - Backtesting Latency Models Module

Provides latency models: FixedLatencyModel and JitterLatencyModel.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
import numpy as np


class AbstractLatencyModel(ABC):
    """Abstract Base Class for order latency models."""

    @abstractmethod
    def calculate_latency_seconds(self) -> float:
        """Calculate network & matching engine delay in seconds."""
        pass


class FixedLatencyModel(AbstractLatencyModel):
    """Fixed millisecond latency model."""

    def __init__(self, latency_ms: float = 50.0) -> None:
        self.latency_seconds = latency_ms / 1000.0

    def calculate_latency_seconds(self) -> float:
        return self.latency_seconds


class JitterLatencyModel(AbstractLatencyModel):
    """Gaussian jitter latency model simulating variable network conditions."""

    def __init__(self, mean_ms: float = 50.0, std_ms: float = 10.0, random_seed: int = 42) -> None:
        self.mean_seconds = mean_ms / 1000.0
        self.std_seconds = std_ms / 1000.0
        self.rng = np.random.default_rng(seed=random_seed)

    def calculate_latency_seconds(self) -> float:
        lat = self.rng.normal(self.mean_seconds, self.std_seconds)
        return max(0.001, float(lat))


__all__ = [
    "AbstractLatencyModel",
    "FixedLatencyModel",
    "JitterLatencyModel",
]
