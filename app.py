import asyncio
import logging
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, ReplyKeyboardRemove
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InputMediaPhoto

from config import get_settings
from db import (
    init_db,
    add_user,
    get_user,
    add_listing,
    get_listings,
    get_user_phone,
    get_listing,
    get_listing_photos,
    get_credits,
    add_credits,
    spend_credit,
    set_listing_status,
    add_listing_payment,
    get_listing_payment,
    set_listing_payment_status,
)
from keyboards import (
    main_menu,
    category_menu,
    sell_photos_menu,
    phone_request_menu,
    contact_reveal_menu,
    admin_review_menu,
)
from labels import (
    BTN_BUY,
    BTN_SELL,
    BTN_HOME,
    BTN_CAR,
    BTN_JOB_SEEK,
    BTN_JOB_OFFER,
    BTN_BACK,
    BTN_DONE,
    BTN_CANCEL,
    BTN_SEND_PHONE,
)
from states import Register, SellFlow

logging.basicConfig(level=logging.INFO)

settings = get_settings()
if not settings.bot_token:
    raise SystemExit('BOT_TOKEN env not set')


async def is_subscribed(bot: Bot, user_id: int) -> bool:
    if not settings.channel_username:
        return True
    try:
        member = await bot.get_chat_member(settings.channel_username, user_id)
        return member.status in {'creator', 'administrator', 'member'}
    except Exception:
        return False


def subscribe_keyboard():
    kb = InlineKeyboardBuilder()
    if settings.channel_username and settings.channel_username.startswith('@'):
        kb.button(text='📢 Kanalga o‘tish', url=f"https://t.me/{settings.channel_username.lstrip('@')}")
    kb.button(text='✅ Obuna bo‘ldim', callback_data='check_sub')
    kb.adjust(1)
    return kb.as_markup()


async def ensure_registered(message: Message, state: FSMContext) -> bool:
    user = get_user(message.from_user.id)
    if user:
        return True
    await message.answer(
        'Ro‘yxatdan o‘tish uchun telefon raqamingizni yuboring:',
        reply_markup=phone_request_menu(),
    )
    await state.set_state(Register.waiting_phone)
    return False


async def send_welcome(message: Message, bot: Bot):
    if settings.sticker_file_id:
        try:
            await bot.send_sticker(message.chat.id, settings.sticker_file_id)
        except Exception:
            pass
    await message.answer(
        '👋 Assalomu alaykum! Makler xizmatiga xush kelibsiz.\n'
        '👇 Quyidan xizmat turini tanlang:',
        reply_markup=main_menu(),
    )


def payment_help_text() -> str:
    admin_line = f"\nTo‘lov uchun: {settings.admin_contact}" if settings.admin_contact else ''
    return f"To‘lov bo‘yicha murojaat qiling.{admin_line}"


def category_to_code(text: str) -> str | None:
    if text == BTN_HOME:
        return 'uy'
    if text == BTN_CAR:
        return 'moshina'
    if text == BTN_JOB_SEEK:
        return 'ish_qidiryapman'
    if text == BTN_JOB_OFFER:
        return 'ishchi_kerak'
    return None


def category_title(code: str) -> str:
    return {
        'uy': '🏠 Uy',
        'moshina': '🚗 Moshina',
        'ish_qidiryapman': '👤 Ish qidiryapman',
        'ishchi_kerak': '🧑‍💼 Ishchi kerak',
    }.get(code, code)


TEMPLATES: dict[str, list[tuple[str, str]]] = {
    'uy': [
        ('title', 'Sarlavha (masalan: 2 xonali kvartira)'),
        ('price', 'Narx (so‘m)'),
        ('location', 'Joylashuv (shahar/tuman/mahalla)'),
        ('rooms', 'Xonalar soni'),
        ('area', 'Maydon (kv.m)'),
        ('floor', 'Qavat (masalan: 3/9)'),
        ('condition', 'Holati (ta’mirlangan/ta’mir talab)'),
        ('details', 'Qo‘shimcha ma’lumot'),
    ],
    'moshina': [
        ('title', 'Sarlavha (masalan: Gentra 2015, mexanika)'),
        ('price', 'Narx (so‘m)'),
        ('location', 'Joylashuv (shahar)'),
        ('model', 'Modeli (masalan: Gentra)'),
        ('year', 'Yili'),
        ('engine', 'Dvigitel (masalan: 1.5)'),
        ('transmission', 'Uzatma (mexanika/avtomat)'),
        ('mileage', 'Probeg (km)'),
    ],
    'ish_qidiryapman': [
        ('name', 'Ism va yosh'),
        ('position', 'Qaysi ish kerak (lavozim)'),
        ('experience', 'Tajriba'),
        ('schedule', 'Ish vaqti / jadval'),
        ('salary', 'Kutilayotgan maosh'),
    ],
    'ishchi_kerak': [
        ('position', 'Qaysi ishchi kerak (lavozim)'),
        ('location', 'Manzil'),
        ('schedule', 'Ish vaqti / jadval'),
        ('salary', 'Taklif qilinadigan maosh'),
        ('requirements', 'Talablar'),
    ],
}


