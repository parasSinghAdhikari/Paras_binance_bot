"""
Input validation for trading orders
Validates symbol, quantity, price, and other parameters
"""
import re
from typing import Dict, Any
from logger_setup import logger

class OrderValidator:
    """Validates order parameters before sending to exchange"""
    # Symbol format: uppercase alphanumeric
    SYMBOL_PATTERN = re.compile(r'^[A-Z]{3,10}USDT$')
    # Trading limits (should be fetched from exchange info)
    MIN_QUANTITY = 0.001
    MAX_QUANTITY = 10000
    MIN_PRICE = 0.01    
    MAX_PRICE = 1000000

    @staticmethod
    def validate_symbol(symbol: str) -> bool:
        if not OrderValidator.SYMBOL_PATTERN.match(symbol):
            logger.error("Invalid symbol format", symbol=symbol)
            raise ValueError(f"Invalid symbol format: {symbol}. Must be in format: XXXUSDT") 
        logger.info("Symbol validated", symbol=symbol)
        return True
    
    @staticmethod
    def validate_quantity(quantity: float, symbol: str) -> bool:
        if quantity < OrderValidator.MIN_QUANTITY:
            logger.error("Quantity too small", quantity=quantity, min=OrderValidator.MIN_QUANTITY)
            raise ValueError(f"Quantity {quantity} is below minimum {OrderValidator.MIN_QUANTITY}")
        
        if quantity > OrderValidator.MAX_QUANTITY:
            logger.error("Quantity too large", quantity=quantity, max=OrderValidator.MAX_QUANTITY)
            raise ValueError(f"Quantity {quantity} exceeds maximum {OrderValidator.MAX_QUANTITY}")
        logger.info("Quantity validated", quantity=quantity, symbol=symbol)
        return True
    
    @staticmethod
    def validate_price(price: float, symbol: str) -> bool:
        if price < OrderValidator.MIN_PRICE:
            logger.error("Price too low", price=price, min=OrderValidator.MIN_PRICE)
            raise ValueError(f"Price {price} is below minimum {OrderValidator.MIN_PRICE}")
        if price > OrderValidator.MAX_PRICE:
            logger.error("Price too high", price=price, max=OrderValidator.MAX_PRICE)
            raise ValueError(f"Price {price} exceeds maximum {OrderValidator.MAX_PRICE}")
        
        logger.info("Price validated", price=price, symbol=symbol)
        return True
        
    @staticmethod
    def validate_order(symbol: str, quantity: float, price: float = None,
        order_type: str = 'MARKET') -> Dict[str, Any]:
        
        logger.info("Validating order", symbol=symbol, quantity=quantity,price=price, order_type=order_type)
        
        OrderValidator.validate_symbol(symbol)
        OrderValidator.validate_quantity(quantity, symbol)
        if order_type in ['LIMIT', 'STOP_LIMIT'] and price:
            OrderValidator.validate_price(price, symbol)
        
        validated_params = {
        'symbol': symbol,
        'quantity': quantity,
        'type': order_type
        }
        if price:
            validated_params['price'] = price
        logger.info("Order validation successful", params=validated_params)
        return validated_params