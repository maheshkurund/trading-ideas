#!/usr/bin/env python3
"""
Stock AI - Easy Mode
====================
Simple, one-command interface for stock analysis.

Usage:
    python easy.py                    # Analyze default watchlist
    python easy.py RELIANCE.NS        # Analyze single stock
    python easy.py --backtest         # Run backtest
    python easy.py --portfolio        # Show portfolio
    python easy.py --news             # Show market news
"""

import sys
import argparse
from datetime import datetime


def analyze_stock(symbol: str):
    """Complete analysis for a single stock."""
    print(f"\n{'='*60}")
    print(f"  📊 ANALYZING: {symbol}")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}\n")

    try:
        import yfinance as yf
        from stock_ai.indicators import TechnicalIndicators
        from stock_ai.volume import analyze_volume
        from stock_ai.risk import calculate_position
        from stock_ai.news import get_sentiment_signal

        # Fetch data
        print("📡 Fetching data...")
        ticker = yf.Ticker(symbol)
        df = ticker.history(period="6mo")

        if df.empty:
            print(f"❌ No data found for {symbol}")
            return

        # Normalize column names to lowercase for consistency
        df.columns = [col.lower() for col in df.columns]

        info = ticker.info
        current_price = (
            info.get("currentPrice")
            or info.get("regularMarketPrice")
            or df["close"].iloc[-1]
        )

        # Current price
        prev_close = df["close"].iloc[-2] if len(df) > 1 else current_price
        change_pct = (current_price - prev_close) / prev_close * 100

        print(f"\n💰 Current Price: ₹{current_price:,.2f} ({change_pct:+.2f}%)")

        # Technical Analysis
        print("\n📈 Technical Analysis:")
        print("-" * 40)

        ti = TechnicalIndicators(df, symbol)
        signals = ti.get_signals()  # This calls calculate_all() internally

        # RSI (indicators use lowercase column names: 'rsi', 'macd', etc.)
        rsi = ti.df["rsi"].iloc[-1] if "rsi" in ti.df.columns else 50.0
        rsi_signal = (
            "🟢 OVERSOLD" if rsi < 30 else "🔴 OVERBOUGHT" if rsi > 70 else "⚪ NEUTRAL"
        )
        print(f"  RSI: {rsi:.1f} {rsi_signal}")

        # MACD
        macd = ti.df["macd"].iloc[-1] if "macd" in ti.df.columns else 0.0
        macd_signal_val = (
            ti.df["macd_signal"].iloc[-1] if "macd_signal" in ti.df.columns else 0.0
        )
        macd_trend = "🟢 BULLISH" if macd > macd_signal_val else "🔴 BEARISH"
        print(f"  MACD: {macd:.2f} vs Signal: {macd_signal_val:.2f} {macd_trend}")

        # Moving averages (format: sma_50, sma_200)
        sma_50 = ti.df["sma_50"].iloc[-1] if "sma_50" in ti.df.columns else None
        sma_200 = ti.df["sma_200"].iloc[-1] if "sma_200" in ti.df.columns else None
        if sma_50 and sma_200:
            trend = (
                "🟢 UPTREND"
                if current_price > sma_50 > sma_200
                else (
                    "🔴 DOWNTREND"
                    if current_price < sma_50 < sma_200
                    else "⚪ SIDEWAYS"
                )
            )
            print(f"  Trend: {trend}")
            print(f"  SMA 50: ₹{sma_50:,.2f} | SMA 200: ₹{sma_200:,.2f}")

        # Volume Analysis
        print("\n📊 Volume Analysis:")
        print("-" * 40)
        vol_analysis = analyze_volume(df, symbol)
        print(f"  {vol_analysis.message}")
        print(
            f"  Volume: {vol_analysis.current_volume:,.0f} ({vol_analysis.volume_ratio:.1f}x avg)"
        )

        # News Sentiment
        print("\n📰 News Sentiment:")
        print("-" * 40)
        try:
            sentiment, reason = get_sentiment_signal(symbol)
            sentiment_emoji = (
                "🟢"
                if sentiment == "BULLISH"
                else "🔴" if sentiment == "BEARISH" else "⚪"
            )
            print(f"  {sentiment_emoji} {sentiment}: {reason}")
        except Exception as e:
            print(f"  Could not fetch news: {e}")

        # Overall Signal
        print("\n" + "=" * 40)
        print("  📍 OVERALL SIGNAL")
        print("=" * 40)

        # Simple scoring
        score = 0
        reasons = []

        if rsi < 30:
            score += 2
            reasons.append("RSI oversold")
        elif rsi > 70:
            score -= 2
            reasons.append("RSI overbought")

        if macd > macd_signal_val:
            score += 1
            reasons.append("MACD bullish")
        else:
            score -= 1
            reasons.append("MACD bearish")

        if sma_50 and sma_200 and current_price > sma_50 > sma_200:
            score += 1
            reasons.append("Above moving averages")
        elif sma_50 and sma_200 and current_price < sma_50 < sma_200:
            score -= 1
            reasons.append("Below moving averages")

        if vol_analysis.confirms_price_move:
            score += 1 if change_pct > 0 else -1

        if score >= 2:
            action = "🟢 BUY"
        elif score <= -2:
            action = "🔴 SELL"
        else:
            action = "⚪ HOLD"

        print(f"\n  Signal: {action}")
        print(f"  Score: {score:+d}")
        print(f"  Reasons: {', '.join(reasons)}")

        # Investment Horizon Analysis
        print("\n⏱️  Investment Horizon:")
        print("-" * 40)

        # Calculate volatility (standard deviation of daily returns)
        daily_returns = df["close"].pct_change().dropna()
        volatility = daily_returns.std() * (252**0.5) * 100  # Annualized volatility %

        # Calculate trend strength using ADX if available, else use price momentum
        price_3m_ago = df["close"].iloc[-63] if len(df) >= 63 else df["close"].iloc[0]
        price_1m_ago = df["close"].iloc[-21] if len(df) >= 21 else df["close"].iloc[0]
        momentum_3m = (current_price - price_3m_ago) / price_3m_ago * 100
        momentum_1m = (current_price - price_1m_ago) / price_1m_ago * 100

        # Determine investment horizon
        horizon_score = 0
        horizon_reasons = []

        # High volatility favors short-term (swing trading)
        if volatility > 35:
            horizon_score -= 2
            horizon_reasons.append(f"High volatility ({volatility:.1f}%)")
        elif volatility < 20:
            horizon_score += 2
            horizon_reasons.append(f"Low volatility ({volatility:.1f}%)")
        else:
            horizon_reasons.append(f"Moderate volatility ({volatility:.1f}%)")

        # Strong consistent trend favors long-term
        if sma_50 and sma_200:
            if current_price > sma_50 > sma_200:
                horizon_score += 2
                horizon_reasons.append("Strong uptrend (price > SMA50 > SMA200)")
            elif current_price < sma_50 < sma_200:
                horizon_score -= 1
                horizon_reasons.append("Downtrend - wait or short-term only")

        # RSI extremes favor short-term
        if rsi < 30 or rsi > 70:
            horizon_score -= 1
            horizon_reasons.append(
                f"RSI at extreme ({rsi:.0f}) - short-term opportunity"
            )

        # Momentum alignment
        if (momentum_1m > 0 and momentum_3m > 0) or (
            momentum_1m < 0 and momentum_3m < 0
        ):
            horizon_score += 1
            horizon_reasons.append("Consistent momentum direction")
        else:
            horizon_score -= 1
            horizon_reasons.append("Mixed momentum signals")

        # Determine horizon recommendation
        if horizon_score >= 3:
            horizon = "🟢 LONG-TERM (1-3 years)"
            horizon_desc = "Suitable for buy-and-hold strategy"
            recommended_periods = [(12, "1 Year"), (24, "2 Years"), (36, "3 Years")]
        elif horizon_score >= 1:
            horizon = "🟡 MEDIUM-TERM (3-12 months)"
            horizon_desc = "Monitor quarterly, adjust as needed"
            recommended_periods = [(3, "3 Months"), (6, "6 Months"), (12, "1 Year")]
        else:
            horizon = "🔴 SHORT-TERM (1-3 months)"
            horizon_desc = "Active monitoring required, set strict stop-loss"
            recommended_periods = [(1, "1 Month"), (3, "3 Months"), (6, "6 Months")]

        print(f"  Recommendation: {horizon}")
        print(f"  {horizon_desc}")
        print(f"\n  Factors:")
        for reason in horizon_reasons:
            print(f"    • {reason}")

        # Risk Management
        print("\n💼 Position Sizing (₹1,00,000 portfolio):")
        print("-" * 40)
        pos = calculate_position(symbol, current_price, portfolio_value=100000)
        print(f"  Shares to buy: {pos.shares_to_buy}")
        print(f"  Investment: ₹{pos.total_investment:,.2f}")
        print(
            f"  Stop-Loss: ₹{pos.stop_loss_price:,.2f} ({pos.stop_loss_percent:.1f}%)"
        )
        print(
            f"  Take-Profit: ₹{pos.take_profit_price:,.2f} (+{pos.take_profit_percent:.1f}%)"
        )
        print(f"  Risk:Reward = 1:{pos.risk_reward_ratio:.1f}")

        # Estimated Profit Projections based on recommended horizon
        print(f"\n💹 Estimated Profit Projections ({horizon.split()[0]} Horizon):")
        print("-" * 50)

        # Calculate historical annualized return
        df_2y = ticker.history(period="2y")
        if len(df_2y) > 250:  # At least 1 year of data
            df_2y.columns = [col.lower() for col in df_2y.columns]
            start_price_hist = df_2y["close"].iloc[0]
            end_price_hist = df_2y["close"].iloc[-1]
            days = len(df_2y)
            total_return = (end_price_hist - start_price_hist) / start_price_hist
            annualized_return = ((1 + total_return) ** (252 / days)) - 1
        else:
            annualized_return = 0.12  # Default 12% if not enough data

        investment = 100000

        print(f"  Based on historical annual return: {annualized_return*100:.1f}%\n")
        print(f"  {'Period':<12} {'Value':>15} {'Profit':>15} {'Return':>10}")
        print(f"  {'-'*12} {'-'*15} {'-'*15} {'-'*10}")

        for months, label in recommended_periods:
            # Compound growth: FV = PV * (1 + r)^t
            years = months / 12
            future_value = investment * ((1 + annualized_return) ** years)
            profit = future_value - investment
            return_pct = (profit / investment) * 100
            print(
                f"  {label:<12} ₹{future_value:>12,.0f} ₹{profit:>12,.0f} {return_pct:>8.1f}%"
            )

        print(f"\n  ⚠️  Note: Projections based on past performance.")
        print(f"      Actual returns may vary. Not financial advice.")

        # LLM Analysis (if Ollama is available)
        print("\n🤖 AI Analysis (Ollama):")
        print("-" * 40)
        try:
            from stock_ai.llm_analyzer import LLMAnalyzer
            from stock_ai.indicators import AnalysisResult, IndicatorResult, Signal

            analyzer = LLMAnalyzer()

            if analyzer.ollama_available:
                # Build analysis result from calculated indicators
                indicator_results = []

                # RSI indicator (oversold=BUY opportunity, overbought=SELL)
                rsi_signal = (
                    Signal.BUY
                    if rsi < 30
                    else Signal.SELL if rsi > 70 else Signal.HOLD
                )
                indicator_results.append(
                    IndicatorResult(
                        name="RSI",
                        value=rsi,
                        signal=rsi_signal,
                        description=f"RSI at {rsi:.1f} - {'oversold' if rsi < 30 else 'overbought' if rsi > 70 else 'neutral'}",
                        timeframe="short-term",
                    )
                )

                # MACD indicator
                macd_signal_enum = (
                    Signal.BUY if macd > macd_signal_val else Signal.SELL
                )
                indicator_results.append(
                    IndicatorResult(
                        name="MACD",
                        value=macd,
                        signal=macd_signal_enum,
                        description=f"MACD {'above' if macd > macd_signal_val else 'below'} signal line",
                        timeframe="short-term",
                    )
                )

                # Trend indicator
                if sma_50 and sma_200:
                    if current_price > sma_50 > sma_200:
                        trend_signal = Signal.BUY
                        trend_desc = "Price above SMA50 above SMA200 - strong uptrend"
                    elif current_price < sma_50 < sma_200:
                        trend_signal = Signal.SELL
                        trend_desc = "Price below SMA50 below SMA200 - downtrend"
                    else:
                        trend_signal = Signal.HOLD
                        trend_desc = "Mixed moving averages - sideways trend"

                    indicator_results.append(
                        IndicatorResult(
                            name="Trend",
                            value=current_price,
                            signal=trend_signal,
                            description=trend_desc,
                            timeframe="long-term",
                        )
                    )

                # Build price action dict
                price_action_data = {
                    "current_price": current_price,
                    "open": df["open"].iloc[-1],
                    "high": df["high"].iloc[-1],
                    "low": df["low"].iloc[-1],
                    "change_percent": change_pct,
                    "sma_50": sma_50 or 0,
                    "sma_200": sma_200 or 0,
                    "rsi": rsi,
                }

                # Determine overall signals
                overall_short = (
                    Signal.BUY
                    if score >= 2
                    else Signal.SELL if score <= -2 else Signal.HOLD
                )
                overall_long = (
                    Signal.BUY
                    if horizon_score >= 2
                    else Signal.SELL if horizon_score <= -1 else Signal.HOLD
                )

                analysis_result = AnalysisResult(
                    symbol=symbol,
                    timestamp=datetime.now().isoformat(),
                    indicators=indicator_results,
                    overall_short_term=overall_short,
                    overall_long_term=overall_long,
                    price_action=price_action_data,
                )

                # Get LLM suggestion
                suggestion = analyzer.analyze(symbol, analysis_result)

                if suggestion:
                    # Short-term recommendation
                    st_emoji = (
                        "🟢"
                        if suggestion.short_term_action == "BUY"
                        else "🔴" if suggestion.short_term_action == "SELL" else "🟡"
                    )
                    print(f"\n  📅 SHORT-TERM (1-7 days):")
                    print(
                        f"     {st_emoji} {suggestion.short_term_action} ({suggestion.short_term_confidence} confidence)"
                    )
                    if suggestion.short_term_reasons:
                        for reason in suggestion.short_term_reasons[:3]:
                            print(f"       • {reason}")
                    if suggestion.short_term_entry_price:
                        print(
                            f"     Entry: ₹{suggestion.short_term_entry_price:,.2f}",
                            end="",
                        )
                        if suggestion.short_term_target_price:
                            print(
                                f" → Target: ₹{suggestion.short_term_target_price:,.2f}",
                                end="",
                            )
                        if suggestion.short_term_stop_loss:
                            print(
                                f" | SL: ₹{suggestion.short_term_stop_loss:,.2f}",
                                end="",
                            )
                        print()

                    # Long-term recommendation
                    lt_emoji = (
                        "🟢"
                        if suggestion.long_term_action == "BUY"
                        else "🔴" if suggestion.long_term_action == "SELL" else "🟡"
                    )
                    print(f"\n  📅 LONG-TERM (1-3 months):")
                    print(
                        f"     {lt_emoji} {suggestion.long_term_action} ({suggestion.long_term_confidence} confidence)"
                    )
                    if suggestion.long_term_reasons:
                        for reason in suggestion.long_term_reasons[:3]:
                            print(f"       • {reason}")
                    if suggestion.long_term_entry_price:
                        print(
                            f"     Entry: ₹{suggestion.long_term_entry_price:,.2f}",
                            end="",
                        )
                        if suggestion.long_term_target_price:
                            print(
                                f" → Target: ₹{suggestion.long_term_target_price:,.2f}",
                                end="",
                            )
                        print()

                    # Risk factors
                    if suggestion.risk_factors:
                        print(f"\n  ⚠️  Risk Factors:")
                        for risk in suggestion.risk_factors[:3]:
                            print(f"       • {risk}")
                else:
                    print("  Could not generate AI analysis")
            else:
                print("  Ollama not available. To enable AI analysis:")
                print(
                    "    1. Install Ollama: curl -fsSL https://ollama.com/install.sh | sh"
                )
                print("    2. Start Ollama: ollama serve")
                print("    3. Pull model: ollama pull llama3")
        except ImportError as e:
            print(f"  LLM module not available: {e}")
        except Exception as e:
            print(f"  AI analysis error: {e}")

        print(f"\n{'='*60}\n")

    except ImportError as e:
        print(f"Missing dependency: {e}")
        print("Run: pip install yfinance")
    except Exception as e:
        print(f"Error: {e}")
        import traceback

        traceback.print_exc()


