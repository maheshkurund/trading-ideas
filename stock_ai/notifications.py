"""
Notification Module for Stock AI Trading Tool.

This module provides multi-channel notifications:
- Email alerts via SMTP
- Telegram bot messages
- File logging for alert history

Usage:
    from notifications import NotificationManager
    
    notifier = NotificationManager()
    notifier.send_alert("BUY Signal", "RELIANCE.NS shows strong buy signal")
"""

import logging
import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
import json
import os

from .config import CONFIG

# Configure logging
logger = logging.getLogger(__name__)


@dataclass
class Alert:
    """Alert data structure."""
    
    id: str
    symbol: str
    alert_type: str  # "BUY", "SELL", "SIGNIFICANT_MOVE", "INFO"
    title: str
    message: str
    timestamp: datetime
    priority: str = "NORMAL"  # "LOW", "NORMAL", "HIGH", "URGENT"
    sent_email: bool = False
    sent_telegram: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "symbol": self.symbol,
            "alert_type": self.alert_type,
            "title": self.title,
            "message": self.message,
            "timestamp": self.timestamp.isoformat(),
            "priority": self.priority,
            "sent_email": self.sent_email,
            "sent_telegram": self.sent_telegram
        }


class AlertCooldown:
    """
    Manages alert cooldown to prevent spam.
    
    Tracks when alerts were last sent per symbol/type combination
    to avoid sending duplicate alerts within the cooldown period.
    """
    
    def __init__(self, cooldown_seconds: int):
        """
        Initialize cooldown manager.
        
        Args:
            cooldown_seconds: Minimum seconds between similar alerts
        """
        self.cooldown_seconds = cooldown_seconds
        self._last_alerts: Dict[str, datetime] = {}
    
    def can_send(self, key: str) -> bool:
        """
        Check if an alert can be sent (cooldown expired).
        
        Args:
            key: Unique identifier for the alert type (e.g., "RELIANCE.NS_BUY")
            
        Returns:
            True if alert can be sent
        """
        if key not in self._last_alerts:
            return True
        
        elapsed = (datetime.now() - self._last_alerts[key]).total_seconds()
        return elapsed >= self.cooldown_seconds
    
    def record(self, key: str) -> None:
        """
        Record that an alert was sent.
        
        Args:
            key: Unique identifier for the alert type
        """
        self._last_alerts[key] = datetime.now()
    
    def clear_expired(self) -> None:
        """Remove expired cooldown entries to save memory."""
        now = datetime.now()
        expired = [
            key for key, time in self._last_alerts.items()
            if (now - time).total_seconds() >= self.cooldown_seconds * 2
        ]
        for key in expired:
            del self._last_alerts[key]


