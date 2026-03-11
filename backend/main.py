"""
Main Application Entry Point
Orchestrates all services: Data, Models, Trading, Dashboard
"""
import asyncio
import logging
import sys
from pathlib import Path
from typing import Optional
import signal

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from config_manager import ConfigManager
from shared.db_manager import DBManager

logger = logging.getLogger(__name__)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('trading_bot.log'),
        logging.StreamHandler()
    ]
)


class TradingBotApplication:
    """Main application orchestrator"""
    
    def __init__(self):
        self.config_manager = ConfigManager()
        self.db_manager = None
        self.running = False
        
    async def initialize(self):
        """Initialize all services"""
        try:
            logger.info("Initializing Trading Bot Application...")
            
            # Initialize database
            db_config = self.config_manager.get_database_config()
            self.db_manager = DBManager(db_config)
            
            logger.info("Database initialized")
            logger.info("All services initialized successfully")
            
        except Exception as e:
            logger.error(f"Initialization error: {e}")
            raise
    
    async def start(self):
        """Start all services"""
        try:
            logger.info("Starting Trading Bot...")
            self.running = True
            logger.info("Trading Bot started successfully")
            
        except Exception as e:
            logger.error(f"Error starting services: {e}")
            self.running = False
            raise
    
    async def stop(self):
        """Stop all services"""
        try:
            logger.info("Stopping Trading Bot...")
            self.running = False
            
            # Close database
            if self.db_manager:
                await self.db_manager.close()
            
            logger.info("Trading Bot stopped")
            
        except Exception as e:
            logger.error(f"Error stopping services: {e}")
    
    async def run(self):
        """Run the application"""
        try:
            await self.initialize()
            
            # Setup signal handlers
            def signal_handler(sig, frame):
                logger.info("Received shutdown signal")
                asyncio.create_task(self.stop())
            
            signal.signal(signal.SIGINT, signal_handler)
            signal.signal(signal.SIGTERM, signal_handler)
            
            # Start services
            await self.start()
            
            # Keep running
            while self.running:
                await asyncio.sleep(1)
            
        except Exception as e:
            logger.error(f"Fatal error: {e}")
            await self.stop()
            sys.exit(1)


async def main():
    """Main entry point"""
    app = TradingBotApplication()
    await app.run()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Application interrupted by user")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)