def run_backtest(symbol: str = "RELIANCE.NS", period: str = "1y"):
    """Run backtest on a symbol."""
    print(f"\n📊 BACKTESTING: {symbol} ({period})\n")

    try:
        from stock_ai.backtester import quick_backtest

        result = quick_backtest(symbol, period)
        print(result.summary())

        if result.trades:
            print("\nLast 5 trades:")
            for trade in result.trades[-5:]:
                pl = (
                    f"+{trade.profit_percent:.1f}%"
                    if trade.profit_percent and trade.profit_percent > 0
                    else f"{trade.profit_percent:.1f}%"
                )
                print(
                    f"  {trade.date.strftime('%Y-%m-%d') if hasattr(trade.date, 'strftime') else trade.date}: {trade.trade_type.value} @ ₹{trade.price:.2f} → {pl}"
                )

    except ImportError as e:
        print(f"Missing dependency: {e}")
    except Exception as e:
        print(f"Error: {e}")


def show_portfolio():
    """Show portfolio summary."""
    try:
        from stock_ai.portfolio import Portfolio

        portfolio = Portfolio()
        summary = portfolio.get_summary()

        print(summary.summary_text())
        print(portfolio.holdings_table())

        if not summary.holdings:
            print("\n💡 To add holdings, use:")
            print("   from stock_ai.portfolio import quick_buy")
            print("   quick_buy('RELIANCE.NS', 10, 2500.00)")

    except Exception as e:
        print(f"Error: {e}")