def format_listing_description(category: str, data: dict[str, str]) -> str:
    if category == 'moshina':
        return (
            f"🚗 {data.get('title','').strip()}\n"
            "────────────────────\n"
            f"💰 Narx: {data.get('price','').strip()}\n"
            f"📍 Joylashuv: {data.get('location','').strip()}\n"
            "\n"
            f"🧾 Model: {data.get('model','').strip()}\n"
            f"📅 Yil: {data.get('year','').strip()}\n"
            f"⚙️ Dvigitel: {data.get('engine','').strip()}\n"
            f"🕹️ Uzatma: {data.get('transmission','').strip()}\n"
            f"🛣️ Probeg: {data.get('mileage','').strip()}\n"
            "\n"
            "🏷️ #Mashina #elon"
        )
    if category == 'uy':
        return (
            f"🏠 {data.get('title','').strip()}\n"
            "────────────────────\n"
            f"💰 Narx: {data.get('price','').strip()}\n"
            f"📍 Joylashuv: {data.get('location','').strip()}\n"
            f"🚪 Xonalar: {data.get('rooms','').strip()}\n"
            f"📐 Maydon: {data.get('area','').strip()} kv.m\n"
            f"🏢 Qavat: {data.get('floor','').strip()}\n"
            f"🛠️ Holati: {data.get('condition','').strip()}\n"
            f"📝 Qo‘shimcha: {data.get('details','').strip()}\n"
            "\n"
            "🏷️ #Uy #elon"
        )
    lines = [f"{category_title(category)}"]
    for key, label in TEMPLATES.get(category, []):
        value = data.get(key, '').strip()
        if value:
            lines.append(f"{label}: {value}")
    return '\n'.join(lines)


def redact_public_description(text: str) -> str:
    filtered = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith(('💰 Narx', 'Narx:', 'Narx ', '💵 Narx')):
            continue
        filtered.append(line)
    # Remove consecutive empty lines
    compact = []
    for line in filtered:
        if line.strip() == '' and (not compact or compact[-1].strip() == ''):
            continue
        compact.append(line)
    return '\n'.join(compact).strip()


def clean_field_input(label: str, text: str) -> str:
    raw = text.strip()
    prefix = label.split('(')[0].strip().rstrip(':')
    for variant in {label.strip(), prefix, prefix + ':'}:
        if raw.lower().startswith(variant.lower()):
            return raw[len(variant):].lstrip(' :-–—')
    return raw


async def start_handler(message: Message, state: FSMContext, bot: Bot):
    if not await is_subscribed(bot, message.from_user.id):
        await message.answer(
            'Botdan foydalanish uchun avval kanalga obuna bo‘ling:',
            reply_markup=subscribe_keyboard(),
        )
        return

    user = get_user(message.from_user.id)
    if not user:
        await message.answer(
            'Ro‘yxatdan o‘tish uchun telefon raqamingizni yuboring:',
            reply_markup=phone_request_menu(),
        )
        await state.set_state(Register.waiting_phone)
        return

    await send_welcome(message, bot)


async def register_phone(message: Message, state: FSMContext, bot: Bot):
    contact = message.contact
    if not contact or contact.user_id != message.from_user.id:
        await message.answer('Iltimos, telefon raqamni tugma orqali yuboring.')
        return
    add_user(message.from_user.id, message.from_user.full_name, contact.phone_number)
    await state.clear()
    await message.answer('Ro‘yxatdan o‘tish yakunlandi!')
    await send_welcome(message, bot)


async def main_menu_handler(message: Message, state: FSMContext):
    if message.text == BTN_BUY:
        await message.answer('🔎 Qaysi turdagi e’lonlarni ko‘rmoqchisiz?', reply_markup=category_menu())
        await state.set_state(SellFlow.waiting_category)
        await state.update_data(mode='buy')
        return

    if message.text == BTN_SELL:
        ok = await ensure_registered(message, state)
        if not ok:
            return
        await message.answer('📦 Nimani sotmoqchisiz?', reply_markup=category_menu())
        await state.set_state(SellFlow.waiting_category)
        await state.update_data(mode='sell')
        return



