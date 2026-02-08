"""
News & Sentiment Module
=======================
Simple news fetching and basic sentiment analysis.
Uses free RSS feeds for market news.
"""

import re
import requests
from dataclasses import dataclass, field
from typing import List, Optional
from datetime import datetime, timedelta
from enum import Enum
import xml.etree.ElementTree as ET


class Sentiment(Enum):
    """News sentiment."""
    VERY_BULLISH = "Very Bullish"
    BULLISH = "Bullish"
    NEUTRAL = "Neutral"
    BEARISH = "Bearish"
    VERY_BEARISH = "Very Bearish"


@dataclass
class NewsItem:
    """Single news article."""
    title: str
    link: str
    source: str
    published: Optional[datetime] = None
    summary: str = ""
    sentiment: Sentiment = Sentiment.NEUTRAL
    sentiment_score: float = 0.0  # -1 to +1
    
    def is_recent(self, hours: int = 24) -> bool:
        """Check if news is recent."""
        if not self.published:
            return True
        return datetime.now() - self.published < timedelta(hours=hours)


@dataclass
class NewsSummary:
    """Summary of news for a stock."""
    symbol: str
    items: List[NewsItem] = field(default_factory=list)
    overall_sentiment: Sentiment = Sentiment.NEUTRAL
    avg_score: float = 0.0
    bullish_count: int = 0
    bearish_count: int = 0
    
    def summary_text(self) -> str:
        """Human readable summary."""
        if not self.items:
            return f"No recent news for {self.symbol}"
        
        return f"""
📰 NEWS SUMMARY: {self.symbol}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Total Articles: {len(self.items)}
Bullish: {self.bullish_count} | Bearish: {self.bearish_count}
Overall: {self.overall_sentiment.value} (Score: {self.avg_score:+.2f})

Recent Headlines:
{chr(10).join(f'  • {item.title[:60]}...' if len(item.title) > 60 else f'  • {item.title}' for item in self.items[:5])}
"""


# Keyword-based sentiment (simple but effective)
BULLISH_KEYWORDS = [
    'surge', 'soar', 'jump', 'rally', 'gain', 'rise', 'climb', 'high',
    'record', 'best', 'growth', 'profit', 'beat', 'exceed', 'strong',
    'upgrade', 'buy', 'bullish', 'positive', 'up', 'boom', 'outperform',
    'breakout', 'momentum', 'bullrun', 'recovery', 'rebound'
]

BEARISH_KEYWORDS = [
    'fall', 'drop', 'plunge', 'crash', 'decline', 'slip', 'tumble', 'low',
    'loss', 'miss', 'weak', 'downgrade', 'sell', 'bearish', 'negative',
    'down', 'slump', 'concern', 'risk', 'warning', 'fear', 'panic',
    'breakdown', 'correction', 'pullback'
]


def analyze_sentiment(text: str) -> tuple[Sentiment, float]:
    """
    Analyze text sentiment using keyword matching.
    
    Returns:
        (Sentiment, score from -1 to +1)
    """
    text_lower = text.lower()
    
    bullish_count = sum(1 for word in BULLISH_KEYWORDS if word in text_lower)
    bearish_count = sum(1 for word in BEARISH_KEYWORDS if word in text_lower)
    
    total = bullish_count + bearish_count
    if total == 0:
        return Sentiment.NEUTRAL, 0.0
    
    score = (bullish_count - bearish_count) / total
    
    if score >= 0.6:
        return Sentiment.VERY_BULLISH, score
    elif score >= 0.2:
        return Sentiment.BULLISH, score
    elif score <= -0.6:
        return Sentiment.VERY_BEARISH, score
    elif score <= -0.2:
        return Sentiment.BEARISH, score
    else:
        return Sentiment.NEUTRAL, score


# Free RSS feed sources
RSS_FEEDS = {
    'moneycontrol': 'https://www.moneycontrol.com/rss/latestnews.xml',
    'economictimes': 'https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms',
    'livemint': 'https://www.livemint.com/rss/markets',
    'businessstandard': 'https://www.business-standard.com/rss/markets-106.rss',
}


