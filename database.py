import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os

DATABASE_PATH = os.path.join(os.path.dirname(__file__), 'prizebond.db')

def get_db():
    """Get database connection."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize the database with tables."""
    conn = get_db()
    cursor = conn.cursor()
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            notifications_enabled INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Add notifications_enabled column if not exists (for existing databases)
    try:
        cursor.execute('ALTER TABLE users ADD COLUMN notifications_enabled INTEGER DEFAULT 1')
    except sqlite3.OperationalError:
        pass  # Column already exists
    
    # Processed draws table (to track which draws have been checked)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS processed_draws (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            draw_date TEXT UNIQUE NOT NULL,
            processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Bonds table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bonds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            bond_number TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id),
            UNIQUE (user_id, category, bond_number)
        )
    ''')
    
    conn.commit()
    conn.close()
    print("Database initialized successfully!")

# User functions
def create_user(username, email, password):
    """Create a new user."""
    conn = get_db()
    cursor = conn.cursor()
    try:
        password_hash = generate_password_hash(password)
        cursor.execute(
            'INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)',
            (username, email, password_hash)
        )
        conn.commit()
        user_id = cursor.lastrowid
        conn.close()
        return {'success': True, 'user_id': user_id}
    except sqlite3.IntegrityError as e:
        conn.close()
        if 'username' in str(e):
            return {'success': False, 'error': 'Username already exists'}
        elif 'email' in str(e):
            return {'success': False, 'error': 'Email already exists'}
        return {'success': False, 'error': str(e)}

def get_user_by_email(email):
    """Get user by email."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
    user = cursor.fetchone()
    conn.close()
    return dict(user) if user else None

def get_user_by_id(user_id):
    """Get user by ID."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
    user = cursor.fetchone()
    conn.close()
    return dict(user) if user else None

def verify_password(stored_hash, password):
    """Verify password against hash."""
    return check_password_hash(stored_hash, password)

# Bond functions
def add_bonds(user_id, category, bond_numbers):
    """Add multiple bonds for a user."""
    conn = get_db()
    cursor = conn.cursor()
    added = 0
    skipped = 0
    
    for number in bond_numbers:
        number = number.strip()
        if number:
            try:
                cursor.execute(
                    'INSERT INTO bonds (user_id, category, bond_number) VALUES (?, ?, ?)',
                    (user_id, category, number)
                )
                added += 1
            except sqlite3.IntegrityError:
                skipped += 1  # Duplicate
    
    conn.commit()
    conn.close()
    return {'added': added, 'skipped': skipped}

def get_user_bonds(user_id, category=None):
    """Get all bonds for a user, optionally filtered by category."""
    conn = get_db()
    cursor = conn.cursor()
    
    if category:
        cursor.execute(
            'SELECT * FROM bonds WHERE user_id = ? AND category = ? ORDER BY category, bond_number',
            (user_id, category)
        )
    else:
        cursor.execute(
            'SELECT * FROM bonds WHERE user_id = ? ORDER BY category, bond_number',
            (user_id,)
        )
    
    bonds = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return bonds

def delete_bond(user_id, bond_id):
    """Delete a specific bond."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM bonds WHERE id = ? AND user_id = ?', (bond_id, user_id))
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return deleted

def get_bond_counts(user_id):
    """Get count of bonds per category for a user."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT category, COUNT(*) as count 
        FROM bonds 
        WHERE user_id = ? 
        GROUP BY category
    ''', (user_id,))
    
    counts = {row['category']: row['count'] for row in cursor.fetchall()}
    conn.close()
    return counts

# Notification functions
def get_notification_settings(user_id):
    """Get user's notification settings."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT notifications_enabled FROM users WHERE id = ?', (user_id,))
    result = cursor.fetchone()
    conn.close()
    return bool(result['notifications_enabled']) if result else False

def update_notification_settings(user_id, enabled):
    """Update user's notification settings."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('UPDATE users SET notifications_enabled = ? WHERE id = ?', (1 if enabled else 0, user_id))
    conn.commit()
    conn.close()
    return True

def get_users_with_notifications():
    """Get all users who have notifications enabled and have bonds."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT DISTINCT u.id, u.username, u.email 
        FROM users u 
        INNER JOIN bonds b ON u.id = b.user_id 
        WHERE u.notifications_enabled = 1
    ''')
    users = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return users

def is_draw_processed(draw_date):
    """Check if a draw has already been processed."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT id FROM processed_draws WHERE draw_date = ?', (draw_date,))
    result = cursor.fetchone()
    conn.close()
    return result is not None

def mark_draw_processed(draw_date):
    """Mark a draw as processed."""
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute('INSERT INTO processed_draws (draw_date) VALUES (?)', (draw_date,))
        conn.commit()
    except sqlite3.IntegrityError:
        pass  # Already processed
    conn.close()

# Initialize database on import
if __name__ == '__main__':
    init_db()
