# BrainHub Telegram Bot - Quick Start Guide

## Setup Instructions

### 1. Get Your Telegram Bot Token

1. Open Telegram and search for **@BotFather**
2. Start a chat with BotFather
3. Send `/newbot` and follow the instructions
4. BotFather will give you a token like: `123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11`

### 2. Configure Environment Variables

1. Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```

2. Edit `.env` and paste your token:
```
TELEGRAM_BOT_TOKEN=your_token_here
LOG_LEVEL=INFO
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

Or use make:
```bash
make install
```

### 4. Run the Bot

```bash
python -m src.app
```

The bot will start polling for messages. You should see:
```
Starting BrainHub Bot...
Telegram service initialized
Starting Telegram bot polling...
```

## Testing the Bot

1. Find your bot on Telegram by searching for the username BotFather gave you
2. Send `/start` - you'll get the welcome message
3. Send `/help` - you'll see available commands
4. Send any message - it will be saved as a task

## Available Commands

- `/start` - Initialize and get welcome message
- `/help` - Show available commands
- `/tasks` - View your tasks (coming soon)
- `/add` - Add a new task (coming soon)

## Project Structure

```
src/
├── __init__.py           # Package initialization
├── app.py                # Main application entry point
├── config.py             # Configuration management
├── telegram_service.py   # Telegram bot service
├── logger.py             # Logging setup
└── main.py               # Legacy main file

tests/
├── __init__.py
├── test_example.py       # Example tests
└── test_telegram_service.py  # Telegram service tests
```

## Features Implemented

✅ Read messages from Telegram users  
✅ Send messages to Telegram users  
✅ Welcome message on `/start`  
✅ Help command  
✅ Message acknowledgment  
✅ Async message handling  
✅ Logging system  

## Next Steps

- [ ] Database integration for storing tasks
- [ ] Task management commands
- [ ] User authentication
- [ ] Scheduled reminders
- [ ] Task categories/tags
