import os
from pathlib import Path
from dataclasses import dataclass
from dotenv import load_dotenv

# Force loading .env from project root even if BOT_TOKEN is set empty in the environment
ENV_PATH = Path(__file__).resolve().parent / '.env'
load_dotenv(dotenv_path=ENV_PATH, override=True)

@dataclass
class Settings:
    bot_token: str
    channel_username: str
    sticker_file_id: str | None
    admin_ids: set[int]
    admin_contact: str | None
    contact_price: int
    post_price: int
    post_amount: int


def get_settings() -> Settings:
    token = os.getenv('BOT_TOKEN', '').strip()
    channel = os.getenv('CHANNEL_USERNAME', '').strip()
    if channel and not channel.startswith('@') and not channel.lstrip('-').isdigit():
        channel = '@' + channel
    sticker = os.getenv('STICKER_FILE_ID', '').strip() or None
    admin_ids_raw = os.getenv('ADMIN_IDS', '').strip()
    admin_ids = set()
    if admin_ids_raw:
        for part in admin_ids_raw.split(','):
            part = part.strip()
            if part.isdigit():
                admin_ids.add(int(part))
    admin_contact = os.getenv('ADMIN_CONTACT', '').strip() or None
    contact_price_raw = os.getenv('CONTACT_PRICE', '').strip()
    contact_price = int(contact_price_raw) if contact_price_raw.isdigit() else 1
    post_price_raw = os.getenv('POST_PRICE', '').strip()
    post_price = int(post_price_raw) if post_price_raw.isdigit() else 1
    post_amount_raw = os.getenv('POST_AMOUNT', '').strip()
    post_amount = int(post_amount_raw) if post_amount_raw.isdigit() else 20000
    return Settings(
        bot_token=token,
        channel_username=channel,
        sticker_file_id=sticker,
        admin_ids=admin_ids,
        admin_contact=admin_contact,
        contact_price=contact_price,
        post_price=post_price,
        post_amount=post_amount,
    )
