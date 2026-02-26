from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command

from ml_models.threat_detector import ThreatDetector
from utils.alerts import send_alert
from context_manager import ContextManager

router = Router()
detector = ThreatDetector()
context = ContextManager()

@router.message(F.text)
async def handle_text(message: Message):
    user_id = message.from_user.id
    text = message.text
    
    # Сохраняем в контекст для анализа последовательности
    context.add_message(user_id, text)
    
    # Анализируем сообщение на угрозы
    threat_result = await detector.analyze_message(text)
    
    if threat_result.get("is_threat"):
        # Отправляем оповещение администраторам
        await send_alert(
            user_id=user_id,
            username=message.from_user.username,
            text=text,
            threat_info=threat_result
        )
        
        # Можно также заблокировать пользователя или пометить сообщение
        await message.reply(
            "⚠️ Ваше сообщение содержит подозрительный контент "
            "и будет передано на проверку модераторам."
        )
    else:
        # Обычный ответ (если бот выполняет и другие функции)
        # await message.reply(generate_response(text))
        pass

@router.message(F.photo)
async def handle_photo(message: Message):
    # Обработка изображений
    photo = message.photo[-1]  # Берем самое большое изображение
    # Скачиваем и анализируем..