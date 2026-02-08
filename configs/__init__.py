"""
Configs Package - Configuration Profiles for Stock AI Trading Tool.

This package provides pre-defined configuration profiles for different
trading styles and use cases.

Available Profiles:
    - default: Balanced settings for general use
    - conservative: Lower risk, focus on quality signals
    - aggressive: Higher risk tolerance, more signals
    - day-trader: Short-term intraday focus
    - long-term: Long-term investing focus
    - sme-focused: SME and small-cap stocks
    - dividend: High dividend-yield stocks

Usage:
    from configs.profiles import get_profile, list_profiles
    
    # Get specific profile
    profile = get_profile("conservative")
    
    # List all profiles
    profiles = list_profiles()
"""

from .profiles import (
    get_profile,
    list_profiles,
    print_profile_info,
    PROFILES,
    DEFAULT_PROFILE,
    CONSERVATIVE_PROFILE,
    AGGRESSIVE_PROFILE,
    DAY_TRADER_PROFILE,
    LONG_TERM_PROFILE,
    SME_FOCUSED_PROFILE,
    DIVIDEND_PROFILE,
)

__all__ = [
    "get_profile",
    "list_profiles",
    "print_profile_info",
    "PROFILES",
    "DEFAULT_PROFILE",
    "CONSERVATIVE_PROFILE",
    "AGGRESSIVE_PROFILE",
    "DAY_TRADER_PROFILE",
    "LONG_TERM_PROFILE",
    "SME_FOCUSED_PROFILE",
    "DIVIDEND_PROFILE",
]
