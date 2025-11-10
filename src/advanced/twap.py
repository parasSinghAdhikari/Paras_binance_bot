"""
TWAP (Time-Weighted Average Price) Implementation
Splits large orders into smaller chunks executed over time
"""
import time
import threading
from config import Config
from logger_setup import logger

class TWAPExecutor:
    """Executes TWAP orders inside a background thread."""

    def __init__(self, client, auto_monitor):
        Config.validate()
        self.client = client
        self.order_monitor = auto_monitor
        self.active_threads = {}     # Store running TWAP threads
        self.stop_flags = {}         # For cancelling TWAP
        logger.info("TWAPExecutor initialized")

    def execute_twap(self, symbol: str, side: str, total_quantity: float,
                     duration_minutes: int, interval_seconds: int = 60,
                     order_type: str = 'MARKET'):
        """Start TWAP in background thread."""
        thread_name = f"TWAP_{symbol}_{int(time.time())}"
        self.stop_flags[thread_name] = False

        thread = threading.Thread(
            target=self._run_twap,
            args=(thread_name, symbol, side, total_quantity,
                  duration_minutes, interval_seconds, order_type),
            daemon=True
        )
        thread.start()

        self.active_threads[thread_name] = thread

        logger.info(
            "TWAP background thread started",
            thread_name=thread_name,
            symbol=symbol,
            total_quantity=total_quantity
        )

        return (duration_minutes * 60) // interval_seconds

    def _run_twap(self, thread_name, symbol, side, total_quantity,
                  duration_minutes, interval_seconds, order_type):

        try:
            total_intervals = (duration_minutes * 60) // interval_seconds
            quantity_per_slice = total_quantity / total_intervals

            logger.info("TWAP parameters calculated",
                        thread=thread_name,
                        num_slices=total_intervals,
                        slice_qty=quantity_per_slice)

            for i in range(total_intervals):

                if self.stop_flags.get(thread_name):
                    logger.warning("TWAP stopped manually", thread=thread_name)
                    break

                try:
                    if order_type == 'MARKET':
                        order = self.client.new_order(
                            symbol=symbol,
                            side=side,
                            type='MARKET',
                            quantity=quantity_per_slice
                        )

                        self.order_monitor.add_order_to_monitor(
                            symbol,
                            order.get('orderId'),
                            side,
                            quantity_per_slice,
                            order.get('type')
                        )
                    else:
                        raise NotImplementedError("TWAP LIMIT not implemented yet")

                    logger.info("TWAP slice executed",
                                thread=thread_name,
                                slice_number=i+1,
                                order_id=order.get("orderId"),
                                executed_qty=order.get("executedQty"),
                                avg_price=order.get("avgPrice"))

                except Exception as e:
                    logger.error("TWAP slice failed",
                                 thread=thread_name,
                                 slice_number=i+1,
                                 error=str(e))
                    # Continue to next interval
                    pass

                # Wait before next slice
                if i < total_intervals - 1:
                    for _ in range(interval_seconds):
                        if self.stop_flags.get(thread_name):
                            logger.warning("TWAP stopped during sleep", thread=thread_name)
                            return
                        time.sleep(1)

            logger.info("TWAP completed", thread=thread_name)

        except Exception as e:
            logger.error("TWAP background thread crashed",
                         thread=thread_name,
                         error=str(e),
                         exc_info=True)

    def stop_twap(self, thread_name):
        """Signal a TWAP thread to stop."""
        if thread_name in self.stop_flags:
            self.stop_flags[thread_name] = True
            logger.warning("Stop signal sent to TWAP", thread=thread_name)
        else:
            logger.warning("TWAP thread not found", thread=thread_name)