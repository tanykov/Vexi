import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from datetime import datetime
import re

from config import Config
from database import db, User, Threat, Tender

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Инициализация бота
bot = Bot(token=Config.BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# Состояния для FSM (Finite State Machine)
class TenderStates(StatesGroup):
    waiting_for_title = State()
    waiting_for_description = State()
    waiting_for_reward = State()

class ReportStates(StatesGroup):
    waiting_for_description = State()
    waiting_for_evidence = State()

# ========== ХЭНДЛЕРЫ КОМАНД ==========

@dp.message(Command("start"))
async def cmd_start(message: Message):
    """Обработка команды /start"""
    # Регистрируем пользователя в БД
    with db.session() as session:
        user = session.query(User).filter_by(telegram_id=message.from_user.id).first()
        if not user:
            user = User(
                telegram_id=message.from_user.id,
                username=message.from_user.username,
                first_name=message.from_user.first_name,
                last_name=message.from_user.last_name
            )
            session.add(user)
            session.commit()
    
    welcome_text = f"""
🔐 Добро пожаловать в CrimeMonitorBot, {message.from_user.first_name}!

Я помогаю выявлять и предотвращать киберпреступления в Telegram.

📋 Доступные команды:
/help - Показать справку
/report - Сообщить о подозрительной активности
/tenders - Просмотреть открытые тендеры
/create_tender - Создать новый тендер (задачу)
/my_stats - Моя статистика
/profile - Мой профиль

Вместе мы сделаем интернет безопаснее!
    """
    await message.answer(welcome_text)

@dp.message(Command("help"))
async def cmd_help(message: Message):
    """Подробная справка"""
    help_text = """
🆘 **Как пользоваться ботом:**

1️⃣ **Сообщить об угрозе** (/report)
   - Отправляйте подозрительные сообщения, каналы или пользователей
   - Система проанализирует их и определит категорию угрозы

2️⃣ **Участвовать в тендерах** (/tenders)
   - Просматривайте открытые задачи по расследованию
   - Выполняйте задания и получайте рейтинг

3️⃣ **Создать тендер** (/create_tender)
   - Если вы нашли подозрительную активность, создайте задачу
   - Другие пользователи помогут в расследовании

4️⃣ **Профиль и статистика** (/profile, /my_stats)
   - Отслеживайте свой рейтинг доверия
   - Смотрите историю ваших обращений

🔍 **Что мы ищем:**
• Мошенничество и фишинг
• Незаконный оборот наркотиков
• Экстремистский контент
• Призывы к насилию
• Детскую порнографию

⚠️ Если угроза критическая - немедленно обратитесь в полицию!
    """
    await message.answer(help_text, parse_mode="Markdown")

@dp.message(Command("profile"))
async def cmd_profile(message: Message):
    """Просмотр профиля"""
    with db.session() as session:
        user = session.query(User).filter_by(telegram_id=message.from_user.id).first()
        threats_count = session.query(Threat).filter_by(user_id=user.id).count()
        verified_threats = session.query(Threat).filter_by(
            user_id=user.id, status='verified'
        ).count()
        
        profile_text = f"""
👤 **Профиль пользователя**
━━━━━━━━━━━━━━━━━━━━━
🆔 ID: {user.telegram_id}
📛 Имя: {user.first_name} {user.last_name or ''}
@{user.username or 'нет username'}

📊 **Статистика:**
⭐ Рейтинг доверия: {user.trust_score}/100
📝 Всего обращений: {threats_count}
✅ Подтверждено: {verified_threats}
❌ Ложных срабатываний: {threats_count - verified_threats}

🏅 **Статус:** {'Администратор' if user.is_admin else 'Пользователь'}
🔒 **Блокировка:** {'Да' if user.is_blocked else 'Нет'}
📅 На сайте с: {user.created_at.strftime('%d.%m.%Y')}
        """
        await message.answer(profile_text, parse_mode="Markdown")

@dp.message(Command("my_stats"))
async def cmd_stats(message: Message):
    """Статистика пользователя"""
    with db.session() as session:
        user = session.query(User).filter_by(telegram_id=message.from_user.id).first()
        threats = session.query(Threat).filter_by(user_id=user.id).all()
        
        # Статистика по категориям
        categories = {}
        for threat in threats:
            if threat.category:
                categories[threat.category] = categories.get(threat.category, 0) + 1
        
        # Тендеры
        created_tenders = session.query(Tender).filter_by(created_by=user.id).count()
        assigned_tenders = session.query(Tender).filter_by(assigned_to=user.id).count()
        
        stats_text = f"""
📈 **Ваша статистика**
━━━━━━━━━━━━━━━━━━━━━

🔍 **Обнаруженные угрозы:**
Всего: {len(threats)}
"""
        for cat, count in categories.items():
            stats_text += f"  • {cat}: {count}\n"
        
        stats_text += f"""
📋 **Тендеры:**
Создано: {created_tenders}
Выполнено: {assigned_tenders}

⭐ **Рейтинг:** {user.trust_score}/100

🏆 **Достижения:**
{get_achievements(user.trust_score)}
        """
        await message.answer(stats_text, parse_mode="Markdown")

def get_achievements(score):
    if score >= 80:
        return "🦅 Легенда кибербезопасности"
    elif score >= 60:
        return "🛡️ Опытный детектив"
    elif score >= 40:
        return "🔍 Активный борец"
    elif score >= 20:
        return "🌱 Новичок"
    else:
        return "📝 Только начинаю"

# ========== ОБРАБОТКА УГРОЗ ==========

@dp.message(Command("report"))
async def cmd_report(message: Message, state: FSMContext):
    """Начало процесса сообщения об угрозе"""
    await message.answer(
        "📝 Опишите подробно, что вы обнаружили:\n"
        "(ссылку на сообщение, канал или пользователя, скриншоты прикрепите следующим сообщением)"
    )
    await state.set_state(ReportStates.waiting_for_description)

@dp.message(ReportStates.waiting_for_description)
async def process_report_description(message: Message, state: FSMContext):
    """Получение описания угрозы"""
    await state.update_data(description=message.text)
    await message.answer(
        "📎 Теперь отправьте скриншоты или дополнительные доказательства "
        "(можно отправить несколько файлов).\n"
        "Если доказательств нет, отправьте /skip"
    )
    await state.set_state(ReportStates.waiting_for_evidence)

@dp.message(ReportStates.waiting_for_evidence)
async def process_report_evidence(message: Message, state: FSMContext):
    """Получение доказательств и анализ угрозы"""
    data = await state.get_data()
    description = data.get('description', '')
    
    # Анализируем текст на угрозы
    threat_analysis = analyze_threat(description)
    
    # Сохраняем в БД
    with db.session() as session:
        user = session.query(User).filter_by(telegram_id=message.from_user.id).first()
        
        threat = Threat(
            user_id=user.id,
            message_text=description,
            category=threat_analysis['category'],
            confidence=threat_analysis['confidence']
        )
        session.add(threat)
        session.commit()
        
        # Обновляем рейтинг пользователя
        user.trust_score = min(100, user.trust_score + 2)
        session.commit()
    
    # Отправляем результат
    result_text = f"""
✅ **Ваше сообщение принято!**

🔍 **Результаты анализа:**
Категория: {threat_analysis['category']}
Уверенность: {threat_analysis['confidence']*100:.1f}%

📊 **Статус:** Ожидает проверки модератором
🎁 **Бонус:** +2 к рейтингу доверия

Спасибо за помощь в обеспечении безопасности!
    """
    await message.answer(result_text)
    
    # Уведомляем админов (если угроза критическая)
    if threat_analysis['confidence'] > 0.8:
        await notify_admins(threat, description)
    
    await state.clear()

@dp.message(Command("skip"))
async def skip_evidence(message: Message, state: FSMContext):
    """Пропуск загрузки доказательств"""
    await process_report_evidence(message, state)

def analyze_threat(text: str) -> dict:
    """Анализ текста на наличие угроз"""
    text_lower = text.lower()
    
    for category, keywords in Config.THREAT_KEYWORDS.items():
        for keyword in keywords:
            if keyword in text_lower:
                # Простой алгоритм определения уверенности
                keyword_count = sum(1 for k in keywords if k in text_lower)
                confidence = min(0.95, keyword_count / len(keywords) + 0.3)
                return {
                    'category': category,
                    'confidence': confidence
                }
    
    return {
        'category': 'не определено',
        'confidence': 0.1
    }

async def notify_admins(threat: Threat, description: str):
    """Уведомление администраторов о критической угрозе"""
    for admin_id in Config.ADMIN_IDS:
        try:
            await bot.send_message(
                admin_id,
                f"🚨 **КРИТИЧЕСКАЯ УГРОЗА!**\n\n"
                f"Категория: {threat.category}\n"
                f"Уверенность: {threat.confidence*100:.1f}%\n"
                f"Описание: {description[:200]}...",
                parse_mode="Markdown"
            )
        except:
            pass

# ========== ТЕНДЕРНАЯ СИСТЕМА ==========

@dp.message(Command("tenders"))
async def cmd_tenders(message: Message):
    """Просмотр открытых тендеров"""
    with db.session() as session:
        tenders = session.query(Tender).filter_by(status='open').all()
        
        if not tenders:
            await message.answer("📭 На данный момент нет открытых тендеров.")
            return
        
        for tender in tenders[:5]:  # Показываем первые 5
            tender_text = f"""
📋 **Тендер #{tender.id}**
━━━━━━━━━━━━━━━━━━━━━
📌 **{tender.title}**

📝 {tender.description[:100]}...

🎁 Награда: {tender.reward}
👤 Автор: @{tender.creator.username if tender.creator else 'Unknown'}
📅 Создан: {tender.created_at.strftime('%d.%m.%Y')}

/take_tender_{tender.id} - Взять в работу
            """
            await message.answer(tender_text, parse_mode="Markdown")

@dp.message(Command("create_tender"))
async def cmd_create_tender(message: Message, state: FSMContext):
    """Создание нового тендера"""
    await message.answer(
        "📌 Введите **название** тендера (кратко опишите задачу):"
    )
    await state.set_state(TenderStates.waiting_for_title)

@dp.message(TenderStates.waiting_for_title)
async def process_tender_title(message: Message, state: FSMContext):
    """Получение названия тендера"""
    await state.update_data(title=message.text)
    await message.answer(
        "📝 Теперь подробно опишите **задачу**:\n"
        "(что нужно найти, проверить или расследовать)"
    )
    await state.set_state(TenderStates.waiting_for_description)

@dp.message(TenderStates.waiting_for_description)
async def process_tender_description(message: Message, state: FSMContext):
    """Получение описания тендера"""
    await state.update_data(description=message.text)
    await message.answer(
        "🎁 Укажите **награду** за выполнение:\n"
        "(например: повышение рейтинга, доступ к курсам, приз)"
    )
    await state.set_state(TenderStates.waiting_for_reward)

@dp.message(TenderStates.waiting_for_reward)
async def process_tender_reward(message: Message, state: FSMContext):
    """Создание тендера в БД"""
    data = await state.get_data()
    
    with db.session() as session:
        user = session.query(User).filter_by(telegram_id=message.from_user.id).first()
        
        tender = Tender(
            title=data['title'],
            description=data['description'],
            reward=message.text,
            created_by=user.id,
            status='open'
        )
        session.add(tender)
        session.commit()
        
        # Повышаем рейтинг за создание тендера
        user.trust_score = min(100, user.trust_score + 5)
        session.commit()
    
    await message.answer(
        f"✅ **Тендер успешно создан!**\n\n"
        f"ID тендера: #{tender.id}\n"
        f"Статус: открыт\n\n"
        f"Другие пользователи теперь могут взять его в работу."
    )
    await state.clear()

@dp.message(lambda message: message.text and message.text.startswith('/take_tender_'))
async def take_tender(message: Message):
    """Взять тендер в работу"""
    try:
        tender_id = int(message.text.replace('/take_tender_', ''))
        
        with db.session() as session:
            tender = session.query(Tender).get(tender_id)
            user = session.query(User).filter_by(telegram_id=message.from_user.id).first()
            
            if not tender:
                await message.answer("❌ Тендер не найден.")
                return
            
            if tender.status != 'open':
                await message.answer("❌ Этот тендер уже не доступен.")
                return
            
            tender.assigned_to = user.id
            tender.status = 'in_progress'
            session.commit()
            
            await message.answer(
                f"✅ **Вы взяли тендер #{tender_id} в работу!**\n\n"
                f"📌 {tender.title}\n\n"
                f"Приступайте к расследованию. Когда будете готовы, "
                f"отправьте результаты модератору."
            )
    except:
        await message.answer("❌ Ошибка при взятии тендера.")

# ========== ОБРАБОТКА МЕДИАФАЙЛОВ ==========

@dp.message(lambda message: message.photo or message.video or message.document)
async def handle_media(message: Message):
    """Обработка медиафайлов"""
    file_type = 'фото' if message.photo else 'видео' if message.video else 'документ'
    
    await message.answer(
        f"📎 Получен {file_type}. Анализируем...\n"
        f"В текущей версии прототипа анализ медиафайлов в разработке."
    )

# ========== ЗАПУСК БОТА ==========

async def main():
    logger.info("Запуск CrimeMonitorBot...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())