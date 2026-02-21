"""WhatsApp Cloud API client."""

import httpx
from typing import Optional, Dict, Any, List

from app.config import settings
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


class WhatsAppClient:
    """Client for WhatsApp Cloud API."""
    
    def __init__(self):
        self.api_url = settings.whatsapp_api_url
        self.token = settings.whatsapp_token
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }
    
    async def send_message(self, payload: Dict[str, Any]) -> Optional[Dict]:
        """
        Send message via WhatsApp Cloud API.
        
        Args:
            payload: Message payload
            
        Returns:
            API response or None on error
        """
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.api_url}/messages",
                    headers=self.headers,
                    json=payload,
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    logger.info(f"Message sent successfully: {response.json()}")
                    return response.json()
                else:
                    logger.error(f"Failed to send message: {response.status_code} - {response.text}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error sending message: {e}")
            return None
    
    async def send_text(self, to: str, text: str) -> Optional[Dict]:
        """
        Send text message.
        
        Args:
            to: Recipient phone number
            text: Message text
            
        Returns:
            API response or None on error
        """
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "text",
            "text": {
                "preview_url": False,
                "body": text
            }
        }
        return await self.send_message(payload)
    
    async def send_buttons(
        self,
        to: str,
        body_text: str,
        buttons: List[Dict[str, str]],
        header: Optional[str] = None,
        footer: Optional[str] = None
    ) -> Optional[Dict]:
        """
        Send interactive button message.
        
        Args:
            to: Recipient phone number
            body_text: Main message text
            buttons: List of buttons (max 3), each with 'id' and 'title'
            header: Optional header text
            footer: Optional footer text
            
        Returns:
            API response or None on error
        """
        # WhatsApp allows max 3 buttons
        buttons = buttons[:3]
        
        button_objects = [
            {
                "type": "reply",
                "reply": {
                    "id": btn["id"],
                    "title": btn["title"][:20]  # Max 20 chars
                }
            }
            for btn in buttons
        ]
        
        interactive = {
            "type": "button",
            "body": {"text": body_text},
            "action": {"buttons": button_objects}
        }
        
        if header:
            interactive["header"] = {"type": "text", "text": header}
        if footer:
            interactive["footer"] = {"text": footer}
        
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "interactive",
            "interactive": interactive
        }
        
        return await self.send_message(payload)
    
    async def send_list(
        self,
        to: str,
        body_text: str,
        button_text: str,
        sections: List[Dict[str, Any]],
        header: Optional[str] = None,
        footer: Optional[str] = None
    ) -> Optional[Dict]:
        """
        Send interactive list message.
        
        Args:
            to: Recipient phone number
            body_text: Main message text
            button_text: Text for the list button
            sections: List sections, each with 'title' and 'rows'
            header: Optional header text
            footer: Optional footer text
            
        Returns:
            API response or None on error
        """
        interactive = {
            "type": "list",
            "body": {"text": body_text},
            "action": {
                "button": button_text[:20],  # Max 20 chars
                "sections": sections
            }
        }
        
        if header:
            interactive["header"] = {"type": "text", "text": header}
        if footer:
            interactive["footer"] = {"text": footer}
        
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "interactive",
            "interactive": interactive
        }
        
        return await self.send_message(payload)
    
    async def download_media(self, media_id: str) -> tuple:
        """
        Download media file from WhatsApp in 2 steps:
        1. GET /{media_id} → get temporary URL
        2. GET temp_url → download binary content
        
        Args:
            media_id: WhatsApp media ID
            
        Returns:
            Tuple of (audio_bytes, mime_type) or (None, None) on error
        """
        try:
            base_url = "https://graph.facebook.com/v18.0"
            
            # Step 1: Get the media URL
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.get(
                    f"{base_url}/{media_id}",
                    headers=self.headers,
                )
            
            if response.status_code != 200:
                logger.error(f"Failed to get media URL: {response.status_code} - {response.text}")
                return None, None
            
            media_data = response.json()
            media_url = media_data.get("url")
            mime_type = media_data.get("mime_type", "audio/ogg")
            
            if not media_url:
                logger.error("No URL in media response")
                return None, None
            
            logger.info(f"Got media URL for {media_id}, type={mime_type}")
            
            # Step 2: Download the actual file
            async with httpx.AsyncClient(timeout=60) as client:
                response = await client.get(
                    media_url,
                    headers=self.headers,
                )
            
            if response.status_code != 200:
                logger.error(f"Failed to download media: {response.status_code}")
                return None, None
            
            audio_bytes = response.content
            logger.info(f"Downloaded media: {len(audio_bytes)} bytes")
            
            return audio_bytes, mime_type
            
        except Exception as e:
            logger.error(f"Error downloading media: {e}")
            return None, None
    
    async def mark_as_read(self, message_id: str) -> Optional[Dict]:
        """
        Mark message as read.
        
        Args:
            message_id: WhatsApp message ID
            
        Returns:
            API response or None on error
        """
        payload = {
            "messaging_product": "whatsapp",
            "status": "read",
            "message_id": message_id
        }
        return await self.send_message(payload)


# Global client instance
whatsapp_client = WhatsAppClient()
