"""Mock product catalog generator."""

from typing import List
from app.models.product import Product

# Mock product data - Electronics catalog
MOCK_PRODUCTS = [
    # Smartphones
    {
        "sku": "PHONE-IP15-BLK-256",
        "name": "iPhone 15 Pro Max",
        "description": "6.7-inch Super Retina XDR display, A17 Pro chip, ProMotion technology, Titanium design with textured matte glass back, 48MP Main camera",
        "category": "Smartphones",
        "price": 1199.99,
        "stock": 15,
        "image_url": "https://example.com/iphone15.jpg"
    },
    {
        "sku": "PHONE-SAM-S24-BLU-512",
        "name": "Samsung Galaxy S24 Ultra",
        "description": "6.8-inch Dynamic AMOLED 2X display, Snapdragon 8 Gen 3, 200MP camera with AI zoom, S Pen included, 5000mAh battery",
        "category": "Smartphones",
        "price": 1299.99,
        "stock": 12,
        "image_url": "https://example.com/galaxy-s24.jpg"
    },
    {
        "sku": "PHONE-PIX-8-GRY-256",
        "name": "Google Pixel 8 Pro",
        "description": "6.7-inch LTPO OLED display, Google Tensor G3, Magic Eraser, Best Take, Night Sight, Temperature sensor",
        "category": "Smartphones",
        "price": 999.99,
        "stock": 20,
        "image_url": "https://example.com/pixel8.jpg"
    },
    {
        "sku": "PHONE-ONE-12-BLK-256",
        "name": "OnePlus 12",
        "description": "6.82-inch AMOLED display, Snapdragon 8 Gen 3, 50MP Hasselblad camera, 100W fast charging, OxygenOS 14",
        "category": "Smartphones",
        "price": 799.99,
        "stock": 18,
        "image_url": "https://example.com/oneplus12.jpg"
    },
    
    # Laptops
    {
        "sku": "LAPTOP-MBP-M3-16-SLV",
        "name": "MacBook Pro 16\" M3 Max",
        "description": "16-inch Liquid Retina XDR display, Apple M3 Max chip, 36GB unified memory, 1TB SSD, Up to 22 hours battery life",
        "category": "Laptops",
        "price": 3499.99,
        "stock": 8,
        "image_url": "https://example.com/macbook-pro.jpg"
    },
    {
        "sku": "LAPTOP-DELL-XPS15-PLT",
        "name": "Dell XPS 15",
        "description": "15.6-inch 4K OLED InfinityEdge display, Intel Core i9-13900H, NVIDIA RTX 4070, 32GB RAM, 1TB SSD",
        "category": "Laptops",
        "price": 2499.99,
        "stock": 10,
        "image_url": "https://example.com/dell-xps15.jpg"
    },
    {
        "sku": "LAPTOP-LEN-X1-BLK",
        "name": "Lenovo ThinkPad X1 Carbon Gen 11",
        "description": "14-inch 2.8K OLED display, Intel Core i7-1365U, 32GB RAM, 1TB SSD, MIL-STD-810H durability",
        "category": "Laptops",
        "price": 2199.99,
        "stock": 7,
        "image_url": "https://example.com/thinkpad-x1.jpg"
    },
    {
        "sku": "LAPTOP-HP-SPEC-SLV",
        "name": "HP Spectre x360 14",
        "description": "13.5-inch 3K2K OLED touchscreen, Intel Core i7-1355U, 16GB RAM, 1TB SSD, 2-in-1 convertible design",
        "category": "Laptops",
        "price": 1699.99,
        "stock": 12,
        "image_url": "https://example.com/hp-spectre.jpg"
    },
    {
        "sku": "LAPTOP-ASUS-ROG-BLK",
        "name": "ASUS ROG Zephyrus G14",
        "description": "14-inch QHD 165Hz display, AMD Ryzen 9 7940HS, NVIDIA RTX 4060, 32GB RAM, Gaming laptop",
        "category": "Laptops",
        "price": 1899.99,
        "stock": 9,
        "image_url": "https://example.com/asus-rog.jpg"
    },
    
    # Tablets
    {
        "sku": "TABLET-IPAD-PRO-13-SLV",
        "name": "iPad Pro 13-inch M4",
        "description": "13-inch Ultra Retina XDR display, Apple M4 chip, 256GB storage, Apple Pencil Pro compatible, Face ID",
        "category": "Tablets",
        "price": 1299.99,
        "stock": 14,
        "image_url": "https://example.com/ipad-pro.jpg"
    },
    {
        "sku": "TABLET-SAM-TAB-S9-GRY",
        "name": "Samsung Galaxy Tab S9 Ultra",
        "description": "14.6-inch Dynamic AMOLED 2X display, Snapdragon 8 Gen 2, S Pen included, Water resistant IP68",
        "category": "Tablets",
        "price": 1199.99,
        "stock": 11,
        "image_url": "https://example.com/tab-s9.jpg"
    },
    {
        "sku": "TABLET-IPAD-AIR-BLU",
        "name": "iPad Air 11-inch M2",
        "description": "11-inch Liquid Retina display, Apple M2 chip, 128GB storage, Touch ID, All-day battery life",
        "category": "Tablets",
        "price": 599.99,
        "stock": 22,
        "image_url": "https://example.com/ipad-air.jpg"
    },
    
    # Smartwatches
    {
        "sku": "WATCH-AW-ULTRA-TIT",
        "name": "Apple Watch Ultra 2",
        "description": "49mm titanium case, Always-On Retina display, Dual-frequency GPS, Action button, Up to 36 hours battery",
        "category": "Smartwatches",
        "price": 799.99,
        "stock": 16,
        "image_url": "https://example.com/apple-watch-ultra.jpg"
    },
    {
        "sku": "WATCH-SAM-6-BLK",
        "name": "Samsung Galaxy Watch 6 Classic",
        "description": "47mm stainless steel, Super AMOLED display, Rotating bezel, Sleep tracking, Body composition",
        "category": "Smartwatches",
        "price": 429.99,
        "stock": 19,
        "image_url": "https://example.com/galaxy-watch.jpg"
    },
    {
        "sku": "WATCH-FITBIT-SENSE-GLD",
        "name": "Fitbit Sense 2",
        "description": "Advanced health smartwatch, Stress management, ECG app, Skin temperature, 6+ day battery life",
        "category": "Smartwatches",
        "price": 299.99,
        "stock": 25,
        "image_url": "https://example.com/fitbit-sense.jpg"
    },
    {
        "sku": "WATCH-GARMIN-FENIX-BLK",
        "name": "Garmin Fenix 7X Solar",
        "description": "51mm multisport GPS watch, Solar charging, Topographic maps, 28-day battery, Military-grade durability",
        "category": "Smartwatches",
        "price": 899.99,
        "stock": 8,
        "image_url": "https://example.com/garmin-fenix.jpg"
    },
    
    # Accessories
    {
        "sku": "ACC-AIRPODS-PRO-WHT",
        "name": "AirPods Pro (2nd Gen)",
        "description": "Active Noise Cancellation, Adaptive Audio, Personalized Spatial Audio, MagSafe charging case, USB-C",
        "category": "Accessories",
        "price": 249.99,
        "stock": 35,
        "image_url": "https://example.com/airpods-pro.jpg"
    },
    {
        "sku": "ACC-SONY-XM5-BLK",
        "name": "Sony WH-1000XM5",
        "description": "Industry-leading noise canceling headphones, 30-hour battery, Hi-Res Audio, Multipoint connection",
        "category": "Accessories",
        "price": 399.99,
        "stock": 28,
        "image_url": "https://example.com/sony-xm5.jpg"
    },
    {
        "sku": "ACC-ANKER-GAN-BLK",
        "name": "Anker 747 GaN Charger 150W",
        "description": "4-port fast charger, GaN technology, Charges laptops, tablets, and phones simultaneously, Compact design",
        "category": "Accessories",
        "price": 109.99,
        "stock": 42,
        "image_url": "https://example.com/anker-charger.jpg"
    },
    {
        "sku": "ACC-SANDISK-1TB",
        "name": "SanDisk Extreme Portable SSD 1TB",
        "description": "Up to 1050MB/s read speeds, IP55 water and dust resistant, USB-C, Hardware encryption",
        "category": "Accessories",
        "price": 139.99,
        "stock": 38,
        "image_url": "https://example.com/sandisk-ssd.jpg"
    },
    {
        "sku": "ACC-LOGITECH-MX-GRY",
        "name": "Logitech MX Master 3S",
        "description": "Wireless performance mouse, 8K DPI sensor, Quiet clicks, Multi-device, Ergonomic design",
        "category": "Accessories",
        "price": 99.99,
        "stock": 31,
        "image_url": "https://example.com/mx-master.jpg"
    },
    {
        "sku": "ACC-BELKIN-3IN1-WHT",
        "name": "Belkin 3-in-1 Wireless Charger",
        "description": "Charge iPhone, Apple Watch, and AirPods simultaneously, MagSafe compatible, 15W fast charging",
        "category": "Accessories",
        "price": 149.99,
        "stock": 27,
        "image_url": "https://example.com/belkin-charger.jpg"
    },
    
    # Monitors
    {
        "sku": "MONITOR-LG-38-CURVED",
        "name": "LG UltraWide 38\" Curved",
        "description": "38-inch WQHD+ curved display, 144Hz, NVIDIA G-SYNC, HDR 600, USB-C 94W power delivery",
        "category": "Monitors",
        "price": 1499.99,
        "stock": 6,
        "image_url": "https://example.com/lg-ultrawide.jpg"
    },
    {
        "sku": "MONITOR-DELL-U2723DE",
        "name": "Dell UltraSharp 27\" 4K",
        "description": "27-inch 4K IPS display, USB-C hub with 90W power, Height adjustable, ComfortView Plus",
        "category": "Monitors",
        "price": 699.99,
        "stock": 13,
        "image_url": "https://example.com/dell-ultrasharp.jpg"
    },
    {
        "sku": "MONITOR-ASUS-PG279QM",
        "name": "ASUS ROG Swift 27\" Gaming",
        "description": "27-inch QHD, 240Hz, 1ms response, NVIDIA G-SYNC, HDR, Adjustable stand",
        "category": "Monitors",
        "price": 849.99,
        "stock": 9,
        "image_url": "https://example.com/asus-swift.jpg"
    },
    
    # Audio
    {
        "sku": "AUDIO-BOSE-SOUNDBAR",
        "name": "Bose Smart Soundbar 900",
        "description": "Dolby Atmos soundbar, Voice assistants, Wi-Fi and Bluetooth connectivity, Premium glass top",
        "category": "Audio",
        "price": 899.99,
        "stock": 11,
        "image_url": "https://example.com/bose-soundbar.jpg"
    },
    {
        "sku": "AUDIO-SONOS-ARC-BLK",
        "name": "Sonos Arc",
        "description": "Premium smart soundbar, Dolby Atmos, 11 speakers, Trueplay tuning, Compatible with Sonos ecosystem",
        "category": "Audio",
        "price": 899.99,
        "stock": 14,
        "image_url": "https://example.com/sonos-arc.jpg"
    },
]


def get_mock_products() -> List[dict]:
    """
    Get list of mock product data.
    
    Returns:
        List of product dictionaries
    """
    return MOCK_PRODUCTS.copy()


def get_products_by_category(category: str) -> List[dict]:
    """
    Get mock products filtered by category.
    
    Args:
        category: Category name
        
    Returns:
        List of products in category
    """
    return [p for p in MOCK_PRODUCTS if p["category"] == category]


def get_all_categories() -> List[str]:
    """
    Get all unique categories.
    
    Returns:
        List of category names
    """
    return list(set(p["category"] for p in MOCK_PRODUCTS))