class EmailNotifier:
    """
    Email notification sender using SMTP.
    
    Supports Gmail and other SMTP servers with TLS.
    """
    
    def __init__(self, config: Optional[Any] = None):
        """
        Initialize email notifier.
        
        Args:
            config: Notification configuration
        """
        self.config = config or CONFIG.notifications
        self.enabled = self.config.email_enabled
        
        if self.enabled:
            self._validate_config()
    
    def _validate_config(self) -> None:
        """Validate email configuration."""
        required = ["smtp_username", "smtp_password", "email_recipient"]
        
        for field in required:
            if not getattr(self.config, field, None):
                logger.warning(f"Email notification disabled: {field} not configured")
                self.enabled = False
                return
        
        logger.info("Email notifications enabled")
    
    def send(self, subject: str, body: str, html_body: Optional[str] = None) -> bool:
        """
        Send an email notification.
        
        Args:
            subject: Email subject
            body: Plain text body
            html_body: Optional HTML body
            
        Returns:
            True if email sent successfully
        """
        if not self.enabled:
            logger.debug("Email notifications disabled, skipping")
            return False
        
        try:
            # Create message
            msg = MIMEMultipart("alternative")
            msg["Subject"] = f"[Stock AI] {subject}"
            msg["From"] = self.config.smtp_username
            msg["To"] = self.config.email_recipient
            
            # Add plain text part
            part1 = MIMEText(body, "plain")
            msg.attach(part1)
            
            # Add HTML part if provided
            if html_body:
                part2 = MIMEText(html_body, "html")
                msg.attach(part2)
            
            # Send email
            context = ssl.create_default_context()
            
            with smtplib.SMTP(self.config.smtp_server, self.config.smtp_port) as server:
                server.starttls(context=context)
                server.login(self.config.smtp_username, self.config.smtp_password)
                server.sendmail(
                    self.config.smtp_username,
                    self.config.email_recipient,
                    msg.as_string()
                )
            
            logger.info(f"Email sent: {subject}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False


class TelegramNotifier:
    """
    Telegram bot notification sender.
    
    Uses Telegram Bot API to send messages to a chat.
    """
    
    def __init__(self, config: Optional[Any] = None):
        """
        Initialize Telegram notifier.
        
        Args:
            config: Notification configuration
        """
        self.config = config or CONFIG.notifications
        self.enabled = self.config.telegram_enabled
        self.api_base = "https://api.telegram.org"
        
        if self.enabled:
            self._validate_config()
    
    def _validate_config(self) -> None:
        """Validate Telegram configuration."""
        if not self.config.telegram_bot_token:
            logger.warning("Telegram disabled: bot token not configured")
            self.enabled = False
            return
        
        if not self.config.telegram_chat_id:
            logger.warning("Telegram disabled: chat ID not configured")
            self.enabled = False
            return
        
        logger.info("Telegram notifications enabled")
    
    def send(self, message: str, parse_mode: str = "HTML") -> bool:
        """
        Send a Telegram message.
        
        Args:
            message: Message text (supports HTML/Markdown)
            parse_mode: "HTML" or "Markdown"
            
        Returns:
            True if message sent successfully
        """
        if not self.enabled:
            logger.debug("Telegram notifications disabled, skipping")
            return False
        
        try:
            import requests
            
            url = f"{self.api_base}/bot{self.config.telegram_bot_token}/sendMessage"
            
            payload = {
                "chat_id": self.config.telegram_chat_id,
                "text": message,
                "parse_mode": parse_mode
            }
            
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
            
            result = response.json()
            if result.get("ok"):
                logger.info("Telegram message sent")
                return True
            else:
                logger.error(f"Telegram API error: {result}")
                return False
                
        except ImportError:
            logger.error("requests library required for Telegram notifications")
            return False
        except Exception as e:
            logger.error(f"Failed to send Telegram message: {e}")
            return False


class FileLogger:
    """
    File-based alert logger.
    
    Logs all alerts to a file for history and debugging.
    """
    
    def __init__(self, log_file: Optional[str] = None):
        """
        Initialize file logger.
        
        Args:
            log_file: Path to log file
        """
        self.log_file = log_file or CONFIG.logging.log_file
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(self.log_file), exist_ok=True)
    
    def log(self, alert: Alert) -> None:
        """
        Log an alert to file.
        
        Args:
            alert: Alert to log
        """
        try:
            log_entry = {
                **alert.to_dict(),
                "logged_at": datetime.now().isoformat()
            }
            
            with open(self.log_file, "a") as f:
                f.write(json.dumps(log_entry) + "\n")
                
        except Exception as e:
            logger.error(f"Failed to log alert to file: {e}")
    
    def get_recent(self, limit: int = 100) -> List[Dict]:
        """
        Get recent alerts from log file.
        
        Args:
            limit: Maximum number of alerts to return
            
        Returns:
            List of alert dictionaries
        """
        try:
            if not os.path.exists(self.log_file):
                return []
            
            alerts = []
            with open(self.log_file, "r") as f:
                for line in f:
                    try:
                        alerts.append(json.loads(line.strip()))
                    except json.JSONDecodeError:
                        continue
            
            return alerts[-limit:]
            
        except Exception as e:
            logger.error(f"Failed to read alert log: {e}")
            return []


