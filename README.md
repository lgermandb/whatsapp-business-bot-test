# WhatsApp Business Seller Bot 🛍️

A professional conversational WhatsApp bot for selling products from a catalog, with full checkout and payment integration using **WhatsApp Cloud API** (Meta), **FastAPI**, and **Stripe**.

## ✨ Features

- 💬 **Conversational Shopping**: Natural conversation flow for browsing and purchasing
- 📱 **WhatsApp Cloud API**: Direct integration with Meta's official WhatsApp Business API (no third-party services required)
- 🛒 **Shopping Cart**: Add, view, and manage items in cart
- 🔍 **Product Search**: Browse by category or search for specific products
- 💳 **Stripe Integration**: Secure payment processing with checkout sessions
- 📦 **Order Management**: Track orders and payment status
- 🎯 **State Management**: Persistent conversation state across messages
- 🤖 **Intent Recognition**: Pattern-based understanding of user messages

## 🏗️ Architecture

```
whatsapp-seller-bot/
├── app/
│   ├── catalog/           # Product catalog management
│   ├── cart/              # Shopping cart operations
│   ├── conversation/      # Conversation flow and state management
│   ├── models/            # Database models (Product, Order, Session)
│   ├── services/          # Business logic services
│   ├── whatsapp/          # WhatsApp API client
│   └── utils/             # Utilities and logging
├── scripts/               # Database seeding and utilities
├── main.py                # FastAPI application
├── requirements.txt       # Python dependencies
└── .env                   # Environment configuration
```

## 🚀 Quick Start

### Prerequisites

- **Python 3.10+**
- **Meta Developer Account** (for WhatsApp Cloud API)
- **Stripe Account** (for payments - test mode available)
- **ngrok** (for local development webhooks)

### Installation

1. **Clone or navigate to the project directory**:
   ```bash
   cd whatsapp-seller-bot
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables**:
   ```bash
   # Copy example env file
   copy .env.example .env
   
   # Edit .env with your credentials (see Configuration section below)
   ```

4. **Seed the database** with sample products:
   ```bash
   python scripts/seed_products.py
   ```

5. **Run the application**:
   ```bash
   # Development mode with auto-reload
   python main.py
   
   # Or using uvicorn directly
   uvicorn main:app --reload
   ```

The server will start at `http://localhost:8000`

## ⚙️ Configuration

### Required Environment Variables

Edit your `.env` file with the following credentials:

#### WhatsApp Cloud API

