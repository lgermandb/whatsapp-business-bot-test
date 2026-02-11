"""Order management service."""

from typing import List, Optional, Dict, Any
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.order import Order, OrderStatus
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


class OrderService:
    """Service for order management."""
    
    @staticmethod
    async def create_order(
        db: AsyncSession,
        customer_phone: str,
        cart_items: List[Dict[str, Any]],
        customer_name: Optional[str] = None,
        notes: Optional[str] = None
    ) -> Order:
        """
        Create a new order from cart items.
        
        Args:
            db: Database session
            customer_phone: Customer phone number
            cart_items: List of cart items
            customer_name: Optional customer name
            notes: Optional order notes
            
        Returns:
            Created Order object
        """
        try:
            # Calculate total
            total_amount = sum(
                item["price"] * item["quantity"]
                for item in cart_items
            )
            
            # Create order
            order = Order(
                customer_phone=customer_phone,
                customer_name=customer_name,
                items_json="[]",  # Will be set via property
                total_amount=round(total_amount, 2),
                status=OrderStatus.PENDING,
                notes=notes
            )
            
            # Set items using property setter
            order.items = cart_items
            
            db.add(order)
            await db.commit()
            await db.refresh(order)
            
            logger.info(f"Created order {order.id} for {customer_phone} - Total: ${total_amount:.2f}")
            return order
            
        except Exception as e:
            logger.error(f"Error creating order: {e}")
            await db.rollback()
            raise
    
    @staticmethod
    async def get_order_by_id(db: AsyncSession, order_id: int) -> Optional[Order]:
        """
        Get order by ID.
        
        Args:
            db: Database session
            order_id: Order ID
            
        Returns:
            Order object or None
        """
        try:
            result = await db.execute(
                select(Order).where(Order.id == order_id)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error fetching order {order_id}: {e}")
            return None
    
    @staticmethod
    async def get_order_by_payment_intent(
        db: AsyncSession,
        payment_intent_id: str
    ) -> Optional[Order]:
        """
        Get order by Stripe payment intent ID.
        
        Args:
            db: Database session
            payment_intent_id: Stripe payment intent ID
            
        Returns:
            Order object or None
        """
        try:
            result = await db.execute(
                select(Order).where(Order.payment_intent_id == payment_intent_id)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error fetching order by payment intent: {e}")
            return None
    
    @staticmethod
    async def get_customer_orders(
        db: AsyncSession,
        customer_phone: str,
        limit: int = 10
    ) -> List[Order]:
        """
        Get orders for a customer.
        
        Args:
            db: Database session
            customer_phone: Customer phone number
            limit: Maximum number of orders
            
        Returns:
            List of Order objects
        """
        try:
            result = await db.execute(
                select(Order)
                .where(Order.customer_phone == customer_phone)
                .order_by(Order.created_at.desc())
                .limit(limit)
            )
            orders = result.scalars().all()
            return list(orders)
        except Exception as e:
            logger.error(f"Error fetching orders for {customer_phone}: {e}")
            return []
    
    @staticmethod
    async def update_order_status(
        db: AsyncSession,
        order: Order,
        status: OrderStatus
    ) -> Order:
        """
        Update order status.
        
        Args:
            db: Database session
            order: Order object
            status: New status
            
        Returns:
            Updated order
        """
        try:
            order.status = status
            await db.commit()
            await db.refresh(order)
            logger.info(f"Updated order {order.id} status to {status}")
            return order
        except Exception as e:
            logger.error(f"Error updating order status: {e}")
            await db.rollback()
            raise
    
    @staticmethod
    async def set_payment_intent(
        db: AsyncSession,
        order: Order,
        payment_intent_id: str,
        payment_url: Optional[str] = None
    ) -> Order:
        """
        Set payment intent details for order.
        
        Args:
            db: Database session
            order: Order object
            payment_intent_id: Stripe payment intent ID
            payment_url: Payment URL
            
        Returns:
            Updated order
        """
        try:
            order.payment_intent_id = payment_intent_id
            if payment_url:
                order.payment_url = payment_url
            await db.commit()
            await db.refresh(order)
            logger.info(f"Set payment intent for order {order.id}")
            return order
        except Exception as e:
            logger.error(f"Error setting payment intent: {e}")
            await db.rollback()
            raise
    
    @staticmethod
    def format_order_summary(order: Order) -> str:
        """
        Format order as readable summary.
        
        Args:
            order: Order object
            
        Returns:
            Formatted string
        """
        status_emoji = {
            OrderStatus.PENDING: "⏳",
            OrderStatus.PAID: "✅",
            OrderStatus.CANCELLED: "❌",
            OrderStatus.COMPLETED: "🎉",
        }
        
        lines = [
            f"📦 *Order #{order.id}*",
            f"Status: {status_emoji.get(order.status, '•')} {order.status.value.title()}\n",
            f"*Items:*"
        ]
        
        for i, item in enumerate(order.items, 1):
            subtotal = item["price"] * item["quantity"]
            lines.append(
                f"{i}. {item['name']}\n"
                f"   ${item['price']:.2f} × {item['quantity']} = ${subtotal:.2f}"
            )
        
        lines.append(f"\n*Total: {order.format_total()}*")
        
        if order.customer_name:
            lines.append(f"Customer: {order.customer_name}")
        
        return "\n".join(lines)
