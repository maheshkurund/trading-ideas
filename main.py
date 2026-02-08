#!/usr/bin/env python3
"""
Stock AI Trading Tool - Main Application Entry Point.

This is the main orchestrator that:
- Runs continuously during market hours (9:15 AM - 3:30 PM IST)
- Fetches real-time and historical data
- Calculates technical indicators
- Generates ML predictions
- Uses local LLM for analysis
- Sends alerts on actionable signals

Usage:
    python main.py                    # Run normally
    python main.py --once             # Run once and exit
    python main.py --train            # Force model training
    python main.py --symbol RELIANCE.NS  # Analyze single stock

For continuous deployment:
    systemctl start stock-ai.service
"""

import argparse
import logging
import signal
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any

import pandas as pd
import pytz

# Import all modules
from stock_ai.config import CONFIG, load_config
from stock_ai.data_fetcher import DataFetcher, StockQuote
from stock_ai.indicators import TechnicalIndicators, AnalysisResult, analyze_stock
from stock_ai.ml_model import StockPredictor, ModelManager, PredictionResult
from stock_ai.llm_analyzer import LLMAnalyzer, LLMSuggestion
from stock_ai.notifications import NotificationManager, Alert
from stock_ai.database import Database

# Configure logging
def setup_logging():
    """Configure logging with file and console handlers."""
    log_format = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"
    
    # Root logger
    logging.basicConfig(
        level=getattr(logging, CONFIG.logging.log_level),
        format=log_format,
        datefmt=date_format
    )
    
    # Add file handler (create directory if needed)
    log_file = Path(CONFIG.logging.log_file)
    log_file.parent.mkdir(parents=True, exist_ok=True)
    file_handler = logging.FileHandler(log_file)
    file_handler.setFormatter(logging.Formatter(log_format, date_format))
    logging.getLogger().addHandler(file_handler)
    
    # Reduce verbosity of some libraries
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("yfinance").setLevel(logging.WARNING)
    logging.getLogger("tensorflow").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)


