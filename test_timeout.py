"""Test script to debug timeout issues"""
import sys
import os
import asyncio
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from services.stock_data import fetch_stock_price
from services.technical_analysis import fetch_technical_data


async def test_ticker(ticker: str = "AAPL"):
    print(f"\n🧪 Testing {ticker}...\n")
    
    # Test stock price
    print(f"⏱️ Fetching stock price for {ticker}...")
    start = time.time()
    stock = await fetch_stock_price(ticker)
    elapsed = time.time() - start
    
    if stock:
        print(f"✅ Stock price OK ({elapsed:.2f}s): ${stock.current_price}")
    else:
        print(f"❌ Stock price FAILED ({elapsed:.2f}s)")
        return
    
    # Test technical analysis
    print(f"\n⏱️ Fetching technical data for {ticker}...")
    start = time.time()
    technical = await fetch_technical_data(ticker)
    elapsed = time.time() - start
    
    if technical:
        print(f"✅ Technical analysis OK ({elapsed:.2f}s)")
        print(f"   RSI: {technical.rsi}")
        print(f"   MACD: {technical.macd}")
        print(f"   Trend: {technical.trend}")
    else:
        print(f"❌ Technical analysis FAILED ({elapsed:.2f}s)")


if __name__ == "__main__":
    asyncio.run(test_ticker("AAPL"))
