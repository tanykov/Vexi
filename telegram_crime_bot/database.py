from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import json

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    telegram_id = db.Column(db.BigInteger, unique=True, nullable=False)
    username = db.Column(db.String(100))
    first_name = db.Column(db.String(100))
    last_name = db.Column(db.String(100))
    is_blocked = db.Column(db.Boolean, default=False)
    is_admin = db.Column(db.Boolean, default=False)
    trust_score = db.Column(db.Float, default=50.0)  # Рейтинг доверия 0-100
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    threats = db.relationship('Threat', backref='user', lazy=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'telegram_id': self.telegram_id,
            'username': self.username,
            'first_name': self.first_name,
            'is_blocked': self.is_blocked,
            'is_admin': self.is_admin,
            'trust_score': self.trust_score,
            'created_at': self.created_at.isoformat()
        }

class Threat(db.Model):
    __tablename__ = 'threats'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    message_text = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50))
    confidence = db.Column(db.Float)  # Уверенность 0-1
    status = db.Column(db.String(20), default='pending')  # pending, verified, false_alarm
    reviewed_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    reviewed_at = db.Column(db.DateTime)
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'username': self.user.username if self.user else None,
            'message': self.message_text,
            'category': self.category,
            'confidence': self.confidence,
            'status': self.status,
            'created_at': self.created_at.isoformat()
        }

class Tender(db.Model):
    __tablename__ = 'tenders'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    reward = db.Column(db.String(100))  # Награда
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    assigned_to = db.Column(db.Integer, db.ForeignKey('users.id'))
    status = db.Column(db.String(20), default='open')  # open, in_progress, completed
    evidence = db.Column(db.Text)  # JSON с доказательствами
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)
    
    creator = db.relationship('User', foreign_keys=[created_by], backref='created_tenders')
    assignee = db.relationship('User', foreign_keys=[assigned_to], backref='assigned_tenders')
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'reward': self.reward,
            'created_by': self.creator.username if self.creator else None,
            'assigned_to': self.assignee.username if self.assignee else None,
            'status': self.status,
            'evidence': json.loads(self.evidence) if self.evidence else [],
            'created_at': self.created_at.isoformat()
        }