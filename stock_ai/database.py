"""
Database Module for Stock AI Trading Tool.

This module provides SQLite-based persistence:
- Historical price data storage
- Alert history
- Analysis results cache
- Model metadata

Usage:
    from database import Database
    
    db = Database()
    db.save_price_data(symbol, df)
    df = db.get_price_data(symbol, days=30)
"""

import logging
import sqlite3
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from contextlib import contextmanager
import pandas as pd
import json

from .config import CONFIG

# Configure logging
logger = logging.getLogger(__name__)


class Database:
    """
    SQLite database manager for Stock AI Tool.
    
    Handles all data persistence including:
    - Historical price data (OHLCV)
    - Alert history
    - Analysis results
    - Model training metadata
    
    Attributes:
        db_path: Path to SQLite database file
        config: Database configuration
    """
    
    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize database connection.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.config = CONFIG.database
        self.db_path = db_path or self.config.db_path
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        # Initialize database schema
        self._init_schema()
        
        logger.info(f"Database initialized at {self.db_path}")
    
    @contextmanager
    def _get_connection(self):
        """
        Get database connection with context management.
        
        Yields:
            SQLite connection object
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            conn.close()
    
    def _init_schema(self) -> None:
        """Initialize database schema."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Price data table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS price_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    date DATE NOT NULL,
                    open REAL,
                    high REAL,
                    low REAL,
                    close REAL,
                    volume INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(symbol, date)
                )
            """)
            
            # Create index for faster queries
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_price_symbol_date 
                ON price_data(symbol, date)
            """)
            
            # Alerts table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS alerts (
                    id TEXT PRIMARY KEY,
                    symbol TEXT NOT NULL,
                    alert_type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    message TEXT,
                    priority TEXT DEFAULT 'NORMAL',
                    timestamp TIMESTAMP NOT NULL,
                    sent_email BOOLEAN DEFAULT 0,
                    sent_telegram BOOLEAN DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_alerts_symbol_timestamp 
                ON alerts(symbol, timestamp)
            """)
            
            # Analysis results table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS analysis_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    analysis_type TEXT NOT NULL,
                    result_json TEXT NOT NULL,
                    timestamp TIMESTAMP NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_analysis_symbol_timestamp 
                ON analysis_results(symbol, timestamp)
            """)
            
            # Model metadata table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS model_metadata (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL UNIQUE,
                    model_path TEXT,
                    last_train_date TIMESTAMP,
                    train_samples INTEGER,
                    train_loss REAL,
                    val_loss REAL,
                    config_json TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Real-time quotes table (for caching)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS realtime_quotes (
                    symbol TEXT PRIMARY KEY,
                    price REAL,
                    change REAL,
                    change_percent REAL,
                    open REAL,
                    high REAL,
                    low REAL,
                    prev_close REAL,
                    volume INTEGER,
                    timestamp TIMESTAMP NOT NULL
                )
            """)
            
            logger.debug("Database schema initialized")
    
    # ==================== Price Data Methods ====================
    
    def save_price_data(self, symbol: str, df: pd.DataFrame) -> int:
        """
        Save historical price data to database.
        
        Args:
            symbol: Stock symbol
            df: DataFrame with OHLCV data
            
        Returns:
            Number of rows inserted/updated
        """
        if df is None or df.empty:
            return 0
        
        # Standardize column names
        df = df.copy()
        df.columns = [c.lower() for c in df.columns]
        
        # Ensure date column exists
        if "date" not in df.columns and "datetime" in df.columns:
            df["date"] = df["datetime"]
        
        if "date" not in df.columns:
            if df.index.name == "date" or df.index.name == "Date":
                df = df.reset_index()
                df.columns = [c.lower() for c in df.columns]
        
        rows_affected = 0
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            for _, row in df.iterrows():
                try:
                    date_val = row.get("date")
                    if hasattr(date_val, "date"):
                        date_val = date_val.date()
                    elif isinstance(date_val, str):
                        date_val = datetime.fromisoformat(date_val.split("T")[0]).date()
                    
                    cursor.execute("""
                        INSERT OR REPLACE INTO price_data 
                        (symbol, date, open, high, low, close, volume)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        symbol,
                        date_val,
                        float(row.get("open", 0)),
                        float(row.get("high", 0)),
                        float(row.get("low", 0)),
                        float(row.get("close", 0)),
                        int(row.get("volume", 0))
                    ))
                    rows_affected += 1
                except Exception as e:
                    logger.warning(f"Failed to insert row: {e}")
        
        logger.info(f"Saved {rows_affected} price records for {symbol}")
        return rows_affected
    
    def get_price_data(
        self,
        symbol: str,
        days: Optional[int] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> pd.DataFrame:
        """
        Get historical price data from database.
        
        Args:
            symbol: Stock symbol
            days: Number of days to retrieve (from today)
            start_date: Start date for data
            end_date: End date for data
            
        Returns:
            DataFrame with OHLCV data
        """
        with self._get_connection() as conn:
            query = "SELECT date, open, high, low, close, volume FROM price_data WHERE symbol = ?"
            params = [symbol]
            
            if days:
                cutoff = datetime.now() - timedelta(days=days)
                query += " AND date >= ?"
                params.append(cutoff.date())
            elif start_date:
                query += " AND date >= ?"
                params.append(start_date.date() if hasattr(start_date, "date") else start_date)
            
            if end_date:
                query += " AND date <= ?"
                params.append(end_date.date() if hasattr(end_date, "date") else end_date)
            
            query += " ORDER BY date ASC"
            
            df = pd.read_sql_query(query, conn, params=params, parse_dates=["date"])
        
        logger.debug(f"Retrieved {len(df)} price records for {symbol}")
        return df
    
    def get_latest_price_date(self, symbol: str) -> Optional[datetime]:
        """
        Get the most recent price date for a symbol.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            Latest date or None
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT MAX(date) as max_date FROM price_data WHERE symbol = ?",
                (symbol,)
            )
            row = cursor.fetchone()
            
            if row and row["max_date"]:
                return datetime.strptime(row["max_date"], "%Y-%m-%d")
        
        return None
    
    def cleanup_old_price_data(self) -> int:
        """
        Remove price data older than retention period.
        
        Returns:
            Number of rows deleted
        """
        cutoff = datetime.now() - timedelta(days=self.config.price_data_retention_days)
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM price_data WHERE date < ?", (cutoff.date(),))
            deleted = cursor.rowcount
        
        logger.info(f"Cleaned up {deleted} old price records")
        return deleted
    
    # ==================== Alert Methods ====================
    
    def save_alert(self, alert_dict: Dict[str, Any]) -> None:
        """
        Save an alert to database.
        
        Args:
            alert_dict: Alert dictionary
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT OR REPLACE INTO alerts
                (id, symbol, alert_type, title, message, priority, timestamp, sent_email, sent_telegram)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                alert_dict.get("id"),
                alert_dict.get("symbol"),
                alert_dict.get("alert_type"),
                alert_dict.get("title"),
                alert_dict.get("message"),
                alert_dict.get("priority", "NORMAL"),
                alert_dict.get("timestamp"),
                alert_dict.get("sent_email", False),
                alert_dict.get("sent_telegram", False)
            ))
        
        logger.debug(f"Saved alert: {alert_dict.get('id')}")
    
    def get_alerts(
        self,
        symbol: Optional[str] = None,
        alert_type: Optional[str] = None,
        days: int = 7,
        limit: int = 100
    ) -> List[Dict]:
        """
        Get alerts from database.
        
        Args:
            symbol: Filter by symbol
            alert_type: Filter by alert type
            days: Number of days to look back
            limit: Maximum number of alerts
            
        Returns:
            List of alert dictionaries
        """
        with self._get_connection() as conn:
            query = "SELECT * FROM alerts WHERE timestamp >= ?"
            params = [(datetime.now() - timedelta(days=days)).isoformat()]
            
            if symbol:
                query += " AND symbol = ?"
                params.append(symbol)
            
            if alert_type:
                query += " AND alert_type = ?"
                params.append(alert_type)
            
            query += " ORDER BY timestamp DESC LIMIT ?"
            params.append(limit)
            
            cursor = conn.cursor()
            cursor.execute(query, params)
            
            alerts = [dict(row) for row in cursor.fetchall()]
        
        return alerts
    
    def cleanup_old_alerts(self) -> int:
        """
        Remove alerts older than retention period.
        
        Returns:
            Number of rows deleted
        """
        cutoff = datetime.now() - timedelta(days=self.config.alert_retention_days)
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM alerts WHERE timestamp < ?", (cutoff.isoformat(),))
            deleted = cursor.rowcount
        
        logger.info(f"Cleaned up {deleted} old alerts")
        return deleted
    
    # ==================== Analysis Results Methods ====================
    
    def save_analysis_result(
        self,
        symbol: str,
        analysis_type: str,
        result: Dict[str, Any]
    ) -> None:
        """
        Save analysis result to database.
        
        Args:
            symbol: Stock symbol
            analysis_type: Type of analysis ("technical", "ml", "llm")
            result: Analysis result dictionary
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO analysis_results
                (symbol, analysis_type, result_json, timestamp)
                VALUES (?, ?, ?, ?)
            """, (
                symbol,
                analysis_type,
                json.dumps(result),
                datetime.now().isoformat()
            ))
        
        logger.debug(f"Saved {analysis_type} analysis for {symbol}")
    
    def get_latest_analysis(
        self,
        symbol: str,
        analysis_type: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get the most recent analysis result.
        
        Args:
            symbol: Stock symbol
            analysis_type: Type of analysis
            
        Returns:
            Analysis result dictionary or None
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT result_json, timestamp 
                FROM analysis_results 
                WHERE symbol = ? AND analysis_type = ?
                ORDER BY timestamp DESC
                LIMIT 1
            """, (symbol, analysis_type))
            
            row = cursor.fetchone()
            
            if row:
                result = json.loads(row["result_json"])
                result["_db_timestamp"] = row["timestamp"]
                return result
        
        return None
    
    # ==================== Model Metadata Methods ====================
    
    def save_model_metadata(
        self,
        symbol: str,
        model_path: str,
        train_samples: int,
        train_loss: float,
        val_loss: float,
        config: Dict[str, Any]
    ) -> None:
        """
        Save model training metadata.
        
        Args:
            symbol: Stock symbol
            model_path: Path to saved model
            train_samples: Number of training samples
            train_loss: Final training loss
            val_loss: Final validation loss
            config: Model configuration
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT OR REPLACE INTO model_metadata
                (symbol, model_path, last_train_date, train_samples, train_loss, val_loss, config_json, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                symbol,
                model_path,
                datetime.now().isoformat(),
                train_samples,
                train_loss,
                val_loss,
                json.dumps(config),
                datetime.now().isoformat()
            ))
        
        logger.info(f"Saved model metadata for {symbol}")
    
    def get_model_metadata(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get model metadata for a symbol.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            Model metadata dictionary or None
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute(
                "SELECT * FROM model_metadata WHERE symbol = ?",
                (symbol,)
            )
            
            row = cursor.fetchone()
            
            if row:
                return dict(row)
        
        return None
    
    # ==================== Real-time Quote Cache Methods ====================
    
    def cache_quote(self, quote_dict: Dict[str, Any]) -> None:
        """
        Cache a real-time quote.
        
        Args:
            quote_dict: Quote dictionary
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT OR REPLACE INTO realtime_quotes
                (symbol, price, change, change_percent, open, high, low, prev_close, volume, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                quote_dict.get("symbol"),
                quote_dict.get("price"),
                quote_dict.get("change"),
                quote_dict.get("change_percent"),
                quote_dict.get("open"),
                quote_dict.get("high"),
                quote_dict.get("low"),
                quote_dict.get("prev_close"),
                quote_dict.get("volume"),
                quote_dict.get("timestamp", datetime.now().isoformat())
            ))
    
    def get_cached_quote(self, symbol: str, max_age_seconds: int = 300) -> Optional[Dict]:
        """
        Get cached quote if not too old.
        
        Args:
            symbol: Stock symbol
            max_age_seconds: Maximum cache age in seconds
            
        Returns:
            Cached quote dictionary or None
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute(
                "SELECT * FROM realtime_quotes WHERE symbol = ?",
                (symbol,)
            )
            
            row = cursor.fetchone()
            
            if row:
                timestamp = datetime.fromisoformat(row["timestamp"])
                age = (datetime.now() - timestamp).total_seconds()
                
                if age <= max_age_seconds:
                    return dict(row)
        
        return None
    
    # ==================== Utility Methods ====================
    
    def export_to_csv(self, symbol: str, output_dir: Optional[str] = None) -> str:
        """
        Export price data to CSV file.
        
        Args:
            symbol: Stock symbol
            output_dir: Output directory (default from config)
            
        Returns:
            Path to exported CSV file
        """
        output_dir = output_dir or self.config.csv_backup_dir
        os.makedirs(output_dir, exist_ok=True)
        
        df = self.get_price_data(symbol)
        
        if df.empty:
            logger.warning(f"No data to export for {symbol}")
            return ""
        
        safe_symbol = symbol.replace(".", "_")
        filepath = os.path.join(output_dir, f"{safe_symbol}_{datetime.now().strftime('%Y%m%d')}.csv")
        
        df.to_csv(filepath, index=False)
        logger.info(f"Exported {len(df)} rows to {filepath}")
        
        return filepath
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get database statistics.
        
        Returns:
            Statistics dictionary
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            stats = {}
            
            # Count price data
            cursor.execute("SELECT COUNT(*) as count, COUNT(DISTINCT symbol) as symbols FROM price_data")
            row = cursor.fetchone()
            stats["price_records"] = row["count"]
            stats["symbols_with_data"] = row["symbols"]
            
            # Count alerts
            cursor.execute("SELECT COUNT(*) as count FROM alerts")
            stats["alerts"] = cursor.fetchone()["count"]
            
            # Count analysis results
            cursor.execute("SELECT COUNT(*) as count FROM analysis_results")
            stats["analysis_results"] = cursor.fetchone()["count"]
            
            # Database file size
            stats["db_size_mb"] = os.path.getsize(self.db_path) / (1024 * 1024)
        
        return stats
    
    def vacuum(self) -> None:
        """Optimize database by running VACUUM."""
        with self._get_connection() as conn:
            conn.execute("VACUUM")
        logger.info("Database vacuumed")


def main():
    """Test database functionality."""
    logging.basicConfig(level=logging.INFO)
    
    db = Database()
    
    # Test saving price data
    print("Testing price data storage...")
    test_df = pd.DataFrame({
        "date": pd.date_range(start="2024-01-01", periods=10, freq="D"),
        "open": [100 + i for i in range(10)],
        "high": [102 + i for i in range(10)],
        "low": [98 + i for i in range(10)],
        "close": [101 + i for i in range(10)],
        "volume": [1000000 + i * 10000 for i in range(10)]
    })
    
    rows = db.save_price_data("TEST.NS", test_df)
    print(f"Saved {rows} rows")
    
    # Test retrieving data
    retrieved = db.get_price_data("TEST.NS", days=30)
    print(f"Retrieved {len(retrieved)} rows")
    print(retrieved.head())
    
    # Test statistics
    stats = db.get_statistics()
    print(f"\nDatabase statistics: {stats}")
    
    # Cleanup test data
    with db._get_connection() as conn:
        conn.execute("DELETE FROM price_data WHERE symbol = 'TEST.NS'")
    print("\nTest data cleaned up")


if __name__ == "__main__":
    main()
