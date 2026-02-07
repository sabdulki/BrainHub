"""Example: Sending direct messages to users."""

import asyncio
from src.config import Config
from src.telegram_service import TelegramService


async def send_direct_message_example():
    """Example of sending a direct message to a specific user."""
    # Initialize the service
    telegram_service = TelegramService(Config.TELEGRAM_BOT_TOKEN)
    
    # Replace with actual chat ID (user ID)
    chat_id = 123456789
    
    # Send a message
    success = await telegram_service.send_message(
        chat_id=chat_id,
        message="Hi! This is a test message from BrainHub 📝"
    )
    
    if success:
        print(f"Message sent successfully to {chat_id}")
    else:
        print(f"Failed to send message to {chat_id}")


async def send_welcome_example():
    """Example of sending welcome message."""
    telegram_service = TelegramService(Config.TELEGRAM_BOT_TOKEN)
    
    chat_id = 123456789
    user_name = "John"
    
    success = await telegram_service.send_welcome_message(chat_id, user_name)
    if success:
        print(f"Welcome message sent to {user_name}")


if __name__ == "__main__":
    Config.validate()
    
    print("Running direct message example...")
    asyncio.run(send_direct_message_example())
    
    print("\nRunning welcome message example...")
    asyncio.run(send_welcome_example())
