import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    BOT_TOKEN = os.getenv('BOT_TOKEN')
    ADMIN_IDS = [int(id) for id in os.getenv('ADMIN_IDS', '').split(',') if id]
    SECRET_KEY = os.getenv('SECRET_KEY', 'default-secret-key')
    DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///crimemonitor.db')
    
    # Категории угроз
    THREAT_CATEGORIES = [
        'насилие',
        'экстремизм',
        'мошенничество',
        'наркотики',
        'детская порнография',
        'терроризм'
    ]
    
    # Ключевые слова для детектирования
    THREAT_KEYWORDS = {
        'насилие': ['убить', 'избить', 'зарезать', 'труп', 'кровь'],
        'экстремизм': ['взорвать', 'теракт', 'смертник', 'джихад'],
        'мошенничество': ['перевод', 'карта', 'крипта', 'инвестиция', 'развод'],
        'наркотики': ['соль', 'скорость', 'закладка', 'меф', 'клад'],
        'терроризм': ['аллах акбар', 'шахид', 'кавказ', 'игил']
    }