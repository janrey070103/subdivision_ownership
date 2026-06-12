from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from datetime import datetime
from app import db
from app.models import ResidentRequest, Owner, ActivityLog
from app.services.decorators import staff_required

requests_bp = Blueprint('requests', __name__)


@requests_bp.route('/')
@login_required
def index():
    """Request inbox with queue display."""
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', '')
    priority = request.args.get('priority', '', type=str)
    category = request.args.get('category', '')
    
    query = ResidentRequest.query
    
    # Apply filters
    if status:
        query = query.filter_by(status=status)
    if priority:
        query = query.filter_by(priority=int(priority))
    if category:
        query = query.filter_by(category=category)
    
    # Order by priority (urgent first) then by submission date (FIFO)
    query = query.order_by(
        ResidentRequest.priority.asc(),
        ResidentRequest.submitted_at.asc()
    )
    
    requests_list = query.paginate(page=page, per_page=10, error_out=False)
    
    # Get urgent requests count
    urgent_count = ResidentRequest.query.filter_by(priority=1, status='queued').count()
    queued_count = ResidentRequest.query.filter_by(status='queued').count()
    in_progress_count = ResidentRequest.query.filter_by(status='in_progress').count()
    
    return render_template('requests/index.html',
        requests=requests_list,
        urgent_count=urgent_count,
        queued_count=queued_count,
        in_progress_count=in_progress_count,
        current_filters={
            'status': status,
            'priority': priority,
            'category': category
        }
    )


@requests_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    """Create a new service request."""
    # For staff, allow selecting any owner
    # For users, auto-assign to their owner profile
    owners = []
    if current_user.is_staff():
        owners = Owner.query.filter_by(is_active=True).order_by(Owner.last_name).all()
    
    if request.method == 'POST':
        # Determine owner
        if current_user.is_staff():
            owner_id = request.form.get('owner_id', type=int)
        else:
            # Get owner linked to user
            if current_user.owner_profile:
                owner_id = current_user.owner_profile.id
            else:
                flash('No owner profile linked to your account.', 'danger')
                return redirect(url_for('requests.index'))
        
        category = request.form.get('category', '')
        subject = request.form.get('subject', '').strip()
        description = request.form.get('description', '').strip()
        priority = request.form.get('priority', 2, type=int)
        
        # Validation
        errors = []
        if not owner_id:
            errors.append('Please select an owner/resident.')
        if not category:
            errors.append('Category is required.')
        if not subject:
            errors.append('Subject is required.')
        if not description:
            errors.append('Description is required.')
        
        if errors:
            for error in errors:
                flash(error, 'danger')
            return render_template('requests/create.html', owners=owners)
        
        # Create request
        req = ResidentRequest(
            request_number=ResidentRequest.generate_request_number(),
            owner_id=owner_id,
            category=category,
            subject=subject,
            description=description,
            priority=priority if current_user.is_staff() else 2,  # Only staff can set priority
            status='queued'
        )
        
        db.session.add(req)
        db.session.commit()
        
        # Log activity
        ActivityLog.log(
            user_id=current_user.id,
            action='create',
            module='requests',
            description=f'Created request {req.request_number}: {subject}',
            entity_type='ResidentRequest',
            entity_id=req.id,
            ip_address=request.remote_addr
        )
        
        flash('Request submitted successfully.', 'success')
        return redirect(url_for('requests.view', id=req.id))
    
    return render_template('requests/create.html', owners=owners)


@requests_bp.route('/<int:id>')
@login_required
def view(id):
    """View request details."""
    req = ResidentRequest.query.get_or_404(id)
    
    # Non-staff can only view their own requests
    if not current_user.is_staff():
        if not current_user.owner_profile or req.owner_id != current_user.owner_profile.id:
            flash('Access denied.', 'danger')
            return redirect(url_for('requests.index'))
    
    return render_template('requests/view.html', request=req)


