"""
Grid Trading Strategy Implementation
Places buy and sell orders at regular intervals within a price range
"""
from binance.um_futures import UMFutures
from config import Config
from logger_setup import logger

class GridTradingExecutor:
    """Implements grid trading strategy for ranging markets"""
    def __init__(self,client,auto_monitor):
        Config.validate()
        self.client = client
        self.grid_orders = []
        self.order_monitor = auto_monitor
        
        logger.info("GridTradingExecutor initialized ")
        

    def setup_grid(self, symbol: str, lower_price: float, upper_price: float,
        num_grids: int, quantity_per_grid: float) -> list:
        try:
            logger.info("Setting up grid trading",symbol=symbol,
                                                lower_price=lower_price,
                                                upper_price=upper_price,
                                                num_grids=num_grids,
                                                quantity_per_grid=quantity_per_grid)
            
            if lower_price >= upper_price:
                raise ValueError("lower_price must be LESS than upper_price")

            # Calculate grid spacing
            price_step = (upper_price - lower_price) / (num_grids - 1)
            logger.info("Grid parameters calculated",price_step=price_step)
            orders = []
            # Place buy orders below current price and sell orders above
            current_price = self._get_current_price(symbol)
            for i in range(num_grids):
                grid_price = float(int(lower_price + (i * price_step)))
                # Determine order side based on price relative to current
                if grid_price < current_price:
                    side = 'BUY'
                else:
                    side = 'SELL'
                try:
                    order = self.client.new_order(symbol=symbol,
                                            side=side,
                                            type='LIMIT',
                                            quantity=quantity_per_grid,
                                            price=grid_price,
                                            timeInForce='GTC')
                    orders.append(order)
                    logger.info("Grid order placed",grid_level=i+1,
                                                side=side,
                                                price=grid_price,
                                                order_id=order.get('orderId'))
                    self.order_monitor.add_order_to_monitor(symbol,order.get('orderId'), side, quantity_per_grid,order.get('type'))
                   
                except Exception as e:
                    logger.error("Grid order failed",grid_level=i+1,price=grid_price,error=str(e))
            
            self.grid_orders = orders
            logger.info("Grid setup completed",total_orders=len(orders))
            return orders
        except Exception as e:
            logger.error("Grid setup failed",symbol=symbol,error=str(e),exc_info=True)
            raise
    
    def _get_current_price(self, symbol: str) -> float:
        """Get current market price"""
        ticker = self.client.ticker_price(symbol=symbol)
        return float(ticker['price'])

    def cancel_all_grid_orders(self, symbol: str) -> int:
        """Cancel all active grid orders"""
        try:
            logger.info("Canceling all grid orders", symbol=symbol)
            canceled_count = 0
            for order in self.grid_orders:
                try:
                    self.client.cancel_order(symbol=symbol,orderId=order['orderId'])
                    canceled_count += 1
                except:
                    pass
            logger.info("Grid orders canceled", count=canceled_count)
            self.grid_orders = []
            return canceled_count
        except Exception as e:
            logger.error("Failed to cancel grid orders", error=str(e))
            raise
