"""Configuration management for BrainHub."""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Application configuration."""

    # Telegram settings
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_API_URL = "https://api.telegram.org"
    REQUEST_TIMEOUT = 30
    
    # OpenAI settings
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    
    # Database settings
    DATABASE_PATH = os.getenv("DATABASE_PATH", "brainhub.db")
    
    # Bot settings
    BOT_NAME = "BrainHub Bot"
    WELCOME_MESSAGE = "Hi! 👋 I can track your tasks and help you remember important things.\n\nUse /help to see available commands."
    
    # Timezone settings (GMT+4 for Dubai)
    TIMEZONE_OFFSET_HOURS = int(os.getenv("TIMEZONE_OFFSET_HOURS", "4"))
    
    # Logging
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    @classmethod
    def validate(cls) -> bool:
        """Validate required configuration."""
        if not cls.TELEGRAM_BOT_TOKEN:
            raise ValueError("TELEGRAM_BOT_TOKEN not set in .env file")
        if not cls.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY not set in .env file")
        return True
