import sys
import time
from market_orders import MarketOrderExecutor
from limit_orders import LimitOrderExecutor
from stop_limit_orders import StopLimitOrderExecutor
from advanced.oco import OCOOrderExecutor
from advanced.twap import TWAPExecutor
from advanced.grid import GridTradingExecutor
from logger_setup import logger
from order_excution import OrderMonitor
from config import Config
from binance.um_futures import UMFutures

"""
Simple Interactive Trading Bot
- Takes first implementation
- Changed to interactive mode
- ONE monitor thread runs entire session
- Unlimited commands in one run
"""

class TradingBot:
    def __init__(self):
        print("\n" + "="*70)
        print("INITIALIZING BOT".center(70))
        print("="*70 + "\n")
        Config.validate()
        self.client = UMFutures(
            key=Config.API_KEY,
            secret=Config.API_SECRET,
            base_url=Config.BASE_URL
        )
        print("Starting monitor...")
        self.monitor = OrderMonitor(self.client, check_interval=5)
        self.monitor.start_monitoring()

        logger.info("Bot initialized", action="startup")
        print(" Monitor thread started")
        print(" Ready for commands\n")

    def place_market_order(self, symbol, side, quantity):
        try:
            executor = MarketOrderExecutor(self.client,self.monitor)
            result = executor.place_market_order(symbol, side, quantity)
            print(f"\n Market order placed: {result.get('orderId')}")
        except Exception as e:
            print(f"\n Error: {str(e)}\n")

    def place_limit_order(self, symbol, side, quantity, price):
        try:
            executor = LimitOrderExecutor(self.client,self.monitor)
            result = executor.place_limit_order(symbol, side, quantity, price)
            print(f"\n Limit order placed: {result.get('orderId')}")
        except Exception as e:
            print(f"\n Error: {str(e)}\n")

    def stop_limit_order(self, symbol, side, quantity,stopprice,limitprice):
        try:
            executor = StopLimitOrderExecutor(self.client,self.monitor)
            result = executor.place_stop_limit_order(symbol, side, quantity,stopprice,limitprice)
            print(f"\n Stop Limit order placed: {result.get('orderId')}")
        except Exception as e:
            print(f"\n Error: {str(e)}\n")

    def place_oco_orders(self, symbol, side, quantity, tp_price, sl_price):
        try:
            executor = OCOOrderExecutor(self.client,self.monitor)
            result = executor.place_oco_orders(symbol, side, quantity, tp_price, sl_price)
            print(f"\n OCO orders placed (TP: {result['take_profit']['orderId']}, SL: {result['stop_loss']['orderId']})")
        except Exception as e:
            print(f"\n Error: {str(e)}\n")

    def execute_twap(self, symbol, side, total_qty, duration_min, interval_sec=60):
        try:
            executor = TWAPExecutor(self.client,self.monitor)
            orders = executor.execute_twap(symbol, side, total_qty, duration_min, interval_sec)
            print(f"\n TWAP submitted: {orders} orders\n")
        except Exception as e:
            print(f"\n Error: {str(e)}\n")

    def setup_grid(self, symbol, lower, upper, num_grids, qty):
        try:
            executor = GridTradingExecutor(self.client,self.monitor)
            result = executor.setup_grid(symbol, lower, upper, num_grids, qty)
            print(f"\n Grid setup completed: {len(result)} orders\n")
        except Exception as e:
            print(f"\n Error: {str(e)}\n")

    # Implement 'view_orders', 'history', 'analyze', 'show_help' as before
    # with logging: logger.info("Viewed orders", ...) etc.

    def view_orders(self, order_type=None):
        """View monitored orders"""
        orders = self.monitor.get_monitored_orders()
        
        if not orders:
            print("\n No active orders\n")
            return
        
        if order_type:
            orders = {k: v for k, v in orders.items() if v['order_type'] == order_type}
            if not orders:
                print(f"\n No orders of type {order_type}\n")
                return
        
        print(f"\n{'='*110}")
        print(f"MONITORED ORDERS {f'({order_type})' if order_type else ''}".center(110))
        print(f"{'='*110}")
        print(f"{'Symbol':<12} {'Order ID':<18} {'Type':<12} {'Side':<6} {'Qty':<12} {'Status':<12}")
        print("-" * 110)
        
        for _, order in orders.items():
            print(f"{order['symbol']:<12} {str(order['order_id']):<18} "
                  f"{order['order_type']:<12} {order['side']:<6} "
                  f"{order['quantity']:<12} {order['status']:<12}")
        
        print(f"{'='*110}\n")

    def get_order_status(self, symbol: str, order_id: int) -> dict:
        try:
            logger.info("Querying order status", symbol=symbol, order_id=order_id)
            response = self.client.query_order(symbol=symbol,orderId=order_id)
            logger.info("Order status retrieved",order_id=order_id,
                                                status=response.get('status'),
                                                executed_qty=response.get('executedQty'))
            return f"Symbol:{symbol} , orderId: {order_id} and the status is {response.get("status")}"
        except Exception as e:
            logger.error("Failed to query order status",symbol=symbol,
                                                        order_id=order_id,
                                                        error=str(e),
                                                        exc_info=True)
            raise

    def show_help(self):
        """Show help"""
        print(f"\n{'='*70}")
        print("COMMANDS".center(70))
        print(f"{'='*70}\n")
        print("market <symbol> <side> <qty>")
        print("  Example: market BTCUSDT BUY 0.001\n")
        print("limit <symbol> <side> <qty> <price>")
        print("  Example: limit BTCUSDT BUY 0.001 44000\n")
        print("stoplimit <symbol> <side> <qty> <stopprice> <limitprice>")
        print("  Example: limit BTCUSDT BUY 0.001 42000 41900\n")
        print("oco <symbol> <side> <qty> <tp> <sl>")
        print("  Example: oco BTCUSDT SELL 0.001 46000 42000\n")
        print("twap <symbol> <side> <qty> <min> [sec]")
        print("  Example: twap BTCUSDT BUY 0.01 1\n")
        print("grid <symbol> <lower> <upper> <grids> <qty>")
        print("  Example: grid BTCUSDT 43000 46000 10 0.001\n")
        print("orders [type]                        - View monitored orders")
        print("orderstatus symbol orderid        - View monitored orders") 
        print("help                            - Show this")
        print("exit                            - Exit\n")
        print(f"{'='*70}\n")

    def run(self):
        print("="*70)
        print("INTERACTIVE TRADING BOT".center(70))
        print("="*70 + "\n")
        print("✓ Type 'help' for commands")
        print("✓ Type 'exit' to quit\n")
        while True:
            try:
                cmd = input(">>> ").strip()
                logger.info("User command", command=cmd)
                if not cmd:
                    continue
                parts = cmd.split()
                command = parts[0].lower()

                if command == 'market':
                    if len(parts) == 4:
                        self.place_market_order(parts[1], parts[2].upper(), float(parts[3]))
                    else:
                        print("Usage: market <symbol> <side> <qty>")
                elif command == 'limit':
                    if len(parts) == 5:
                        self.place_limit_order(parts[1], parts[2].upper(), float(parts[3]), float(parts[4]))
                    else:
                        print("Usage: limit <symbol> <side> <qty> <price>")
                elif command == 'stoplimit':
                    if len(parts) == 6:
                        self.stop_limit_order(parts[1], parts[2].upper(), float(parts[3]), float(parts[4]),float(parts[5]))
                    else:
                        print("Usage: limit <symbol> <side> <qty> <price>")              
                elif command == 'oco':
                    if len(parts) == 6:
                        self.place_oco_orders(parts[1], parts[2].upper(), float(parts[3]), float(parts[4]), float(parts[5]))
                    else:
                        print("Usage: oco <symbol> <side> <qty> <tp> <sl>")
                elif command == 'twap':
                    if len(parts) >= 5:
                        interval = int(parts[5]) if len(parts) > 5 else 60
                        self.execute_twap(parts[1], parts[2].upper(), float(parts[3]), int(parts[4]), interval)
                    else:
                        print("Usage: twap <symbol> <side> <qty> <min> [sec]")
                elif command == 'grid':
                    if len(parts) == 6:
                        self.setup_grid(parts[1], float(parts[2]), float(parts[3]), int(parts[4]), float(parts[5]))
                    else:
                        print("Usage: grid <symbol> <lower> <upper> <grids> <qty>")
                elif command=="orders":
                    self.view_orders(parts[1])
                elif command=="orderstatus":
                    print(self.get_order_status(parts[1],int(parts[2])))
                elif command=="help":
                    self.show_help()
                elif command == 'exit' or command == 'quit':
                    logger.info("Bot exited by user")
                    print("\nShutting down...")
                    self.monitor.stop_monitoring()
                    print("✓ Bot closed\n")
                    break
                else:
                    print(f"Unknown: {command}. Type 'help'")
            except KeyboardInterrupt:
                logger.info("Bot interrupted by user")
                print("\nShutting down...")
                self.monitor.stop_monitoring()
                print("✓ Bot closed\n")
                break
            except Exception as e:
                logger.error("Bot error", error=str(e), exc_info=True)
                print(f"\n Error: {str(e)}\n")

if __name__ == '__main__':
    try:
        bot = TradingBot()
        bot.run()
    except Exception as e:
        logger.error("Bot startup error", error=str(e), exc_info=True)
        print(f"\n Error: {str(e)}\n")
        sys.exit(1)