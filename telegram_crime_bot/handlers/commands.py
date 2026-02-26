from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command

router = Router()

@router.message(Command("start"))
async def cmd_start(message: Message):
    await message.reply(
        "Бот для мониторинга противоправного контента.\n"
        "Все сообщения анализируются автоматически."
    )

@router.message(Command("stats"))
async def cmd_stats(message: Message):
    # Только для администраторов
    if message.from_user.id == ADMIN_ID:
        # Показать статистику обнаружений
        pass

@router.message(Command("clear_context"))
async def cmd_clear(message: Message):
    # Очистить контекст диалога
    context.clear(message.from_user.id)
    await message.reply("Контекст очищен")