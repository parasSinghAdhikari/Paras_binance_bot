import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # API keys and URL
    API_KEY = os.getenv('BINANCE_API_KEY')
    API_SECRET = os.getenv('BINANCE_API_SECRET')
    BASE_URL = os.getenv('BASE_URL', 'https://fapi.binance.com')
    
    # Logging
    LOG_FILE = 'bot.log'
    LOG_LEVEL = 'INFO'

    @classmethod
    def validate(cls):
        if not cls.API_KEY or not cls.API_SECRET:
            raise ValueError("API_KEY and API_SECRET are required in .env")
        return True