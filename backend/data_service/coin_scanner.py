import asyncio
from typing import List
from backend.shared.utils import setup_logging, BASE_CURRENCY
from backend.shared.db_manager import DBManager
from backend.shared.binance_client import BinanceClientWrapper

logger = setup_logging('coin_scanner.py')

class CoinScanner:
    def __init__(self, binance_client: BinanceClientWrapper, db_manager: DBManager):
        self.binance_client = binance_client
        self.db_manager = db_manager
        self.active_usdt_pairs: List[str] = []

    async def scan_and_store_pairs(self) -> List[str]:
        logger.info("Scanning for active USDT trading pairs on Binance...")
        all_usdt_pairs = await self.binance_client.get_all_usdt_pairs()

        if all_usdt_pairs:
            self.active_usdt_pairs = all_usdt_pairs
            logger.info(f"Found {len(self.active_usdt_pairs)} active USDT pairs.")
        else:
            logger.warning("Could not retrieve active USDT pairs. Using previously scanned list if available.")
        
        # In a real system, you might persist this list to a DB or a cache
        # For now, simply returning it for the data_service to use.
        return self.active_usdt_pairs

    def get_active_pairs(self) -> List[str]:
        return self.active_usdt_pairs