def show_news(symbol: str = None):
    """Show market news."""
    try:
        from stock_ai.news import get_market_news

        if symbol:
            print(f"\n📰 NEWS FOR: {symbol}\n")
            news = get_market_news(symbol)
        else:
            print("\n📰 MARKET NEWS\n")
            news = get_market_news(limit_per_source=3)

        print(news.summary_text())

    except Exception as e:
        print(f"Error fetching news: {e}")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Stock AI - Easy Mode",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python easy.py                    # Analyze default stocks
  python easy.py RELIANCE.NS        # Analyze single stock
  python easy.py TCS.NS INFY.NS     # Analyze multiple stocks
  python easy.py --backtest         # Run backtest on RELIANCE
  python easy.py --backtest TCS.NS  # Backtest TCS
  python easy.py --portfolio        # Show portfolio
  python easy.py --news             # Show market news
  python easy.py --news RELIANCE.NS # News for specific stock
        """,
    )

    parser.add_argument("symbols", nargs="*", help="Stock symbols to analyze")
    parser.add_argument("--backtest", "-b", action="store_true", help="Run backtest")
    parser.add_argument("--portfolio", "-p", action="store_true", help="Show portfolio")
    parser.add_argument("--news", "-n", action="store_true", help="Show news")
    parser.add_argument("--period", default="1y", help="Backtest period (default: 1y)")

    args = parser.parse_args()

    print(
        """
╔═══════════════════════════════════════════════════════════╗
║           📈 STOCK AI - EASY MODE 📉                      ║
╚═══════════════════════════════════════════════════════════╝
    """
    )

    if args.portfolio:
        show_portfolio()
        return

    if args.news:
        symbol = args.symbols[0] if args.symbols else None
        show_news(symbol)
        return

    if args.backtest:
        symbol = args.symbols[0] if args.symbols else "RELIANCE.NS"
        run_backtest(symbol, args.period)
        return

    # Default: analyze stocks
    symbols = args.symbols if args.symbols else ["RELIANCE.NS", "TCS.NS", "HDFCBANK.NS"]

    for symbol in symbols:
        if not symbol.endswith(".NS") and not symbol.endswith(".BO"):
            symbol = f"{symbol}.NS"
        analyze_stock(symbol)


if __name__ == "__main__":
    main()
