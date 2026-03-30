from flask import Blueprint, render_template, jsonify, request
from flask_login import login_required, current_user
from services.notification_service import NotificationService
from models.notification import Notification
from datetime import datetime, timedelta

notifications_bp = Blueprint('notifications', __name__, url_prefix='/notifications')
notification_service = NotificationService()

# Store recently shown notifications
recently_shown = {}

@notifications_bp.route('/')
@login_required
def history():
    """Show notification history page"""
    notifications = notification_service.get_user_notifications(current_user, limit=50)
    return render_template('notifications/history.html', notifications=notifications)

@notifications_bp.route('/api/recent')
@login_required
def api_recent():
    """API endpoint for notifications"""
    new_only = request.args.get('new_only', 'false').lower() == 'true'
    count_only = request.args.get('count_only', 'false').lower() == 'true'
    
    # Get notifications from last 5 minutes
    five_min_ago = datetime.utcnow() - timedelta(minutes=5)
    recent = Notification.query.filter(
        Notification.user_id == current_user.id,
        Notification.timestamp > five_min_ago
    ).order_by(Notification.timestamp.desc()).all()
    
    if count_only:
        return jsonify({'count': len(recent)})
    
    if new_only:
        # Only return truly new notifications
        new_notifications = []
        for notif in recent:
            key = f"{notif.id}_{notif.risk_level}"
            if key not in recently_shown:
                recently_shown[key] = datetime.utcnow()
                new_notifications.append({
                    'id': notif.id,
                    'risk_type': notif.risk_type,
                    'message': notif.message,
                    'risk_level': notif.risk_level,
                    'risk_score': notif.risk_score
                })
        
        # Clean up old entries
        now = datetime.utcnow()
        for key in list(recently_shown.keys()):
            if (now - recently_shown[key]).seconds > 300:
                del recently_shown[key]
        
        return jsonify({'new_notifications': new_notifications})
    
    # Return all recent
    return jsonify({
        'notifications': [{
            'id': n.id,
            'risk_type': n.risk_type,
            'message': n.message,
            'risk_level': n.risk_level,
            'risk_score': n.risk_score,
            'timestamp': n.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        } for n in notification_service.get_user_notifications(current_user, limit=10)],
        'count': len(recent)
    })
@notifications_bp.route('/check-subscription')
@login_required
def check_subscription():
    """Check if user has an active push subscription"""
    try:
        subscription = PushSubscription.query.filter_by(user_id=current_user.id).first()
        
        return jsonify({
            'subscribed': subscription is not None,
            'permission': Notification.permission if hasattr(Notification, 'permission') else 'unknown'
        })
    except Exception as e:
        return jsonify({'error': str(e), 'subscribed': False}), 500