class NotificationManager:
    """
    Central notification manager.
    
    Coordinates sending alerts through multiple channels
    with cooldown management and logging.
    
    Attributes:
        email: Email notifier
        telegram: Telegram notifier
        file_logger: File logger
        cooldown: Cooldown manager
    """
    
    def __init__(self):
        """Initialize notification manager."""
        self.config = CONFIG.notifications
        self.email = EmailNotifier()
        self.telegram = TelegramNotifier()
        self.file_logger = FileLogger()
        self.cooldown = AlertCooldown(self.config.alert_cooldown)
        
        self._alert_counter = 0
    
    def _generate_alert_id(self) -> str:
        """Generate unique alert ID."""
        self._alert_counter += 1
        return f"ALERT_{datetime.now().strftime('%Y%m%d%H%M%S')}_{self._alert_counter:04d}"
    
    def create_alert(
        self,
        symbol: str,
        alert_type: str,
        title: str,
        message: str,
        priority: str = "NORMAL"
    ) -> Alert:
        """
        Create a new alert.
        
        Args:
            symbol: Stock symbol
            alert_type: Type of alert
            title: Alert title
            message: Alert message
            priority: Alert priority
            
        Returns:
            Created Alert object
        """
        return Alert(
            id=self._generate_alert_id(),
            symbol=symbol,
            alert_type=alert_type,
            title=title,
            message=message,
            timestamp=datetime.now(),
            priority=priority
        )
    
    def send_alert(
        self,
        symbol: str,
        alert_type: str,
        title: str,
        message: str,
        priority: str = "NORMAL",
        force: bool = False
    ) -> Alert:
        """
        Send an alert through all enabled channels.
        
        Args:
            symbol: Stock symbol
            alert_type: Type of alert ("BUY", "SELL", etc.)
            title: Alert title
            message: Alert message
            priority: Alert priority
            force: Force send even if in cooldown
            
        Returns:
            Alert object with send status
        """
        alert = self.create_alert(symbol, alert_type, title, message, priority)
        
        # Check cooldown
        cooldown_key = f"{symbol}_{alert_type}"
        if not force and not self.cooldown.can_send(cooldown_key):
            logger.debug(f"Alert in cooldown: {cooldown_key}")
            self.file_logger.log(alert)
            return alert
        
        # Check if alert type is enabled
        should_send = False
        if alert_type == "BUY" and self.config.alert_on_buy_signal:
            should_send = True
        elif alert_type == "SELL" and self.config.alert_on_sell_signal:
            should_send = True
        elif alert_type == "SIGNIFICANT_MOVE" and self.config.alert_on_significant_move:
            should_send = True
        elif alert_type == "INFO":
            should_send = True
        elif force:
            should_send = True
        
        if not should_send:
            logger.debug(f"Alert type disabled: {alert_type}")
            self.file_logger.log(alert)
            return alert
        
        # Send via enabled channels
        email_body = self._format_email_body(alert)
        telegram_msg = self._format_telegram_message(alert)
        
        alert.sent_email = self.email.send(title, email_body)
        alert.sent_telegram = self.telegram.send(telegram_msg)
        
        # Record cooldown
        if alert.sent_email or alert.sent_telegram:
            self.cooldown.record(cooldown_key)
        
        # Log to file
        self.file_logger.log(alert)
        
        logger.info(f"Alert sent: {title} (Email: {alert.sent_email}, Telegram: {alert.sent_telegram})")
        
        return alert
    
    def _format_email_body(self, alert: Alert) -> str:
        """Format alert for email."""
        return f"""
Stock AI Trading Alert
{'=' * 40}

Symbol: {alert.symbol}
Type: {alert.alert_type}
Priority: {alert.priority}
Time: {alert.timestamp.strftime('%Y-%m-%d %H:%M:%S IST')}

{alert.message}

{'=' * 40}
This is an automated alert from your Stock AI Trading Tool.
        """.strip()
    
    def _format_telegram_message(self, alert: Alert) -> str:
        """Format alert for Telegram."""
        priority_emoji = {
            "LOW": "🔵",
            "NORMAL": "🟡",
            "HIGH": "🟠",
            "URGENT": "🔴"
        }
        
        type_emoji = {
            "BUY": "🟢",
            "SELL": "🔴",
            "SIGNIFICANT_MOVE": "⚡",
            "INFO": "ℹ️"
        }
        
        emoji = type_emoji.get(alert.alert_type, "📊")
        priority = priority_emoji.get(alert.priority, "🟡")
        
        return f"""
{emoji} <b>{alert.title}</b> {priority}

<b>Symbol:</b> {alert.symbol}
<b>Time:</b> {alert.timestamp.strftime('%H:%M:%S')}

{alert.message}
        """.strip()
    
    def send_buy_alert(self, symbol: str, message: str, priority: str = "NORMAL") -> Alert:
        """Convenience method for buy alerts."""
        return self.send_alert(
            symbol=symbol,
            alert_type="BUY",
            title=f"BUY Signal: {symbol}",
            message=message,
            priority=priority
        )
    
    def send_sell_alert(self, symbol: str, message: str, priority: str = "NORMAL") -> Alert:
        """Convenience method for sell alerts."""
        return self.send_alert(
            symbol=symbol,
            alert_type="SELL",
            title=f"SELL Signal: {symbol}",
            message=message,
            priority=priority
        )
    
    def send_significant_move_alert(
        self,
        symbol: str,
        change_percent: float,
        message: str
    ) -> Alert:
        """
        Send alert for significant price movement.
        
        Args:
            symbol: Stock symbol
            change_percent: Percentage change
            message: Additional message
            
        Returns:
            Alert object
        """
        if abs(change_percent) < self.config.significant_move_percent:
            logger.debug(f"Move not significant enough: {change_percent:.2f}%")
            return None
        
        direction = "UP" if change_percent > 0 else "DOWN"
        priority = "HIGH" if abs(change_percent) > 5 else "NORMAL"
        
        return self.send_alert(
            symbol=symbol,
            alert_type="SIGNIFICANT_MOVE",
            title=f"{symbol} {direction} {abs(change_percent):.1f}%",
            message=message,
            priority=priority
        )
    
    def send_daily_summary(self, summary: str) -> Alert:
        """
        Send daily market summary.
        
        Args:
            summary: Summary text
            
        Returns:
            Alert object
        """
        return self.send_alert(
            symbol="SUMMARY",
            alert_type="INFO",
            title="Daily Market Summary",
            message=summary,
            priority="LOW",
            force=True
        )
    
    def get_alert_history(self, limit: int = 100) -> List[Dict]:
        """
        Get recent alert history.
        
        Args:
            limit: Maximum number of alerts
            
        Returns:
            List of alert dictionaries
        """
        return self.file_logger.get_recent(limit)


def main():
    """Test notification functionality."""
    logging.basicConfig(level=logging.INFO)
    
    manager = NotificationManager()
    
    # Test creating and logging an alert (won't actually send without config)
    alert = manager.send_alert(
        symbol="RELIANCE.NS",
        alert_type="BUY",
        title="Test Buy Signal",
        message="This is a test alert. RSI indicates oversold condition.",
        priority="NORMAL"
    )
    
    print(f"Alert created: {alert.id}")
    print(f"Email sent: {alert.sent_email}")
    print(f"Telegram sent: {alert.sent_telegram}")
    
    # Test getting history
    history = manager.get_alert_history(10)
    print(f"\nAlert history: {len(history)} alerts")
    for h in history[-3:]:
        print(f"  - {h['timestamp']}: {h['title']}")


if __name__ == "__main__":
    main()
