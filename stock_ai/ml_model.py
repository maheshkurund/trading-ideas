"""
Machine Learning Model Module for Stock AI Trading Tool.

This module provides LSTM-based price prediction:
- Data preprocessing and normalization
- LSTM model training
- Short-term (1-day) and long-term (30-day) predictions
- Model persistence and loading

Usage:
    from ml_model import StockPredictor
    
    predictor = StockPredictor("RELIANCE.NS")
    predictor.train(historical_df)
    predictions = predictor.predict()
"""

import logging
import os
import pickle
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import numpy as np
import pandas as pd

from .config import CONFIG

# Configure logging
logger = logging.getLogger(__name__)


@dataclass
class PredictionResult:
    """Result from price prediction."""
    
    symbol: str
    timestamp: str
    current_price: float
    
    # Short-term predictions
    short_term_days: int
    short_term_predicted_price: float
    short_term_change_percent: float
    short_term_signal: str  # "BUY", "SELL", "HOLD"
    short_term_confidence: float
    
    # Long-term predictions
    long_term_days: int
    long_term_predicted_price: float
    long_term_change_percent: float
    long_term_signal: str
    long_term_confidence: float
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "symbol": self.symbol,
            "timestamp": self.timestamp,
            "current_price": self.current_price,
            "short_term": {
                "days": self.short_term_days,
                "predicted_price": self.short_term_predicted_price,
                "change_percent": self.short_term_change_percent,
                "signal": self.short_term_signal,
                "confidence": self.short_term_confidence
            },
            "long_term": {
                "days": self.long_term_days,
                "predicted_price": self.long_term_predicted_price,
                "change_percent": self.long_term_change_percent,
                "signal": self.long_term_signal,
                "confidence": self.long_term_confidence
            }
        }
    
    def get_summary(self) -> str:
        """Get text summary of predictions."""
        lines = [
            f"Price Predictions for {self.symbol}",
            f"Current Price: ₹{self.current_price:.2f}",
            "-" * 40,
            f"Short-term ({self.short_term_days} day):",
            f"  Predicted: ₹{self.short_term_predicted_price:.2f} ({self.short_term_change_percent:+.2f}%)",
            f"  Signal: {self.short_term_signal} (Confidence: {self.short_term_confidence:.0%})",
            f"Long-term ({self.long_term_days} days):",
            f"  Predicted: ₹{self.long_term_predicted_price:.2f} ({self.long_term_change_percent:+.2f}%)",
            f"  Signal: {self.long_term_signal} (Confidence: {self.long_term_confidence:.0%})",
        ]
        return "\n".join(lines)


