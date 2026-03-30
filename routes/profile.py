from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models.user import User, db
from models.profile import Profile

# Create blueprint for profile routes
profile_bp = Blueprint('profile', __name__, url_prefix='/profile')

@profile_bp.route('/setup', methods=['GET', 'POST'])
@login_required
def setup():
    """
    Handle profile creation and updates
    First-time users are redirected here after login
    """
    # Check if user already has a profile
    if current_user.profile:
        profile = current_user.profile
    else:
        profile = None
    
    if request.method == 'POST':
        # Get form data
        name = request.form.get('name', '').strip()
        age = request.form.get('age', 0)
        gender = request.form.get('gender', '')
        occupation = request.form.get('occupation', '').strip()
        
        # Medical conditions (checkboxes - will be 'on' if checked)
        asthma = request.form.get('asthma') == 'on'
        heart_risk = request.form.get('heart_risk') == 'on'
        respiratory_distress = request.form.get('respiratory_distress') == 'on'
        allergies = request.form.get('allergies') == 'on'
        heat_sensitivity = request.form.get('heat_sensitivity') == 'on'
        diabetes = request.form.get('diabetes') == 'on'
        
        # Validation
        if not name or not age or not gender or not occupation:
            flash('Please fill in all required fields', 'danger')
            return render_template('profile/setup.html', profile=profile)
        
        try:
            age = int(age)
            if age < 0 or age > 150:
                flash('Please enter a valid age', 'danger')
                return render_template('profile/setup.html', profile=profile)
        except ValueError:
            flash('Age must be a number', 'danger')
            return render_template('profile/setup.html', profile=profile)
        
        # Create or update profile
        if profile:
            # Update existing profile
            profile.name = name
            profile.age = age
            profile.gender = gender
            profile.occupation = occupation
            profile.asthma = asthma
            profile.heart_risk = heart_risk
            profile.respiratory_distress = respiratory_distress
            profile.allergies = allergies
            profile.heat_sensitivity = heat_sensitivity
            profile.diabetes = diabetes
        else:
            # Create new profile
            profile = Profile(
                id=current_user.id,
                name=name,
                age=age,
                gender=gender,
                occupation=occupation,
                asthma=asthma,
                heart_risk=heart_risk,
                respiratory_distress=respiratory_distress,
                allergies=allergies,
                heat_sensitivity=heat_sensitivity,
                diabetes=diabetes
            )
            db.session.add(profile)
        
        # Mark profile as completed
        current_user.profile_completed = True
        
        # Save changes
        db.session.commit()
        
        flash('Profile saved successfully!', 'success')
        return redirect(url_for('dashboard.index'))
    
    # GET request - show form
    return render_template('profile/setup.html', profile=profile)

@profile_bp.route('/view')
@login_required
def view():
    """View profile page"""
    if not current_user.profile:
        return redirect(url_for('profile.setup'))
    
    return render_template('profile/view.html', profile=current_user.profile)

@profile_bp.route('/edit')
@login_required
def edit():
    """Redirect to setup for editing"""
    return redirect(url_for('profile.setup'))