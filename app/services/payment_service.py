"""Stripe payment integration."""

from typing import Optional, Dict, Any
import stripe

from app.config import settings
from app.utils.logger import setup_logger

logger = setup_logger(__name__)

# Configure Stripe
stripe.api_key = settings.stripe_secret_key


class PaymentService:
    """Service for Stripe payment integration."""
    
    @staticmethod
    def create_payment_link(
        amount: float,
        currency: str = "usd",
        description: str = "WhatsApp Bot Purchase",
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, str]]:
        """
        Create a Stripe payment link.
        
        Args:
            amount: Amount in dollars
            currency: Currency code
            description: Payment description
            metadata: Additional metadata
            
        Returns:
            Dict with payment_url and payment_intent_id, or None on error
        """
        if not settings.stripe_secret_key or settings.stripe_secret_key == "":
            logger.warning("Stripe not configured, skipping payment link generation")
            return {
                "payment_url": "https://example.com/payment (Stripe not configured)",
                "payment_intent_id": "mock_payment_intent"
            }
        
        try:
            # Convert amount to cents
            amount_cents = int(amount * 100)
            
            # Create payment intent
            payment_intent = stripe.PaymentIntent.create(
                amount=amount_cents,
                currency=currency,
                description=description,
                metadata=metadata or {},
                automatic_payment_methods={
                    "enabled": True,
                },
            )
            
            # Note: In production, you'd create a Checkout Session or use Payment Links
            # For simplicity, we're using Payment Intents here
            # You can upgrade to use stripe.checkout.Session.create() for a better flow
            
            logger.info(f"Created payment intent: {payment_intent.id}")
            
            return {
                "payment_intent_id": payment_intent.id,
                "payment_url": f"https://dashboard.stripe.com/test/payments/{payment_intent.id}",
                "client_secret": payment_intent.client_secret
            }
            
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating payment: {e}")
            return None
        except Exception as e:
            logger.error(f"Error creating payment link: {e}")
            return None
    
    @staticmethod
    def create_checkout_session(
        amount: float,
        order_id: int,
        customer_phone: str,
        success_url: Optional[str] = None,
        cancel_url: Optional[str] = None
    ) -> Optional[Dict[str, str]]:
        """
        Create a Stripe Checkout Session (preferred method).
        
        Args:
            amount: Amount in dollars
            order_id: Order ID for metadata
            customer_phone: Customer phone number
            success_url: URL to redirect on success
            cancel_url: URL to redirect on cancel
            
        Returns:
            Dict with checkout_url and session_id, or None on error
        """
        if not settings.stripe_secret_key or settings.stripe_secret_key == "":
            logger.warning("Stripe not configured, returning mock checkout URL")
            return {
                "checkout_url": "https://example.com/checkout (Stripe not configured)",
                "session_id": "mock_session_id"
            }
        
        try:
            # Default URLs
            if not success_url:
                success_url = f"{settings.webhook_url}/payment/success?session_id={{CHECKOUT_SESSION_ID}}"
            if not cancel_url:
                cancel_url = f"{settings.webhook_url}/payment/cancel"
            
            # Create checkout session
            session = stripe.checkout.Session.create(
                payment_method_types=["card"],
                line_items=[
                    {
                        "price_data": {
                            "currency": "usd",
                            "product_data": {
                                "name": f"Order #{order_id}",
                                "description": "WhatsApp Bot Purchase",
                            },
                            "unit_amount": int(amount * 100),
                        },
                        "quantity": 1,
                    }
                ],
                mode="payment",
                success_url=success_url,
                cancel_url=cancel_url,
                metadata={
                    "order_id": str(order_id),
                    "customer_phone": customer_phone,
                },
            )
            
            logger.info(f"Created checkout session: {session.id}")
            
            return {
                "checkout_url": session.url,
                "session_id": session.id
            }
            
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating checkout session: {e}")
            return None
        except Exception as e:
            logger.error(f"Error creating checkout session: {e}")
            return None
    
    @staticmethod
    def verify_webhook_signature(
        payload: bytes,
        signature: str
    ) -> Optional[Dict[str, Any]]:
        """
        Verify Stripe webhook signature.
        
        Args:
            payload: Request body bytes
            signature: Stripe signature header
            
        Returns:
            Event dict or None if verification fails
        """
        if not settings.stripe_webhook_secret:
            logger.warning("Stripe webhook secret not configured")
            return None
        
        try:
            event = stripe.Webhook.construct_event(
                payload, signature, settings.stripe_webhook_secret
            )
            return event
        except ValueError:
            logger.error("Invalid payload")
            return None
        except stripe.error.SignatureVerificationError:
            logger.error("Invalid signature")
            return None
    
    @staticmethod
    def get_payment_status(payment_intent_id: str) -> Optional[str]:
        """
        Get payment intent status.
        
        Args:
            payment_intent_id: Payment intent ID
            
        Returns:
            Status string or None
        """
        try:
            payment_intent = stripe.PaymentIntent.retrieve(payment_intent_id)
            return payment_intent.status
        except Exception as e:
            logger.error(f"Error retrieving payment status: {e}")
            return None
