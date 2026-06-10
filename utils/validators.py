import re


def is_valid_ticker(ticker: str) -> bool:
    """Basic validation: 1-5 uppercase letters, optional dot+suffix (e.g. BRK.B)"""
    pattern = r"^[A-Z]{1,5}(\.[A-Z]{1,2})?$"
    return bool(re.match(pattern, ticker.upper().strip()))


def normalize_ticker(ticker: str) -> str:
    return ticker.upper().strip()
