"""Tests for Telegram service."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from src.telegram_service import TelegramService


@pytest.fixture
def telegram_service():
    """Create a TelegramService instance for testing."""
    return TelegramService("test_token_123")


@pytest.mark.asyncio
async def test_send_message_success(telegram_service):
    """Test successful message sending."""
    with patch.object(telegram_service.bot, 'send_message', new_callable=AsyncMock) as mock_send:
        result = await telegram_service.send_message(123456, "Test message")
        
        mock_send.assert_called_once_with(chat_id=123456, text="Test message")
        assert result is True


@pytest.mark.asyncio
async def test_send_message_failure(telegram_service):
    """Test message sending failure."""
    with patch.object(telegram_service.bot, 'send_message', side_effect=Exception("API Error")):
        result = await telegram_service.send_message(123456, "Test message")
        assert result is False


@pytest.mark.asyncio
async def test_send_welcome_message(telegram_service):
    """Test welcome message sending."""
    with patch.object(telegram_service, 'send_message', new_callable=AsyncMock) as mock_send:
        mock_send.return_value = True
        result = await telegram_service.send_welcome_message(123456, "John")
        
        assert result is True
        mock_send.assert_called_once()
