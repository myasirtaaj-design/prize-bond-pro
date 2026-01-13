from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
import requests
from bs4 import BeautifulSoup
import re
import database

app = Flask(__name__)
app.secret_key = 'prizebond-secret-key-2024'

# Initialize database
database.init_db()

# Flask-Login setup
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

class User(UserMixin):
    def __init__(self, user_data):
        self.id = user_data['id']
        self.username = user_data['username']
        self.email = user_data['email']

@login_manager.user_loader
def load_user(user_id):
    user_data = database.get_user_by_id(int(user_id))
    if user_data:
        return User(user_data)
    return None

# ===============================
# AUTH ROUTES
# ===============================

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        if not username or not email or not password:
            return render_template('signup.html', error='All fields are required')
        
        if password != confirm_password:
            return render_template('signup.html', error='Passwords do not match')
        
        if len(password) < 6:
            return render_template('signup.html', error='Password must be at least 6 characters')
        
        result = database.create_user(username, email, password)
        
        if result['success']:
            return redirect(url_for('login', success='Account created! Please login.'))
        else:
            return render_template('signup.html', error=result['error'])
    
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    success = request.args.get('success')
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        
        user_data = database.get_user_by_email(email)
        
        if user_data and database.verify_password(user_data['password_hash'], password):
            user = User(user_data)
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            return render_template('login.html', error='Invalid email or password')
    
    return render_template('login.html', success=success)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# ===============================
# MAIN ROUTES
# ===============================

@app.route('/')
def index():
    # Public checker - anyone can use without login
    return render_template('index.html')

@app.route('/dashboard')
@login_required
def dashboard():
    bond_counts = database.get_bond_counts(current_user.id)
    bonds = database.get_user_bonds(current_user.id)
    notifications_enabled = database.get_notification_settings(current_user.id)
    return render_template('dashboard.html', user=current_user, bond_counts=bond_counts, bonds=bonds, notifications_enabled=notifications_enabled)

# ===============================
# NOTIFICATION SETTINGS API
# ===============================

@app.route('/api/notifications', methods=['GET'])
@login_required
def get_notification_settings():
    enabled = database.get_notification_settings(current_user.id)
    return jsonify({'success': True, 'enabled': enabled})

@app.route('/api/notifications', methods=['POST'])
@login_required
def update_notification_settings():
    data = request.json
    enabled = data.get('enabled', True)
    database.update_notification_settings(current_user.id, enabled)
    return jsonify({'success': True, 'enabled': enabled})

@app.route('/api/trigger-check', methods=['POST'])
def trigger_scheduled_check():
    """Endpoint to trigger scheduled check (called by cron job or manually)."""
    # Simple API key protection
    import os
    api_key = request.headers.get('X-API-Key') or request.args.get('key')
    expected_key = os.environ.get('SCHEDULER_API_KEY', 'prizebond-scheduler-2024')
    
    if api_key != expected_key:
        return jsonify({'success': False, 'error': 'Invalid API key'}), 401
    
    from scheduler import run_scheduled_check
    draw_date = request.json.get('draw_date') if request.json else None
    force = request.json.get('force', False) if request.json else False
    
    result = run_scheduled_check(draw_date=draw_date, force=force)
    return jsonify(result)

# ===============================
# BOND MANAGEMENT API
# ===============================

@app.route('/api/bonds', methods=['GET'])
@login_required
def get_bonds():
    category = request.args.get('category')
    bonds = database.get_user_bonds(current_user.id, category)
    return jsonify({'success': True, 'bonds': bonds})

@app.route('/api/bonds', methods=['POST'])
@login_required
def add_bonds():
    data = request.json
    category = data.get('category')
    bond_numbers = data.get('bonds', [])
    
    if not category or not bond_numbers:
        return jsonify({'success': False, 'error': 'Category and bonds required'})
    
    result = database.add_bonds(current_user.id, category, bond_numbers)
    return jsonify({'success': True, 'added': result['added'], 'skipped': result['skipped']})

@app.route('/api/bonds/<int:bond_id>', methods=['DELETE'])
@login_required
def delete_bond(bond_id):
    deleted = database.delete_bond(current_user.id, bond_id)
    return jsonify({'success': deleted})

# ===============================
# DATE FETCHING API
# ===============================