class StockAIApp:
    """
    Main application class for Stock AI Trading Tool.
    
    Orchestrates all components:
    - Data fetching
    - Technical analysis
    - ML predictions
    - LLM analysis
    - Notifications
    - Database persistence
    
    Attributes:
        config: Application configuration
        fetcher: Data fetcher instance
        model_manager: ML model manager
        llm_analyzer: LLM analyzer instance
        notifier: Notification manager
        db: Database instance
        running: Flag for main loop control
    """
    
    def __init__(self):
        """Initialize the application."""
        self.config = CONFIG
        self.fetcher = DataFetcher()
        self.model_manager = ModelManager()
        self.llm_analyzer = LLMAnalyzer()
        self.notifier = NotificationManager()
        self.db = Database()
        
        self.running = True
        self.last_analysis_time: Dict[str, datetime] = {}
        self.ist = pytz.timezone(self.config.market.timezone)
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        logger.info("Stock AI Trading Tool initialized")
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully."""
        logger.info(f"Received signal {signum}, shutting down...")
        self.running = False
    
    def is_market_open(self) -> bool:
        """
        Check if Indian stock market is currently open.
        
        Returns:
            True if market is open (9:15 AM - 3:30 PM IST, weekdays)
        """
        now = datetime.now(self.ist)
        
        # Check if it's a weekday
        if now.weekday() >= 5:  # Saturday = 5, Sunday = 6
            return False
        
        # Check market hours
        market_open = now.replace(
            hour=self.config.market.market_open.hour,
            minute=self.config.market.market_open.minute,
            second=0,
            microsecond=0
        )
        market_close = now.replace(
            hour=self.config.market.market_close.hour,
            minute=self.config.market.market_close.minute,
            second=0,
            microsecond=0
        )
        
        return market_open <= now <= market_close
    
    def get_sleep_interval(self) -> int:
        """
        Get appropriate sleep interval based on market status.
        
        Returns:
            Sleep interval in seconds
        """
        if self.is_market_open():
            return self.config.market.refresh_interval_market
        else:
            return self.config.market.refresh_interval_off_market
    
    def initialize_historical_data(self) -> None:
        """
        Initialize historical data for all watchlist stocks.
        
        Fetches 2 years of historical data and stores in database.
        """
        logger.info("Initializing historical data...")
        
        for symbol in self.config.watchlist.stocks:
            try:
                # Check if we already have recent data
                latest_date = self.db.get_latest_price_date(symbol)
                
                if latest_date and (datetime.now() - latest_date).days < 5:
                    logger.info(f"{symbol}: Historical data up to date")
                    continue
                
                # Fetch historical data
                df = self.fetcher.get_historical_data(symbol)
                
                if df is not None and not df.empty:
                    rows = self.db.save_price_data(symbol, df)
                    logger.info(f"{symbol}: Saved {rows} historical records")
                else:
                    logger.warning(f"{symbol}: No historical data available")
                    
            except Exception as e:
                logger.error(f"Error initializing data for {symbol}: {e}")
        
        logger.info("Historical data initialization complete")
    
    def train_models(self, force: bool = False) -> Dict[str, Any]:
        """
        Train ML models for all stocks that need training.
        
        Args:
            force: Force training even if recently trained
            
        Returns:
            Training results dictionary
        """
        logger.info("Training ML models...")
        results = {}
        
        for symbol in self.config.watchlist.stocks:
            try:
                predictor = self.model_manager.get_predictor(symbol)
                
                if force or predictor.needs_retraining():
                    # Get historical data from database
                    df = self.db.get_price_data(symbol)
                    
                    if df is None or len(df) < 100:
                        # Fetch from yfinance if not enough in DB
                        df = self.fetcher.get_historical_data(symbol)
                    
                    if df is not None and len(df) >= 100:
                        train_result = predictor.train(df)
                        results[symbol] = train_result
                        
                        # Save metadata to database
                        if "error" not in train_result:
                            self.db.save_model_metadata(
                                symbol=symbol,
                                model_path=predictor.model_path,
                                train_samples=train_result.get("samples", 0),
                                train_loss=train_result.get("train_loss", 0),
                                val_loss=train_result.get("val_loss", 0),
                                config={
                                    "lookback": self.config.ml.lstm_lookback,
                                    "units": self.config.ml.lstm_units
                                }
                            )
                    else:
                        results[symbol] = {"status": "skipped", "reason": "insufficient_data"}
                else:
                    results[symbol] = {"status": "skipped", "reason": "recently_trained"}
                    
            except Exception as e:
                logger.error(f"Error training model for {symbol}: {e}")
                results[symbol] = {"status": "error", "error": str(e)}
        
        logger.info(f"Model training complete: {len(results)} stocks processed")
        return results
    
    def analyze_stock(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Perform complete analysis on a single stock.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            Complete analysis result dictionary
        """
        logger.info(f"Analyzing {symbol}...")
        
        result = {
            "symbol": symbol,
            "timestamp": datetime.now().isoformat(),
            "quote": None,
            "technical_analysis": None,
            "ml_prediction": None,
            "llm_suggestion": None,
            "alert_triggered": False
        }
        
        try:
            # 1. Fetch real-time quote
            quote = self.fetcher.get_realtime_quote(symbol)
            if quote:
                result["quote"] = quote.to_dict()
                self.db.cache_quote(quote.to_dict())
            
            # 2. Get recent data for analysis
            df = self.db.get_price_data(symbol, days=self.config.llm.context_history_days)
            
            if df is None or df.empty:
                df = self.fetcher.get_historical_data(symbol, period="3mo")
            
            if df is None or df.empty:
                logger.warning(f"No data available for {symbol}")
                return result
            
            # Update with latest quote if available
            if quote:
                latest_row = {
                    "date": datetime.now().date(),
                    "open": quote.open,
                    "high": quote.high,
                    "low": quote.low,
                    "close": quote.price,
                    "volume": quote.volume
                }
                # Append or update today's data
                if not df.empty and df.iloc[-1]["date"].date() == datetime.now().date():
                    df.iloc[-1] = latest_row
                else:
                    df = pd.concat([df, pd.DataFrame([latest_row])], ignore_index=True)
            
            # 3. Technical analysis
            analysis = analyze_stock(symbol, df)
            result["technical_analysis"] = analysis.to_dict()
            self.db.save_analysis_result(symbol, "technical", analysis.to_dict())
            
            # 4. ML prediction
            predictor = self.model_manager.get_predictor(symbol)
            if predictor.is_trained:
                prediction = predictor.predict(df)
                if prediction:
                    result["ml_prediction"] = prediction.to_dict()
                    self.db.save_analysis_result(symbol, "ml", prediction.to_dict())
            else:
                prediction = None
            
            # 5. Fetch fundamentals
            fundamentals = self.fetcher.get_fundamentals(symbol)
            
            # 6. LLM analysis
            suggestion = self.llm_analyzer.analyze(
                symbol=symbol,
                analysis=analysis,
                prediction=prediction,
                fundamentals=fundamentals
            )
            result["llm_suggestion"] = suggestion.to_dict()
            self.db.save_analysis_result(symbol, "llm", suggestion.to_dict())
            
            # 7. Check for alerts
            alert = self._check_and_send_alerts(symbol, analysis, prediction, suggestion, quote)
            result["alert_triggered"] = alert is not None
            
            self.last_analysis_time[symbol] = datetime.now()
            logger.info(f"Analysis complete for {symbol}: ST={suggestion.short_term_action}, LT={suggestion.long_term_action}")
            
            return result
            
        except Exception as e:
            logger.error(f"Error analyzing {symbol}: {e}")
            import traceback
            traceback.print_exc()
            return result
    
    def _check_and_send_alerts(
        self,
        symbol: str,
        analysis: AnalysisResult,
        prediction: Optional[PredictionResult],
        suggestion: LLMSuggestion,
        quote: Optional[StockQuote]
    ) -> Optional[Alert]:
        """
        Check conditions and send alerts if triggered.
        
        Args:
            symbol: Stock symbol
            analysis: Technical analysis result
            prediction: ML prediction result
            suggestion: LLM suggestion
            quote: Real-time quote
            
        Returns:
            Alert if one was sent, None otherwise
        """
        alert = None
        
        # Check for significant move
        if quote and abs(quote.change_percent) >= self.config.notifications.significant_move_percent:
            direction = "UP" if quote.change_percent > 0 else "DOWN"
            message = f"""
{symbol} has moved {quote.change_percent:+.2f}% today!

Current Price: ₹{quote.price:.2f}
Day High: ₹{quote.high:.2f}
Day Low: ₹{quote.low:.2f}

{suggestion.get_alert_message() if suggestion else ''}
            """.strip()
            
            alert = self.notifier.send_significant_move_alert(
                symbol=symbol,
                change_percent=quote.change_percent,
                message=message
            )
        
        # Check for strong buy signal
        elif suggestion.short_term_action == "BUY" and suggestion.short_term_confidence == "HIGH":
            alert = self.notifier.send_buy_alert(
                symbol=symbol,
                message=suggestion.get_alert_message(),
                priority="HIGH"
            )
        
        # Check for buy signal with ML confirmation
        elif (suggestion.short_term_action == "BUY" and 
              prediction and prediction.short_term_signal == "BUY"):
            alert = self.notifier.send_buy_alert(
                symbol=symbol,
                message=suggestion.get_alert_message(),
                priority="NORMAL"
            )
        
        # Check for strong sell signal
        elif suggestion.short_term_action == "SELL" and suggestion.short_term_confidence == "HIGH":
            alert = self.notifier.send_sell_alert(
                symbol=symbol,
                message=suggestion.get_alert_message(),
                priority="HIGH"
            )
        
        return alert
    
    def run_analysis_cycle(self) -> Dict[str, Any]:
        """
        Run one complete analysis cycle for all watchlist stocks.
        
        Returns:
            Dictionary with results for each symbol
        """
        logger.info("Starting analysis cycle...")
        cycle_results = {}
        
        for symbol in self.config.watchlist.stocks:
            result = self.analyze_stock(symbol)
            if result:
                cycle_results[symbol] = result
        
        logger.info(f"Analysis cycle complete: {len(cycle_results)} stocks analyzed")
        return cycle_results
    
    def generate_daily_summary(self) -> str:
        """
        Generate a daily market summary.
        
        Returns:
            Summary text
        """
        lines = [
            "📊 Daily Stock AI Summary",
            f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M IST')}",
            "",
            "Stock Signals:"
        ]
        
        buy_signals = []
        sell_signals = []
        
        for symbol in self.config.watchlist.stocks:
            latest = self.db.get_latest_analysis(symbol, "llm")
            
            if latest:
                short_action = latest.get("short_term", {}).get("action", "HOLD")
                confidence = latest.get("short_term", {}).get("confidence", "MEDIUM")
                
                if short_action == "BUY":
                    buy_signals.append(f"🟢 {symbol} ({confidence})")
                elif short_action == "SELL":
                    sell_signals.append(f"🔴 {symbol} ({confidence})")
        
        if buy_signals:
            lines.append("\nBuy Signals:")
            lines.extend([f"  {s}" for s in buy_signals])
        
        if sell_signals:
            lines.append("\nSell Signals:")
            lines.extend([f"  {s}" for s in sell_signals])
        
        if not buy_signals and not sell_signals:
            lines.append("  No strong signals today")
        
        # Add database stats
        stats = self.db.get_statistics()
        lines.extend([
            "",
            f"Database: {stats['price_records']} price records, {stats['alerts']} alerts"
        ])
        
        return "\n".join(lines)
    
    def run(self, once: bool = False, train: bool = False, symbol: Optional[str] = None):
        """
        Main run loop.
        
        Args:
            once: Run once and exit
            train: Force model training
            symbol: Analyze single stock only
        """
        logger.info("=" * 50)
        logger.info("Starting Stock AI Trading Tool")
        logger.info(f"Watchlist: {len(self.config.watchlist.stocks)} stocks")
        logger.info(f"Market hours: {self.config.market.market_open} - {self.config.market.market_close} IST")
        logger.info("=" * 50)
        
        # Initialize historical data
        self.initialize_historical_data()
        
        # Train models if needed or forced
        if train:
            self.train_models(force=True)
        else:
            self.train_models()
        
        # Single stock analysis
        if symbol:
            result = self.analyze_stock(symbol)
            if result:
                self._print_analysis_result(result)
            return
        
        # Single run
        if once:
            self.run_analysis_cycle()
            summary = self.generate_daily_summary()
            print("\n" + summary)
            return
        
        # Continuous run
        logger.info("Entering continuous monitoring mode...")
        last_summary_date = None
        
        while self.running:
            try:
                current_time = datetime.now(self.ist)
                
                # Check if market is open
                if self.is_market_open():
                    logger.info(f"Market is OPEN - running analysis at {current_time.strftime('%H:%M:%S')}")
                    self.run_analysis_cycle()
                else:
                    logger.debug(f"Market is CLOSED - waiting at {current_time.strftime('%H:%M:%S')}")
                    
                    # Send daily summary after market close
                    if (current_time.hour == 16 and 
                        (last_summary_date is None or last_summary_date != current_time.date())):
                        summary = self.generate_daily_summary()
                        self.notifier.send_daily_summary(summary)
                        last_summary_date = current_time.date()
                
                # Weekly model retraining (Sunday)
                if current_time.weekday() == 6 and current_time.hour == 10:
                    self.train_models(force=True)
                
                # Periodic cleanup
                if current_time.hour == 0 and current_time.minute < 5:
                    self.db.cleanup_old_price_data()
                    self.db.cleanup_old_alerts()
                
                # Sleep until next cycle
                sleep_time = self.get_sleep_interval()
                logger.debug(f"Sleeping for {sleep_time} seconds...")
                
                # Sleep in intervals to allow for signal handling
                for _ in range(sleep_time):
                    if not self.running:
                        break
                    time.sleep(1)
                    
            except KeyboardInterrupt:
                logger.info("Interrupted by user")
                break
            except Exception as e:
                logger.error(f"Error in main loop: {e}")
                import traceback
                traceback.print_exc()
                time.sleep(60)  # Wait before retrying
        
        logger.info("Stock AI Trading Tool stopped")
    
    def _print_analysis_result(self, result: Dict[str, Any]):
        """Print analysis result to console."""
        print("\n" + "=" * 60)
        print(f"Analysis for {result['symbol']}")
        print("=" * 60)
        
        if result.get("quote"):
            q = result["quote"]
            print(f"\nCurrent Price: ₹{q['price']:.2f} ({q['change_percent']:+.2f}%)")
        
        if result.get("technical_analysis"):
            ta = result["technical_analysis"]
            print(f"\nTechnical Signals:")
            print(f"  Short-term: {ta['overall_short_term']}")
            print(f"  Long-term: {ta['overall_long_term']}")
        
        if result.get("ml_prediction"):
            ml = result["ml_prediction"]
            print(f"\nML Predictions:")
            print(f"  {ml['short_term']['days']}-day: ₹{ml['short_term']['predicted_price']:.2f} ({ml['short_term']['change_percent']:+.2f}%)")
            print(f"  {ml['long_term']['days']}-day: ₹{ml['long_term']['predicted_price']:.2f} ({ml['long_term']['change_percent']:+.2f}%)")
        
        if result.get("llm_suggestion"):
            llm = result["llm_suggestion"]
            print(f"\nLLM Recommendation:")
            print(f"  Short-term: {llm['short_term']['action']} ({llm['short_term']['confidence']})")
            print(f"  Long-term: {llm['long_term']['action']} ({llm['long_term']['confidence']})")
            
            if llm['short_term'].get('reasons'):
                print(f"\n  Reasons:")
                for reason in llm['short_term']['reasons'][:3]:
                    print(f"    • {reason}")
        
        print("\n" + "=" * 60)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Stock AI Trading Tool - Personal AI-powered stock analysis for Indian markets"
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run analysis once and exit"
    )
    parser.add_argument(
        "--train",
        action="store_true",
        help="Force ML model training"
    )
    parser.add_argument(
        "--symbol",
        type=str,
        help="Analyze a single stock symbol (e.g., RELIANCE.NS)"
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug logging"
    )
    
    args = parser.parse_args()
    
    # Set debug logging if requested
    if args.debug:
        CONFIG.logging.log_level = "DEBUG"
    
    # Setup logging
    setup_logging()
    
    # Create and run application
    app = StockAIApp()
    app.run(once=args.once, train=args.train, symbol=args.symbol)


if __name__ == "__main__":
    main()