@requests_bp.route('/<int:id>/process', methods=['POST'])
@login_required
@staff_required
def process(id):
    """Process a request - move to in_progress."""
    req = ResidentRequest.query.get_or_404(id)
    
    if req.status != 'queued':
        flash('Request is not in queue.', 'warning')
        return redirect(url_for('requests.view', id=id))
    
    req.status = 'in_progress'
    req.assigned_to = current_user.id
    req.assigned_at = datetime.utcnow()
    
    response_notes = request.form.get('response_notes', '').strip()
    if response_notes:
        req.response_notes = response_notes
    
    db.session.commit()
    
    # Log activity
    ActivityLog.log(
        user_id=current_user.id,
        action='update',
        module='requests',
        description=f'Started processing request {req.request_number}',
        entity_type='ResidentRequest',
        entity_id=req.id,
        ip_address=request.remote_addr
    )
    
    flash('Request is now in progress.', 'success')
    return redirect(url_for('requests.view', id=id))


@requests_bp.route('/<int:id>/resolve', methods=['POST'])
@login_required
@staff_required
def resolve(id):
    """Resolve a request."""
    req = ResidentRequest.query.get_or_404(id)
    
    if req.status not in ['queued', 'in_progress']:
        flash('Request cannot be resolved.', 'warning')
        return redirect(url_for('requests.view', id=id))
    
    resolution_notes = request.form.get('resolution_notes', '').strip()
    
    if not resolution_notes:
        flash('Resolution notes are required.', 'danger')
        return redirect(url_for('requests.view', id=id))
    
    req.status = 'resolved'
    req.resolution_notes = resolution_notes
    req.resolved_at = datetime.utcnow()
    
    if not req.assigned_to:
        req.assigned_to = current_user.id
        req.assigned_at = datetime.utcnow()
    
    db.session.commit()
    
    # Log activity
    ActivityLog.log(
        user_id=current_user.id,
        action='update',
        module='requests',
        description=f'Resolved request {req.request_number}',
        entity_type='ResidentRequest',
        entity_id=req.id,
        ip_address=request.remote_addr
    )
    
    flash('Request resolved successfully.', 'success')
    return redirect(url_for('requests.view', id=id))


@requests_bp.route('/<int:id>/escalate', methods=['POST'])
@login_required
@staff_required
def escalate(id):
    """Escalate request priority."""
    req = ResidentRequest.query.get_or_404(id)
    
    old_priority = req.priority
    req.priority = 1  # Set to urgent/high
    
    db.session.commit()
    
    # Log activity
    ActivityLog.log(
        user_id=current_user.id,
        action='update',
        module='requests',
        description=f'Escalated request {req.request_number} to high priority',
        entity_type='ResidentRequest',
        entity_id=req.id,
        old_values={'priority': old_priority},
        new_values={'priority': 1},
        ip_address=request.remote_addr
    )
    
    flash('Request escalated to high priority.', 'success')
    return redirect(url_for('requests.view', id=id))


@requests_bp.route('/<int:id>/cancel', methods=['POST'])
@login_required
@staff_required
def cancel(id):
    """Cancel a request."""
    req = ResidentRequest.query.get_or_404(id)
    
    if req.status == 'resolved':
        flash('Cannot cancel resolved request.', 'warning')
        return redirect(url_for('requests.view', id=id))
    
    req.status = 'cancelled'
    req.resolution_notes = request.form.get('reason', 'Cancelled by staff')
    req.resolved_at = datetime.utcnow()
    
    db.session.commit()
    
    # Log activity
    ActivityLog.log(
        user_id=current_user.id,
        action='update',
        module='requests',
        description=f'Cancelled request {req.request_number}',
        entity_type='ResidentRequest',
        entity_id=req.id,
        ip_address=request.remote_addr
    )
    
    flash('Request cancelled.', 'info')
    return redirect(url_for('requests.view', id=id))


@requests_bp.route('/board')
@login_required
@staff_required
def board():
    """Status board view."""
    queued = ResidentRequest.query.filter_by(status='queued').order_by(
        ResidentRequest.priority.asc(),
        ResidentRequest.submitted_at.asc()
    ).all()
    
    in_progress = ResidentRequest.query.filter_by(status='in_progress').order_by(
        ResidentRequest.priority.asc(),
        ResidentRequest.assigned_at.asc()
    ).all()
    
    resolved_today = ResidentRequest.query.filter(
        ResidentRequest.status == 'resolved',
        ResidentRequest.resolved_at >= datetime.utcnow().replace(hour=0, minute=0, second=0)
    ).order_by(ResidentRequest.resolved_at.desc()).all()
    
    return render_template('requests/board.html',
        queued=queued,
        in_progress=in_progress,
        resolved_today=resolved_today
    )
