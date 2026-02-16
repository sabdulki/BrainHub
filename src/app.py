"""Main application module."""

import logging
from src.config import Config
from src.logger import setup_logging
from src.telegram_service import TelegramService

logger = logging.getLogger(__name__)


class BrainHub:
    """Main application class."""

    def __init__(self):
        """Initialize the application."""
        setup_logging()
        Config.validate()
        self.telegram_service = TelegramService(
            Config.TELEGRAM_BOT_TOKEN,
            Config.OPENAI_API_KEY,
            Config.DATABASE_PATH,
        )

    def run(self) -> None:
        """Run the application."""
        try:
            logger.info(f"Starting {Config.BOT_NAME}...")
            # Use the blocking run_polling which handles the event loop
            self.telegram_service.run_polling()
        except KeyboardInterrupt:
            logger.info("Shutting down...")
        except Exception as e:
            logger.error(f"Error running application: {e}")
            raise


def main() -> None:
    """Entry point for the application."""
    app = BrainHub()
    app.run()



if __name__ == "__main__":
    main()