Get these from [Meta Developer Console](https://developers.facebook.com/apps/):

```env
VERIFY_TOKEN=your_random_verify_token_here
WHATSAPP_TOKEN=your_whatsapp_access_token
PHONE_NUMBER_ID=your_phone_number_id
BUSINESS_ACCOUNT_ID=your_business_account_id
```

#### Stripe Payment Processing

Get these from [Stripe Dashboard](https://dashboard.stripe.com/apikeys):

```env
STRIPE_SECRET_KEY=sk_test_your_stripe_secret_key
STRIPE_WEBHOOK_SECRET=whsec_your_webhook_secret
```

#### Application Settings

```env
ENVIRONMENT=development
DATABASE_URL=sqlite+aiosqlite:///./data/whatsapp_bot.db
WEBHOOK_URL=https://your-ngrok-url.ngrok.io
```

### Setting Up WhatsApp Cloud API

1. **Create a Meta App**:
   - Go to [Meta for Developers](https://developers.facebook.com/)
   - Click "My Apps" → "Create App"
   - Select "Business" type
   - Add "WhatsApp" product

2. **Get API Credentials**:
   - Navigate to WhatsApp → API Setup
   - Copy your **Phone Number ID** and **Access Token**
   - Generate a random string for **VERIFY_TOKEN** (keep it secret)

3. **Configure Webhook** (after starting your app):
   - Start ngrok: `ngrok http 8000`
   - Copy the HTTPS URL (e.g., `https://abc123.ngrok.io`)
   - In Meta Console → WhatsApp → Configuration:
     - Webhook URL: `https://your-ngrok-url.ngrok.io/webhook`
     - Verify Token: Your `VERIFY_TOKEN` from `.env`
     - Subscribe to: `messages`
   - Click "Verify and Save"

### Setting Up Stripe

1. **Create a Stripe Account** (or use existing):
   - Go to [Stripe Dashboard](https://dashboard.stripe.com/)
   - Use test mode for development

2. **Get API Keys**:
   - Navigate to Developers → API keys
   - Copy your **Secret Key** (starts with `sk_test_`)
   - Add to `.env` as `STRIPE_SECRET_KEY`

3. **Configure Webhook** (optional, for payment confirmations):
   - Navigate to Developers → Webhooks
   - Add endpoint: `https://your-ngrok-url.ngrok.io/stripe-webhook`
   - Select event: `checkout.session.completed`
   - Copy **Signing Secret** to `.env` as `STRIPE_WEBHOOK_SECRET`

## 📱 Testing the Bot

### 1. Start the Server

```bash
python main.py
```

### 2. Expose with ngrok

In a new terminal:

```bash
ngrok http 8000
```

Copy the HTTPS URL and update your `.env` file's `WEBHOOK_URL`.

### 3. Configure WhatsApp Webhook

In Meta Developer Console:
- Set webhook URL to: `https://your-ngrok-url.ngrok.io/webhook`
- Verify with  your `VERIFY_TOKEN`

### 4. Send Test Messages

From your WhatsApp:
1. Send "Hi" to your test number
2. Bot responds with welcome message and buttons
3. Click "Browse Products"
4. Select a category
5. Choose a product
6. Add to cart
7. Proceed to checkout
8. Complete payment

## 🛠️ Development

### Project Structure

- **`main.py`**: FastAPI app with webhook endpoints
- **`app/conversation/`**: Conversation state machine and flow logic
  - `states.py`: Conversation state definitions
  - `state_manager.py`: State transition management
  - `intent_handler.py`: Intent recognition from user messages
  - `flow_handler.py`: Main conversation flow routing
- **`app/services/`**: Business logic layer
  - `product_service.py`: Product catalog operations
  - `session_service.py`: User session management
  - `order_service.py`: Order creation and tracking
  - `payment_service.py`: Stripe integration
- **`app/cart/`**: Shopping cart management
- **`app/catalog/`**: Product catalog and mock data
- **`app/models/`**: SQLAlchemy database models
- **`app/whatsapp/`**: WhatsApp Cloud API client

### Adding New Products

Edit `app/catalog/mock_data.py` or create products programmatically:

```python
from app.models.product import Product

# Add to MOCK_PRODUCTS list
{
    "sku": "PROD-SKU-001",
    "name": "Product Name",
    "description": "Product description",
    "category": "Category Name",
    "price": 99.99,
    "stock": 50,
    "image_url": "https://example.com/image.jpg"
}
```

Then re-run: `python scripts/seed_products.py`

### Database

The bot uses **SQLite** by default (stored in `data/whatsapp_bot.db`).

To use **PostgreSQL** in production:

```env
DATABASE_URL=postgresql+asyncpg://user:pass@localhost/dbname
```

Install additional dependency:
```bash
pip install asyncpg
```

## 📊 Conversation Flow

```
START → GREETING → MAIN_MENU
                       ↓
          ┌────────────┴────────────┐
          ↓                         ↓
    BROWSE_CATEGORIES          VIEW_CART
          ↓                         ↓
    VIEW_PRODUCTS            CHECKOUT_NAME
          ↓                         ↓
   VIEW_PRODUCT_DETAIL       CHECKOUT_CONFIRM
          ↓                         ↓
    ADD_TO_CART              PAYMENT_PENDING
          ↓                         ↓
    VIEW_CART                ORDER_COMPLETE
```

## 🎓 Example Conversation

```
User: Hi
Bot: 👋 Welcome to Our Electronics Store!
     [Browse Products] [View Cart] [Help]

User: [Click "Browse Products"]
Bot: 📂 Choose a category:
     - Smartphones
     - Laptops
     - Tablets
     - Smartwatches
     [View Categories]

User: [Select "Smartphones"]
Bot: 🏷️ Smartphones Products
     1. iPhone 15 Pro Max - $1,199.99
     2. Samsung Galaxy S24 Ultra - $1,299.99
     [View Products]

User: [Select "iPhone 15 Pro Max"]
Bot: *iPhone 15 Pro Max*
     6.7-inch display, A17 Pro chip...
     💰 Price: $1,199.99
     📦 Stock: ✅ In Stock
     [Add to Cart] [Back] [View Cart]

User: [Click "Add to Cart"]
Bot: ✅ Added to cart!
     🛒 Cart: 1 item(s)
     [Continue Shopping] [View Cart] [Checkout]

User: [Click "Checkout"]
Bot: 📝 Checkout
     Please enter your full name:

User: John Doe
Bot: 📦 Order Confirmation
     Name: John Doe
     Total: $1,199.99
     [Confirm & Pay] [Cancel]

User: [Click "Confirm & Pay"]
Bot: ✅ Order Created Successfully!
     Order #1
     💳 Payment Link: https://checkout.stripe.com/...
```

## 🚀 Production Deployment

### Recommended Stack

- **Server**: Cloud platform (AWS, GCP, Heroku, Railway)
- **Database**: PostgreSQL (RDS, Cloud SQL, or managed)
- **Webhook**: Public HTTPS endpoint (required by Meta)
- **Process Manager**: systemd or Docker

### Environment Setup

```env
ENVIRONMENT=production
DATABASE_URL=postgresql+asyncpg://user:pass@host/db
WEBHOOK_URL=https://your-production-domain.com
```

### Security Checklist

- ✅ Use environment variables for secrets
- ✅ Enable HTTPS (required by WhatsApp)
- ✅ Validate webhook signatures
- ✅ Use Stripe test mode until thoroughly tested
- ✅ Implement rate limiting
- ✅ Monitor logs and errors
- ✅ Back up database regularly

## 🐛 Troubleshooting

### Webhook Verification Failed

- Check that `VERIFY_TOKEN` in `.env` matches Meta Console
- Ensure ngrok URL![alt text](image.png) is up-to-date
- Verify server is running on port 8000

### Messages Not Received

- Check webhook subscription in Meta Console (should be "messages")
- Verify ngrok tunnel is active
- Check server logs for errors
- Ensure phone number is not blocked

### Payment Link Not Working

- Verify `STRIPE_SECRET_KEY` is a **test key** (`sk_test_...`)
- Check Stripe Dashboard for errors
- Ensure `WEBHOOK_URL` is set correctly

### Products Not Loading

- Run database seeding: `python scripts/seed_products.py`
- Check database file exists in `data/` directory
- View logs for database errors

## 📄 License

MIT License - Free for commercial and personal use

## 🤝 Support

For issues or questions:
1. Check logs in the console
2. Review Meta WhatsApp documentation
3. Check Stripe documentation for payment issues

## 🎉 Features Roadmap

- [ ] GPT integration for smarter conversations
- [ ] Multi-language support
- [ ] Product images in messages
- [ ] Order history and tracking
- [ ] Admin dashboard
- [ ] Analytics and reporting
- [ ] Inventory management
- [ ] Discount codes and promotions

---

**Built with ❤️ using FastAPI, WhatsApp Cloud API, and Stripe**
