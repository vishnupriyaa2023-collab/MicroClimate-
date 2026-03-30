from flask import Blueprint, render_template, jsonify, redirect, url_for, flash
from flask_login import login_required, current_user
from services.firebase_service import FirebaseService
from services.risk_engine import RiskEngine
from services.notification_service import NotificationService
from config import Config
import json
from datetime import datetime

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')

firebase_service = FirebaseService(Config.FIREBASE_DATABASE_URL)
risk_engine = RiskEngine(use_ml=False)
notification_service = NotificationService()

@dashboard_bp.route('/')
@login_required
def index():
    """Main dashboard page"""
    if not current_user.profile:
        flash('Please complete your profile first', 'warning')
        return redirect(url_for('profile.setup'))
    
    sensor_data = firebase_service.get_latest_sensor_data()
    
    if not sensor_data:
        flash('Unable to fetch sensor data. Using default values.', 'warning')
        sensor_data = {
            'temperature': 25.0,
            'humidity': 50.0,
            'air_quality': 400,
            'noise': 300,
            'crowd': 0,
            'distance': 100.0,
            'timestamp': int(datetime.now().timestamp() * 1000)
        }
    
    risk_result = risk_engine.compute_all_risks(sensor_data, current_user.profile)
    
    # Generate notifications
    notification_service.generate_notifications_for_user(
        current_user, sensor_data, risk_result
    )
    
    # Get sensor history
    sensor_history = firebase_service.get_sensor_history(limit=10)
    
    # Prepare chart data
    chart_data = {
        'timestamps': [],
        'temperatures': [],
        'humidities': [],
        'air_quality': []
    }
    
    for data in sensor_history:
        timestamp = datetime.fromtimestamp(data['timestamp'] / 1000).strftime('%H:%M')
        chart_data['timestamps'].append(timestamp)
        chart_data['temperatures'].append(data['temperature'])
        chart_data['humidities'].append(data['humidity'])
        chart_data['air_quality'].append(data['air_quality'])
    
    return render_template(
        'dashboard/index.html',
        sensor_data=sensor_data,
        risk_result=risk_result,
        chart_data=json.dumps(chart_data)
    )

@dashboard_bp.route('/api/latest-data')
@login_required
def api_latest_data():
    """API endpoint for auto-refresh"""
    sensor_data = firebase_service.get_latest_sensor_data()
    
    if not sensor_data:
        return jsonify({'error': 'No data available'}), 404
    
    risk_result = risk_engine.compute_all_risks(sensor_data, current_user.profile)
    
    # Generate notifications (this will create new notifications if risks are detected)
    new_notifications = notification_service.generate_notifications_for_user(
        current_user, sensor_data, risk_result
    )
    
    return jsonify({
        'sensor_data': sensor_data,
        'risk_result': risk_result,
        'new_notifications': len(new_notifications)
    })