async def category_handler(message: Message, state: FSMContext, bot: Bot):
    text = message.text
    if text == BTN_BACK:
        await state.clear()
        await message.answer('🏠 Asosiy menyu:', reply_markup=main_menu())
        return

    if text not in {BTN_HOME, BTN_CAR, BTN_JOB_SEEK, BTN_JOB_OFFER}:
        await message.answer('ℹ️ Iltimos, menyudan tanlang.')
        return

    data = await state.get_data()
    mode = data.get('mode')
    category = category_to_code(text)
    if not category:
        await message.answer('Iltimos, menyudan tanlang.')
        return
    await state.update_data(category=category)

    if mode == 'sell':
        if category in {'ish_qidiryapman', 'ishchi_kerak'}:
            await state.set_state(SellFlow.waiting_template_field)
            await state.update_data(template_index=0, template_data={})
            first_prompt = TEMPLATES[category][0][1]
            await message.answer(first_prompt, reply_markup=ReplyKeyboardRemove())
            return
        await message.answer(
            f'🖼️ Rasmlarni yuboring (bir nechta bo‘lishi mumkin). Tayyor bo‘lgach "{BTN_DONE}" bosing.',
            reply_markup=sell_photos_menu(),
        )
        await state.set_state(SellFlow.waiting_photos)
        await state.update_data(photos=[])
        return

    if mode == 'buy':
        listings = get_listings(category)
        if not listings:
            await message.answer('📭 Hozircha e’lonlar yo‘q.', reply_markup=main_menu())
            await state.clear()
            return
        for item in listings:
            listing = item['listing']
            photos = item['photos']
            public_desc = redact_public_description(listing['description'])
            caption = f"{public_desc}\n\n📞 Sotuvchi: Kontakt pullik"
            media = []
            for idx, ph in enumerate(photos):
                if idx == 0:
                    media.append(InputMediaPhoto(media=ph['file_id'], caption=caption))
                else:
                    media.append(InputMediaPhoto(media=ph['file_id']))
            if media:
                await bot.send_media_group(message.chat.id, media)
            else:
                await message.answer(caption)
            await message.answer(
                '☎️ Kontaktni ko‘rish uchun tugmani bosing:',
                reply_markup=contact_reveal_menu(listing['id'], settings.contact_price, settings.admin_contact),
            )
        await message.answer('🏠 Asosiy menyu:', reply_markup=main_menu())
        await state.clear()


async def collect_photos(message: Message, state: FSMContext):
    if message.text == BTN_CANCEL:
        await state.clear()
        await message.answer('❌ Bekor qilindi. Asosiy menyu:', reply_markup=main_menu())
        return

    if message.text == BTN_DONE:
        data = await state.get_data()
        photos = data.get('photos', [])
        if not photos:
            await message.answer('⚠️ Avval rasmlar yuboring.')
            return
        category = data.get('category')
        if category in TEMPLATES:
            await state.set_state(SellFlow.waiting_template_field)
            await state.update_data(template_index=0, template_data={})
            first_prompt = TEMPLATES[category][0][1]
            await message.answer(first_prompt, reply_markup=ReplyKeyboardRemove())
        else:
            await message.answer('✍️ Endi e’lon matnini yozing:', reply_markup=ReplyKeyboardRemove())
            await state.set_state(SellFlow.waiting_description)
        return

    if not message.photo:
        await message.answer(f'📸 Iltimos, rasm yuboring yoki "{BTN_DONE}" bosing.')
        return

    photo = message.photo[-1]
    data = await state.get_data()
    photos = data.get('photos', [])
    photos.append((photo.file_id, photo.file_unique_id))
    await state.update_data(photos=photos)
    await message.answer(f'✅ Rasm qabul qilindi. Yana yuboring yoki "{BTN_DONE}" bosing.')


