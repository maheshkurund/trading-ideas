"""
Volume Analysis Module
======================
Volume is the truth-teller of the market.
No signal is valid without volume confirmation.
"""

import pandas as pd
import numpy as np
from dataclasses import dataclass
from typing import Optional
from enum import Enum


class VolumeSignal(Enum):
    """Volume-based signals."""
    SPIKE_UP = "Volume Spike (Bullish)"
    SPIKE_DOWN = "Volume Spike (Bearish)"
    ABOVE_AVERAGE = "Above Average"
    BELOW_AVERAGE = "Below Average"
    CLIMAX = "Climax Volume"
    DRY_UP = "Volume Dry Up"
    NORMAL = "Normal"


@dataclass
class VolumeAnalysis:
    """Volume analysis results."""
    symbol: str
    current_volume: float
    avg_volume_20d: float
    volume_ratio: float  # Current / Average
    signal: VolumeSignal
    confirms_price_move: bool
    message: str
    
    def is_valid_signal(self) -> bool:
        """Volume confirms the price move."""
        return self.confirms_price_move and self.volume_ratio > 1.0


def analyze_volume(
    df: pd.DataFrame,
    symbol: str = "",
    spike_threshold: float = 2.0,  # 2x average = spike
    dry_threshold: float = 0.5,    # <50% average = dry
) -> VolumeAnalysis:
    """
    Analyze volume patterns.
    
    Args:
        df: DataFrame with 'volume' and 'close' columns (case-insensitive)
        symbol: Stock symbol
        spike_threshold: Multiplier for spike detection
        dry_threshold: Multiplier for volume dry-up detection
    
    Returns:
        VolumeAnalysis with signal and confirmation
    """
    # Normalize column names to lowercase
    df = df.copy()
    df.columns = [col.lower() for col in df.columns]
    
    if 'volume' not in df.columns:
        return VolumeAnalysis(
            symbol=symbol,
            current_volume=0,
            avg_volume_20d=0,
            volume_ratio=0,
            signal=VolumeSignal.NORMAL,
            confirms_price_move=False,
            message="No volume data available"
        )
    
    # Calculate volume metrics
    current_volume = df['volume'].iloc[-1]
    avg_volume = df['volume'].rolling(20).mean().iloc[-1]
    volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1.0
    
    # Price change
    price_change = 0
    if len(df) > 1:
        price_change = (df['close'].iloc[-1] - df['close'].iloc[-2]) / df['close'].iloc[-2] * 100
    
    # Determine signal
    signal = VolumeSignal.NORMAL
    confirms = False
    message = ""
    
    if volume_ratio >= spike_threshold:
        if price_change > 0:
            signal = VolumeSignal.SPIKE_UP
            confirms = True
            message = f"🚀 Volume spike ({volume_ratio:.1f}x avg) with price UP {price_change:+.2f}% - BULLISH"
        else:
            signal = VolumeSignal.SPIKE_DOWN
            confirms = True
            message = f"📉 Volume spike ({volume_ratio:.1f}x avg) with price DOWN {price_change:+.2f}% - BEARISH"
    
    elif volume_ratio >= 1.5:
        signal = VolumeSignal.ABOVE_AVERAGE
        confirms = True
        message = f"📊 Above average volume ({volume_ratio:.1f}x) - Signal confirmed"
    
    elif volume_ratio <= dry_threshold:
        signal = VolumeSignal.DRY_UP
        confirms = False
        message = f"🔇 Volume dry-up ({volume_ratio:.1f}x avg) - Low conviction"
    
    elif volume_ratio < 0.8:
        signal = VolumeSignal.BELOW_AVERAGE
        confirms = False
        message = f"⚠️ Below average volume ({volume_ratio:.1f}x) - Weak signal"
    
    else:
        signal = VolumeSignal.NORMAL
        confirms = True
        message = f"📈 Normal volume ({volume_ratio:.1f}x avg)"
    
    return VolumeAnalysis(
        symbol=symbol,
        current_volume=current_volume,
        avg_volume_20d=avg_volume,
        volume_ratio=volume_ratio,
        signal=signal,
        confirms_price_move=confirms,
        message=message
    )


def add_volume_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add volume-based indicators to DataFrame.
    
    Adds:
        - volume_sma_20: 20-day volume moving average
        - volume_ratio: Current volume / SMA
        - obv: On-Balance Volume
        - vpt: Volume Price Trend
    """
    df = df.copy()
    # Normalize column names to lowercase
    df.columns = [col.lower() for col in df.columns]
    
    # Volume moving average
    df['volume_sma_20'] = df['volume'].rolling(20).mean()
    df['volume_ratio'] = df['volume'] / df['volume_sma_20']
    
    # On-Balance Volume (OBV)
    df['obv'] = 0.0
    for i in range(1, len(df)):
        if df['close'].iloc[i] > df['close'].iloc[i-1]:
            df.loc[df.index[i], 'obv'] = df['obv'].iloc[i-1] + df['volume'].iloc[i]
        elif df['close'].iloc[i] < df['close'].iloc[i-1]:
            df.loc[df.index[i], 'obv'] = df['obv'].iloc[i-1] - df['volume'].iloc[i]
        else:
            df.loc[df.index[i], 'obv'] = df['obv'].iloc[i-1]
    
    # Volume Price Trend (VPT)
    df['vpt'] = ((df['close'] - df['close'].shift(1)) / df['close'].shift(1) * df['volume']).cumsum()
    
    return df


def check_volume_confirmation(
    df: pd.DataFrame,
    signal: str,
) -> tuple[bool, str]:
    """
    Check if volume confirms a trading signal.
    
    Args:
        df: DataFrame with volume data
        signal: "BUY" or "SELL"
    
    Returns:
        (is_confirmed, reason)
    """
    analysis = analyze_volume(df)
    
    if signal.upper() == "BUY":
        if analysis.signal in [VolumeSignal.SPIKE_UP, VolumeSignal.ABOVE_AVERAGE]:
            return True, f"✅ BUY confirmed: {analysis.message}"
        elif analysis.signal == VolumeSignal.DRY_UP:
            return False, f"❌ BUY not confirmed: Low volume suggests weak buying interest"
        elif analysis.signal == VolumeSignal.SPIKE_DOWN:
            return False, f"❌ BUY not confirmed: High volume selling pressure"
        else:
            return True, f"⚠️ BUY partially confirmed: {analysis.message}"
    
    elif signal.upper() == "SELL":
        if analysis.signal in [VolumeSignal.SPIKE_DOWN, VolumeSignal.ABOVE_AVERAGE]:
            return True, f"✅ SELL confirmed: {analysis.message}"
        elif analysis.signal == VolumeSignal.DRY_UP:
            return False, f"❌ SELL not confirmed: Low volume, may be temporary dip"
        elif analysis.signal == VolumeSignal.SPIKE_UP:
            return False, f"❌ SELL not confirmed: High volume buying, reversal possible"
        else:
            return True, f"⚠️ SELL partially confirmed: {analysis.message}"
    
    return True, "No signal to confirm"


# Simple helper
def is_volume_spike(df: pd.DataFrame, threshold: float = 2.0) -> bool:
    """Quick check: Is current volume a spike?"""
    # Normalize column names to lowercase
    df = df.copy()
    df.columns = [col.lower() for col in df.columns]
    
    if 'volume' not in df.columns or len(df) < 20:
        return False
    
    current = df['volume'].iloc[-1]
    avg = df['volume'].rolling(20).mean().iloc[-1]
    
    return current > (avg * threshold)
