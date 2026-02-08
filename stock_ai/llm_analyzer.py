"""
LLM Analyzer Module for Stock AI Trading Tool.

This module provides local LLM integration using Ollama:
- RAG-based analysis (analyzes data, doesn't learn/train)
- Generates buy/sell suggestions with rationale
- Correlates technical indicators with ML predictions
- Privacy-focused local execution

Usage:
    from llm_analyzer import LLMAnalyzer

    analyzer = LLMAnalyzer()
    suggestion = analyzer.analyze(symbol, indicators, predictions, price_action)
"""

import logging
import json
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field

from .config import CONFIG
from .indicators import AnalysisResult
from .ml_model import PredictionResult

# Configure logging
logger = logging.getLogger(__name__)


@dataclass
class LLMSuggestion:
    """Structured suggestion from LLM analysis."""

    symbol: str
    timestamp: str

    # Short-term analysis
    short_term_action: str  # "BUY", "HOLD", "SELL"
    short_term_confidence: str  # "HIGH", "MEDIUM", "LOW"
    short_term_reasons: List[str] = field(default_factory=list)
    short_term_entry_price: Optional[float] = None
    short_term_target_price: Optional[float] = None
    short_term_stop_loss: Optional[float] = None

    # Long-term analysis
    long_term_action: str = "HOLD"
    long_term_confidence: str = "MEDIUM"
    long_term_reasons: List[str] = field(default_factory=list)
    long_term_entry_price: Optional[float] = None
    long_term_target_price: Optional[float] = None

    # Risk assessment
    risk_factors: List[str] = field(default_factory=list)

    # Raw LLM response
    raw_response: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "symbol": self.symbol,
            "timestamp": self.timestamp,
            "short_term": {
                "action": self.short_term_action,
                "confidence": self.short_term_confidence,
                "reasons": self.short_term_reasons,
                "entry_price": self.short_term_entry_price,
                "target_price": self.short_term_target_price,
                "stop_loss": self.short_term_stop_loss,
            },
            "long_term": {
                "action": self.long_term_action,
                "confidence": self.long_term_confidence,
                "reasons": self.long_term_reasons,
                "entry_price": self.long_term_entry_price,
                "target_price": self.long_term_target_price,
            },
            "risk_factors": self.risk_factors,
        }

    def get_summary(self) -> str:
        """Get formatted summary."""
        lines = [
            f"=== LLM Analysis for {self.symbol} ===",
            f"Generated: {self.timestamp}",
            "",
            "SHORT-TERM OUTLOOK:",
            f"  Action: {self.short_term_action} (Confidence: {self.short_term_confidence})",
        ]

        if self.short_term_entry_price:
            lines.append(f"  Entry: ₹{self.short_term_entry_price:.2f}")
        if self.short_term_target_price:
            lines.append(f"  Target: ₹{self.short_term_target_price:.2f}")
        if self.short_term_stop_loss:
            lines.append(f"  Stop Loss: ₹{self.short_term_stop_loss:.2f}")

        lines.append("  Reasons:")
        for reason in self.short_term_reasons[:3]:
            lines.append(f"    • {reason}")

        lines.extend(
            [
                "",
                "LONG-TERM OUTLOOK:",
                f"  Action: {self.long_term_action} (Confidence: {self.long_term_confidence})",
            ]
        )

        if self.long_term_entry_price:
            lines.append(f"  Entry: ₹{self.long_term_entry_price:.2f}")
        if self.long_term_target_price:
            lines.append(f"  Target: ₹{self.long_term_target_price:.2f}")

        lines.append("  Reasons:")
        for reason in self.long_term_reasons[:3]:
            lines.append(f"    • {reason}")

        if self.risk_factors:
            lines.extend(["", "RISK FACTORS:"])
            for risk in self.risk_factors[:3]:
                lines.append(f"  ⚠ {risk}")

        return "\n".join(lines)

    def get_alert_message(self) -> str:
        """Get concise message for notifications."""
        action_emoji = {"BUY": "🟢", "SELL": "🔴", "HOLD": "🟡"}

        st_emoji = action_emoji.get(self.short_term_action, "⚪")
        lt_emoji = action_emoji.get(self.long_term_action, "⚪")

        msg = f"""📊 {self.symbol} Analysis

Short-term: {st_emoji} {self.short_term_action} ({self.short_term_confidence})
Long-term: {lt_emoji} {self.long_term_action} ({self.long_term_confidence})

Key Points:
• {self.short_term_reasons[0] if self.short_term_reasons else 'No specific signals'}
• {self.long_term_reasons[0] if self.long_term_reasons else 'No specific signals'}
"""

        if self.short_term_entry_price and self.short_term_action == "BUY":
            msg += f"\nEntry: ₹{self.short_term_entry_price:.2f}"
            if self.short_term_target_price:
                msg += f" | Target: ₹{self.short_term_target_price:.2f}"
            if self.short_term_stop_loss:
                msg += f" | SL: ₹{self.short_term_stop_loss:.2f}"

        return msg


