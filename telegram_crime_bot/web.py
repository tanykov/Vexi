from flask import Flask, render_template, jsonify, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
import json

from config import Config
from database import db, User, Threat, Tender

# Создание Flask приложения
app = Flask(__name__)
app.config['SECRET_KEY'] = Config.SECRET_KEY
app.config['SQLALCHEMY_DATABASE_URI'] = Config.DATABASE_URL
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

# Создание таблиц
with app.app_context():
    db.create_all()

# ========== МАРШРУТЫ ==========

@app.route('/')
def index():
    """Главная страница - дашборд"""
    with app.app_context():
        # Статистика
        total_users = User.query.count()
        total_threats = Threat.query.count()
        pending_threats = Threat.query.filter_by(status='pending').count()
        total_tenders = Tender.query.count()
        
        # Последние угрозы
        recent_threats = Threat.query.order_by(Threat.created_at.desc()).limit(10).all()
        
        # Статистика по дням (последние 7 дней)
        days = []
        threats_by_day = []
        
        for i in range(6, -1, -1):
            day = datetime.now() - timedelta(days=i)
            day_start = datetime(day.year, day.month, day.day)
            day_end = day_start + timedelta(days=1)
            
            count = Threat.query.filter(
                Threat.created_at >= day_start,
                Threat.created_at < day_end
            ).count()
            
            days.append(day.strftime('%d.%m'))
            threats_by_day.append(count)
        
        return render_template(
            'dashboard.html',
            total_users=total_users,
            total_threats=total_threats,
            pending_threats=pending_threats,
            total_tenders=total_tenders,
            recent_threats=recent_threats,
            days=json.dumps(days),
            threats_by_day=json.dumps(threats_by_day)
        )

@app.route('/api/threats')
def api_threats():
    """API для получения списка угроз"""
    threats = Threat.query.order_by(Threat.created_at.desc()).all()
    return jsonify([t.to_dict() for t in threats])

@app.route('/api/threats/<int:threat_id>', methods=['POST'])
def update_threat(threat_id):
    """Обновление статуса угрозы"""
    threat = Threat.query.get(threat_id)
    if not threat:
        return jsonify({'error': 'Threat not found'}), 404
    
    data = request.json
    threat.status = data.get('status', threat.status)
    
    if data.get('reviewed_by'):
        threat.reviewed_by = data['reviewed_by']
        threat.reviewed_at = datetime.utcnow()
    
    db.session.commit()
    return jsonify({'success': True})

@app.route('/api/users')
def api_users():
    """API для получения списка пользователей"""
    users = User.query.all()
    return jsonify([u.to_dict() for u in users])

@app.route('/api/tenders')
def api_tenders():
    """API для получения списка тендеров"""
    tenders = Tender.query.all()
    return jsonify([t.to_dict() for t in tenders])

@app.route('/api/stats')
def api_stats():
    """API для получения статистики"""
    total_users = User.query.count()
    total_threats = Threat.query.count()
    pending_threats = Threat.query.filter_by(status='pending').count()
    verified_threats = Threat.query.filter_by(status='verified').count()
    false_alarms = Threat.query.filter_by(status='false_alarm').count()
    
    # Угрозы по категориям
    categories = {}
    for threat in Threat.query.all():
        if threat.category:
            categories[threat.category] = categories.get(threat.category, 0) + 1
    
    return jsonify({
        'total_users': total_users,
        'total_threats': total_threats,
        'pending_threats': pending_threats,
        'verified_threats': verified_threats,
        'false_alarms': false_alarms,
        'categories': categories
    })

@app.route('/admin/block_user/<int:user_id>', methods=['POST'])
def block_user(user_id):
    """Блокировка пользователя"""
    user = User.query.get(user_id)
    if user:
        user.is_blocked = not user.is_blocked
        db.session.commit()
        return jsonify({'success': True, 'is_blocked': user.is_blocked})
    return jsonify({'error': 'User not found'}), 404

@app.route('/admin/make_admin/<int:user_id>', methods=['POST'])
def make_admin(user_id):
    """Назначение администратора"""
    user = User.query.get(user_id)
    if user:
        user.is_admin = not user.is_admin
        db.session.commit()
        return jsonify({'success': True, 'is_admin': user.is_admin})
    return jsonify({'error': 'User not found'}), 404

if __name__ == '__main__':
    app.run(debug=True, port=5000)