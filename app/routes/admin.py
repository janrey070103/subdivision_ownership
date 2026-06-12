from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from werkzeug.security import generate_password_hash
from app import db
from app.models import User, Owner, ActivityLog, Property, SalesTransaction, ResidentRequest, Payment
from app.services.decorators import admin_required, staff_required

admin_bp = Blueprint('admin', __name__)


@admin_bp.route('/')
@login_required
@admin_required
def index():
    """Admin dashboard."""
    # System statistics
    total_users = User.query.count()
    active_users = User.query.filter_by(is_active=True).count()
    total_owners = Owner.query.count()
    
    # Recent logs
    recent_logs = ActivityLog.query.order_by(
        ActivityLog.created_at.desc()
    ).limit(20).all()
    
    return render_template('admin/index.html',
        total_users=total_users,
        active_users=active_users,
        total_owners=total_owners,
        recent_logs=recent_logs
    )


# ==================== USER MANAGEMENT ====================

@admin_bp.route('/users')
@login_required
@admin_required
def users():
    """User management list."""
    page = request.args.get('page', 1, type=int)
    role = request.args.get('role', '')
    status = request.args.get('status', '')
    
    query = User.query
    
    if role:
        query = query.filter_by(role=role)
    if status == 'active':
        query = query.filter_by(is_active=True)
    elif status == 'inactive':
        query = query.filter_by(is_active=False)
    
    users = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=10, error_out=False
    )
    
    return render_template('admin/users/index.html', users=users)


@admin_bp.route('/users/create', methods=['GET', 'POST'])
@login_required
@admin_required
def create_user():
    """Create a new user."""
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        phone = request.form.get('phone', '').strip()
        role = request.form.get('role', 'user')
        
        # Validation
        errors = []
        if User.query.filter_by(email=email).first():
            errors.append('Email already exists.')
        if User.query.filter_by(username=username).first():
            errors.append('Username already taken.')
        if len(password) < 6:
            errors.append('Password must be at least 6 characters.')
        
        if errors:
            for error in errors:
                flash(error, 'danger')
            return render_template('admin/users/create.html')
        
        user = User(
            email=email,
            username=username,
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            role=role,
            is_verified=True,  # Admin-created users are pre-verified
            is_active=True
        )
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        ActivityLog.log(
            user_id=current_user.id,
            action='create',
            module='admin',
            description=f'Created user {username} with role {role}',
            entity_type='User',
            entity_id=user.id,
            ip_address=request.remote_addr
        )
        
        flash('User created successfully.', 'success')
        return redirect(url_for('admin.users'))
    
    return render_template('admin/users/create.html')


