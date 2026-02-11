"""Shopping cart management."""

from typing import Dict, List, Any, Optional
from app.models.product import Product
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


class CartManager:
    """Manages shopping cart operations."""
    
    @staticmethod
    def add_item(
        cart: Dict[str, Any],
        product: Product,
        quantity: int = 1
    ) -> Dict[str, Any]:
        """
        Add item to cart.
        
        Args:
            cart: Current cart dictionary
            product: Product to add
            quantity: Quantity to add
            
        Returns:
            Updated cart
        """
        if "items" not in cart:
            cart["items"] = []
        
        # Check if product already in cart
        for item in cart["items"]:
            if item["product_id"] == product.id:
                item["quantity"] += quantity
                logger.info(f"Updated quantity for product {product.id} in cart")
                return cart
        
        # Add new item
        cart["items"].append({
            "product_id": product.id,
            "name": product.name,
            "price": product.price,
            "quantity": quantity,
            "sku": product.sku
        })
        logger.info(f"Added product {product.id} to cart")
        return cart
    
    @staticmethod
    def remove_item(
        cart: Dict[str, Any],
        product_id: int
    ) -> Dict[str, Any]:
        """
        Remove item from cart.
        
        Args:
            cart: Current cart dictionary
            product_id: Product ID to remove
            
        Returns:
            Updated cart
        """
        if "items" not in cart:
            return cart
        
        cart["items"] = [
            item for item in cart["items"]
            if item["product_id"] != product_id
        ]
        logger.info(f"Removed product {product_id} from cart")
        return cart
    
    @staticmethod
    def update_quantity(
        cart: Dict[str, Any],
        product_id: int,
        quantity: int
    ) -> Dict[str, Any]:
        """
        Update item quantity in cart.
        
        Args:
            cart: Current cart dictionary
            product_id: Product ID
            quantity: New quantity
            
        Returns:
            Updated cart
        """
        if "items" not in cart:
            return cart
        
        for item in cart["items"]:
            if item["product_id"] == product_id:
                if quantity <= 0:
                    return CartManager.remove_item(cart, product_id)
                item["quantity"] = quantity
                logger.info(f"Updated quantity for product {product_id} to {quantity}")
                break
        
        return cart
    
    @staticmethod
    def clear_cart(cart: Dict[str, Any]) -> Dict[str, Any]:
        """
        Clear all items from cart.
        
        Args:
            cart: Current cart dictionary
            
        Returns:
            Empty cart
        """
        cart["items"] = []
        logger.info("Cleared cart")
        return cart
    
    @staticmethod
    def get_item_count(cart: Dict[str, Any]) -> int:
        """
        Get total number of items in cart.
        
        Args:
            cart: Cart dictionary
            
        Returns:
            Total item count
        """
        if "items" not in cart:
            return 0
        return sum(item["quantity"] for item in cart["items"])
    
    @staticmethod
    def calculate_total(cart: Dict[str, Any]) -> float:
        """
        Calculate cart total.
        
        Args:
            cart: Cart dictionary
            
        Returns:
            Total amount
        """
        if "items" not in cart:
            return 0.0
        
        total = sum(
            item["price"] * item["quantity"]
            for item in cart["items"]
        )
        return round(total, 2)
    
    @staticmethod
    def format_cart(cart: Dict[str, Any]) -> str:
        """
        Format cart as readable string.
        
        Args:
            cart: Cart dictionary
            
        Returns:
            Formatted cart string
        """
        if not cart.get("items"):
            return "🛒 Your cart is empty."
        
        lines = ["🛒 *Your Cart:*\n"]
        
        for i, item in enumerate(cart["items"], 1):
            subtotal = item["price"] * item["quantity"]
            lines.append(
                f"{i}. *{item['name']}*\n"
                f"   ${item['price']:.2f} × {item['quantity']} = ${subtotal:.2f}\n"
                f"   Product ID: {item['product_id']}"
            )
        
        total = CartManager.calculate_total(cart)
        item_count = CartManager.get_item_count(cart)
        
        lines.append(f"\n*Total Items:* {item_count}")
        lines.append(f"*Total Amount:* ${total:.2f}")
        
        return "\n".join(lines)
    
    @staticmethod
    def is_empty(cart: Dict[str, Any]) -> bool:
        """
        Check if cart is empty.
        
        Args:
            cart: Cart dictionary
            
        Returns:
            True if cart is empty
        """
        return not cart.get("items") or len(cart["items"]) == 0
