from datetime import datetime
from app import db


class ActivityLog(db.Model):
    """Audit trail for all system activities."""
    __tablename__ = 'activity_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    
    # Relationship
    user = db.relationship('User', backref='activity_logs')
    
    # Activity Details
    action = db.Column(db.String(50), nullable=False)  # create, update, delete, login, etc.
    module = db.Column(db.String(50), nullable=False)  # property, sales, request, user, etc.
    entity_type = db.Column(db.String(50))  # Property, SalesTransaction, etc.
    entity_id = db.Column(db.Integer)
    
    # Change tracking
    description = db.Column(db.Text, nullable=False)
    old_values = db.Column(db.JSON)  # Store previous values
    new_values = db.Column(db.JSON)  # Store new values
    
    # Request details
    ip_address = db.Column(db.String(50))
    user_agent = db.Column(db.String(500))
    
    # Timestamp
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    @staticmethod
    def log(user_id, action, module, description, entity_type=None, entity_id=None,
            old_values=None, new_values=None, ip_address=None, user_agent=None):
        """Create a new activity log entry."""
        log_entry = ActivityLog(
            user_id=user_id,
            action=action,
            module=module,
            description=description,
            entity_type=entity_type,
            entity_id=entity_id,
            old_values=old_values,
            new_values=new_values,
            ip_address=ip_address,
            user_agent=user_agent
        )
        db.session.add(log_entry)
        db.session.commit()
        return log_entry
    
    def get_action_color(self):
        """Return action color for UI."""
        colors = {
            'create': 'success',
            'update': 'primary',
            'delete': 'danger',
            'login': 'info',
            'logout': 'secondary',
            'view': 'light',
            'export': 'warning'
        }
        return colors.get(self.action, 'secondary')
    
    def get_action_icon(self):
        """Return action icon class."""
        icons = {
            'create': 'bi-plus-circle',
            'update': 'bi-pencil',
            'delete': 'bi-trash',
            'login': 'bi-box-arrow-in-right',
            'logout': 'bi-box-arrow-left',
            'view': 'bi-eye',
            'export': 'bi-download'
        }
        return icons.get(self.action, 'bi-activity')
    
    def __repr__(self):
        return f'<ActivityLog {self.action} {self.module}>'