async def collect_template_field(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    category = data.get('category')
    template_index = data.get('template_index', 0)
    template_data = data.get('template_data', {})
    photos = data.get('photos', [])

    fields = TEMPLATES.get(category, [])
    if not fields:
        await message.answer('Shablon topilmadi. Asosiy menyu:', reply_markup=main_menu())
        await state.clear()
        return

    key, label = fields[template_index]
    template_data[key] = clean_field_input(label, message.text)
    template_index += 1

    if template_index < len(fields):
        await state.update_data(template_index=template_index, template_data=template_data)
        await message.answer(fields[template_index][1])
        return

    description = format_listing_description(category, template_data)
    listing_id = add_listing(message.from_user.id, category, description, photos, status='pending_payment')
    await state.set_state(SellFlow.waiting_payment)
    await state.update_data(payment_listing_id=listing_id)
    post_amount = f"{settings.post_amount:,}".replace(',', ' ')
    await message.answer(
        f'💳 E’loningiz tayyor. To‘lov summasi: {post_amount} so‘m.\n'
        'Endi to‘lov chekini rasm qilib yuboring.',
        reply_markup=ReplyKeyboardRemove(),
    )


async def save_listing_handler(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    category = data.get('category')
    template_data = {'description': message.text}
    if category in TEMPLATES:
        template_data = {'details': message.text}
    description = (
        format_listing_description(category, template_data)
        if category in TEMPLATES
        else message.text
    )
    data = await state.get_data()
    photos = data.get('photos', [])
    listing_id = add_listing(message.from_user.id, category, description, photos, status='pending_payment')
    await state.set_state(SellFlow.waiting_payment)
    await state.update_data(payment_listing_id=listing_id)
    post_amount = f"{settings.post_amount:,}".replace(',', ' ')
    await message.answer(
        f'💳 E’loningiz tayyor. To‘lov summasi: {post_amount} so‘m.\n'
        'Endi to‘lov chekini rasm qilib yuboring.',
        reply_markup=ReplyKeyboardRemove(),
    )


async def check_sub_callback(query, bot: Bot, state: FSMContext):
    if await is_subscribed(bot, query.from_user.id):
        await query.message.edit_text('Obuna tasdiqlandi!')
        user = get_user(query.from_user.id)
        if not user:
            await query.message.answer(
                'Ro‘yxatdan o‘tish uchun telefon raqamingizni yuboring:',
                reply_markup=phone_request_menu(),
            )
            await state.set_state(Register.waiting_phone)
        else:
            await query.message.answer('Asosiy menyu:', reply_markup=main_menu())
    else:
        await query.answer('Obuna topilmadi. Avval kanalga obuna bo‘ling.', show_alert=True)




async def reveal_contact_callback(query, state: FSMContext):
    user = get_user(query.from_user.id)
    if not user:
        await query.message.answer(
            '📝 Kontaktni ko‘rish uchun avval ro‘yxatdan o‘ting:',
            reply_markup=phone_request_menu(),
        )
        await state.set_state(Register.waiting_phone)
        await query.answer()
        return

    data = query.data.split(':', 1)
    if len(data) != 2 or not data[1].isdigit():
        await query.answer('Xato so‘rov.', show_alert=True)
        return
    listing_id = int(data[1])
    listing = get_listing(listing_id)
    if not listing:
        await query.answer('E’lon topilmadi.', show_alert=True)
        return

    if not spend_credit(query.from_user.id, settings.contact_price):
        await query.message.answer(
            f"⛔ Kredit yetarli emas. Balans: {get_credits(query.from_user.id)}\n"
            f"{payment_help_text()}",
            reply_markup=main_menu(),
        )
        await query.answer()
        return

    phone = get_user_phone(listing['seller_tg_id']) or 'Noma’lum'
    await query.message.answer(f"📞 Sotuvchi telefoni: {phone}")
    await query.answer('Kontakt ochildi!')


async def balance_handler(message: Message):
    balance = get_credits(message.from_user.id)
    await message.answer(f"💳 Sizning balansingiz: {balance} kredit", reply_markup=main_menu())


async def add_credits_handler(message: Message):
    if message.from_user.id not in settings.admin_ids:
        return
    parts = message.text.split()
    if len(parts) != 3 or not parts[1].isdigit() or not parts[2].isdigit():
        await message.answer('ℹ️ Foydalanish: /addcredits <tg_id> <kredit>')
        return
    tg_id = int(parts[1])
    amount = int(parts[2])
    new_balance = add_credits(tg_id, amount)
    await message.answer(f"✅ Kredit qo‘shildi. Yangi balans: {new_balance}")


async def payment_proof_handler(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    listing_id = data.get('payment_listing_id')
    if not listing_id:
        await message.answer('Xatolik: e’lon topilmadi.')
        await state.clear()
        return
    if not message.photo:
        await message.answer('Iltimos, to‘lov chekini rasm qilib yuboring.')
        return
    photo = message.photo[-1]
    add_listing_payment(listing_id, message.from_user.id, photo.file_id)
    await state.clear()
    await message.answer('✅ Chek qabul qilindi. Admin tekshiradi.', reply_markup=main_menu())
    await notify_admins_payment(bot, listing_id, photo.file_id)


async def notify_admins(bot: Bot, listing_id: int, description: str, category: str):
    if not settings.admin_ids:
        return
    text = (
        '🆕 Yangi e’lon (tasdiqlash kerak)\n'
        f'Kategoriya: {category_title(category)}\n\n'
        f'{description}'
    )
    for admin_id in settings.admin_ids:
        try:
            await bot.send_message(admin_id, text, reply_markup=admin_review_menu(listing_id))
        except Exception:
            pass


async def notify_admins_payment(bot: Bot, listing_id: int, proof_file_id: str):
    if not settings.admin_ids:
        return
    listing = get_listing(listing_id)
    if not listing:
        return
    text = (
        '💳 To‘lov cheki (tasdiqlash kerak)\n'
        f'Kategoriya: {category_title(listing["category"])}\n\n'
        f'{listing["description"]}'
    )
    for admin_id in settings.admin_ids:
        try:
            await bot.send_photo(admin_id, proof_file_id, caption=text, reply_markup=admin_review_menu(listing_id))
        except Exception:
            pass


async def approve_reject_callback(query, bot: Bot):
    # Immediately answer callback to avoid Telegram "loading" hang
    try:
        await query.answer()
    except Exception:
        pass
    data = query.data.split(':', 1)
    if len(data) != 2 or not data[1].isdigit():
        await query.answer('Xato so‘rov.', show_alert=True)
        return
    action, listing_id_str = data
    listing_id = int(listing_id_str)
    listing = get_listing(listing_id)
    if not listing:
        await query.answer('E’lon topilmadi.', show_alert=True)
        return
    if action == 'approve':
        payment = get_listing_payment(listing_id)
        if payment and payment['status'] == 'pending':
            set_listing_payment_status(listing_id, 'approved')
        set_listing_status(listing_id, 'approved')
        await safe_edit_admin_message(query, '✅ To‘lov tasdiqlandi va e’lon chiqdi.')
        try:
            await bot.send_message(listing['seller_tg_id'], '✅ E’loningiz tasdiqlandi va kanalga chiqdi.')
        except Exception:
            pass
        if settings.channel_username:
            try:
                photos = get_listing_photos(listing_id)
                if photos:
                    media = []
                    for idx, ph in enumerate(photos):
                        if idx == 0:
                            media.append(InputMediaPhoto(media=ph['file_id'], caption=redact_public_description(listing['description'])))
                        else:
                            media.append(InputMediaPhoto(media=ph['file_id']))
                    await bot.send_media_group(settings.channel_username, media)
                else:
                    await bot.send_message(settings.channel_username, redact_public_description(listing['description']))
            except Exception:
                pass
    elif action == 'reject':
        set_listing_payment_status(listing_id, 'rejected')
        set_listing_status(listing_id, 'rejected')
        await safe_edit_admin_message(query, '❌ To‘lov rad etildi.')
        try:
            await bot.send_message(listing['seller_tg_id'], '❌ To‘lov rad etildi. Iltimos, qayta chek yuboring.')
        except Exception:
            pass


async def safe_edit_admin_message(query, text: str):
    try:
        if query.message and query.message.photo:
            await query.message.edit_caption(caption=text)
        elif query.message:
            await query.message.edit_text(text)
    except Exception:
        try:
            await query.message.answer(text)
        except Exception:
            pass


async def main():
    init_db()
    bot = Bot(settings.bot_token)
    dp = Dispatcher()

    dp.message.register(start_handler, CommandStart())
    dp.message.register(balance_handler, Command('balance'))
    dp.message.register(add_credits_handler, Command('addcredits'))
    dp.message.register(register_phone, Register.waiting_phone)
    dp.message.register(main_menu_handler, F.text.in_({BTN_BUY, BTN_SELL}))
    dp.message.register(category_handler, SellFlow.waiting_category)
    dp.message.register(collect_photos, SellFlow.waiting_photos)
    dp.message.register(save_listing_handler, SellFlow.waiting_description)
    dp.message.register(collect_template_field, SellFlow.waiting_template_field)
    dp.message.register(payment_proof_handler, SellFlow.waiting_payment)

    dp.callback_query.register(check_sub_callback, F.data == 'check_sub')
    dp.callback_query.register(reveal_contact_callback, F.data.startswith('reveal:'))
    dp.callback_query.register(approve_reject_callback, F.data.startswith('approve:'))
    dp.callback_query.register(approve_reject_callback, F.data.startswith('reject:'))

    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())
