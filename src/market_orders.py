"""
Market Order Implementation
Executes orders immediately at the best available market price
"""
from binance.um_futures import UMFutures
from config import Config
from validator import OrderValidator
from logger_setup import logger
import time

class MarketOrderExecutor:
    """Handles market order execution on Binance Futures"""
    def __init__(self,client,monitor):
        """Initialize Binance Futures client"""
        Config.validate()
        self.client = client
        self.order_monitor = monitor
        logger.info("MarketOrderExecutor initialized", base_url=Config.BASE_URL)


    def place_market_order(self, symbol: str, side: str, quantity: float) -> dict:
        try:
            # Validate inputs
            OrderValidator.validate_order(symbol, quantity, order_type='MARKET')
            if side not in ['BUY', 'SELL']:
                raise ValueError(f"Invalid side: {side}. Must be 'BUY' or 'SELL'")
            logger.info("Placing market order", symbol=symbol, side=side,quantity=quantity, timestamp=time.time())
                         
            # Place market order
            response = self.client.new_order(symbol=symbol,side=side,type='MARKET',quantity=quantity)
            # Log successful order
            logger.info("Market order placed successfully",order_id=response.get('orderId'),
                                                            symbol=symbol,
                                                            side=side,
                                                            quantity=quantity,
                                                            status=response.get('status'),
                                                            executed_qty=response.get('executedQty'),
                                                            avg_price=response.get('avgPrice'),
                                                            timestamp=response.get('updateTime'))
            
            
            # Add to automatic monitoring
            self.order_monitor.add_order_to_monitor(symbol,response.get('orderId'), side, quantity,response.get("type"))
    

            return response
        except Exception as e:
            logger.error("Market order failed",symbol=symbol,
                                                side=side,
                                                quantity=quantity,
                                                error=str(e),
                                                error_type=type(e).__name__,
                                                exc_info=True)
            raise
        
    