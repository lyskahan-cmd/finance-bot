"""Telegram handlers for start, onboarding, and main menu navigation."""
from aiogram import Dispatcher
from bot.handlers.menu import create_menu_router
from bot.handlers.onboarding import create_onboarding_router
from bot.handlers.start import create_start_router


def build_dispatcher() -> Dispatcher:
    dispatcher = Dispatcher()
    dispatcher.include_routers(create_start_router(), create_onboarding_router(), create_menu_router())
    return dispatcher
