# -*- coding: utf-8 -*-
from aiogram.types import InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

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


def main_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_BUY), KeyboardButton(text=BTN_SELL)],
        ],
        resize_keyboard=True,
    )


def category_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_HOME), KeyboardButton(text=BTN_CAR)],
            [KeyboardButton(text=BTN_JOB_SEEK), KeyboardButton(text=BTN_JOB_OFFER)],
            [KeyboardButton(text=BTN_BACK)],
        ],
        resize_keyboard=True,
    )


def sell_photos_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_DONE)],
            [KeyboardButton(text=BTN_CANCEL)],
        ],
        resize_keyboard=True,
    )


def back_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=BTN_BACK)]],
        resize_keyboard=True,
    )


def phone_request_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=BTN_SEND_PHONE, request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def contact_reveal_menu(listing_id: int, price: int, admin_contact: str | None = None) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text=f'📞 Kontaktni ochish ({price} kredit)', callback_data=f'reveal:{listing_id}')
    if admin_contact:
        contact = admin_contact.strip()
        if contact.startswith('@'):
            url = f"https://t.me/{contact.lstrip('@')}"
        elif contact.startswith('https://t.me/'):
            url = contact
        else:
            url = None
        if url:
            kb.button(text='🧑‍💼 Makler bilan bog‘lanish', url=url)
    kb.adjust(1)
    return kb.as_markup()


def admin_review_menu(listing_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text='✅ Tasdiqlash', callback_data=f'approve:{listing_id}')
    kb.button(text='❌ Rad etish', callback_data=f'reject:{listing_id}')
    kb.adjust(1)
    return kb.as_markup()