class StockPredictor:
    """
    LSTM-based stock price predictor.
    
    Uses historical OHLCV data to train LSTM models for price prediction.
    Supports both short-term (next day) and long-term (30 days) forecasts.
    
    Attributes:
        symbol: Stock symbol
        config: ML configuration
        model: Trained Keras model
        scaler: Data scaler for normalization
    """
    
    def __init__(self, symbol: str):
        """
        Initialize predictor for a stock.
        
        Args:
            symbol: Stock symbol (e.g., "RELIANCE.NS")
        """
        self.symbol = symbol
        self.config = CONFIG.ml
        self.model = None
        self.scaler = None
        self.is_trained = False
        self.last_train_date = None
        
        # Model file paths
        safe_symbol = symbol.replace(".", "_")
        self.model_path = os.path.join(self.config.models_dir, f"{safe_symbol}_model.keras")
        self.scaler_path = os.path.join(self.config.models_dir, f"{safe_symbol}_scaler.pkl")
        self.meta_path = os.path.join(self.config.models_dir, f"{safe_symbol}_meta.pkl")
        
        # Try to load existing model
        self._load_model()
    
    def _create_model(self, input_shape: Tuple[int, int]) -> Any:
        """
        Create LSTM model architecture.
        
        Args:
            input_shape: Shape of input data (lookback, features)
            
        Returns:
            Compiled Keras model
        """
        try:
            from tensorflow.keras.models import Sequential
            from tensorflow.keras.layers import LSTM, Dense, Dropout
            from tensorflow.keras.optimizers import Adam
            
            model = Sequential([
                LSTM(
                    self.config.lstm_units,
                    return_sequences=True,
                    input_shape=input_shape
                ),
                Dropout(0.2),
                LSTM(self.config.lstm_units, return_sequences=False),
                Dropout(0.2),
                Dense(25),
                Dense(1)
            ])
            
            model.compile(
                optimizer=Adam(learning_rate=0.001),
                loss='mean_squared_error',
                metrics=['mae']
            )
            
            logger.info(f"Created LSTM model for {self.symbol}")
            return model
            
        except ImportError:
            logger.error("TensorFlow/Keras not installed. Install with: pip install tensorflow")
            raise
    
    def _prepare_data(
        self,
        df: pd.DataFrame,
        lookback: Optional[int] = None
    ) -> Tuple[np.ndarray, np.ndarray, Any]:
        """
        Prepare data for LSTM training.
        
        Args:
            df: DataFrame with OHLCV data
            lookback: Number of days to look back
            
        Returns:
            Tuple of (X_train, y_train, scaler)
        """
        from sklearn.preprocessing import MinMaxScaler
        
        if lookback is None:
            lookback = self.config.lstm_lookback
        
        # Use closing prices for prediction
        if "close" not in df.columns:
            df.columns = [c.lower() for c in df.columns]
        
        data = df["close"].values.reshape(-1, 1)
        
        # Normalize data
        scaler = MinMaxScaler(feature_range=(0, 1))
        scaled_data = scaler.fit_transform(data)
        
        # Create sequences
        X, y = [], []
        for i in range(lookback, len(scaled_data)):
            X.append(scaled_data[i - lookback:i, 0])
            y.append(scaled_data[i, 0])
        
        X = np.array(X)
        y = np.array(y)
        
        # Reshape for LSTM [samples, time steps, features]
        X = np.reshape(X, (X.shape[0], X.shape[1], 1))
        
        return X, y, scaler
    
    def train(
        self,
        df: pd.DataFrame,
        epochs: Optional[int] = None,
        batch_size: Optional[int] = None,
        validation_split: float = 0.2
    ) -> Dict[str, float]:
        """
        Train LSTM model on historical data.
        
        Args:
            df: DataFrame with OHLCV data (at least 2 years recommended)
            epochs: Training epochs
            batch_size: Batch size
            validation_split: Fraction of data for validation
            
        Returns:
            Dictionary with training metrics
        """
        if epochs is None:
            epochs = self.config.lstm_epochs
        if batch_size is None:
            batch_size = self.config.lstm_batch_size
        
        logger.info(f"Training LSTM model for {self.symbol}")
        
        # Prepare data
        X, y, self.scaler = self._prepare_data(df)
        
        if len(X) < 100:
            logger.warning(f"Insufficient data for training: {len(X)} samples")
            return {"error": "insufficient_data"}
        
        # Split into train/validation
        split_idx = int(len(X) * (1 - validation_split))
        X_train, X_val = X[:split_idx], X[split_idx:]
        y_train, y_val = y[:split_idx], y[split_idx:]
        
        # Create model
        self.model = self._create_model((X.shape[1], 1))
        
        # Train with early stopping
        try:
            from tensorflow.keras.callbacks import EarlyStopping
            
            early_stop = EarlyStopping(
                monitor='val_loss',
                patience=10,
                restore_best_weights=True
            )
            
            history = self.model.fit(
                X_train, y_train,
                epochs=epochs,
                batch_size=batch_size,
                validation_data=(X_val, y_val),
                callbacks=[early_stop],
                verbose=0
            )
            
            # Get final metrics
            train_loss = history.history['loss'][-1]
            val_loss = history.history['val_loss'][-1]
            
            self.is_trained = True
            self.last_train_date = datetime.now()
            
            # Save model
            self._save_model()
            
            logger.info(f"Model trained - Train Loss: {train_loss:.6f}, Val Loss: {val_loss:.6f}")
            
            return {
                "train_loss": train_loss,
                "val_loss": val_loss,
                "epochs_trained": len(history.history['loss']),
                "samples": len(X)
            }
            
        except Exception as e:
            logger.error(f"Training failed: {e}")
            return {"error": str(e)}
    
    def predict(
        self,
        recent_data: pd.DataFrame,
        short_term_days: Optional[int] = None,
        long_term_days: Optional[int] = None
    ) -> Optional[PredictionResult]:
        """
        Generate price predictions.
        
        Args:
            recent_data: Recent OHLCV data (at least lookback period)
            short_term_days: Days for short-term prediction
            long_term_days: Days for long-term prediction
            
        Returns:
            PredictionResult or None if prediction fails
        """
        if not self.is_trained or self.model is None:
            logger.warning(f"Model not trained for {self.symbol}")
            return None
        
        if short_term_days is None:
            short_term_days = self.config.short_term_days
        if long_term_days is None:
            long_term_days = self.config.long_term_days
        
        try:
            # Prepare recent data
            if "close" not in recent_data.columns:
                recent_data.columns = [c.lower() for c in recent_data.columns]
            
            prices = recent_data["close"].values[-self.config.lstm_lookback:]
            current_price = prices[-1]
            
            if len(prices) < self.config.lstm_lookback:
                logger.warning("Insufficient recent data for prediction")
                return None
            
            # Normalize
            scaled_prices = self.scaler.transform(prices.reshape(-1, 1))
            
            # Predict short-term (iterative prediction)
            short_term_pred = self._predict_days(scaled_prices, short_term_days)
            short_term_price = self.scaler.inverse_transform([[short_term_pred]])[0, 0]
            short_term_change = (short_term_price / current_price - 1) * 100
            
            # Predict long-term
            long_term_pred = self._predict_days(scaled_prices, long_term_days)
            long_term_price = self.scaler.inverse_transform([[long_term_pred]])[0, 0]
            long_term_change = (long_term_price / current_price - 1) * 100
            
            # Generate signals based on threshold
            threshold = self.config.buy_threshold_percent
            
            def get_signal(change: float) -> Tuple[str, float]:
                if change >= threshold:
                    confidence = min(abs(change) / (threshold * 2), 1.0)
                    return "BUY", confidence
                elif change <= -threshold:
                    confidence = min(abs(change) / (threshold * 2), 1.0)
                    return "SELL", confidence
                else:
                    return "HOLD", 0.5
            
            short_signal, short_conf = get_signal(short_term_change)
            long_signal, long_conf = get_signal(long_term_change)
            
            result = PredictionResult(
                symbol=self.symbol,
                timestamp=datetime.now().isoformat(),
                current_price=current_price,
                short_term_days=short_term_days,
                short_term_predicted_price=short_term_price,
                short_term_change_percent=short_term_change,
                short_term_signal=short_signal,
                short_term_confidence=short_conf,
                long_term_days=long_term_days,
                long_term_predicted_price=long_term_price,
                long_term_change_percent=long_term_change,
                long_term_signal=long_signal,
                long_term_confidence=long_conf
            )
            
            logger.info(f"Predictions for {self.symbol}: Short-term {short_term_change:+.2f}%, Long-term {long_term_change:+.2f}%")
            return result
            
        except Exception as e:
            logger.error(f"Prediction failed for {self.symbol}: {e}")
            return None
    
    def _predict_days(self, scaled_data: np.ndarray, days: int) -> float:
        """
        Predict price for N days ahead using iterative prediction.
        
        Args:
            scaled_data: Normalized price data
            days: Number of days to predict ahead
            
        Returns:
            Predicted normalized price
        """
        current_sequence = scaled_data.flatten().tolist()
        
        for _ in range(days):
            # Prepare input
            X = np.array(current_sequence[-self.config.lstm_lookback:])
            X = X.reshape(1, self.config.lstm_lookback, 1)
            
            # Predict next day
            pred = self.model.predict(X, verbose=0)[0, 0]
            current_sequence.append(pred)
        
        return current_sequence[-1]
    
    def _save_model(self) -> None:
        """Save model, scaler, and metadata to disk."""
        try:
            os.makedirs(self.config.models_dir, exist_ok=True)
            
            # Save Keras model
            self.model.save(self.model_path)
            
            # Save scaler
            with open(self.scaler_path, 'wb') as f:
                pickle.dump(self.scaler, f)
            
            # Save metadata
            meta = {
                "symbol": self.symbol,
                "last_train_date": self.last_train_date.isoformat() if self.last_train_date else None,
                "lookback": self.config.lstm_lookback,
                "lstm_units": self.config.lstm_units
            }
            with open(self.meta_path, 'wb') as f:
                pickle.dump(meta, f)
            
            logger.info(f"Model saved for {self.symbol}")
            
        except Exception as e:
            logger.error(f"Failed to save model: {e}")
    
    def _load_model(self) -> bool:
        """
        Load model from disk if available.
        
        Returns:
            True if model loaded successfully
        """
        try:
            if not os.path.exists(self.model_path):
                return False
            
            from tensorflow.keras.models import load_model
            
            self.model = load_model(self.model_path)
            
            with open(self.scaler_path, 'rb') as f:
                self.scaler = pickle.load(f)
            
            with open(self.meta_path, 'rb') as f:
                meta = pickle.load(f)
                self.last_train_date = datetime.fromisoformat(meta["last_train_date"]) if meta.get("last_train_date") else None
            
            self.is_trained = True
            logger.info(f"Model loaded for {self.symbol}")
            return True
            
        except Exception as e:
            logger.warning(f"Failed to load model for {self.symbol}: {e}")
            return False
    
    def needs_retraining(self) -> bool:
        """
        Check if model needs retraining based on configured interval.
        
        Returns:
            True if model should be retrained
        """
        if not self.is_trained or self.last_train_date is None:
            return True
        
        days_since_training = (datetime.now() - self.last_train_date).days
        return days_since_training >= self.config.retrain_interval_days