@app.route('/api/dates', methods=['POST'])
def get_dates():
    data = request.json
    category = data.get('category')
    
    cat_map = {
        '100': '1', '200': '2', '750': '3', '1500': '4',
        '7500': '5', '15000': '6', '25000': '7', '40000': '8'
    }
    
    cat_id = cat_map.get(str(category))
    if not cat_id:
        return jsonify({'success': False, 'message': 'Invalid category'})
        
    try:
        url = "https://www.savings.gov.pk/latest/ajaxData.php"
        payload = {'id': cat_id}
        headers = {'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8'}
        
        r = requests.post(url, data=payload, headers=headers, timeout=10)
        
        if r.status_code == 200:
            soup = BeautifulSoup(r.text, 'html.parser')
            options = []
            for opt in soup.find_all('option'):
                val = opt.get('value')
                text = opt.text.strip()
                if val:
                    options.append({'value': val, 'label': text})
            return jsonify({'success': True, 'dates': options})
        else:
            return jsonify({'success': False, 'message': 'Failed to fetch dates'})
            
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

# ===============================
# CHECK BONDS API
# ===============================

@app.route('/api/check-official', methods=['POST'])
def check_official():
    data = request.json
    bonds = data.get('bonds', [])
    category = data.get('category')
    date_id = data.get('date_id')
    
    if not bonds or not category or not date_id:
        return jsonify({'success': False, 'message': 'Missing data'})

    cat_map = {
        '100': '1', '200': '2', '750': '3', '1500': '4',
        '7500': '5', '15000': '6', '25000': '7', '40000': '8'
    }
    country_id = cat_map.get(str(category))
    
    if not country_id:
        return jsonify({'success': False, 'message': 'Invalid category'})
    
    results = []
    BATCH_SIZE = 30
    chunks = [bonds[i:i + BATCH_SIZE] for i in range(0, len(bonds), BATCH_SIZE)]
    
    for chunk in chunks:
        joined_bonds = ','.join(chunk)
        
        try:
            url = "https://www.savings.gov.pk/latest/results.php"
            payload = {
                'country': country_id,
                'state': date_id,
                'range_from': '',
                'range_to': '',
                'pb_number_list': joined_bonds,
                'btnsearch': 'Search'
            }
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Content-Type': 'application/x-www-form-urlencoded',
                'Origin': 'https://www.savings.gov.pk',
                'Referer': 'https://www.savings.gov.pk/latest/results.php'
            }
            
            r = requests.post(url, data=payload, headers=headers, timeout=30)
            
            if r.status_code == 200:
                response_text = r.text
                soup = BeautifulSoup(response_text, 'html.parser')
                
                has_winner = 'you won' in response_text.lower()
                is_no_match = 'oops' in response_text.lower() or 'try again' in response_text.lower()
                
                winning_details = {}
                
                if has_winner and not is_no_match:
                    div_rows = soup.find_all('div', class_='divTableRow')
                    
                    for row in div_rows:
                        cells = row.find_all('div', class_='divTableCell')
                        if len(cells) >= 6:
                            cell_texts = [c.get_text(strip=True) for c in cells]
                            first_cell = cell_texts[0].lower()
                            if first_cell in ['first', 'second', 'third']:
                                bond_num = cell_texts[1].strip()
                                winning_details[bond_num] = {
                                    'prize_category': cell_texts[0],
                                    'prize_amount': cell_texts[2],
                                    'draw_place': cell_texts[3],
                                    'draw_no': cell_texts[4],
                                    'draw_date': cell_texts[5]
                                }
                
                for bond in chunk:
                    bond_clean = bond.strip()
                    if bond_clean in winning_details:
                        details = winning_details[bond_clean]
                        results.append({
                            'number': bond_clean,
                            'status': 'WINNER',
                            'prize_category': details['prize_category'],
                            'prize_amount': details['prize_amount'],
                            'draw_place': details['draw_place'],
                            'draw_no': details['draw_no'],
                            'draw_date': details['draw_date']
                        })
                    else:
                        results.append({
                            'number': bond_clean,
                            'status': 'No Prize',
                            'prize_category': '-',
                            'prize_amount': '-',
                            'draw_place': '-',
                            'draw_no': '-',
                            'draw_date': '-'
                        })
            else:
                for bond in chunk:
                    results.append({
                        'number': bond.strip(), 
                        'status': 'Error',
                        'prize_category': '-',
                        'prize_amount': '-',
                        'draw_place': '-',
                        'draw_no': '-',
                        'draw_date': '-'
                    })
                    
        except Exception as e:
            print(f"Error checking bonds: {e}")
            for bond in chunk:
                results.append({
                    'number': bond.strip(), 
                    'status': 'Error',
                    'prize_category': '-',
                    'prize_amount': '-',
                    'draw_place': '-',
                    'draw_no': '-',
                    'draw_date': '-'
                })
                
    return jsonify({
        'success': True,
        'results': results,
        'total_winners': sum(1 for r in results if r['status'] == 'WINNER')
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000)
