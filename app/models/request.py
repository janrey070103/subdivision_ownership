from datetime import datetime
from app import db


class ResidentRequest(db.Model):
    """Resident service request queue - FIFO with priority support."""
    __tablename__ = 'resident_requests'
    
    id = db.Column(db.Integer, primary_key=True)
    request_number = db.Column(db.String(50), unique=True, nullable=False)
    owner_id = db.Column(db.Integer, db.ForeignKey('owners.id'), nullable=False)
    
    # Request Details
    category = db.Column(db.String(50), nullable=False)
    # Categories: maintenance, billing, document_request, complaint, inquiry, other
    subject = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    
    # Priority: 1 (urgent/high), 2 (normal), 3 (low)
    priority = db.Column(db.Integer, default=2)
    
    # Status: queued -> in_progress -> resolved / cancelled
    status = db.Column(db.String(20), default='queued')
    
    # Queue position tracking
    queue_position = db.Column(db.Integer)
    
    # Processing
    assigned_to = db.Column(db.Integer, db.ForeignKey('users.id'))
    response_notes = db.Column(db.Text)
    resolution_notes = db.Column(db.Text)
    
    # Timestamps
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    assigned_at = db.Column(db.DateTime)
    resolved_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    assignee = db.relationship('User', backref='assigned_requests')
    
    @staticmethod
    def generate_request_number():
        """Generate unique request number."""
        import random
        import string
        date_part = datetime.utcnow().strftime('%Y%m%d')
        random_part = ''.join(random.choices(string.digits, k=4))
        return f"REQ-{date_part}-{random_part}"
    
    def get_priority_label(self):
        """Return priority label."""
        labels = {1: 'High', 2: 'Normal', 3: 'Low'}
        return labels.get(self.priority, 'Normal')
    
    def get_priority_color(self):
        """Return priority color for UI."""
        colors = {1: 'danger', 2: 'primary', 3: 'secondary'}
        return colors.get(self.priority, 'primary')
    
    def get_status_color(self):
        """Return status color for UI."""
        colors = {
            'queued': 'warning',
            'in_progress': 'primary',
            'resolved': 'success',
            'cancelled': 'secondary'
        }
        return colors.get(self.status, 'secondary')
    
    def get_category_label(self):
        """Return formatted category label."""
        labels = {
            'maintenance': 'Maintenance',
            'billing': 'Billing Inquiry',
            'document_request': 'Document Request',
            'complaint': 'Complaint',
            'inquiry': 'General Inquiry',
            'other': 'Other'
        }
        return labels.get(self.category, self.category.title())
    
    def __repr__(self):
        return f'<ResidentRequest {self.request_number}>'
