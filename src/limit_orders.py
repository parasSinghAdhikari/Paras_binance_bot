"""
Limit Order Implementation
Places orders at specific price levels with time-in-force options
"""
from binance.um_futures import UMFutures
from config import Config
from validator import OrderValidator
from logger_setup import logger
from order_excution import OrderMonitor
import time

class LimitOrderExecutor:
    """Handles limit order execution on Binance Futures"""
    def __init__(self,client,monitor):
        """Initialize Binance Futures client"""
        Config.validate()
        self.client = client
        self.order_monitor = monitor
        logger.info("LimitOrderExecutor initialized ")
        
    def place_limit_order(self, symbol: str, side: str, quantity: float,
        price: float, time_in_force: str = 'GTC') -> dict:
        try:
            #  Validate inputs
            OrderValidator.validate_order(symbol, quantity, price, order_type='LIMIT')
            if side not in ['BUY', 'SELL']:
                raise ValueError(f"Invalid side: {side}. Must be 'BUY' or 'SELL'")
            if time_in_force not in ['GTC', 'IOC', 'FOK']:
                raise ValueError(f"Invalid time_in_force: {time_in_force}")
        
            logger.info("Placing limit order",symbol=symbol,
                                        side=side,
                                        quantity=quantity,
                                        price=price,
                                        time_in_force=time_in_force,
                                        timestamp=time.time())
            # Place limit order
            response = self.client.new_order(symbol=symbol,
                                        side=side,
                                        type='LIMIT',
                                        quantity=quantity,
                                        price=price,
                                        timeInForce=time_in_force)
            # Log successful order
            logger.info("Limit order placed successfully",order_id=response.get('orderId'),
                                                    symbol=symbol,
                                                    side=side,
                                                    quantity=quantity,
                                                    price=price,
                                                    status=response.get('status'),
                                                    timestamp=response.get('updateTime'))
            
            self.order_monitor.add_order_to_monitor(symbol,response.get('orderId'), side, quantity,response.get('type'))
           
            return response
        except Exception as e:
            logger.error("Limit order failed",symbol=symbol,
                                            side=side,
                                            quantity=quantity,
                                            price=price,
                                            error=str(e),
                                            error_type=type(e).__name__,
                                            exc_info=True)
            raise

    def cancel_order(self, symbol: str, order_id: int) -> dict:
        try:
            logger.info("Canceling order", symbol=symbol, order_id=order_id)
            response = self.client.cancel_order(symbol=symbol,orderId=order_id)
            logger.info("Order canceled successfully",order_id=order_id,
                                                    symbol=symbol,
                                                    status=response.get('status'))
            return response
        except Exception as e:
            logger.error("Failed to cancel order",symbol=symbol,
                                                order_id=order_id,  
                                                error=str(e),
                                                exc_info=True)
            raise
