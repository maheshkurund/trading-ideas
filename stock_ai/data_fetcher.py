"""
Data Fetcher Module for Stock AI Trading Tool.

This module handles:
- Real-time price fetching from NSE API
- Historical data fetching via yfinance
- Data validation and preprocessing
- Rate limiting to avoid API blocks

Usage:
    from data_fetcher import DataFetcher
    
    fetcher = DataFetcher()
    realtime_data = fetcher.get_realtime_quote("RELIANCE.NS")
    historical_data = fetcher.get_historical_data("RELIANCE.NS", period="2y")
"""

import logging
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import requests
import pandas as pd
import yfinance as yf
from dataclasses import dataclass

from .config import CONFIG

# Configure logging
logger = logging.getLogger(__name__)


@dataclass
class StockQuote:
    """Real-time stock quote data structure."""
    
    symbol: str
    price: float
    change: float
    change_percent: float
    open: float
    high: float
    low: float
    prev_close: float
    volume: int
    timestamp: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage."""
        return {
            "symbol": self.symbol,
            "price": self.price,
            "change": self.change,
            "change_percent": self.change_percent,
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "prev_close": self.prev_close,
            "volume": self.volume,
            "timestamp": self.timestamp.isoformat()
        }


class RateLimiter:
    """
    Simple rate limiter to avoid API blocks.
    
    Implements token bucket algorithm for rate limiting.
    """
    
    def __init__(self, requests_per_minute: int):
        """
        Initialize rate limiter.
        
        Args:
            requests_per_minute: Maximum requests allowed per minute
        """
        self.requests_per_minute = requests_per_minute
        self.interval = 60.0 / requests_per_minute
        self.last_request_time = 0.0
    
    def wait(self) -> None:
        """Wait if necessary to respect rate limits."""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.interval:
            sleep_time = self.interval - elapsed
            logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f}s")
            time.sleep(sleep_time)
        self.last_request_time = time.time()


class DataFetcher:
    """
    Fetches stock data from NSE API and yfinance.
    
    Handles both real-time quotes and historical OHLCV data
    with proper rate limiting and error handling.
    
    Attributes:
        config: Application configuration
        rate_limiter: Rate limiter instance
        session: Requests session for HTTP calls
    """
    
    def __init__(self):
        """Initialize the data fetcher with configuration."""
        self.config = CONFIG
        self.rate_limiter = RateLimiter(self.config.api.requests_per_minute)
        self.session = requests.Session()
        
        # Set headers to mimic browser requests
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json",
        })
    
    def _clean_symbol(self, symbol: str) -> str:
        """
        Clean symbol for NSE API (remove .NS suffix).
        
        Args:
            symbol: Stock symbol (e.g., "RELIANCE.NS")
            
        Returns:
            Cleaned symbol (e.g., "RELIANCE")
        """
        return symbol.replace(".NS", "").replace(".BO", "")
    
    def get_realtime_quote(self, symbol: str) -> Optional[StockQuote]:
        """
        Fetch real-time stock quote from NSE API.
        
        Args:
            symbol: Stock symbol (e.g., "RELIANCE.NS")
            
        Returns:
            StockQuote object or None if fetch fails
            
        Example:
            >>> fetcher = DataFetcher()
            >>> quote = fetcher.get_realtime_quote("RELIANCE.NS")
            >>> print(f"Current price: {quote.price}")
        """
        clean_symbol = self._clean_symbol(symbol)
        url = f"{self.config.api.nse_api_base}/nse/{clean_symbol}"
        
        for attempt in range(self.config.api.max_retries):
            try:
                self.rate_limiter.wait()
                
                response = self.session.get(
                    url,
                    timeout=self.config.api.request_timeout
                )
                response.raise_for_status()
                
                data = response.json()
                
                # Parse NSE API response
                # Note: API structure may vary, adjust parsing as needed
                quote = self._parse_nse_response(symbol, data)
                
                if quote:
                    logger.info(f"Fetched quote for {symbol}: ₹{quote.price}")
                    return quote
                    
            except requests.exceptions.RequestException as e:
                logger.warning(f"Attempt {attempt + 1} failed for {symbol}: {e}")
                if attempt < self.config.api.max_retries - 1:
                    time.sleep(self.config.api.retry_delay)
                    
            except (KeyError, ValueError) as e:
                logger.error(f"Error parsing response for {symbol}: {e}")
                break
        
        # Fallback to yfinance for real-time data
        logger.info(f"Falling back to yfinance for {symbol}")
        return self._get_yfinance_quote(symbol)
    
    def _parse_nse_response(self, symbol: str, data: Dict) -> Optional[StockQuote]:
        """
        Parse NSE API response into StockQuote.
        
        Args:
            symbol: Stock symbol
            data: Raw API response data
            
        Returns:
            StockQuote object or None if parsing fails
        """
        try:
            # Handle different possible response structures
            if "priceInfo" in data:
                price_info = data["priceInfo"]
                return StockQuote(
                    symbol=symbol,
                    price=float(price_info.get("lastPrice", 0)),
                    change=float(price_info.get("change", 0)),
                    change_percent=float(price_info.get("pChange", 0)),
                    open=float(price_info.get("open", 0)),
                    high=float(price_info.get("intraDayHighLow", {}).get("max", 0)),
                    low=float(price_info.get("intraDayHighLow", {}).get("min", 0)),
                    prev_close=float(price_info.get("previousClose", 0)),
                    volume=int(data.get("securityWiseDP", {}).get("quantityTraded", 0)),
                    timestamp=datetime.now()
                )
            elif "lastPrice" in data:
                return StockQuote(
                    symbol=symbol,
                    price=float(data.get("lastPrice", 0)),
                    change=float(data.get("change", 0)),
                    change_percent=float(data.get("pChange", 0)),
                    open=float(data.get("open", 0)),
                    high=float(data.get("dayHigh", 0)),
                    low=float(data.get("dayLow", 0)),
                    prev_close=float(data.get("previousClose", 0)),
                    volume=int(data.get("totalTradedVolume", 0)),
                    timestamp=datetime.now()
                )
            else:
                logger.warning(f"Unknown response structure for {symbol}")
                return None
                
        except (KeyError, ValueError, TypeError) as e:
            logger.error(f"Error parsing NSE response: {e}")
            return None
    
    def _get_yfinance_quote(self, symbol: str) -> Optional[StockQuote]:
        """
        Fallback method to get quote from yfinance.
        
        Args:
            symbol: Stock symbol with .NS suffix
            
        Returns:
            StockQuote object or None if fetch fails
        """
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            
            # Get latest price data
            hist = ticker.history(period="1d")
            
            if hist.empty:
                logger.warning(f"No data from yfinance for {symbol}")
                return None
            
            latest = hist.iloc[-1]
            prev_close = info.get("previousClose", latest["Open"])
            current_price = latest["Close"]
            
            return StockQuote(
                symbol=symbol,
                price=float(current_price),
                change=float(current_price - prev_close),
                change_percent=float((current_price - prev_close) / prev_close * 100),
                open=float(latest["Open"]),
                high=float(latest["High"]),
                low=float(latest["Low"]),
                prev_close=float(prev_close),
                volume=int(latest["Volume"]),
                timestamp=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"yfinance fallback failed for {symbol}: {e}")
            return None
    
    def get_historical_data(
        self,
        symbol: str,
        period: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        interval: Optional[str] = None
    ) -> Optional[pd.DataFrame]:
        """
        Fetch historical OHLCV data using yfinance.
        
        Args:
            symbol: Stock symbol (e.g., "RELIANCE.NS")
            period: Time period (e.g., "2y", "1mo", "5d")
            start_date: Start date for historical data
            end_date: End date for historical data
            interval: Data interval (e.g., "1d", "1h", "5m")
            
        Returns:
            DataFrame with OHLCV data or None if fetch fails
            
        Example:
            >>> fetcher = DataFetcher()
            >>> df = fetcher.get_historical_data("RELIANCE.NS", period="2y")
            >>> print(df.tail())
        """
        if period is None:
            period = self.config.watchlist.historical_period
        if interval is None:
            interval = self.config.watchlist.historical_interval
            
        try:
            ticker = yf.Ticker(symbol)
            
            if start_date and end_date:
                df = ticker.history(
                    start=start_date,
                    end=end_date,
                    interval=interval
                )
            else:
                df = ticker.history(
                    period=period,
                    interval=interval
                )
            
            if df.empty:
                logger.warning(f"No historical data for {symbol}")
                return None
            
            # Clean and standardize column names
            df = df.reset_index()
            df.columns = [col.lower().replace(" ", "_") for col in df.columns]
            
            # Ensure date column is datetime (handle timezone-aware dates)
            def normalize_datetime(series):
                """Convert datetime to timezone-naive to avoid dtype issues."""
                dt_series = pd.to_datetime(series)
                if dt_series.dt.tz is not None:
                    return dt_series.dt.tz_convert(None)
                return dt_series
            
            if "date" in df.columns:
                df["date"] = normalize_datetime(df["date"])
            elif "datetime" in df.columns:
                df["date"] = normalize_datetime(df["datetime"])
                df = df.drop(columns=["datetime"])
            
            # Add symbol column
            df["symbol"] = symbol
            
            logger.info(f"Fetched {len(df)} historical records for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch historical data for {symbol}: {e}")
            return None
    
    def get_fundamentals(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Fetch fundamental data for a stock using yfinance.
        
        Args:
            symbol: Stock symbol (e.g., "RELIANCE.NS")
            
        Returns:
            Dictionary with fundamental data or None if fetch fails
        """
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            
            fundamentals = {
                "symbol": symbol,
                "company_name": info.get("longName", ""),
                "sector": info.get("sector", ""),
                "industry": info.get("industry", ""),
                "market_cap": info.get("marketCap", 0),
                "pe_ratio": info.get("trailingPE", 0),
                "forward_pe": info.get("forwardPE", 0),
                "pb_ratio": info.get("priceToBook", 0),
                "dividend_yield": info.get("dividendYield", 0),
                "eps": info.get("trailingEps", 0),
                "book_value": info.get("bookValue", 0),
                "debt_to_equity": info.get("debtToEquity", 0),
                "roe": info.get("returnOnEquity", 0),
                "profit_margin": info.get("profitMargins", 0),
                "revenue_growth": info.get("revenueGrowth", 0),
                "52_week_high": info.get("fiftyTwoWeekHigh", 0),
                "52_week_low": info.get("fiftyTwoWeekLow", 0),
                "50_day_avg": info.get("fiftyDayAverage", 0),
                "200_day_avg": info.get("twoHundredDayAverage", 0),
                "fetch_timestamp": datetime.now().isoformat()
            }
            
            logger.info(f"Fetched fundamentals for {symbol}")
            return fundamentals
            
        except Exception as e:
            logger.error(f"Failed to fetch fundamentals for {symbol}: {e}")
            return None
    
    def fetch_all_watchlist(self) -> Dict[str, StockQuote]:
        """
        Fetch real-time quotes for all watchlist stocks.
        
        Returns:
            Dictionary mapping symbol to StockQuote
        """
        quotes = {}
        
        for symbol in self.config.watchlist.stocks:
            quote = self.get_realtime_quote(symbol)
            if quote:
                quotes[symbol] = quote
        
        logger.info(f"Fetched {len(quotes)} quotes from watchlist")
        return quotes
    
    def fetch_all_historical(self) -> Dict[str, pd.DataFrame]:
        """
        Fetch historical data for all watchlist stocks.
        
        Returns:
            Dictionary mapping symbol to DataFrame
        """
        historical_data = {}
        
        for symbol in self.config.watchlist.stocks:
            df = self.get_historical_data(symbol)
            if df is not None and not df.empty:
                historical_data[symbol] = df
        
        logger.info(f"Fetched historical data for {len(historical_data)} stocks")
        return historical_data


def main():
    """Test data fetcher functionality."""
    logging.basicConfig(level=logging.INFO)
    
    fetcher = DataFetcher()
    
    # Test real-time quote
    print("\n=== Real-time Quote Test ===")
    quote = fetcher.get_realtime_quote("RELIANCE.NS")
    if quote:
        print(f"Symbol: {quote.symbol}")
        print(f"Price: ₹{quote.price:.2f}")
        print(f"Change: {quote.change_percent:.2f}%")
    
    # Test historical data
    print("\n=== Historical Data Test ===")
    df = fetcher.get_historical_data("RELIANCE.NS", period="1mo")
    if df is not None:
        print(df.tail())
    
    # Test fundamentals
    print("\n=== Fundamentals Test ===")
    fundamentals = fetcher.get_fundamentals("RELIANCE.NS")
    if fundamentals:
        print(f"Company: {fundamentals['company_name']}")
        print(f"P/E Ratio: {fundamentals['pe_ratio']:.2f}")
        print(f"Market Cap: ₹{fundamentals['market_cap']:,}")


if __name__ == "__main__":
    main()
