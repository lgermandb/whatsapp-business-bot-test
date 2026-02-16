"""Main FastAPI application with WhatsApp webhook endpoints."""

from fastapi import FastAPI, Request, Response, Depends, HTTPException
from fastapi.responses import JSONResponse, PlainTextResponse
from sqlalchemy.ext.asyncio import AsyncSession
from contextlib import asynccontextmanager
import json

from app.database import init_db, get_db
from app.config import settings
from app.conversation.ai_flow_handler import AIFlowHandler
from app.whatsapp.client import whatsapp_client
from app.services.stt_service import STTService
from app.services.conversation_log_service import ConversationLogService
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    logger.info("Starting WhatsApp Seller Bot...")
    logger.info("Initializing database...")
    await init_db()
    logger.info("Database initialized successfully")
    yield
    # Shutdown
    logger.info("Shutting down WhatsApp Seller Bot...")


# Create FastAPI app
app = FastAPI(
    title="WhatsApp Business Seller Bot",
    description="Conversational WhatsApp bot for selling products",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "WhatsApp Business Seller Bot",
        "status": "running",
        "version": "1.0.0"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "whatsapp-seller-bot"
    }


@app.get("/webhook")
async def verify_webhook(request: Request):
    """
    Verify WhatsApp webhook.
    
    Meta will send a GET request with:
    - hub.mode
    - hub.challenge
    - hub.verify_token
    """
    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")
    
    logger.info(f"Webhook verification request: mode={mode}, token={token}")
    
    if mode == "subscribe" and token == settings.verify_token:
        logger.info("Webhook verified successfully")
        return PlainTextResponse(content=challenge)
    else:
        logger.warning("Webhook verification failed")
        raise HTTPException(status_code=403, detail="Verification failed")


