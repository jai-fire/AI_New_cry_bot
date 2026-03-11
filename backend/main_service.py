"""
Main Trading Service - Starts orchestrator and web server
Run this to start the complete trading system
"""
import asyncio
import logging
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    """Main entry point"""
    try:
        logger.info("=" * 60)
        logger.info("Starting AI Trading Bot - Complete System")
        logger.info("=" * 60)
        
        # Initialize components
        from backend.shared.db_manager import DBManager
        from backend.config_manager import ConfigManager
        from backend.trading_service.trading_orchestrator import TradingOrchestrator
        
        logger.info("Initializing configuration...")
        config_manager = ConfigManager()
        
        logger.info("Initializing database...")
        db_manager = DBManager()
        
        logger.info("Initializing trading orchestrator...")
        orchestrator = TradingOrchestrator(db_manager, config_manager)
        
        # Start orchestrator
        logger.info("Starting trading orchestrator...")
        await orchestrator.start()
        
        logger.info("=" * 60)
        logger.info("Trading Orchestrator Started Successfully!")
        logger.info("=" * 60)
        logger.info("")
        logger.info("System Status:")
        logger.info(f"  - Trading: ACTIVE")
        logger.info(f"  - Model Training: ENABLED")
        logger.info(f"  - Trade Execution: ENABLED")
        logger.info(f"  - Risk Management: ENABLED")
        logger.info("")
        logger.info("Starting Web Server...")
        logger.info("Dashboard: http://localhost:5000")
        logger.info("API: http://localhost:5000/api")
        logger.info("")
        
        # Start web server in a separate thread
        import threading
        from backend.web_server import app
        
        def run_web_server():
            app.run(
                host='0.0.0.0',
                port=5000,
                debug=False,
                use_reloader=False,
                threaded=True
            )
        
        web_thread = threading.Thread(target=run_web_server, daemon=True)
        web_thread.start()
        
        logger.info("Web Server Started!")
        logger.info("")
        logger.info("=" * 60)
        logger.info("AI Trading Bot is Running!")
        logger.info("=" * 60)
        logger.info("")
        logger.info("Press Ctrl+C to stop")
        
        # Keep running
        try:
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            logger.info("")
            logger.info("Shutting down...")
            await orchestrator.stop()
            logger.info("Trading Bot stopped")
            sys.exit(0)
    
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
        sys.exit(0)
