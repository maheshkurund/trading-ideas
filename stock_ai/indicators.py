"""
Technical Indicators Module for Stock AI Trading Tool.

This module provides calculations for various technical indicators:
- RSI (Relative Strength Index)
- MACD (Moving Average Convergence Divergence)
- SMA/EMA (Simple/Exponential Moving Averages)
- Bollinger Bands
- Volume Analysis
- Golden Cross / Death Cross detection

Usage:
    from indicators import TechnicalIndicators
    
    indicators = TechnicalIndicators(df)  # df with OHLCV data
    indicators.calculate_all()
    signals = indicators.get_signals()
"""

import logging
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from enum import Enum
import pandas as pd
import numpy as np

from .config import CONFIG

# Configure logging
logger = logging.getLogger(__name__)


class Signal(Enum):
    """Trading signal enumeration."""
    STRONG_BUY = "STRONG_BUY"
    BUY = "BUY"
    HOLD = "HOLD"
    SELL = "SELL"
    STRONG_SELL = "STRONG_SELL"


@dataclass
class IndicatorResult:
    """Result from a single indicator calculation."""
    
    name: str
    value: float
    signal: Signal
    description: str
    timeframe: str  # "short-term" or "long-term"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "value": self.value,
            "signal": self.signal.value,
            "description": self.description,
            "timeframe": self.timeframe
        }


