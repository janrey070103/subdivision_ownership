from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user
from app import db
from app.models import Property, SalesTransaction, ResidentRequest, Owner

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    """Landing page - redirect to login or dashboard."""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    return render_template('index.html')


@main_bp.route('/dashboard')
@login_required
def dashboard():
    """Main dashboard with metrics and overview."""
    # Property statistics
    total_properties = Property.query.count()
    available_properties = Property.query.filter_by(status='available').count()
    reserved_properties = Property.query.filter_by(status='reserved').count()
    sold_properties = Property.query.filter_by(status='sold').count()
    
    # Sales statistics
    total_transactions = SalesTransaction.query.count()
    pending_sales = SalesTransaction.query.filter(
        SalesTransaction.status.in_(['inquiry', 'reserved'])
    ).count()
    active_sales = SalesTransaction.query.filter(
        SalesTransaction.status.in_(['approved', 'sold'])
    ).count()
    completed_sales = SalesTransaction.query.filter_by(status='completed').count()
    
    # Request queue statistics
    total_requests = ResidentRequest.query.count()
    queued_requests = ResidentRequest.query.filter_by(status='queued').count()
    in_progress_requests = ResidentRequest.query.filter_by(status='in_progress').count()
    resolved_requests = ResidentRequest.query.filter_by(status='resolved').count()
    urgent_requests = ResidentRequest.query.filter_by(priority=1, status='queued').count()
    
    # Recent activities
    recent_transactions = SalesTransaction.query.order_by(
        SalesTransaction.updated_at.desc()
    ).limit(5).all()
    
    recent_requests = ResidentRequest.query.order_by(
        ResidentRequest.submitted_at.desc()
    ).limit(5).all()
    
    # Total owners
    total_owners = Owner.query.count()
    
    return render_template('dashboard.html',
        # Property stats
        total_properties=total_properties,
        available_properties=available_properties,
        reserved_properties=reserved_properties,
        sold_properties=sold_properties,
        
        # Sales stats
        total_transactions=total_transactions,
        pending_sales=pending_sales,
        active_sales=active_sales,
        completed_sales=completed_sales,
        
        # Request stats
        total_requests=total_requests,
        queued_requests=queued_requests,
        in_progress_requests=in_progress_requests,
        resolved_requests=resolved_requests,
        urgent_requests=urgent_requests,
        
        # Other
        total_owners=total_owners,
        recent_transactions=recent_transactions,
        recent_requests=recent_requests
    )


# ============================================
# PUBLIC ROUTES (No Authentication Required)
# ============================================

@main_bp.route('/listings')
def listings():
    """Public property listings for potential buyers."""
    # Get filter parameters
    property_type = request.args.get('type', '')
    min_price = request.args.get('min_price', type=float)
    max_price = request.args.get('max_price', type=float)
    min_area = request.args.get('min_area', type=float)
    phase = request.args.get('phase', '')
    
    # Base query - only available properties
    query = Property.query.filter_by(status='available')
    
    # Apply filters
    if property_type:
        query = query.filter_by(property_type=property_type)
    if min_price:
        query = query.filter(Property.price >= min_price)
    if max_price:
        query = query.filter(Property.price <= max_price)
    if min_area:
        query = query.filter(Property.area_sqm >= min_area)
    if phase:
        query = query.filter_by(phase=phase)
    
    # Get unique phases for filter dropdown
    phases = db.session.query(Property.phase).distinct().all()
    phases = [p[0] for p in phases if p[0]]
    
    properties = query.order_by(Property.price.asc()).all()
    
    return render_template('public/listings.html',
        properties=properties,
        phases=phases,
        filters={
            'type': property_type,
            'min_price': min_price,
            'max_price': max_price,
            'min_area': min_area,
            'phase': phase
        }
    )


@main_bp.route('/listings/<int:id>')
def listing_detail(id):
    """Public property detail page."""
    property = Property.query.get_or_404(id)
    
    # Get similar properties (same type, available)
    similar = Property.query.filter(
        Property.id != id,
        Property.status == 'available',
        Property.property_type == property.property_type
    ).limit(3).all()
    
    return render_template('public/listing_detail.html',
        property=property,
        similar=similar
    )


@main_bp.route('/inquiry', methods=['POST'])
def submit_inquiry():
    """Submit property inquiry from public listing."""
    from flask import request as req, flash
    
    property_id = req.form.get('property_id')
    name = req.form.get('name')
    email = req.form.get('email')
    phone = req.form.get('phone')
    message = req.form.get('message')
    
    # Create a sales inquiry transaction
    property = Property.query.get_or_404(property_id)
    
    txn = SalesTransaction(
        property_id=property.id,
        buyer_name=name,
        buyer_email=email,
        buyer_phone=phone,
        selling_price=property.price,
        status='inquiry',
        status_notes=message
    )
    txn.transaction_number = SalesTransaction.generate_transaction_number()
    db.session.add(txn)
    db.session.commit()
    
    flash('Thank you for your inquiry! Our team will contact you soon.', 'success')
    return redirect(url_for('main.listing_detail', id=property_id))


# Import request at top level
from flask import request
