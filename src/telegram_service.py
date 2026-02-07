"""Telegram Bot API service for message handling."""

import logging
from typing import Dict, Any, Optional
from telegram import Update, Bot
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

from src.config import Config

logger = logging.getLogger(__name__)


class TelegramService:
    """Service for managing Telegram bot interactions."""

    def __init__(self, bot_token: str):
        """Initialize Telegram service.
        
        Args:
            bot_token: Telegram bot token from BotFather
        """
        self.bot_token = bot_token
        self.bot = Bot(token=bot_token)
        self.application: Optional[Application] = None

    async def initialize(self) -> None:
        """Initialize the bot application."""
        self.application = Application.builder().token(self.bot_token).build()

        # Register handlers
        self.application.add_handler(CommandHandler("start", self.handle_start))
        self.application.add_handler(CommandHandler("help", self.handle_help))
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
        
        # Add error handler for debugging
        self.application.add_error_handler(self.error_handler)

        logger.info("Telegram service initialized")

    async def start(self) -> None:
        """Start polling for messages and run until stopped."""
        if not self.application:
            raise RuntimeError("Application not initialized. Call initialize() first.")
        
        logger.info("Starting Telegram bot polling...")
        # run_polling() is blocking and keeps the bot running
        await self.application.run_polling()

    def run_polling(self) -> None:
        """Run the bot with blocking polling (sync wrapper)."""
        import asyncio
        
        if not self.application:
            self.application = Application.builder().token(self.bot_token).build()
            # Register handlers
            self.application.add_handler(CommandHandler("start", self.handle_start))
            self.application.add_handler(CommandHandler("help", self.handle_help))
            self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
            # Add error handler for debugging
            self.application.add_error_handler(self.error_handler)
            logger.info("Telegram service initialized")
        
        logger.info("Starting Telegram bot polling...")
        # This runs the event loop and blocks until interrupted
        self.application.run_polling()

    async def stop(self) -> None:
        """Stop the bot gracefully."""
        if self.application:
            await self.application.stop()
            logger.info("Telegram bot stopped")

    async def handle_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /start command."""
        user = update.effective_user
        welcome_msg = f"Hi {user.first_name}! 👋\n\n{Config.WELCOME_MESSAGE}"
        
        logger.info(f"Handling /start command from user {user.id} ({user.username})")
        await update.message.reply_text(welcome_msg)
        logger.info(f"User {user.id} started the bot")

    async def handle_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /help command."""
        help_text = (
            "Available commands:\n\n"
            "/start - Start the bot\n"
            "/help - Show this help message\n"
            "/tasks - View your tasks\n"
            "/add - Add a new task\n"
            "\nOr just send me a message to create a quick task!"
        )
        
        await update.message.reply_text(help_text)
        logger.info(f"User {update.effective_user.id} requested help")

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle regular text messages."""
        user = update.effective_user
        message_text = update.message.text

        logger.info(f"Message from {user.id} ({user.username}): {message_text}")

        # Echo the message back and acknowledge it as a task
        response = f"Got it! 📝 I saved your task: '{message_text}'"
        await update.message.reply_text(response)
        logger.info(f"Response sent to {user.id}")

    async def error_handler(self, update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle errors in the bot."""
        logger.error(f"Update {update} caused error: {context.error}")

    async def send_message(self, chat_id: int, message: str) -> bool:
        """Send a message to a user.
        
        Args:
            chat_id: Telegram chat ID
            message: Message text to send
            
        Returns:
            True if successful, False otherwise
        """
        try:
            await self.bot.send_message(chat_id=chat_id, text=message)
            logger.info(f"Message sent to {chat_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to send message to {chat_id}: {e}")
            return False

    async def send_welcome_message(self, chat_id: int, user_first_name: str = "User") -> bool:
        """Send welcome message to a user.
        
        Args:
            chat_id: Telegram chat ID
            user_first_name: User's first name
            
        Returns:
            True if successful, False otherwise
        """
        welcome_msg = f"Hi {user_first_name}! 👋\n\n{Config.WELCOME_MESSAGE}"
        return await self.send_message(chat_id, welcome_msg)
