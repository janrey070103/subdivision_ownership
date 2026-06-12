from datetime import datetime
from app import db


class Property(db.Model):
    """Property model for subdivision lots."""
    __tablename__ = 'properties'
    
    id = db.Column(db.Integer, primary_key=True)
    block_number = db.Column(db.String(20), nullable=False)
    lot_number = db.Column(db.String(20), nullable=False)
    area_sqm = db.Column(db.Numeric(10, 2), nullable=False)  # Square meters
    price = db.Column(db.Numeric(12, 2), nullable=False)
    price_per_sqm = db.Column(db.Numeric(10, 2))
    property_type = db.Column(db.String(50), default='residential')  # residential, commercial, corner lot
    status = db.Column(db.String(20), default='available')  # available, reserved, sold
    description = db.Column(db.Text)
    
    # Location details
    phase = db.Column(db.String(20))  # Subdivision phase
    street = db.Column(db.String(100))
    
    # Current owner reference
    current_owner_id = db.Column(db.Integer, db.ForeignKey('owners.id'), nullable=True)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    ownership_history = db.relationship('OwnershipHistory', backref='property', lazy='dynamic',
                                         order_by='desc(OwnershipHistory.transfer_date)')
    sales_transactions = db.relationship('SalesTransaction', backref='property', lazy='dynamic')
    documents = db.relationship('PropertyDocument', backref='property', lazy='dynamic')
    
    # Unique constraint for block + lot combination
    __table_args__ = (
        db.UniqueConstraint('block_number', 'lot_number', name='unique_block_lot'),
    )
    
    @property
    def block_lot(self):
        """Return block and lot formatted."""
        return f"Block {self.block_number}, Lot {self.lot_number}"
    
    def get_status_color(self):
        """Return status color class for UI."""
        colors = {
            'available': 'success',    # Green
            'reserved': 'warning',     # Yellow/Orange
            'sold': 'secondary'        # Gray
        }
        return colors.get(self.status, 'secondary')
    
    def __repr__(self):
        return f'<Property Block {self.block_number} Lot {self.lot_number}>'


class OwnershipHistory(db.Model):
    """Track ownership transfers - Stack structure for history."""
    __tablename__ = 'ownership_history'
    
    id = db.Column(db.Integer, primary_key=True)
    property_id = db.Column(db.Integer, db.ForeignKey('properties.id'), nullable=False)
    owner_id = db.Column(db.Integer, db.ForeignKey('owners.id'), nullable=False)
    transfer_type = db.Column(db.String(30), nullable=False)  # initial, sale, transfer, inheritance
    transfer_date = db.Column(db.DateTime, default=datetime.utcnow)
    remarks = db.Column(db.Text)
    document_reference = db.Column(db.String(100))
    recorded_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship for owner
    owner = db.relationship('Owner', backref='ownership_records')
    recorder = db.relationship('User', backref='recorded_transfers')
    
    def __repr__(self):
        return f'<OwnershipHistory Property:{self.property_id} Owner:{self.owner_id}>'


class PropertyDocument(db.Model):
    """Documents attached to properties."""
    __tablename__ = 'property_documents'
    
    id = db.Column(db.Integer, primary_key=True)
    property_id = db.Column(db.Integer, db.ForeignKey('properties.id'), nullable=False)
    document_type = db.Column(db.String(50), nullable=False)  # title, tax_dec, contract, receipt
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255))
    file_path = db.Column(db.String(500), nullable=False)
    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    description = db.Column(db.Text)
    
    uploader = db.relationship('User', backref='uploaded_documents')
    
    def __repr__(self):
        return f'<PropertyDocument {self.document_type}:{self.filename}>'
