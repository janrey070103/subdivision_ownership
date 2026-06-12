"""
Database initialization script for Subdivision Management System.
Creates tables and seeds with sample data.
"""

from app import create_app, db
from app.models import User, Property, Owner, SalesTransaction, Payment, ResidentRequest, ActivityLog, OwnershipHistory

def init_database():
    """Initialize database tables and create admin user."""
    app = create_app()
    
    with app.app_context():
        # Create all tables
        db.create_all()
        print("✓ Database tables created successfully!")
        
        # Check if admin exists
        admin = User.query.filter_by(email='admin@subdivision.com').first()
        if not admin:
            admin = User(
                email='admin@subdivision.com',
                username='admin',
                first_name='System',
                last_name='Administrator',
                role='admin',
                is_verified=True,
                is_active=True
            )
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
            print("✓ Admin user created (admin@subdivision.com / admin123)")
        else:
            print("→ Admin user already exists")
        
        # Create staff user if not exists
        staff = User.query.filter_by(email='staff@subdivision.com').first()
        if not staff:
            staff = User(
                email='staff@subdivision.com',
                username='staff',
                first_name='Staff',
                last_name='User',
                role='staff',
                is_verified=True,
                is_active=True
            )
            staff.set_password('staff123')
            db.session.add(staff)
            db.session.commit()
            print("✓ Staff user created (staff@subdivision.com / staff123)")
        
        print("\n✓ Database initialization complete!")


def seed_sample_data():
    """Seed database with sample data for testing."""
    app = create_app()
    
    with app.app_context():
        # Check if already seeded
        if Property.query.count() > 0:
            print("→ Sample data already exists. Skipping...")
            return
        
        # Create sample owners
        owners_data = [
            {'first_name': 'Juan', 'last_name': 'Dela Cruz', 'email': 'juan@email.com', 'mobile': '09171234567'},
            {'first_name': 'Maria', 'last_name': 'Santos', 'email': 'maria@email.com', 'mobile': '09179876543'},
            {'first_name': 'Pedro', 'last_name': 'Reyes', 'email': 'pedro@email.com', 'mobile': '09175551234'},
        ]
        
        owners = []
        for data in owners_data:
            owner = Owner(**data)
            db.session.add(owner)
            owners.append(owner)
        db.session.commit()
        print(f"✓ Created {len(owners)} sample owners")
        
        # Create sample properties
        properties_data = []
        for block in range(1, 4):
            for lot in range(1, 6):
                status = 'available'
                current_owner_id = None
                
                if block == 1 and lot <= 2:
                    status = 'sold'
                    current_owner_id = owners[lot - 1].id if lot <= len(owners) else None
                elif block == 2 and lot == 1:
                    status = 'reserved'
                
                prop = Property(
                    block_number=str(block),
                    lot_number=str(lot),
                    area_sqm=100 + (block * 10) + (lot * 5),
                    price=(100 + (block * 10) + (lot * 5)) * 15000,
                    property_type='residential' if block < 3 else 'corner_lot',
                    status=status,
                    phase=f'Phase {block}',
                    street=f'Street {block}',
                    current_owner_id=current_owner_id
                )
                db.session.add(prop)
                properties_data.append(prop)
        
        db.session.commit()
        print(f"✓ Created {len(properties_data)} sample properties")
        
        # Create sample sales transaction
        sold_property = Property.query.filter_by(status='sold').first()
        if sold_property:
            staff = User.query.filter_by(role='staff').first()
            txn = SalesTransaction(
                property_id=sold_property.id,
                buyer_name='Juan Dela Cruz',
                buyer_email='juan@email.com',
                buyer_phone='09171234567',
                selling_price=sold_property.price,
                reservation_fee=10000,
                payment_type='installment',
                status='completed',
                sales_agent_id=staff.id if staff else None
            )
            txn.transaction_number = SalesTransaction.generate_transaction_number()
            db.session.add(txn)
            db.session.commit()
            
            # Add payment
            payment = Payment(
                transaction_id=txn.id,
                amount=sold_property.price,
                payment_type='full',
                payment_method='cash',
                status='completed'
            )
            payment.payment_number = f"{txn.transaction_number}-P001"
            db.session.add(payment)
            db.session.commit()
            print("✓ Created sample sales transaction with payment")
        
        # Create sample requests
        request_data = [
            {'category': 'maintenance', 'subject': 'Repair streetlight', 'description': 'The streetlight near Block 1 Lot 3 is not working.', 'priority': 1},
            {'category': 'billing', 'subject': 'Payment inquiry', 'description': 'I would like to inquire about my remaining balance.', 'priority': 2},
            {'category': 'document_request', 'subject': 'Request copy of title', 'description': 'Please provide a certified copy of my land title.', 'priority': 2},
        ]
        
        for i, data in enumerate(request_data):
            req = ResidentRequest(
                owner_id=owners[i % len(owners)].id,
                status='queued',
                **data
            )
            req.request_number = ResidentRequest.generate_request_number()
            db.session.add(req)
        
        db.session.commit()
        print(f"✓ Created {len(request_data)} sample requests")
        
        print("\n✓ Sample data seeding complete!")


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == 'seed':
        init_database()
        seed_sample_data()
    else:
        init_database()
        print("\nRun with 'seed' argument to also add sample data:")
        print("  python init_db.py seed")
