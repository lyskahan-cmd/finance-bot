"""Localized keyboards used by onboarding and the main menu."""
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup
from bot.services.i18n import text

def language_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text=text("ru", "onboarding.language_ru"), callback_data="language:ru"),
        InlineKeyboardButton(text=text("en", "onboarding.language_en"), callback_data="language:en"),
    ]])

def onboarding_keyboard(language: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(keyboard=[[
        KeyboardButton(text=text(language, "onboarding.back")),
        KeyboardButton(text=text(language, "onboarding.cancel")),
    ]], resize_keyboard=True)

def main_menu_keyboard(language: str) -> ReplyKeyboardMarkup:
    keys = ["menu.add_expense", "menu.savings", "menu.previous_month", "menu.comparison", "menu.converter", "menu.settings"]
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text=text(language, key))] for key in keys], resize_keyboard=True)
