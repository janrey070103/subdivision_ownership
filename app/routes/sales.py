from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from datetime import datetime
from app import db
from app.models import SalesTransaction, Payment, Property, Owner, ActivityLog
from app.services.decorators import staff_required

sales_bp = Blueprint('sales', __name__)


@sales_bp.route('/')
@login_required
def index():
    """Sales pipeline board view."""
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', '')
    view_mode = request.args.get('view', 'board')  # board or list
    
    query = SalesTransaction.query
    
    if status:
        query = query.filter_by(status=status)
    
    if view_mode == 'list':
        transactions = query.order_by(SalesTransaction.updated_at.desc()).paginate(
            page=page, per_page=10, error_out=False
        )
        return render_template('sales/list.html', transactions=transactions, current_status=status)
    
    # Board view - group by status
    inquiries = SalesTransaction.query.filter_by(status='inquiry').order_by(
        SalesTransaction.inquiry_date.desc()).all()
    reserved = SalesTransaction.query.filter_by(status='reserved').order_by(
        SalesTransaction.reservation_date.desc()).all()
    approved = SalesTransaction.query.filter_by(status='approved').order_by(
        SalesTransaction.approval_date.desc()).all()
    sold = SalesTransaction.query.filter_by(status='sold').order_by(
        SalesTransaction.sold_date.desc()).all()
    completed = SalesTransaction.query.filter_by(status='completed').order_by(
        SalesTransaction.completion_date.desc()).limit(10).all()
    
    return render_template('sales/board.html',
        inquiries=inquiries,
        reserved=reserved,
        approved=approved,
        sold=sold,
        completed=completed
    )


@sales_bp.route('/create', methods=['GET', 'POST'])
@login_required
@staff_required
def create():
    """Create a new sales transaction."""
    available_properties = Property.query.filter_by(status='available').order_by(
        Property.block_number, Property.lot_number).all()
    
    if request.method == 'POST':
        property_id = request.form.get('property_id', type=int)
        buyer_name = request.form.get('buyer_name', '').strip()
        buyer_email = request.form.get('buyer_email', '').strip()
        buyer_phone = request.form.get('buyer_phone', '').strip()
        buyer_address = request.form.get('buyer_address', '').strip()
        selling_price = request.form.get('selling_price', type=float)
        reservation_fee = request.form.get('reservation_fee', 0, type=float)
        payment_type = request.form.get('payment_type', 'cash')
        
        # Validation
        errors = []
        if not property_id:
            errors.append('Please select a property.')
        if not buyer_name:
            errors.append('Buyer name is required.')
        if not selling_price or selling_price <= 0:
            errors.append('Valid selling price is required.')
        
        property = Property.query.get(property_id)
        if not property:
            errors.append('Invalid property selected.')
        elif property.status != 'available':
            errors.append('Property is not available for sale.')
        
        if errors:
            for error in errors:
                flash(error, 'danger')
            return render_template('sales/create.html', properties=available_properties)
        
        # Create transaction
        transaction = SalesTransaction(
            transaction_number=SalesTransaction.generate_transaction_number(),
            property_id=property_id,
            buyer_name=buyer_name,
            buyer_email=buyer_email,
            buyer_phone=buyer_phone,
            buyer_address=buyer_address,
            selling_price=selling_price,
            reservation_fee=reservation_fee,
            payment_type=payment_type,
            status='inquiry',
            sales_agent_id=current_user.id
        )
        
        db.session.add(transaction)
        db.session.commit()
        
        # Log activity
        ActivityLog.log(
            user_id=current_user.id,
            action='create',
            module='sales',
            description=f'Created transaction {transaction.transaction_number} for {property.block_lot}',
            entity_type='SalesTransaction',
            entity_id=transaction.id,
            ip_address=request.remote_addr
        )
        
        flash('Sales transaction created successfully.', 'success')
        return redirect(url_for('sales.view', id=transaction.id))
    
    return render_template('sales/create.html', properties=available_properties)


@sales_bp.route('/<int:id>')
@login_required
def view(id):
    """View transaction details."""
    transaction = SalesTransaction.query.get_or_404(id)
    payments = transaction.payments.all()
    
    return render_template('sales/view.html', transaction=transaction, payments=payments)


