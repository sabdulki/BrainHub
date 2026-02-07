"""Configuration management for BrainHub."""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Application configuration."""

    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    
    # Telegram settings
    TELEGRAM_API_URL = "https://api.telegram.org"
    REQUEST_TIMEOUT = 30
    
    # Bot settings
    BOT_NAME = "BrainHub Bot"
    WELCOME_MESSAGE = "Hi! 👋 I can track your tasks and help you remember important things.\n\nUse /help to see available commands."

    @classmethod
    def validate(cls) -> bool:
        """Validate required configuration."""
        if not cls.TELEGRAM_BOT_TOKEN:
            raise ValueError("TELEGRAM_BOT_TOKEN not set in .env file")
        return True
