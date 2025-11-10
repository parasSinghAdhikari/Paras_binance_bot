"""
Order Monitoring System
Continuously checks if placed orders have been executed
Automatically updates logs when orders fill
"""

import time
import threading
from datetime import datetime
from logger_setup import logger


class OrderMonitor:
    """Monitor orders and detect when they execute"""
    
    def __init__(self, client, check_interval=5):
        """
        Initialize order monitor
        
        Args:
            client: Binance API client
            check_interval: How often to check (seconds)
        """
        self.client = client
        self.check_interval = check_interval
        self.active_orders = {}  # Track orders being monitored
        self.monitoring = False
        self.monitor_thread = None
        
        logger.info("OrderMonitor initialized", check_interval=check_interval)

         #  Load active Binance orders on startup
        self.load_existing_active_orders()
    
    def add_order_to_monitor(self, symbol, order_id, side, quantity,type,price=None,):
        """
        Start monitoring an order
        """
        order_key = f"{symbol}_{order_id}"
        self.active_orders[order_key] = {
            'symbol': symbol,
            'order_id': order_id,
            'side': side,
            'quantity': quantity,
            'price': price,
            'placed_time': datetime.now(),
            'order_type':type,
            'status': 'PENDING',  # Not yet filled
        }
        logger.info(
                    "Order added to monitoring",
                    order_id=order_id,
                    check_interval=self.check_interval
                    )
        
    
    def start_monitoring(self):
        """Start background monitoring thread"""
        if self.monitoring:
            logger.warning("Monitoring already running")
            return
        
        self.monitoring = True
        self.monitor_thread = threading.Thread(
            target=self._monitor_loop,
            daemon=True
        )
        self.monitor_thread.start()
        
        logger.info("Order monitoring started")
    
    def stop_monitoring(self):
        """Stop background monitoring"""
        self.monitoring = False
        
        logger.info("Order monitoring stopped")
    
    def _monitor_loop(self):
        """Main monitoring loop - runs in background"""
        while self.monitoring:
            try:
                # Check all active orders
                self._check_all_orders()
                
                # Wait before checking again
                time.sleep(self.check_interval)
                
            except Exception as e:
                logger.error("Error in monitoring loop", error=str(e), exc_info=True)
    
    def _check_all_orders(self):
        """Check status of all monitored orders"""
        
        # Get list of order keys to iterate (avoid dict changing during iteration)
        order_keys = list(self.active_orders.keys())
        
        for order_key in order_keys:
            order = self.active_orders[order_key]
            
            try:
                # Query Binance for order status
                self._check_single_order(order)
                
            except Exception as e:
                logger.error(
                    "Failed to check order",
                    order_key=order_key,
                    error=str(e)
                )
    
    def _check_single_order(self, order):
        """
        Check single order status from Binance
        
        Args:
            order (dict): Order to check
        """
        symbol = order['symbol']
        order_id = order['order_id']
        
        # Query Binance
        response = self.client.query_order(
            symbol=symbol,
            orderId=order_id
        )
        
        status = response.get('status')
        
        #  DETECT EXECUTION 
        if status == 'FILLED':
            self._handle_order_filled(order, response)
            
        elif status == 'PARTIALLY_FILLED':
            self._handle_order_partially_filled(order, response)
            
        elif status == 'CANCELED':
            self._handle_order_canceled(order, response)
    
    def _handle_order_filled(self, order, response):
        """Handle when order is fully filled"""
        
        order_key = f"{order['symbol']}_{order['order_id']}"
        
        executed_qty = response.get('executedQty')
        avg_price = response.get('avgPrice')
        update_time = response.get('updateTime')
        
        #  LOG ORDER EXECUTION 
        logger.info(
            " ORDER EXECUTED! ",
            symbol=order['symbol'],
            order_id=order['order_id'],
            side=order['side'],
            quantity=executed_qty,
            avg_price=avg_price,
            status='FILLED',
            execution_time=datetime.fromtimestamp(update_time/1000).isoformat()
        )
               
        # Remove from active orders (stop monitoring)
        del self.active_orders[order_key]
        
        logger.info(
            "Order removed from monitoring",
            order_key=order_key,
            reason='FILLED'
        )
    
    def _handle_order_partially_filled(self, order, response):
        """Handle when order is partially filled"""
        
        executed_qty = response.get('executedQty')
        
        logger.warning(
            "Order PARTIALLY filled",
            symbol=order['symbol'],
            order_id=order['order_id'],
            filled_qty=executed_qty,
            original_qty=order['quantity']
        )
        
        
    def _handle_order_canceled(self, order, response):
        """Handle when order is canceled"""
        
        order_key = f"{order['symbol']}_{order['order_id']}"
        
        logger.warning(
            "Order CANCELED",
            symbol=order['symbol'],
            order_id=order['order_id']
        )
        
        # Remove from active orders
        if order_key in self.active_orders:
            del self.active_orders[order_key]
    
    def get_monitored_orders(self):
        """Get all orders being monitored"""
        return self.active_orders.copy()
    
    def load_existing_active_orders(self):
        """
        Load NEW or PARTIALLY_FILLED orders from Binance Futures.
        Must call get_open_orders(symbol=...) for every symbol.
        """
        try:
            logger.info("Loading existing active orders")

            #  Get all futures symbols
            exchange_info = self.client.exchange_info()
            symbols = [s["symbol"] for s in exchange_info["symbols"]]
            print(symbols)
            for symbol in symbols:
                try:
                    open_orders = self.client.get_open_orders(symbol=symbol)
                    for order in open_orders:
                        status = order.get("status")

                        if status in ["NEW", "PARTIALLY_FILLED"]:
                            key = f"{order['symbol']}_{order['orderId']}"

                            self.active_orders[key] = {
                            "symbol": order["symbol"],
                            "order_id": order["orderId"],
                            "side": order["side"],
                            "quantity": float(order["origQty"]),
                            "price": float(order.get("price", 0)),
                            "placed_time": datetime.now(),
                            "status": status,
                            "order_type": order.get("type"),
                            }

                except Exception as inner_error:
                    # Ignore symbols that don't have open orders
                    continue
            logger.info("Loaded active orders count", count=len(self.active_orders))

        except Exception as e:
            logger.error("Failed to load existing active orders", error=str(e), exc_info=True)
    