@app.post("/webhook")
async def handle_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    Handle incoming WhatsApp messages.
    
    Meta sends POST requests with message data.
    """
    try:
        body = await request.json()
        logger.info(f"Received webhook: {json.dumps(body, indent=2)}")
        
        # Parse webhook payload
        # WhatsApp Cloud API structure:
        # {
        #   "object": "whatsapp_business_account",
        #   "entry": [
        #     {
        #       "id": "...",
        #       "changes": [
        #         {
        #           "value": {
        #             "messaging_product": "whatsapp",
        #             "metadata": {...},
        #             "contacts": [...],
        #             "messages": [...]
        #           },
        #           "field": "messages"
        #         }
        #       ]
        #     }
        #   ]
        # }
        
        if body.get("object") != "whatsapp_business_account":
            return {"status": "ignored"}
        
        for entry in body.get("entry", []):
            for change in entry.get("changes", []):
                value = change.get("value", {})
                
                # Check if this is a message
                if change.get("field") != "messages":
                    continue
                
                messages = value.get("messages", [])
                
                for message in messages:
                    await process_message(message, db)
        
        return {"status": "ok"}
        
    except Exception as e:
        logger.error(f"Error handling webhook: {e}", exc_info=True)
        # Return 200 to prevent Meta from retrying
        return {"status": "error", "message": str(e)}


async def process_message(message: dict, db: AsyncSession):
    """
    Process individual WhatsApp message.
    
    Args:
        message: Message object from webhook
        db: Database session
    """
    try:
        message_id = message.get("id")
        from_number = message.get("from")
        message_type = message.get("type")
        timestamp = message.get("timestamp")
        
        logger.info(f"Processing message {message_id} from {from_number}, type: {message_type}")
        
        # Extract message content based on type
        text_message = None
        button_reply = None
        list_reply = None
        
        if message_type == "text":
            text_message = message.get("text", {}).get("body", "")
        
        elif message_type == "interactive":
            interactive = message.get("interactive", {})
            interactive_type = interactive.get("type")
            
            if interactive_type == "button_reply":
                button_reply = interactive.get("button_reply", {}).get("id")
            
            elif interactive_type == "list_reply":
                list_reply = interactive.get("list_reply", {}).get("id")
        
        elif message_type == "button":
            # Handle quick reply buttons
            button_reply = message.get("button", {}).get("payload")
        
        elif message_type == "audio":
            # Handle voice notes and audio messages
            audio_info = message.get("audio", {})
            media_id = audio_info.get("id")
            audio_mime = audio_info.get("mime_type", "audio/ogg")
            
            if not media_id:
                logger.warning("Audio message without media_id, skipping")
                return
            
            logger.info(f"Received audio message: media_id={media_id}, mime={audio_mime}")
            
            # Mark as read immediately so user sees blue ticks
            await whatsapp_client.mark_as_read(message_id)
            
            # Step 1: Download audio from WhatsApp
            audio_bytes, actual_mime = await whatsapp_client.download_media(media_id)
            if not audio_bytes:
                await whatsapp_client.send_text(
                    from_number,
                    "🎙️ No pude descargar tu nota de voz. ¿Podrías intentar de nuevo o escribirlo? ✍️"
                )
                return
            
            # Step 2: Transcribe audio to text
            stt_result = await STTService.transcribe(audio_bytes, actual_mime or audio_mime)
            
            if stt_result.success and stt_result.text.strip():
                text_message = stt_result.text
                logger.info(
                    f"Audio transcribed ({stt_result.provider}): "
                    f"'{text_message[:100]}' "
                    f"[confidence={stt_result.confidence:.2f}, "
                    f"lang={stt_result.language}, "
                    f"duration={stt_result.duration_seconds:.1f}s]"
                )
            else:
                # Transcription failed — ask user to type
                error_detail = stt_result.error or "transcripción vacía"
                logger.warning(f"STT failed: {error_detail}")
                await whatsapp_client.send_text(
                    from_number,
                    "🎙️ No pude entender tu nota de voz. ¿Podrías escribirlo? ✍️"
                )
                return
        
        # Skip if no recognizable content
        if not any([text_message, button_reply, list_reply]):
            logger.info(f"Skipping message type: {message_type}")
            return
        
        # Mark message as read
        await whatsapp_client.mark_as_read(message_id)
        
        # --- Log the user message ---
        input_type = message_type  # "text", "audio", "interactive", "button"
        if message_type == "interactive":
            interactive_type = message.get("interactive", {}).get("type", "")
            input_type = "button" if interactive_type == "button_reply" else "list"
        
        log_text = text_message or button_reply or list_reply or ""
        stt_kwargs = {}
        if message_type == "audio" and stt_result:
            stt_kwargs = {
                "transcribed_text": stt_result.text,
                "stt_provider": stt_result.provider,
                "stt_confidence": stt_result.confidence,
                "stt_language": stt_result.language,
                "audio_duration": stt_result.duration_seconds,
            }
        
        await ConversationLogService.log_user_message(
            db=db,
            phone_number=from_number,
            input_type=input_type,
            text=log_text,
            **stt_kwargs,
        )
        
        # Handle message with AI flow handler
        flow_handler = AIFlowHandler(db)
        await flow_handler.handle_message(
            phone_number=from_number,
            message_text=text_message,
            button_reply=button_reply,
            list_reply=list_reply
        )
        
        logger.info(f"Successfully processed message {message_id}")
        
    except Exception as e:
        logger.error(f"Error processing message: {e}", exc_info=True)


# Stripe webhook (for payment confirmations)
@app.post("/stripe-webhook")
async def stripe_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    Handle Stripe webhook events.
    
    Processes payment confirmations and updates order status.
    """
    try:
        payload = await request.body()
        sig_header = request.headers.get("stripe-signature")
        
        # Import here to avoid circular dependency
        from app.services.payment_service import PaymentService
        from app.services.order_service import OrderService
        from app.models.order import OrderStatus
        
        # Verify webhook signature
        event = PaymentService.verify_webhook_signature(payload, sig_header)
        
        if not event:
            raise HTTPException(status_code=400, detail="Invalid signature")
        
        logger.info(f"Received Stripe event: {event['type']}")
        
        # Handle payment success
        if event["type"] == "checkout.session.completed":
            session_data = event["data"]["object"]
            order_id = session_data.get("metadata", {}).get("order_id")
            customer_phone = session_data.get("metadata", {}).get("customer_phone")
            
            if order_id:
                # Update order status
                order = await OrderService.get_order_by_id(db, int(order_id))
                if order:
                    await OrderService.update_order_status(db, order, OrderStatus.PAID)
                    logger.info(f"Order {order_id} marked as paid")
                    
                    # Send confirmation to customer
                    if customer_phone:
                        confirmation_text = (
                            f"✅ *Payment Received!*\n\n"
                            f"Thank you for your payment!\n"
                            f"Order #{order_id} has been confirmed.\n\n"
                            f"We'll process your order shortly. 🎉"
                        )
                        await whatsapp_client.send_text(customer_phone, confirmation_text)
        
        return {"status": "success"}
        
    except Exception as e:
        logger.error(f"Error processing Stripe webhook: {e}", exc_info=True)
        return {"status": "error", "message": str(e)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