class LLMAnalyzer:
    """
    Local LLM analyzer using Ollama.

    This is a RAG-based analyzer that:
    - Takes technical indicators and ML predictions as context
    - Uses local LLM (Ollama) to generate analysis
    - Does NOT learn or train - purely analyzes provided data
    - Maintains privacy by running locally

    Attributes:
        config: LLM configuration
        ollama_available: Whether Ollama is accessible
    """

    def __init__(self):
        """Initialize LLM analyzer."""
        self.config = CONFIG.llm
        self.ollama_available = False
        self._check_ollama()

    def _check_ollama(self) -> bool:
        """
        Check if Ollama is available and model is loaded.

        Returns:
            True if Ollama is ready to use
        """
        try:
            import ollama

            # Try to list models to verify connection
            models_response = ollama.list()

            # Parse model names - handle ListResponse object with Model objects
            model_names = []

            # Access .models attribute directly (ollama._types.ListResponse)
            models_list = getattr(models_response, 'models', []) or []

            for m in models_list:
                # Model object has .model attribute containing 'llama3:latest'
                model_name = getattr(m, 'model', None)
                if model_name:
                    # Extract base name before colon
                    base_name = model_name.split(':')[0]
                    if base_name:
                        model_names.append(base_name)

            if self.config.ollama_model in model_names or any(
                self.config.ollama_model in n for n in model_names
            ):
                self.ollama_available = True
                logger.info(f"Ollama ready with model: {self.config.ollama_model}")
            else:
                logger.warning(
                    f"Model {self.config.ollama_model} not found. Available: {model_names}"
                )
                logger.info(f"Run: ollama pull {self.config.ollama_model}")
                self.ollama_available = False

            return self.ollama_available

        except ImportError:
            logger.error(
                "Ollama Python library not installed. Install with: pip install ollama"
            )
            return False
        except Exception as e:
            logger.warning(f"Ollama not available: {e}")
            logger.info("Ensure Ollama is running: ollama serve")
            return False

    def _format_indicators(self, analysis: AnalysisResult) -> str:
        """Format technical indicators for LLM prompt."""
        lines = []

        for ind in analysis.indicators:
            lines.append(f"- {ind.name}: {ind.value:.2f}")
            lines.append(f"  Signal: {ind.signal.value}")
            lines.append(f"  {ind.description}")

        lines.append(
            f"\nOverall Short-term Signal: {analysis.overall_short_term.value}"
        )
        lines.append(f"Overall Long-term Signal: {analysis.overall_long_term.value}")

        return "\n".join(lines)

    def _format_predictions(self, prediction: PredictionResult) -> str:
        """Format ML predictions for LLM prompt."""
        lines = [
            f"Current Price: ₹{prediction.current_price:.2f}",
            "",
            f"Short-term Prediction ({prediction.short_term_days} day):",
            f"  Predicted Price: ₹{prediction.short_term_predicted_price:.2f}",
            f"  Expected Change: {prediction.short_term_change_percent:+.2f}%",
            f"  ML Signal: {prediction.short_term_signal}",
            f"  Confidence: {prediction.short_term_confidence:.0%}",
            "",
            f"Long-term Prediction ({prediction.long_term_days} days):",
            f"  Predicted Price: ₹{prediction.long_term_predicted_price:.2f}",
            f"  Expected Change: {prediction.long_term_change_percent:+.2f}%",
            f"  ML Signal: {prediction.long_term_signal}",
            f"  Confidence: {prediction.long_term_confidence:.0%}",
        ]

        return "\n".join(lines)

    def _format_price_action(self, price_action: Dict[str, float]) -> str:
        """Format recent price action for LLM prompt."""
        lines = [
            f"Current Price: ₹{price_action.get('current_price', 0):.2f}",
            f"Today's Open: ₹{price_action.get('open', 0):.2f}",
            f"Today's High: ₹{price_action.get('high', 0):.2f}",
            f"Today's Low: ₹{price_action.get('low', 0):.2f}",
            f"Day Change: {price_action.get('change_percent', 0):+.2f}%",
            f"50-day SMA: ₹{price_action.get('sma_50', 0):.2f}",
            f"200-day SMA: ₹{price_action.get('sma_200', 0):.2f}",
            f"RSI: {price_action.get('rsi', 50):.1f}",
        ]

        return "\n".join(lines)

    def _build_prompt(
        self,
        symbol: str,
        analysis: AnalysisResult,
        prediction: Optional[PredictionResult],
        fundamentals: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Build analysis prompt for LLM.

        Args:
            symbol: Stock symbol
            analysis: Technical analysis result
            prediction: ML prediction result
            fundamentals: Fundamental data (optional)

        Returns:
            Formatted prompt string
        """
        indicators_text = self._format_indicators(analysis)

        if prediction:
            predictions_text = self._format_predictions(prediction)
        else:
            predictions_text = "ML predictions not available"

        price_action_text = self._format_price_action(analysis.price_action)

        # Add fundamentals if available
        fundamentals_text = ""
        if fundamentals:
            fundamentals_text = f"""

FUNDAMENTAL DATA:
- P/E Ratio: {fundamentals.get('pe_ratio', 'N/A')}
- Forward P/E: {fundamentals.get('forward_pe', 'N/A')}
- P/B Ratio: {fundamentals.get('pb_ratio', 'N/A')}
- Dividend Yield: {fundamentals.get('dividend_yield', 'N/A')}
- Debt to Equity: {fundamentals.get('debt_to_equity', 'N/A')}
- ROE: {fundamentals.get('roe', 'N/A')}
- 52-week High: ₹{fundamentals.get('52_week_high', 'N/A')}
- 52-week Low: ₹{fundamentals.get('52_week_low', 'N/A')}
"""

        prompt = self.config.analysis_prompt_template.format(
            stock_symbol=symbol,
            indicators=indicators_text,
            predictions=predictions_text,
            price_action=price_action_text,
        )

        if fundamentals_text:
            prompt += fundamentals_text

        # Add structured output instruction
        prompt += """

Please provide your analysis in a structured format with clear sections:
1. SHORT-TERM (1-7 days): [BUY/HOLD/SELL] - [HIGH/MEDIUM/LOW confidence]
2. LONG-TERM (1-3 months): [BUY/HOLD/SELL] - [HIGH/MEDIUM/LOW confidence]
3. Entry, target, and stop-loss levels if recommending BUY
4. Key reasons (bullet points)
5. Risk factors

Keep the response concise and actionable."""

        return prompt

    def _parse_llm_response(self, symbol: str, response: str) -> LLMSuggestion:
        """
        Parse LLM response into structured suggestion.

        Args:
            symbol: Stock symbol
            response: Raw LLM response text

        Returns:
            Structured LLMSuggestion
        """
        suggestion = LLMSuggestion(
            symbol=symbol,
            timestamp=datetime.now().isoformat(),
            short_term_action="HOLD",
            short_term_confidence="MEDIUM",
            long_term_action="HOLD",
            long_term_confidence="MEDIUM",
            raw_response=response,
        )

        # Parse response (simple keyword extraction)
        response_upper = response.upper()
        lines = response.split("\n")

        # Extract short-term action
        for line in lines:
            line_upper = line.upper()
            if "SHORT-TERM" in line_upper or "SHORT TERM" in line_upper:
                if "BUY" in line_upper:
                    suggestion.short_term_action = "BUY"
                elif "SELL" in line_upper:
                    suggestion.short_term_action = "SELL"

                if "HIGH" in line_upper:
                    suggestion.short_term_confidence = "HIGH"
                elif "LOW" in line_upper:
                    suggestion.short_term_confidence = "LOW"
                break

        # Extract long-term action
        for line in lines:
            line_upper = line.upper()
            if "LONG-TERM" in line_upper or "LONG TERM" in line_upper:
                if "BUY" in line_upper:
                    suggestion.long_term_action = "BUY"
                elif "SELL" in line_upper:
                    suggestion.long_term_action = "SELL"

                if "HIGH" in line_upper:
                    suggestion.long_term_confidence = "HIGH"
                elif "LOW" in line_upper:
                    suggestion.long_term_confidence = "LOW"
                break

        # Extract reasons (lines starting with - or •)
        current_section = None
        for line in lines:
            line_stripped = line.strip()
            line_upper = line_stripped.upper()

            if "SHORT-TERM" in line_upper or "SHORT TERM" in line_upper:
                current_section = "short"
            elif "LONG-TERM" in line_upper or "LONG TERM" in line_upper:
                current_section = "long"
            elif "RISK" in line_upper:
                current_section = "risk"
            elif line_stripped.startswith(("-", "•", "*", "·")):
                reason = line_stripped.lstrip("-•*· ").strip()
                if reason:
                    if current_section == "short":
                        suggestion.short_term_reasons.append(reason)
                    elif current_section == "long":
                        suggestion.long_term_reasons.append(reason)
                    elif current_section == "risk":
                        suggestion.risk_factors.append(reason)

        # Extract price levels (simple regex-like extraction)
        import re

        # Look for entry price
        entry_match = re.search(
            r"entry[:\s]*(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d{1,2})?)",
            response,
            re.IGNORECASE,
        )
        if entry_match:
            try:
                suggestion.short_term_entry_price = float(
                    entry_match.group(1).replace(",", "")
                )
            except ValueError:
                pass

        # Look for target price
        target_match = re.search(
            r"target[:\s]*(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d{1,2})?)",
            response,
            re.IGNORECASE,
        )
        if target_match:
            try:
                suggestion.short_term_target_price = float(
                    target_match.group(1).replace(",", "")
                )
            except ValueError:
                pass

        # Look for stop loss
        sl_match = re.search(
            r"stop[- ]?loss[:\s]*(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d{1,2})?)",
            response,
            re.IGNORECASE,
        )
        if sl_match:
            try:
                suggestion.short_term_stop_loss = float(
                    sl_match.group(1).replace(",", "")
                )
            except ValueError:
                pass

        # If no reasons extracted, add default based on action
        if not suggestion.short_term_reasons:
            suggestion.short_term_reasons = ["Based on technical indicators analysis"]
        if not suggestion.long_term_reasons:
            suggestion.long_term_reasons = ["Based on trend and ML predictions"]

        return suggestion

    def analyze(
        self,
        symbol: str,
        analysis: AnalysisResult,
        prediction: Optional[PredictionResult] = None,
        fundamentals: Optional[Dict[str, Any]] = None,
    ) -> LLMSuggestion:
        """
        Analyze stock using local LLM.

        This is a RAG-based analysis that:
        - Takes provided data as context
        - Queries local LLM for interpretation
        - Does NOT learn or modify any models

        Args:
            symbol: Stock symbol
            analysis: Technical analysis result
            prediction: ML prediction result (optional)
            fundamentals: Fundamental data (optional)

        Returns:
            LLMSuggestion with analysis results
        """
        logger.info(f"Generating LLM analysis for {symbol}")

        # Build prompt with context
        prompt = self._build_prompt(symbol, analysis, prediction, fundamentals)

        if self.ollama_available:
            try:
                import ollama

                response = ollama.chat(
                    model=self.config.ollama_model,
                    messages=[
                        {
                            "role": "system",
                            "content": "You are a stock market analyst assistant. Provide concise, factual analysis based only on the data provided. Do not make claims beyond what the data supports.",
                        },
                        {"role": "user", "content": prompt},
                    ],
                )

                response_text = response["message"]["content"]
                suggestion = self._parse_llm_response(symbol, response_text)

                logger.info(
                    f"LLM analysis complete for {symbol}: ST={suggestion.short_term_action}, LT={suggestion.long_term_action}"
                )
                return suggestion

            except Exception as e:
                logger.error(f"LLM analysis failed: {e}")
                return self._fallback_analysis(symbol, analysis, prediction)
        else:
            logger.warning("Ollama not available, using rule-based fallback")
            return self._fallback_analysis(symbol, analysis, prediction)

    def _fallback_analysis(
        self,
        symbol: str,
        analysis: AnalysisResult,
        prediction: Optional[PredictionResult],
    ) -> LLMSuggestion:
        """
        Fallback rule-based analysis when LLM is not available.

        Args:
            symbol: Stock symbol
            analysis: Technical analysis result
            prediction: ML prediction result

        Returns:
            LLMSuggestion based on rules
        """
        suggestion = LLMSuggestion(
            symbol=symbol,
            timestamp=datetime.now().isoformat(),
            short_term_action="HOLD",
            short_term_confidence="MEDIUM",
            long_term_action="HOLD",
            long_term_confidence="MEDIUM",
            raw_response="[Rule-based analysis - LLM not available]",
        )

        # Determine short-term action from indicators
        short_signal = analysis.overall_short_term.value
        if "BUY" in short_signal:
            suggestion.short_term_action = "BUY"
            suggestion.short_term_confidence = (
                "HIGH" if "STRONG" in short_signal else "MEDIUM"
            )
        elif "SELL" in short_signal:
            suggestion.short_term_action = "SELL"
            suggestion.short_term_confidence = (
                "HIGH" if "STRONG" in short_signal else "MEDIUM"
            )

        # Determine long-term action
        long_signal = analysis.overall_long_term.value
        if "BUY" in long_signal:
            suggestion.long_term_action = "BUY"
            suggestion.long_term_confidence = (
                "HIGH" if "STRONG" in long_signal else "MEDIUM"
            )
        elif "SELL" in long_signal:
            suggestion.long_term_action = "SELL"
            suggestion.long_term_confidence = (
                "HIGH" if "STRONG" in long_signal else "MEDIUM"
            )

        # Correlate with ML predictions if available
        if prediction:
            if (
                prediction.short_term_signal == "BUY"
                and suggestion.short_term_action == "BUY"
            ):
                suggestion.short_term_confidence = "HIGH"
                suggestion.short_term_reasons.append(
                    f"ML model predicts {prediction.short_term_change_percent:+.1f}% gain"
                )
            elif prediction.short_term_signal != suggestion.short_term_action:
                suggestion.short_term_confidence = "LOW"
                suggestion.short_term_reasons.append(
                    "Conflicting signals between indicators and ML"
                )

        # Add indicator-based reasons
        for ind in analysis.indicators:
            if (
                ind.signal.value in ["BUY", "STRONG_BUY"]
                and suggestion.short_term_action == "BUY"
            ):
                suggestion.short_term_reasons.append(ind.description)
            elif (
                ind.signal.value in ["SELL", "STRONG_SELL"]
                and suggestion.short_term_action == "SELL"
            ):
                suggestion.short_term_reasons.append(ind.description)

        # Limit reasons
        suggestion.short_term_reasons = suggestion.short_term_reasons[:3]
        suggestion.long_term_reasons = suggestion.long_term_reasons[:3] or [
            "Based on SMA trend analysis"
        ]

        # Add risk factors
        price_action = analysis.price_action
        if price_action.get("rsi", 50) > 70:
            suggestion.risk_factors.append("RSI indicates overbought condition")
        elif price_action.get("rsi", 50) < 30:
            suggestion.risk_factors.append(
                "RSI indicates oversold - potential further downside"
            )

        current_price = price_action.get("current_price", 0)
        sma_200 = price_action.get("sma_200", current_price)
        if current_price > sma_200 * 1.2:
            suggestion.risk_factors.append(
                "Price significantly above 200 SMA - extended"
            )

        # Set price levels for buy recommendations
        if suggestion.short_term_action == "BUY" and current_price > 0:
            suggestion.short_term_entry_price = current_price
            suggestion.short_term_target_price = current_price * 1.05  # 5% target
            suggestion.short_term_stop_loss = current_price * 0.97  # 3% stop loss

        return suggestion


def main():
    """Test LLM analyzer functionality."""
    logging.basicConfig(level=logging.INFO)

    # Create mock analysis result for testing
    from .indicators import Signal, IndicatorResult, AnalysisResult

    mock_analysis = AnalysisResult(
        symbol="RELIANCE.NS",
        timestamp=datetime.now().isoformat(),
        indicators=[
            IndicatorResult(
                "RSI", 35.5, Signal.BUY, "RSI indicates near oversold", "short-term"
            ),
            IndicatorResult(
                "MACD", 2.5, Signal.BUY, "MACD above signal line", "short-term"
            ),
            IndicatorResult(
                "SMA Crossover", 2450.0, Signal.BUY, "50 SMA above 200 SMA", "long-term"
            ),
        ],
        overall_short_term=Signal.BUY,
        overall_long_term=Signal.BUY,
        price_action={
            "current_price": 2500.0,
            "open": 2480.0,
            "high": 2510.0,
            "low": 2475.0,
            "change_percent": 0.8,
            "sma_50": 2450.0,
            "sma_200": 2350.0,
            "rsi": 35.5,
        },
    )

    # Create mock prediction
    mock_prediction = PredictionResult(
        symbol="RELIANCE.NS",
        timestamp=datetime.now().isoformat(),
        current_price=2500.0,
        short_term_days=1,
        short_term_predicted_price=2550.0,
        short_term_change_percent=2.0,
        short_term_signal="BUY",
        short_term_confidence=0.7,
        long_term_days=30,
        long_term_predicted_price=2650.0,
        long_term_change_percent=6.0,
        long_term_signal="BUY",
        long_term_confidence=0.65,
    )

    # Test analyzer
    analyzer = LLMAnalyzer()
    suggestion = analyzer.analyze("RELIANCE.NS", mock_analysis, mock_prediction)

    print("\n" + suggestion.get_summary())
    print("\n" + "-" * 50)
    print("Alert Message:")
    print(suggestion.get_alert_message())


if __name__ == "__main__":
    main()
