"""
AI Stock Analysis Telegram Bot
Entry point — run this file to start the bot.

Usage:
    python run.py
"""
import sys
import os

# Add project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bot.main import main
import asyncio

if __name__ == "__main__":
    asyncio.run(main())