class ModelManager:
    """
    Manages multiple stock predictors.
    
    Handles training, prediction, and model lifecycle for all watchlist stocks.
    """
    
    def __init__(self):
        """Initialize model manager."""
        self.predictors: Dict[str, StockPredictor] = {}
        self.config = CONFIG
    
    def get_predictor(self, symbol: str) -> StockPredictor:
        """
        Get or create predictor for a symbol.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            StockPredictor instance
        """
        if symbol not in self.predictors:
            self.predictors[symbol] = StockPredictor(symbol)
        return self.predictors[symbol]
    
    def train_all(self, historical_data: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
        """
        Train models for all symbols that need training.
        
        Args:
            historical_data: Dictionary mapping symbol to DataFrame
            
        Returns:
            Training results for each symbol
        """
        results = {}
        
        for symbol, df in historical_data.items():
            predictor = self.get_predictor(symbol)
            
            if predictor.needs_retraining():
                logger.info(f"Training model for {symbol}")
                results[symbol] = predictor.train(df)
            else:
                results[symbol] = {"status": "skipped", "reason": "recently_trained"}
        
        return results
    
    def predict_all(self, recent_data: Dict[str, pd.DataFrame]) -> Dict[str, PredictionResult]:
        """
        Generate predictions for all symbols.
        
        Args:
            recent_data: Dictionary mapping symbol to recent DataFrame
            
        Returns:
            Dictionary mapping symbol to PredictionResult
        """
        predictions = {}
        
        for symbol, df in recent_data.items():
            predictor = self.get_predictor(symbol)
            
            if predictor.is_trained:
                pred = predictor.predict(df)
                if pred:
                    predictions[symbol] = pred
        
        return predictions


def main():
    """Test ML model functionality."""
    import yfinance as yf
    
    logging.basicConfig(level=logging.INFO)
    
    # Fetch sample data
    print("Fetching historical data for RELIANCE.NS...")
    ticker = yf.Ticker("RELIANCE.NS")
    df = ticker.history(period="2y")
    df = df.reset_index()
    
    # Create and train predictor
    print("\nTraining LSTM model...")
    predictor = StockPredictor("RELIANCE.NS")
    
    if predictor.needs_retraining():
        results = predictor.train(df)
        print(f"Training results: {results}")
    
    # Make predictions
    print("\nGenerating predictions...")
    prediction = predictor.predict(df)
    
    if prediction:
        print("\n" + prediction.get_summary())


if __name__ == "__main__":
    main()