@sales_bp.route('/<int:id>/update-status', methods=['POST'])
@login_required
@staff_required
def update_status(id):
    """Update transaction status (workflow progression)."""
    transaction = SalesTransaction.query.get_or_404(id)
    new_status = request.form.get('status')
    notes = request.form.get('notes', '').strip()
    
    valid_transitions = {
        'inquiry': ['reserved', 'cancelled'],
        'reserved': ['approved', 'cancelled'],
        'approved': ['sold', 'cancelled'],
        'sold': ['completed', 'cancelled'],
        'completed': [],
        'cancelled': ['inquiry']  # Allow restart
    }
    
    if new_status not in valid_transitions.get(transaction.status, []):
        flash('Invalid status transition.', 'danger')
        return redirect(url_for('sales.view', id=id))
    
    old_status = transaction.status
    transaction.status = new_status
    transaction.status_notes = notes
    
    # Update dates based on status
    now = datetime.utcnow()
    if new_status == 'reserved':
        transaction.reservation_date = now
        # Update property status
        transaction.property.status = 'reserved'
    elif new_status == 'approved':
        transaction.approval_date = now
        transaction.approved_by = current_user.id
    elif new_status == 'sold':
        transaction.sold_date = now
        transaction.property.status = 'sold'
    elif new_status == 'completed':
        transaction.completion_date = now
    elif new_status == 'cancelled':
        # Restore property if cancelling
        if old_status in ['reserved', 'approved']:
            transaction.property.status = 'available'
    
    db.session.commit()
    
    # Log activity
    ActivityLog.log(
        user_id=current_user.id,
        action='update',
        module='sales',
        description=f'Updated transaction {transaction.transaction_number} status: {old_status} → {new_status}',
        entity_type='SalesTransaction',
        entity_id=transaction.id,
        old_values={'status': old_status},
        new_values={'status': new_status},
        ip_address=request.remote_addr
    )
    
    flash(f'Transaction status updated to {new_status}.', 'success')
    return redirect(url_for('sales.view', id=id))


@sales_bp.route('/<int:id>/add-payment', methods=['GET', 'POST'])
@login_required
@staff_required
def add_payment(id):
    """Add a payment to transaction."""
    transaction = SalesTransaction.query.get_or_404(id)
    
    if request.method == 'POST':
        payment_type = request.form.get('payment_type')
        amount = request.form.get('amount', type=float)
        payment_method = request.form.get('payment_method', 'cash')
        reference_number = request.form.get('reference_number', '').strip()
        remarks = request.form.get('remarks', '').strip()
        
        if not amount or amount <= 0:
            flash('Valid amount is required.', 'danger')
            return render_template('sales/add_payment.html', transaction=transaction)
        
        # Generate payment number
        payment_count = transaction.payments.count() + 1
        payment_number = Payment.generate_payment_number(
            transaction.transaction_number, payment_count
        )
        
        payment = Payment(
            transaction_id=transaction.id,
            payment_number=payment_number,
            payment_type=payment_type,
            amount=amount,
            payment_method=payment_method,
            reference_number=reference_number,
            remarks=remarks,
            status='completed',
            received_by=current_user.id,
            processed_at=datetime.utcnow()
        )
        
        db.session.add(payment)
        db.session.commit()
        
        # Log activity
        ActivityLog.log(
            user_id=current_user.id,
            action='create',
            module='sales',
            description=f'Added payment ₱{amount:,.2f} to {transaction.transaction_number}',
            entity_type='Payment',
            entity_id=payment.id,
            ip_address=request.remote_addr
        )
        
        flash(f'Payment of ₱{amount:,.2f} recorded successfully.', 'success')
        return redirect(url_for('sales.view', id=id))
    
    return render_template('sales/add_payment.html', transaction=transaction)


@sales_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@staff_required
def edit(id):
    """Edit transaction details."""
    transaction = SalesTransaction.query.get_or_404(id)
    
    if transaction.status in ['completed', 'cancelled']:
        flash('Cannot edit completed or cancelled transactions.', 'warning')
        return redirect(url_for('sales.view', id=id))
    
    if request.method == 'POST':
        transaction.buyer_name = request.form.get('buyer_name', '').strip()
        transaction.buyer_email = request.form.get('buyer_email', '').strip()
        transaction.buyer_phone = request.form.get('buyer_phone', '').strip()
        transaction.buyer_address = request.form.get('buyer_address', '').strip()
        transaction.selling_price = request.form.get('selling_price', type=float)
        transaction.reservation_fee = request.form.get('reservation_fee', 0, type=float)
        transaction.payment_type = request.form.get('payment_type', 'cash')
        
        if transaction.payment_type == 'installment':
            transaction.installment_months = request.form.get('installment_months', 0, type=int)
            transaction.downpayment = request.form.get('downpayment', 0, type=float)
            
            # Calculate monthly payment
            balance_after_dp = transaction.selling_price - transaction.downpayment
            if transaction.installment_months > 0:
                transaction.monthly_payment = balance_after_dp / transaction.installment_months
        
        db.session.commit()
        
        # Log activity
        ActivityLog.log(
            user_id=current_user.id,
            action='update',
            module='sales',
            description=f'Updated transaction {transaction.transaction_number}',
            entity_type='SalesTransaction',
            entity_id=transaction.id,
            ip_address=request.remote_addr
        )
        
        flash('Transaction updated successfully.', 'success')
        return redirect(url_for('sales.view', id=id))
    
    return render_template('sales/edit.html', transaction=transaction)
