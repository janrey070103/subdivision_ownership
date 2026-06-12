from datetime import datetime
from decimal import Decimal
from app import db


class SalesTransaction(db.Model):
    """Sales transaction model with workflow status."""
    __tablename__ = 'sales_transactions'
    
    id = db.Column(db.Integer, primary_key=True)
    transaction_number = db.Column(db.String(50), unique=True, nullable=False)
    property_id = db.Column(db.Integer, db.ForeignKey('properties.id'), nullable=False)
    
    # Buyer Information
    buyer_id = db.Column(db.Integer, db.ForeignKey('owners.id'), nullable=True)
    buyer_name = db.Column(db.String(200), nullable=False)
    buyer_email = db.Column(db.String(120))
    buyer_phone = db.Column(db.String(20))
    buyer_address = db.Column(db.Text)
    
    # Transaction Details
    selling_price = db.Column(db.Numeric(12, 2), nullable=False)
    reservation_fee = db.Column(db.Numeric(12, 2), default=0)
    downpayment = db.Column(db.Numeric(12, 2), default=0)
    
    # Payment Terms
    payment_type = db.Column(db.String(30), default='cash')  # cash, installment, bank_financing
    installment_months = db.Column(db.Integer, default=0)
    monthly_payment = db.Column(db.Numeric(12, 2), default=0)
    
    # Status: inquiry -> reserved -> approved -> sold -> completed
    status = db.Column(db.String(20), default='inquiry')
    status_notes = db.Column(db.Text)
    
    # Dates
    inquiry_date = db.Column(db.DateTime, default=datetime.utcnow)
    reservation_date = db.Column(db.DateTime)
    approval_date = db.Column(db.DateTime)
    sold_date = db.Column(db.DateTime)
    completion_date = db.Column(db.DateTime)
    
    # Staff assignment
    sales_agent_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    approved_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    payments = db.relationship('Payment', backref='transaction', lazy='dynamic',
                               order_by='Payment.payment_date')
    documents = db.relationship('TransactionDocument', backref='transaction', lazy='dynamic')
    sales_agent = db.relationship('User', foreign_keys=[sales_agent_id], backref='handled_sales')
    approver = db.relationship('User', foreign_keys=[approved_by], backref='approved_sales')
    buyer = db.relationship('Owner', backref='purchases')
    
    @property
    def total_paid(self):
        """Calculate total amount paid."""
        return sum(p.amount for p in self.payments.filter_by(status='completed')) or Decimal('0')
    
    @property
    def balance(self):
        """Calculate remaining balance."""
        return self.selling_price - self.total_paid
    
    @property
    def payment_progress(self):
        """Calculate payment progress percentage."""
        if self.selling_price <= 0:
            return 0
        return round((float(self.total_paid) / float(self.selling_price)) * 100, 2)
    
    def get_status_color(self):
        """Return status color for UI."""
        colors = {
            'inquiry': 'secondary',
            'reserved': 'warning',
            'approved': 'success',
            'sold': 'primary',
            'completed': 'success',
            'cancelled': 'danger'
        }
        return colors.get(self.status, 'secondary')
    
    @staticmethod
    def generate_transaction_number():
        """Generate unique transaction number."""
        import random
        import string
        year = datetime.utcnow().strftime('%Y')
        random_part = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        return f"TXN-{year}-{random_part}"
    
    def __repr__(self):
        return f'<SalesTransaction {self.transaction_number}>'


class Payment(db.Model):
    """Payment records for sales transactions."""
    __tablename__ = 'payments'
    
    id = db.Column(db.Integer, primary_key=True)
    transaction_id = db.Column(db.Integer, db.ForeignKey('sales_transactions.id'), nullable=False)
    
    # Payment Details
    payment_number = db.Column(db.String(50), nullable=False)
    payment_type = db.Column(db.String(30), nullable=False)  # reservation, downpayment, monthly, full
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    payment_method = db.Column(db.String(30))  # cash, check, bank_transfer, gcash
    reference_number = db.Column(db.String(100))
    
    # Dates
    payment_date = db.Column(db.DateTime, default=datetime.utcnow)
    due_date = db.Column(db.DateTime)
    
    # Status
    status = db.Column(db.String(20), default='pending')  # pending, completed, failed, refunded
    remarks = db.Column(db.Text)
    
    # Processing
    received_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    processed_at = db.Column(db.DateTime)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    receiver = db.relationship('User', backref='received_payments')
    
    @staticmethod
    def generate_payment_number(transaction_number, sequence):
        """Generate payment number."""
        return f"{transaction_number}-P{sequence:03d}"
    
    def __repr__(self):
        return f'<Payment {self.payment_number} - {self.amount}>'


class TransactionDocument(db.Model):
    """Documents attached to transactions."""
    __tablename__ = 'transaction_documents'
    
    id = db.Column(db.Integer, primary_key=True)
    transaction_id = db.Column(db.Integer, db.ForeignKey('sales_transactions.id'), nullable=False)
    document_type = db.Column(db.String(50), nullable=False)  # contract, receipt, id_copy, proof_of_payment
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255))
    file_path = db.Column(db.String(500), nullable=False)
    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    description = db.Column(db.Text)
    
    uploader = db.relationship('User', backref='uploaded_transaction_docs')
    
    def __repr__(self):
        return f'<TransactionDocument {self.document_type}:{self.filename}>'
