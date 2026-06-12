from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Property, Owner, OwnershipHistory, ActivityLog
from app.services.decorators import staff_required

properties_bp = Blueprint('properties', __name__)


@properties_bp.route('/')
@login_required
def index():
    """List all properties with sorting and filtering."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    
    # Filters
    status = request.args.get('status', '')
    property_type = request.args.get('type', '')
    block = request.args.get('block', '')
    
    # Sorting
    sort_by = request.args.get('sort', 'block_number')
    order = request.args.get('order', 'asc')
    
    query = Property.query
    
    # Apply filters
    if status:
        query = query.filter_by(status=status)
    if property_type:
        query = query.filter_by(property_type=property_type)
    if block:
        query = query.filter_by(block_number=block)
    
    # Apply sorting
    sort_column = getattr(Property, sort_by, Property.block_number)
    if order == 'desc':
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())
    
    properties = query.paginate(page=page, per_page=per_page, error_out=False)
    
    # Get unique blocks for filter dropdown
    blocks = db.session.query(Property.block_number).distinct().order_by(Property.block_number).all()
    blocks = [b[0] for b in blocks]
    
    return render_template('properties/index.html',
        properties=properties,
        blocks=blocks,
        current_filters={
            'status': status,
            'type': property_type,
            'block': block,
            'sort': sort_by,
            'order': order
        }
    )


@properties_bp.route('/create', methods=['GET', 'POST'])
@login_required
@staff_required
def create():
    """Create a new property."""
    if request.method == 'POST':
        block_number = request.form.get('block_number', '').strip()
        lot_number = request.form.get('lot_number', '').strip()
        area_sqm = request.form.get('area_sqm', type=float)
        price = request.form.get('price', type=float)
        property_type = request.form.get('property_type', 'residential')
        status = request.form.get('status', 'available')
        phase = request.form.get('phase', '').strip()
        street = request.form.get('street', '').strip()
        description = request.form.get('description', '').strip()
        
        # Validation
        errors = []
        if not block_number:
            errors.append('Block number is required.')
        if not lot_number:
            errors.append('Lot number is required.')
        if not area_sqm or area_sqm <= 0:
            errors.append('Valid area is required.')
        if not price or price <= 0:
            errors.append('Valid price is required.')
        
        # Check duplicate
        existing = Property.query.filter_by(
            block_number=block_number,
            lot_number=lot_number
        ).first()
        if existing:
            errors.append(f'Block {block_number}, Lot {lot_number} already exists.')
        
        if errors:
            for error in errors:
                flash(error, 'danger')
            return render_template('properties/create.html')
        
        # Calculate price per sqm
        price_per_sqm = price / area_sqm if area_sqm > 0 else 0
        
        property = Property(
            block_number=block_number,
            lot_number=lot_number,
            area_sqm=area_sqm,
            price=price,
            price_per_sqm=price_per_sqm,
            property_type=property_type,
            status=status,
            phase=phase,
            street=street,
            description=description
        )
        
        db.session.add(property)
        db.session.commit()
        
        # Log activity
        ActivityLog.log(
            user_id=current_user.id,
            action='create',
            module='properties',
            description=f'Created property {property.block_lot}',
            entity_type='Property',
            entity_id=property.id,
            ip_address=request.remote_addr
        )
        
        flash('Property created successfully.', 'success')
        return redirect(url_for('properties.view', id=property.id))
    
    return render_template('properties/create.html')


@properties_bp.route('/<int:id>')
@login_required
def view(id):
    """View property details."""
    property = Property.query.get_or_404(id)
    ownership_history = property.ownership_history.all()
    
    return render_template('properties/view.html',
        property=property,
        ownership_history=ownership_history
    )


@properties_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@staff_required
def edit(id):
    """Edit property details."""
    property = Property.query.get_or_404(id)
    
    if request.method == 'POST':
        old_values = {
            'block_number': property.block_number,
            'lot_number': property.lot_number,
            'area_sqm': float(property.area_sqm),
            'price': float(property.price),
            'status': property.status
        }
        
        property.block_number = request.form.get('block_number', '').strip()
        property.lot_number = request.form.get('lot_number', '').strip()
        property.area_sqm = request.form.get('area_sqm', type=float)
        property.price = request.form.get('price', type=float)
        property.property_type = request.form.get('property_type', 'residential')
        property.status = request.form.get('status', 'available')
        property.phase = request.form.get('phase', '').strip()
        property.street = request.form.get('street', '').strip()
        property.description = request.form.get('description', '').strip()
        
        if property.area_sqm and property.area_sqm > 0:
            property.price_per_sqm = property.price / property.area_sqm
        
        db.session.commit()
        
        new_values = {
            'block_number': property.block_number,
            'lot_number': property.lot_number,
            'area_sqm': float(property.area_sqm),
            'price': float(property.price),
            'status': property.status
        }
        
        # Log activity
        ActivityLog.log(
            user_id=current_user.id,
            action='update',
            module='properties',
            description=f'Updated property {property.block_lot}',
            entity_type='Property',
            entity_id=property.id,
            old_values=old_values,
            new_values=new_values,
            ip_address=request.remote_addr
        )
        
        flash('Property updated successfully.', 'success')
        return redirect(url_for('properties.view', id=property.id))
    
    return render_template('properties/edit.html', property=property)


@properties_bp.route('/<int:id>/transfer', methods=['GET', 'POST'])
@login_required
@staff_required
def transfer(id):
    """Transfer property ownership."""
    property = Property.query.get_or_404(id)
    owners = Owner.query.filter_by(is_active=True).order_by(Owner.last_name).all()
    
    if request.method == 'POST':
        new_owner_id = request.form.get('owner_id', type=int)
        transfer_type = request.form.get('transfer_type', 'transfer')
        remarks = request.form.get('remarks', '').strip()
        document_reference = request.form.get('document_reference', '').strip()
        
        if not new_owner_id:
            flash('Please select a new owner.', 'danger')
            return render_template('properties/transfer.html', property=property, owners=owners)
        
        new_owner = Owner.query.get_or_404(new_owner_id)
        
        # Create ownership history record
        history = OwnershipHistory(
            property_id=property.id,
            owner_id=new_owner_id,
            transfer_type=transfer_type,
            remarks=remarks,
            document_reference=document_reference,
            recorded_by=current_user.id
        )
        
        # Update property's current owner
        old_owner_id = property.current_owner_id
        property.current_owner_id = new_owner_id
        
        db.session.add(history)
        db.session.commit()
        
        # Log activity
        ActivityLog.log(
            user_id=current_user.id,
            action='update',
            module='properties',
            description=f'Transferred property {property.block_lot} to {new_owner.full_name}',
            entity_type='Property',
            entity_id=property.id,
            old_values={'owner_id': old_owner_id},
            new_values={'owner_id': new_owner_id},
            ip_address=request.remote_addr
        )
        
        flash(f'Property transferred to {new_owner.full_name} successfully.', 'success')
        return redirect(url_for('properties.view', id=property.id))
    
    return render_template('properties/transfer.html', property=property, owners=owners)


@properties_bp.route('/<int:id>/delete', methods=['POST'])
@login_required
@staff_required
def delete(id):
    """Delete a property."""
    property = Property.query.get_or_404(id)
    
    # Check if property has transactions
    if property.sales_transactions.count() > 0:
        flash('Cannot delete property with existing transactions.', 'danger')
        return redirect(url_for('properties.view', id=id))
    
    block_lot = property.block_lot
    
    # Delete ownership history first
    OwnershipHistory.query.filter_by(property_id=id).delete()
    
    db.session.delete(property)
    db.session.commit()
    
    # Log activity
    ActivityLog.log(
        user_id=current_user.id,
        action='delete',
        module='properties',
        description=f'Deleted property {block_lot}',
        entity_type='Property',
        entity_id=id,
        ip_address=request.remote_addr
    )
    
    flash('Property deleted successfully.', 'success')
    return redirect(url_for('properties.index'))


# API endpoints for AJAX operations
@properties_bp.route('/api/search')
@login_required
def api_search():
    """Search properties by block/lot."""
    query = request.args.get('q', '')
    
    properties = Property.query.filter(
        db.or_(
            Property.block_number.ilike(f'%{query}%'),
            Property.lot_number.ilike(f'%{query}%')
        )
    ).limit(10).all()
    
    return jsonify([{
        'id': p.id,
        'block_lot': p.block_lot,
        'status': p.status,
        'price': float(p.price)
    } for p in properties])
