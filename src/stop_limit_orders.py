"""
Stop-Limit Order Implementation
Triggers a limit order when a stop price is reached
"""
from config import Config
from validator import OrderValidator
from logger_setup import logger

class StopLimitOrderExecutor:
    """Handles stop-limit order execution"""
    def __init__(self,client,monitor):
        Config.validate()
        self.client = client
        self.order_monitor = monitor

        logger.info("StopLimitOrderExecutor initialized")
        
    def place_stop_limit_order(self, symbol: str, side: str, quantity: float,
        stop_price: float, limit_price: float) ->dict:
        try:
            OrderValidator.validate_order(symbol, quantity, limit_price,order_type='STOP_LIMIT')
            OrderValidator.validate_price(stop_price, symbol)
            logger.info("Placing stop-limit order",symbol=symbol,
                                                    side=side,
                                                    quantity=quantity,
                                                    stop_price=stop_price,
                                                    limit_price=limit_price)
            response = self.client.new_order(symbol=symbol,
                                                    side=side,
                                                    type='STOP',
                                                    quantity=quantity,
                                                    price=limit_price,
                                                    stopPrice=stop_price,
                                                    timeInForce='GTC')
            logger.info("Stop-limit order placed",order_id=response.get('orderId'),
                                                status=response.get('status'))
            
            self.order_monitor.add_order_to_monitor(symbol,response.get('orderId'), side, quantity,response.get("type"))
            

            return response
        except Exception as e:
            logger.error("Stop-limit order failed",symbol=symbol,error=str(e),exc_info=True)    
        raise
