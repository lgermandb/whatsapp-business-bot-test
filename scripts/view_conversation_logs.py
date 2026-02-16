"""View conversation logs from the database.

Usage:
    python scripts/view_conversation_logs.py                  # Last 20 messages (all users)
    python scripts/view_conversation_logs.py 5215512345678    # Filter by phone number
    python scripts/view_conversation_logs.py --all            # Show all messages
"""

import sys
import sqlite3
from datetime import datetime

DB_PATH = "data/whatsapp_bot.db"


def view_logs(phone_filter=None, limit=20):
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Check if table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='conversation_messages'")
        if not cursor.fetchone():
            print("⚠️  Table 'conversation_messages' not found.")
            print("   Start the server first (python main.py) to create it.")
            return
        
        # Build query
        if phone_filter:
            cursor.execute(
                "SELECT * FROM conversation_messages WHERE phone_number = ? ORDER BY created_at DESC LIMIT ?",
                (phone_filter, limit)
            )
        else:
            cursor.execute(
                "SELECT * FROM conversation_messages ORDER BY created_at DESC LIMIT ?",
                (limit,)
            )
        
        rows = list(reversed(cursor.fetchall()))  # Chronological order
        
        if not rows:
            print("📭 No conversation logs found.")
            return
        
        print(f"\n{'='*70}")
        print(f"  📋 Conversation Logs ({len(rows)} messages)")
        print(f"{'='*70}\n")
        
        current_phone = None
        for row in rows:
            phone = row["phone_number"]
            role = row["role"]
            created = row["created_at"] or ""
            
            # Print phone header when it changes
            if phone != current_phone:
                current_phone = phone
                print(f"  📱 {phone}")
                print(f"  {'─'*60}")
            
            # Format the message
            if role == "user":
                input_type = row["input_type"] or "text"
                text = row["original_text"] or ""
                icon = "🎙️" if input_type == "audio" else "💬"
                
                print(f"  {icon} [{created[:19]}] USER ({input_type}):")
                print(f"     {text[:200]}")
                
                # Show STT info for audio
                if input_type == "audio" and row["stt_provider"]:
                    print(f"     🔊 STT: {row['stt_provider']} | "
                          f"confidence={row['stt_confidence']:.2f} | "
                          f"lang={row['stt_language']} | "
                          f"duration={row['audio_duration']:.1f}s")
            
            elif role == "assistant":
                response = row["response_text"] or ""
                action = row["ai_action"] or "none"
                
                print(f"  🤖 [{created[:19]}] BOT (action={action}):")
                # Truncate long responses for readability
                for line in response[:300].split("\n"):
                    print(f"     {line}")
                if len(response) > 300:
                    print(f"     ... ({len(response)} chars total)")
            
            print()
        
        # Summary stats
        cursor.execute("SELECT COUNT(*) FROM conversation_messages")
        total = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(DISTINCT phone_number) FROM conversation_messages")
        users = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM conversation_messages WHERE input_type = 'audio'")
        audio = cursor.fetchone()[0]
        
        print(f"{'─'*70}")
        print(f"  📊 Total: {total} messages | {users} users | {audio} voice notes")
        print(f"{'─'*70}\n")
        
        conn.close()
        
    except sqlite3.OperationalError as e:
        print(f"❌ Database error: {e}")
        print(f"   Make sure {DB_PATH} exists (start the server first).")


if __name__ == "__main__":
    phone = None
    limit = 20
    
    if len(sys.argv) > 1:
        arg = sys.argv[1]
        if arg == "--all":
            limit = 9999
        else:
            phone = arg
            limit = 50
    
    view_logs(phone_filter=phone, limit=limit)