def fetch_rss_news(
    feed_url: str,
    source_name: str = "Unknown",
    limit: int = 10,
) -> List[NewsItem]:
    """
    Fetch news from RSS feed.
    
    Args:
        feed_url: RSS feed URL
        source_name: Name of the source
        limit: Max articles to fetch
    
    Returns:
        List of NewsItem
    """
    items = []
    
    try:
        response = requests.get(feed_url, timeout=10)
        response.raise_for_status()
        
        root = ET.fromstring(response.content)
        
        # Handle different RSS formats
        for item in root.findall('.//item')[:limit]:
            title = item.find('title')
            link = item.find('link')
            pub_date = item.find('pubDate')
            description = item.find('description')
            
            title_text = title.text if title is not None else "No title"
            link_text = link.text if link is not None else ""
            desc_text = description.text if description is not None else ""
            
            # Parse date
            published = None
            if pub_date is not None and pub_date.text:
                try:
                    # Try common RSS date formats
                    for fmt in [
                        '%a, %d %b %Y %H:%M:%S %z',
                        '%a, %d %b %Y %H:%M:%S GMT',
                        '%Y-%m-%dT%H:%M:%S%z',
                    ]:
                        try:
                            published = datetime.strptime(pub_date.text, fmt)
                            break
                        except ValueError:
                            continue
                except:
                    pass
            
            # Analyze sentiment
            sentiment, score = analyze_sentiment(f"{title_text} {desc_text}")
            
            items.append(NewsItem(
                title=title_text,
                link=link_text,
                source=source_name,
                published=published,
                summary=desc_text[:200] if desc_text else "",
                sentiment=sentiment,
                sentiment_score=score
            ))
    
    except Exception as e:
        print(f"Error fetching RSS from {source_name}: {e}")
    
    return items


def get_market_news(
    symbol: Optional[str] = None,
    sources: List[str] = None,
    limit_per_source: int = 5,
) -> NewsSummary:
    """
    Get market news, optionally filtered by symbol.
    
    Args:
        symbol: Stock symbol to filter (e.g., "RELIANCE.NS")
        sources: List of source names, or None for all
        limit_per_source: Max articles per source
    
    Returns:
        NewsSummary with aggregated news and sentiment
    """
    if sources is None:
        sources = list(RSS_FEEDS.keys())
    
    all_items = []
    
    for source in sources:
        if source in RSS_FEEDS:
            items = fetch_rss_news(RSS_FEEDS[source], source, limit_per_source)
            all_items.extend(items)
    
    # Filter by symbol if provided
    if symbol:
        # Extract company name from symbol
        company_name = symbol.replace('.NS', '').replace('.BO', '').lower()
        
        # Common mappings
        name_mappings = {
            'reliance': ['reliance', 'ril', 'jio'],
            'tcs': ['tcs', 'tata consultancy'],
            'infy': ['infosys', 'infy'],
            'hdfcbank': ['hdfc bank', 'hdfc'],
            'icicibank': ['icici bank', 'icici'],
            'sbin': ['sbi', 'state bank'],
            'tatamotors': ['tata motors', 'tata motor'],
            'wipro': ['wipro'],
            'pfc': ['pfc', 'power finance'],
        }
        
        search_terms = name_mappings.get(company_name, [company_name])
        
        filtered_items = []
        for item in all_items:
            text = f"{item.title} {item.summary}".lower()
            if any(term in text for term in search_terms):
                filtered_items.append(item)
        
        all_items = filtered_items
    
    # Calculate summary stats
    if all_items:
        avg_score = sum(item.sentiment_score for item in all_items) / len(all_items)
        bullish = sum(1 for item in all_items if item.sentiment_score > 0.1)
        bearish = sum(1 for item in all_items if item.sentiment_score < -0.1)
        
        if avg_score >= 0.3:
            overall = Sentiment.BULLISH
        elif avg_score <= -0.3:
            overall = Sentiment.BEARISH
        else:
            overall = Sentiment.NEUTRAL
    else:
        avg_score = 0
        bullish = bearish = 0
        overall = Sentiment.NEUTRAL
    
    return NewsSummary(
        symbol=symbol or "MARKET",
        items=all_items,
        overall_sentiment=overall,
        avg_score=avg_score,
        bullish_count=bullish,
        bearish_count=bearish
    )


def get_sentiment_signal(symbol: str) -> tuple[str, str]:
    """
    Quick sentiment check for a symbol.
    
    Returns:
        (signal, reason) where signal is "BULLISH", "BEARISH", or "NEUTRAL"
    """
    news = get_market_news(symbol, limit_per_source=3)
    
    if not news.items:
        return "NEUTRAL", "No recent news found"
    
    if news.avg_score >= 0.3:
        return "BULLISH", f"Positive news sentiment ({news.bullish_count} bullish articles)"
    elif news.avg_score <= -0.3:
        return "BEARISH", f"Negative news sentiment ({news.bearish_count} bearish articles)"
    else:
        return "NEUTRAL", f"Mixed news sentiment (score: {news.avg_score:+.2f})"


# Quick test
if __name__ == "__main__":
    print("Fetching market news...")
    news = get_market_news(limit_per_source=3)
    print(news.summary_text())
    
    print("\nFetching Reliance news...")
    reliance_news = get_market_news("RELIANCE.NS")
    print(reliance_news.summary_text())