@admin_bp.route('/users/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_user(id):
    """Edit user details."""
    user = User.query.get_or_404(id)
    
    if request.method == 'POST':
        user.first_name = request.form.get('first_name', '').strip()
        user.last_name = request.form.get('last_name', '').strip()
        user.phone = request.form.get('phone', '').strip()
        user.role = request.form.get('role', 'user')
        user.is_active = request.form.get('is_active') == 'on'
        
        # Password update (optional)
        new_password = request.form.get('new_password', '')
        if new_password:
            if len(new_password) < 6:
                flash('Password must be at least 6 characters.', 'danger')
                return render_template('admin/users/edit.html', user=user)
            user.set_password(new_password)
        
        db.session.commit()
        
        ActivityLog.log(
            user_id=current_user.id,
            action='update',
            module='admin',
            description=f'Updated user {user.username}',
            entity_type='User',
            entity_id=user.id,
            ip_address=request.remote_addr
        )
        
        flash('User updated successfully.', 'success')
        return redirect(url_for('admin.users'))
    
    return render_template('admin/users/edit.html', user=user)


@admin_bp.route('/users/<int:id>/toggle-status', methods=['POST'])
@login_required
@admin_required
def toggle_user_status(id):
    """Toggle user active status."""
    user = User.query.get_or_404(id)
    
    if user.id == current_user.id:
        flash('Cannot deactivate your own account.', 'danger')
        return redirect(url_for('admin.users'))
    
    user.is_active = not user.is_active
    db.session.commit()
    
    status = 'activated' if user.is_active else 'deactivated'
    flash(f'User {user.username} {status}.', 'success')
    return redirect(url_for('admin.users'))


# ==================== OWNER MANAGEMENT ====================

@admin_bp.route('/owners')
@login_required
@staff_required
def owners():
    """Owner management list."""
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')
    
    query = Owner.query
    
    if search:
        query = query.filter(
            db.or_(
                Owner.first_name.ilike(f'%{search}%'),
                Owner.last_name.ilike(f'%{search}%'),
                Owner.email.ilike(f'%{search}%')
            )
        )
    
    owners = query.order_by(Owner.last_name, Owner.first_name).paginate(
        page=page, per_page=10, error_out=False
    )
    
    return render_template('admin/owners/index.html', owners=owners, search=search)


@admin_bp.route('/owners/create', methods=['GET', 'POST'])
@login_required
@staff_required
def create_owner():
    """Create a new owner."""
    if request.method == 'POST':
        owner = Owner(
            first_name=request.form.get('first_name', '').strip(),
            middle_name=request.form.get('middle_name', '').strip(),
            last_name=request.form.get('last_name', '').strip(),
            suffix=request.form.get('suffix', '').strip(),
            email=request.form.get('email', '').strip().lower(),
            phone=request.form.get('phone', '').strip(),
            mobile=request.form.get('mobile', '').strip(),
            address_line1=request.form.get('address_line1', '').strip(),
            address_line2=request.form.get('address_line2', '').strip(),
            city=request.form.get('city', '').strip(),
            province=request.form.get('province', '').strip(),
            postal_code=request.form.get('postal_code', '').strip(),
            id_type=request.form.get('id_type', ''),
            id_number=request.form.get('id_number', '').strip(),
            tin=request.form.get('tin', '').strip()
        )
        
        db.session.add(owner)
        db.session.commit()
        
        ActivityLog.log(
            user_id=current_user.id,
            action='create',
            module='admin',
            description=f'Created owner {owner.full_name}',
            entity_type='Owner',
            entity_id=owner.id,
            ip_address=request.remote_addr
        )
        
        flash('Owner created successfully.', 'success')
        return redirect(url_for('admin.owners'))
    
    return render_template('admin/owners/create.html')


@admin_bp.route('/owners/<int:id>')
@login_required
@staff_required
def view_owner(id):
    """View owner details."""
    owner = Owner.query.get_or_404(id)
    properties = owner.properties.all()
    requests = owner.requests.order_by(ResidentRequest.submitted_at.desc()).limit(10).all()
    
    return render_template('admin/owners/view.html',
        owner=owner,
        properties=properties,
        requests=requests
    )


@admin_bp.route('/owners/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@staff_required
def edit_owner(id):
    """Edit owner details."""
    owner = Owner.query.get_or_404(id)
    
    if request.method == 'POST':
        owner.first_name = request.form.get('first_name', '').strip()
        owner.middle_name = request.form.get('middle_name', '').strip()
        owner.last_name = request.form.get('last_name', '').strip()
        owner.suffix = request.form.get('suffix', '').strip()
        owner.email = request.form.get('email', '').strip().lower()
        owner.phone = request.form.get('phone', '').strip()
        owner.mobile = request.form.get('mobile', '').strip()
        owner.address_line1 = request.form.get('address_line1', '').strip()
        owner.address_line2 = request.form.get('address_line2', '').strip()
        owner.city = request.form.get('city', '').strip()
        owner.province = request.form.get('province', '').strip()
        owner.postal_code = request.form.get('postal_code', '').strip()
        owner.id_type = request.form.get('id_type', '')
        owner.id_number = request.form.get('id_number', '').strip()
        owner.tin = request.form.get('tin', '').strip()
        
        db.session.commit()
        
        ActivityLog.log(
            user_id=current_user.id,
            action='update',
            module='admin',
            description=f'Updated owner {owner.full_name}',
            entity_type='Owner',
            entity_id=owner.id,
            ip_address=request.remote_addr
        )
        
        flash('Owner updated successfully.', 'success')
        return redirect(url_for('admin.view_owner', id=owner.id))
    
    return render_template('admin/owners/edit.html', owner=owner)


# ==================== ACTIVITY LOGS ====================

@admin_bp.route('/logs')
@login_required
@admin_required
def logs():
    """View activity logs."""
    page = request.args.get('page', 1, type=int)
    module = request.args.get('module', '')
    action = request.args.get('action', '')
    
    query = ActivityLog.query
    
    if module:
        query = query.filter_by(module=module)
    if action:
        query = query.filter_by(action=action)
    
    logs = query.order_by(ActivityLog.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    # Get unique modules and actions for filters
    modules = db.session.query(ActivityLog.module).distinct().all()
    modules = [m[0] for m in modules]
    actions = db.session.query(ActivityLog.action).distinct().all()
    actions = [a[0] for a in actions]
    
    return render_template('admin/logs.html',
        logs=logs,
        modules=modules,
        actions=actions,
        current_filters={'module': module, 'action': action}
    )


# ==================== REPORTS ====================

@admin_bp.route('/reports')
@login_required
@staff_required
def reports():
    """Reports dashboard with D3.js analytics."""
    from sqlalchemy import func, extract
    from datetime import datetime, timedelta
    import json
    
    # Property status breakdown (for pie chart)
    property_stats = {
        'available': Property.query.filter_by(status='available').count(),
        'reserved': Property.query.filter_by(status='reserved').count(),
        'sold': Property.query.filter_by(status='sold').count(),
        'total': Property.query.count()
    }
    
    # Property type breakdown (for bar chart)
    property_types = db.session.query(
        Property.property_type,
        func.count(Property.id)
    ).group_by(Property.property_type).all()
    property_type_data = [{'type': t[0] or 'Other', 'count': t[1]} for t in property_types]
    
    # Sales statistics
    total_sales_value = db.session.query(
        func.sum(SalesTransaction.selling_price)
    ).filter(
        SalesTransaction.status.in_(['sold', 'completed'])
    ).scalar() or 0
    
    total_collected = db.session.query(
        func.sum(Payment.amount)
    ).filter_by(status='completed').scalar() or 0
    
    sales_stats = {
        'total_value': float(total_sales_value),
        'total_collected': float(total_collected),
        'pending': SalesTransaction.query.filter(
            SalesTransaction.status.in_(['inquiry', 'reserved'])
        ).count(),
        'completed': SalesTransaction.query.filter_by(status='completed').count()
    }
    
    # Sales pipeline breakdown (for funnel chart)
    sales_pipeline = [
        {'stage': 'Inquiry', 'count': SalesTransaction.query.filter_by(status='inquiry').count()},
        {'stage': 'Reserved', 'count': SalesTransaction.query.filter_by(status='reserved').count()},
        {'stage': 'Approved', 'count': SalesTransaction.query.filter_by(status='approved').count()},
        {'stage': 'Sold', 'count': SalesTransaction.query.filter_by(status='sold').count()},
        {'stage': 'Completed', 'count': SalesTransaction.query.filter_by(status='completed').count()},
    ]
    
    # Monthly sales trend (last 6 months)
    monthly_sales = []
    for i in range(5, -1, -1):
        date = datetime.utcnow() - timedelta(days=i*30)
        month_start = date.replace(day=1, hour=0, minute=0, second=0)
        if i > 0:
            next_month = (date + timedelta(days=30)).replace(day=1, hour=0, minute=0, second=0)
        else:
            next_month = datetime.utcnow()
        
        count = SalesTransaction.query.filter(
            SalesTransaction.created_at >= month_start,
            SalesTransaction.created_at < next_month
        ).count()
        
        monthly_sales.append({
            'month': month_start.strftime('%b'),
            'count': count
        })
    
    # Request statistics
    request_stats = {
        'queued': ResidentRequest.query.filter_by(status='queued').count(),
        'in_progress': ResidentRequest.query.filter_by(status='in_progress').count(),
        'resolved': ResidentRequest.query.filter_by(status='resolved').count(),
        'urgent': ResidentRequest.query.filter_by(priority=1, status='queued').count()
    }
    
    # Request categories breakdown (for donut chart)
    request_categories = db.session.query(
        ResidentRequest.category,
        func.count(ResidentRequest.id)
    ).group_by(ResidentRequest.category).all()
    request_category_data = [{'category': c[0] or 'Other', 'count': c[1]} for c in request_categories]
    
    return render_template('admin/reports.html',
        property_stats=property_stats,
        property_type_data=json.dumps(property_type_data),
        sales_stats=sales_stats,
        sales_pipeline=json.dumps(sales_pipeline),
        monthly_sales=json.dumps(monthly_sales),
        request_stats=request_stats,
        request_category_data=json.dumps(request_category_data)
    )