@dataclass
class AnalysisResult:
    """Complete technical analysis result."""
    
    symbol: str
    timestamp: str
    indicators: List[IndicatorResult] = field(default_factory=list)
    overall_short_term: Signal = Signal.HOLD
    overall_long_term: Signal = Signal.HOLD
    price_action: Dict[str, float] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage or display."""
        return {
            "symbol": self.symbol,
            "timestamp": self.timestamp,
            "indicators": [ind.to_dict() for ind in self.indicators],
            "overall_short_term": self.overall_short_term.value,
            "overall_long_term": self.overall_long_term.value,
            "price_action": self.price_action
        }
    
    def get_summary(self) -> str:
        """Get a text summary of the analysis."""
        lines = [f"Technical Analysis for {self.symbol}"]
        lines.append(f"Timestamp: {self.timestamp}")
        lines.append("-" * 40)
        
        for ind in self.indicators:
            lines.append(f"{ind.name}: {ind.value:.2f} -> {ind.signal.value}")
            lines.append(f"  {ind.description}")
        
        lines.append("-" * 40)
        lines.append(f"Overall Short-term: {self.overall_short_term.value}")
        lines.append(f"Overall Long-term: {self.overall_long_term.value}")
        
        return "\n".join(lines)


class TechnicalIndicators:
    """
    Calculate technical indicators for stock analysis.
    
    This class takes OHLCV data and calculates various technical indicators
    to generate trading signals.
    
    Attributes:
        df: DataFrame with OHLCV data
        config: Indicator configuration
        symbol: Stock symbol
    """
    
    def __init__(self, df: pd.DataFrame, symbol: str = ""):
        """
        Initialize with OHLCV data.
        
        Args:
            df: DataFrame with columns: date, open, high, low, close, volume
            symbol: Stock symbol for labeling
        """
        self.df = df.copy()
        self.config = CONFIG.indicators
        self.symbol = symbol
        
        # Ensure column names are lowercase
        self.df.columns = [col.lower() for col in self.df.columns]
        
        # Validate required columns
        required_cols = ["close"]
        for col in required_cols:
            if col not in self.df.columns:
                raise ValueError(f"DataFrame must contain '{col}' column")
    
    def calculate_rsi(self, period: Optional[int] = None) -> pd.Series:
        """
        Calculate Relative Strength Index (RSI).
        
        RSI measures the speed and magnitude of recent price changes.
        Values below 30 indicate oversold (buy signal),
        values above 70 indicate overbought (sell signal).
        
        Args:
            period: RSI calculation period (default from config)
            
        Returns:
            Series with RSI values
        """
        if period is None:
            period = self.config.rsi_period
        
        close = self.df["close"]
        delta = close.diff()
        
        gain = delta.where(delta > 0, 0.0)
        loss = (-delta).where(delta < 0, 0.0)
        
        avg_gain = gain.rolling(window=period, min_periods=1).mean()
        avg_loss = loss.rolling(window=period, min_periods=1).mean()
        
        # Avoid division by zero
        rs = avg_gain / avg_loss.replace(0, np.finfo(float).eps)
        rsi = 100 - (100 / (1 + rs))
        
        self.df["rsi"] = rsi
        return rsi
    
    def calculate_macd(
        self,
        fast: Optional[int] = None,
        slow: Optional[int] = None,
        signal: Optional[int] = None
    ) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        Calculate MACD (Moving Average Convergence Divergence).
        
        MACD shows the relationship between two moving averages.
        A bullish signal occurs when MACD crosses above signal line.
        A bearish signal occurs when MACD crosses below signal line.
        
        Args:
            fast: Fast EMA period
            slow: Slow EMA period
            signal: Signal line period
            
        Returns:
            Tuple of (MACD line, Signal line, Histogram)
        """
        if fast is None:
            fast = self.config.macd_fast
        if slow is None:
            slow = self.config.macd_slow
        if signal is None:
            signal = self.config.macd_signal
        
        close = self.df["close"]
        
        ema_fast = close.ewm(span=fast, adjust=False).mean()
        ema_slow = close.ewm(span=slow, adjust=False).mean()
        
        macd_line = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=signal, adjust=False).mean()
        histogram = macd_line - signal_line
        
        self.df["macd"] = macd_line
        self.df["macd_signal"] = signal_line
        self.df["macd_histogram"] = histogram
        
        return macd_line, signal_line, histogram
    
    def calculate_sma(self, period: int) -> pd.Series:
        """
        Calculate Simple Moving Average.
        
        Args:
            period: SMA period
            
        Returns:
            Series with SMA values
        """
        sma = self.df["close"].rolling(window=period).mean()
        self.df[f"sma_{period}"] = sma
        return sma
    
    def calculate_ema(self, period: int) -> pd.Series:
        """
        Calculate Exponential Moving Average.
        
        Args:
            period: EMA period
            
        Returns:
            Series with EMA values
        """
        ema = self.df["close"].ewm(span=period, adjust=False).mean()
        self.df[f"ema_{period}"] = ema
        return ema
    
    def calculate_bollinger_bands(
        self,
        period: Optional[int] = None,
        std_dev: Optional[float] = None
    ) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        Calculate Bollinger Bands.
        
        Bollinger Bands measure volatility and potential overbought/oversold levels.
        Price near upper band may indicate overbought.
        Price near lower band may indicate oversold.
        
        Args:
            period: Moving average period
            std_dev: Standard deviation multiplier
            
        Returns:
            Tuple of (Upper band, Middle band, Lower band)
        """
        if period is None:
            period = self.config.bb_period
        if std_dev is None:
            std_dev = self.config.bb_std
        
        close = self.df["close"]
        
        middle = close.rolling(window=period).mean()
        std = close.rolling(window=period).std()
        
        upper = middle + (std * std_dev)
        lower = middle - (std * std_dev)
        
        self.df["bb_upper"] = upper
        self.df["bb_middle"] = middle
        self.df["bb_lower"] = lower
        self.df["bb_width"] = (upper - lower) / middle
        
        return upper, middle, lower
    
    def calculate_volume_sma(self, period: Optional[int] = None) -> pd.Series:
        """
        Calculate Volume Simple Moving Average.
        
        Used to identify unusual volume spikes.
        
        Args:
            period: SMA period for volume
            
        Returns:
            Series with volume SMA values
        """
        if period is None:
            period = self.config.volume_sma_period
        
        if "volume" not in self.df.columns:
            logger.warning("Volume data not available")
            return pd.Series()
        
        vol_sma = self.df["volume"].rolling(window=period).mean()
        self.df["volume_sma"] = vol_sma
        self.df["volume_ratio"] = self.df["volume"] / vol_sma
        
        return vol_sma
    
    def calculate_all(self) -> pd.DataFrame:
        """
        Calculate all technical indicators.
        
        Returns:
            DataFrame with all indicators added
        """
        logger.info(f"Calculating all indicators for {self.symbol}")
        
        # RSI
        self.calculate_rsi()
        
        # MACD
        self.calculate_macd()
        
        # Moving Averages
        self.calculate_sma(self.config.sma_short)
        self.calculate_sma(self.config.sma_long)
        self.calculate_ema(self.config.ema_period)
        
        # Bollinger Bands
        self.calculate_bollinger_bands()
        
        # Volume
        self.calculate_volume_sma()
        
        return self.df
    
    def detect_golden_cross(self) -> Optional[str]:
        """
        Detect Golden Cross (bullish) or Death Cross (bearish).
        
        Golden Cross: 50-day SMA crosses above 200-day SMA
        Death Cross: 50-day SMA crosses below 200-day SMA
        
        Returns:
            "golden_cross", "death_cross", or None
        """
        sma_short = f"sma_{self.config.sma_short}"
        sma_long = f"sma_{self.config.sma_long}"
        
        if sma_short not in self.df.columns or sma_long not in self.df.columns:
            self.calculate_sma(self.config.sma_short)
            self.calculate_sma(self.config.sma_long)
        
        if len(self.df) < 2:
            return None
        
        # Check last two rows for crossover
        prev = self.df.iloc[-2]
        curr = self.df.iloc[-1]
        
        # Golden Cross: short SMA crosses above long SMA
        if prev[sma_short] <= prev[sma_long] and curr[sma_short] > curr[sma_long]:
            return "golden_cross"
        
        # Death Cross: short SMA crosses below long SMA
        if prev[sma_short] >= prev[sma_long] and curr[sma_short] < curr[sma_long]:
            return "death_cross"
        
        return None
    
    def detect_macd_crossover(self) -> Optional[str]:
        """
        Detect MACD crossover signals.
        
        Returns:
            "bullish_crossover", "bearish_crossover", or None
        """
        if "macd" not in self.df.columns:
            self.calculate_macd()
        
        if len(self.df) < 2:
            return None
        
        prev = self.df.iloc[-2]
        curr = self.df.iloc[-1]
        
        # Bullish: MACD crosses above signal line
        if prev["macd"] <= prev["macd_signal"] and curr["macd"] > curr["macd_signal"]:
            return "bullish_crossover"
        
        # Bearish: MACD crosses below signal line
        if prev["macd"] >= prev["macd_signal"] and curr["macd"] < curr["macd_signal"]:
            return "bearish_crossover"
        
        return None
    
    def get_signals(self) -> AnalysisResult:
        """
        Generate trading signals from all indicators.
        
        Returns:
            AnalysisResult with all signals and overall recommendation
        """
        from datetime import datetime
        
        # Ensure all indicators are calculated
        self.calculate_all()
        
        indicators = []
        short_term_signals = []
        long_term_signals = []
        
        # Get latest values
        latest = self.df.iloc[-1]
        
        # --- RSI Signal (Short-term) ---
        rsi_value = latest.get("rsi", 50)
        if rsi_value < self.config.rsi_oversold:
            rsi_signal = Signal.BUY
            rsi_desc = f"RSI at {rsi_value:.1f} indicates oversold condition"
        elif rsi_value > self.config.rsi_overbought:
            rsi_signal = Signal.SELL
            rsi_desc = f"RSI at {rsi_value:.1f} indicates overbought condition"
        else:
            rsi_signal = Signal.HOLD
            rsi_desc = f"RSI at {rsi_value:.1f} is in neutral zone"
        
        indicators.append(IndicatorResult(
            name="RSI",
            value=rsi_value,
            signal=rsi_signal,
            description=rsi_desc,
            timeframe="short-term"
        ))
        short_term_signals.append(rsi_signal)
        
        # --- MACD Signal (Short-term) ---
        macd_value = latest.get("macd", 0)
        macd_signal_value = latest.get("macd_signal", 0)
        macd_crossover = self.detect_macd_crossover()
        
        if macd_crossover == "bullish_crossover":
            macd_signal = Signal.STRONG_BUY
            macd_desc = "MACD bullish crossover detected"
        elif macd_crossover == "bearish_crossover":
            macd_signal = Signal.STRONG_SELL
            macd_desc = "MACD bearish crossover detected"
        elif macd_value > macd_signal_value:
            macd_signal = Signal.BUY
            macd_desc = "MACD above signal line, bullish momentum"
        elif macd_value < macd_signal_value:
            macd_signal = Signal.SELL
            macd_desc = "MACD below signal line, bearish momentum"
        else:
            macd_signal = Signal.HOLD
            macd_desc = "MACD neutral"
        
        indicators.append(IndicatorResult(
            name="MACD",
            value=macd_value,
            signal=macd_signal,
            description=macd_desc,
            timeframe="short-term"
        ))
        short_term_signals.append(macd_signal)
        
        # --- Bollinger Bands Signal (Short-term) ---
        close = latest.get("close", 0)
        bb_upper = latest.get("bb_upper", close)
        bb_lower = latest.get("bb_lower", close)
        bb_middle = latest.get("bb_middle", close)
        
        if close <= bb_lower:
            bb_signal = Signal.BUY
            bb_desc = "Price at lower Bollinger Band, potential bounce"
        elif close >= bb_upper:
            bb_signal = Signal.SELL
            bb_desc = "Price at upper Bollinger Band, potential pullback"
        else:
            bb_signal = Signal.HOLD
            bb_desc = "Price within Bollinger Bands"
        
        indicators.append(IndicatorResult(
            name="Bollinger Bands",
            value=close,
            signal=bb_signal,
            description=bb_desc,
            timeframe="short-term"
        ))
        short_term_signals.append(bb_signal)
        
        # --- SMA Crossover Signal (Long-term) ---
        sma_short = latest.get(f"sma_{self.config.sma_short}", 0)
        sma_long = latest.get(f"sma_{self.config.sma_long}", 0)
        cross = self.detect_golden_cross()
        
        if cross == "golden_cross":
            sma_signal = Signal.STRONG_BUY
            sma_desc = "Golden Cross detected (50 SMA crossed above 200 SMA)"
        elif cross == "death_cross":
            sma_signal = Signal.STRONG_SELL
            sma_desc = "Death Cross detected (50 SMA crossed below 200 SMA)"
        elif sma_short > sma_long:
            sma_signal = Signal.BUY
            sma_desc = "Short-term SMA above long-term SMA, bullish trend"
        elif sma_short < sma_long:
            sma_signal = Signal.SELL
            sma_desc = "Short-term SMA below long-term SMA, bearish trend"
        else:
            sma_signal = Signal.HOLD
            sma_desc = "SMAs converging, trend uncertain"
        
        indicators.append(IndicatorResult(
            name="SMA Crossover",
            value=sma_short,
            signal=sma_signal,
            description=sma_desc,
            timeframe="long-term"
        ))
        long_term_signals.append(sma_signal)
        
        # --- Price vs 200 SMA (Long-term) ---
        if close > sma_long * 1.05:
            trend_signal = Signal.BUY
            trend_desc = f"Price {((close/sma_long - 1) * 100):.1f}% above 200 SMA, strong uptrend"
        elif close < sma_long * 0.95:
            trend_signal = Signal.SELL
            trend_desc = f"Price {((1 - close/sma_long) * 100):.1f}% below 200 SMA, downtrend"
        else:
            trend_signal = Signal.HOLD
            trend_desc = "Price near 200 SMA, consolidating"
        
        indicators.append(IndicatorResult(
            name="Trend (200 SMA)",
            value=close,
            signal=trend_signal,
            description=trend_desc,
            timeframe="long-term"
        ))
        long_term_signals.append(trend_signal)
        
        # --- Volume Analysis ---
        volume_ratio = latest.get("volume_ratio", 1.0)
        if volume_ratio > 2.0:
            vol_signal = Signal.BUY if close > latest.get("open", close) else Signal.SELL
            vol_desc = f"Volume {volume_ratio:.1f}x above average, high interest"
        elif volume_ratio > 1.5:
            vol_signal = Signal.HOLD
            vol_desc = f"Volume {volume_ratio:.1f}x above average, moderate interest"
        else:
            vol_signal = Signal.HOLD
            vol_desc = "Volume normal"
        
        indicators.append(IndicatorResult(
            name="Volume",
            value=volume_ratio,
            signal=vol_signal,
            description=vol_desc,
            timeframe="short-term"
        ))
        
        # --- Calculate Overall Signals ---
        def aggregate_signals(signals: List[Signal]) -> Signal:
            """Aggregate multiple signals into one."""
            if not signals:
                return Signal.HOLD
            
            score = 0
            for s in signals:
                if s == Signal.STRONG_BUY:
                    score += 2
                elif s == Signal.BUY:
                    score += 1
                elif s == Signal.SELL:
                    score -= 1
                elif s == Signal.STRONG_SELL:
                    score -= 2
            
            avg = score / len(signals)
            
            if avg >= 1.5:
                return Signal.STRONG_BUY
            elif avg >= 0.5:
                return Signal.BUY
            elif avg <= -1.5:
                return Signal.STRONG_SELL
            elif avg <= -0.5:
                return Signal.SELL
            else:
                return Signal.HOLD
        
        overall_short = aggregate_signals(short_term_signals)
        overall_long = aggregate_signals(long_term_signals)
        
        # Price action summary
        price_action = {
            "current_price": close,
            "open": latest.get("open", 0),
            "high": latest.get("high", 0),
            "low": latest.get("low", 0),
            "change_percent": ((close / latest.get("open", close) - 1) * 100) if latest.get("open", 0) > 0 else 0,
            "sma_50": sma_short,
            "sma_200": sma_long,
            "rsi": rsi_value
        }
        
        return AnalysisResult(
            symbol=self.symbol,
            timestamp=datetime.now().isoformat(),
            indicators=indicators,
            overall_short_term=overall_short,
            overall_long_term=overall_long,
            price_action=price_action
        )


def analyze_stock(symbol: str, df: pd.DataFrame) -> AnalysisResult:
    """
    Convenience function to analyze a stock.
    
    Args:
        symbol: Stock symbol
        df: DataFrame with OHLCV data
        
    Returns:
        AnalysisResult with all signals
    """
    indicators = TechnicalIndicators(df, symbol)
    return indicators.get_signals()


def main():
    """Test technical indicators."""
    import yfinance as yf
    
    logging.basicConfig(level=logging.INFO)
    
    # Fetch sample data
    print("Fetching sample data for RELIANCE.NS...")
    ticker = yf.Ticker("RELIANCE.NS")
    df = ticker.history(period="1y")
    df = df.reset_index()
    df.columns = [c.lower() for c in df.columns]
    
    # Calculate indicators
    print("\nCalculating indicators...")
    ti = TechnicalIndicators(df, "RELIANCE.NS")
    result = ti.get_signals()
    
    # Print summary
    print("\n" + result.get_summary())


if __name__ == "__main__":
    main()
