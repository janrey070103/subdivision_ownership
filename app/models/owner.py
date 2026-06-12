from datetime import datetime
from app import db


class Owner(db.Model):
    """Property owner model."""
    __tablename__ = 'owners'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # Link to user account if exists
    
    # Personal Information
    first_name = db.Column(db.String(50), nullable=False)
    middle_name = db.Column(db.String(50))
    last_name = db.Column(db.String(50), nullable=False)
    suffix = db.Column(db.String(10))  # Jr., Sr., III, etc.
    
    # Contact Information
    email = db.Column(db.String(120), index=True)
    phone = db.Column(db.String(20))
    mobile = db.Column(db.String(20))
    
    # Address
    address_line1 = db.Column(db.String(200))
    address_line2 = db.Column(db.String(200))
    city = db.Column(db.String(100))
    province = db.Column(db.String(100))
    postal_code = db.Column(db.String(20))
    
    # Identification
    id_type = db.Column(db.String(50))  # passport, drivers_license, national_id
    id_number = db.Column(db.String(50))
    tin = db.Column(db.String(20))  # Tax Identification Number
    
    # Status
    is_active = db.Column(db.Boolean, default=True)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    properties = db.relationship('Property', backref='current_owner', lazy='dynamic',
                                  foreign_keys='Property.current_owner_id')
    requests = db.relationship('ResidentRequest', backref='owner', lazy='dynamic')
    
    @property
    def full_name(self):
        """Return full name with optional middle name and suffix."""
        parts = [self.first_name]
        if self.middle_name:
            parts.append(self.middle_name)
        parts.append(self.last_name)
        if self.suffix:
            parts.append(self.suffix)
        return ' '.join(parts)
    
    @property
    def full_address(self):
        """Return complete address."""
        parts = []
        if self.address_line1:
            parts.append(self.address_line1)
        if self.address_line2:
            parts.append(self.address_line2)
        if self.city:
            city_part = self.city
            if self.province:
                city_part += f", {self.province}"
            if self.postal_code:
                city_part += f" {self.postal_code}"
            parts.append(city_part)
        return ', '.join(parts)
    
    def property_count(self):
        """Return number of properties owned."""
        return self.properties.count()
    
    def __repr__(self):
        return f'<Owner {self.full_name}>'
