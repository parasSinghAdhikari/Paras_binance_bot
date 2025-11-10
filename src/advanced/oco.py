"""
OCO (One-Cancels-Other) Order Implementation
Places take-profit and stop-loss orders simultaneously
Note: OCO is not directly supported in Binance Futures API,
so we simulate it with conditional order management
"""

from config import Config
from logger_setup import logger
import threading
import time

class OCOOrderExecutor:
    """Simulates OCO orders for Binance Futures
        Places both TP and SL orders, monitors and cancels the other when one fills
    """
    def __init__(self,client,auto_monitor):
        Config.validate()
        self.client = client
        self.monitoring_threads = {}

        self.order_monitor = auto_monitor
        logger.info("OCOOrderExecutor initialized ")
        
    def place_oco_orders(self, symbol: str, side: str, quantity: float,
        take_profit_price: float, stop_loss_price: float) -> dict:
        try:    
            logger.info("Placing OCO orders",symbol=symbol,
                                            side=side,
                                            quantity=quantity,
                                            tp_price=take_profit_price,
                                            sl_price=stop_loss_price)
            # Place take profit order (limit order)
            tp_order = self.client.new_order(symbol=symbol,
                                            side=side,
                                            type='TAKE_PROFIT',
                                            quantity=quantity,
                                            price=take_profit_price,
                                            stopPrice=take_profit_price,
                                            timeInForce='GTC')
            
            logger.info("Take profit order placed",order_id=tp_order.get('orderId'))
            
            self.order_monitor.add_order_to_monitor(symbol,tp_order.get('orderId'), side, quantity,tp_order.get("type"))
        

            # Place stop loss order
            sl_order = self.client.new_order(symbol=symbol,
                                            side=side,
                                            type='STOP_MARKET',
                                            quantity=quantity,
                                            stopPrice=stop_loss_price)
            logger.info("Stop loss order placed",order_id=sl_order.get('orderId'))
            
            self.order_monitor.add_order_to_monitor(symbol,sl_order.get('orderId'), side, quantity,sl_order.get(type))


            # Start monitoring thread to cancel unfilled order
            self._start_monitoring(symbol, tp_order['orderId'], sl_order['orderId'])
            return {
                'take_profit': tp_order,
                'stop_loss': sl_order
            }
        except Exception as e:
            logger.error("OCO order placement failed",symbol=symbol,error=str(e),exc_info=True)
            raise

    def _start_monitoring(self, symbol: str, tp_order_id: int, sl_order_id: int):
        """Monitor orders and cancel the other when one fills"""
        def monitor():
            while True:
                try:
                    # Check TP order status
                    tp_status = self.client.query_order(symbol=symbol, orderId=tp_order_id)
                    if tp_status['status'] == 'FILLED':
                        logger.info("TP order filled, canceling SL order",tp_order_id=tp_order_id,sl_order_id=sl_order_id)
                        self.client.cancel_order(symbol=symbol, orderId=sl_order_id)
                        break   

                    # Check SL order status
                    sl_status = self.client.query_order(symbol=symbol, orderId=sl_order_id)
                    if sl_status['status'] == 'FILLED':
                        logger.info("SL order filled, canceling TP order",sl_order_id=sl_order_id,tp_order_id=tp_order_id)
                        self.client.cancel_order(symbol=symbol, orderId=tp_order_id)
                        break
                    time.sleep(1) # Check every second
                except Exception as e:
                    logger.error("OCO monitoring error", error=str(e))
                    break
        thread = threading.Thread(target=monitor, daemon=True)
        thread.start()
        self.monitoring_threads[f"{tp_order_id}_{sl_order_id}"] = thread