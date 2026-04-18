import os
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)
app.secret_key = os.urandom(24)  # Generate random secret key

DATABASE = 'intent_reality.db'

# Database helper functions
def get_db():
    """Create database connection"""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database with schema"""
    conn = get_db()
    conn.executescript('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            intent_text TEXT NOT NULL,
            category TEXT DEFAULT 'Other',
            estimated_minutes INTEGER NOT NULL,
            actual_minutes INTEGER,
            completion_status TEXT,
            notes TEXT,
            start_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            end_time TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
        
        CREATE INDEX IF NOT EXISTS idx_user_sessions ON sessions(user_id);
        CREATE INDEX IF NOT EXISTS idx_session_time ON sessions(start_time);
    ''')
    conn.commit()
    conn.close()

# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Routes
@app.route('/')
def index():
    """Homepage"""
    if 'user_id' in session:
        return redirect(url_for('new_session'))
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    """User registration"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm', '')
        
        # Validation
        if not username or not password:
            flash('Username and password are required.', 'danger')
            return render_template('register.html')
        
        if len(username) < 3:
            flash('Username must be at least 3 characters.', 'danger')
            return render_template('register.html')
        
        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
            return render_template('register.html')
        
        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return render_template('register.html')
        
        # Check if username exists
        conn = get_db()
        existing = conn.execute('SELECT id FROM users WHERE username = ?', (username,)).fetchone()
        
        if existing:
            flash('Username already taken.', 'danger')
            conn.close()
            return render_template('register.html')
        
        # Create user
        hash_pw = generate_password_hash(password)
        conn.execute('INSERT INTO users (username, hash) VALUES (?, ?)', (username, hash_pw))
        conn.commit()
        conn.close()
        
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        if not username or not password:
            flash('Please enter username and password.', 'danger')
            return render_template('login.html')
        
        conn = get_db()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()
        
        if user and check_password_hash(user['hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            flash(f'Welcome back, {user["username"]}!', 'success')
            return redirect(url_for('new_session'))
        else:
            flash('Invalid username or password.', 'danger')
            return render_template('login.html')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    """User logout"""
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/new', methods=['GET', 'POST'])
@login_required
def new_session():
    """Create new intent/session"""
    if request.method == 'POST':
        intent_text = request.form.get('intent_text', '').strip()
        category = request.form.get('category', 'Other')
        estimated_minutes = request.form.get('estimated_minutes', type=int)
        
        # Validation
        if not intent_text:
            flash('Please describe your intended task.', 'danger')
            return render_template('new.html')
        
        if not estimated_minutes or estimated_minutes <= 0:
            flash('Please enter a valid estimated time.', 'danger')
            return render_template('new.html')
        
        # Create session
        conn = get_db()
        cursor = conn.execute(
            'INSERT INTO sessions (user_id, intent_text, category, estimated_minutes) VALUES (?, ?, ?, ?)',
            (session['user_id'], intent_text, category, estimated_minutes)
        )
        session_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return redirect(url_for('timer', session_id=session_id))
    
    return render_template('new.html')

@app.route('/timer/<int:session_id>')
@login_required
def timer(session_id):
    """Active session timer"""
    conn = get_db()
    sess = conn.execute(
        'SELECT * FROM sessions WHERE id = ? AND user_id = ?',
        (session_id, session['user_id'])
    ).fetchone()
    conn.close()
    
    if not sess:
        flash('Session not found.', 'danger')
        return redirect(url_for('new_session'))
    
    if sess['end_time']:
        flash('This session has already ended.', 'warning')
        return redirect(url_for('history'))
        
    # Calculate elapsed time to support page refreshes
    try:
        start_dt = datetime.strptime(sess['start_time'], '%Y-%m-%d %H:%M:%S')
        elapsed_seconds = (datetime.utcnow() - start_dt).total_seconds()
    except (ValueError, TypeError):
        elapsed_seconds = 0
    
    return render_template('timer.html', session=sess, elapsed_seconds=elapsed_seconds)

@app.route('/finish/<int:session_id>', methods=['POST'])
@login_required
def finish_session(session_id):
    """End session and save reflection"""
    actual_minutes = request.form.get('actual_minutes', type=int)
    completion_status = request.form.get('completion_status', '')
    notes = request.form.get('notes', '').strip()
    
    if not actual_minutes or actual_minutes <= 0:
        flash('Invalid session duration.', 'danger')
        return redirect(url_for('timer', session_id=session_id))
    
    if completion_status not in ['Yes', 'Partially', 'No']:
        flash('Please select completion status.', 'danger')
        return redirect(url_for('timer', session_id=session_id))
    
    conn = get_db()
    # Verify ownership
    sess = conn.execute(
        'SELECT id FROM sessions WHERE id = ? AND user_id = ?',
        (session_id, session['user_id'])
    ).fetchone()
    
    if not sess:
        flash('Session not found.', 'danger')
        conn.close()
        return redirect(url_for('new_session'))
    
    # Update session
    conn.execute(
        '''UPDATE sessions 
           SET actual_minutes = ?, completion_status = ?, notes = ?, end_time = CURRENT_TIMESTAMP
           WHERE id = ?''',
        (actual_minutes, completion_status, notes, session_id)
    )
    conn.commit()
    conn.close()
    
    flash('Session completed! Nice work.', 'success')
    return redirect(url_for('history'))

@app.route('/history')
@login_required
def history():
    """View session history"""
    conn = get_db()
    sessions = conn.execute(
        '''SELECT * FROM sessions 
           WHERE user_id = ? AND end_time IS NOT NULL
           ORDER BY start_time DESC''',
        (session['user_id'],)
    ).fetchall()
    conn.close()
    
    return render_template('history.html', sessions=sessions)

@app.route('/dashboard')
@login_required
def dashboard():
    """Analytics and insights"""
    conn = get_db()
    
    # Get completed sessions
    sessions = conn.execute(
        '''SELECT * FROM sessions 
           WHERE user_id = ? AND end_time IS NOT NULL
           ORDER BY start_time DESC''',
        (session['user_id'],)
    ).fetchall()
    
    # Calculate statistics
    stats = {
        'total_sessions': len(sessions),
        'completed_count': 0,
        'partially_count': 0,
        'not_completed_count': 0,
        'total_time_spent': 0,
        'total_time_estimated': 0,
        'by_category': {}
    }
    
    for sess in sessions:
        # Completion stats
        if sess['completion_status'] == 'Yes':
            stats['completed_count'] += 1
        elif sess['completion_status'] == 'Partially':
            stats['partially_count'] += 1
        else:
            stats['not_completed_count'] += 1
        
        # Time stats
        stats['total_time_spent'] += sess['actual_minutes']
        stats['total_time_estimated'] += sess['estimated_minutes']
        
        # Category stats
        cat = sess['category']
        if cat not in stats['by_category']:
            stats['by_category'][cat] = {
                'count': 0,
                'completed': 0,
                'time_spent': 0,
                'time_estimated': 0
            }
        stats['by_category'][cat]['count'] += 1
        stats['by_category'][cat]['time_spent'] += sess['actual_minutes']
        stats['by_category'][cat]['time_estimated'] += sess['estimated_minutes']
        if sess['completion_status'] == 'Yes':
            stats['by_category'][cat]['completed'] += 1
    
    # Calculate averages
    if stats['total_sessions'] > 0:
        if stats['total_time_estimated'] > 0:
            stats['avg_overestimation'] = ((stats['total_time_spent'] - stats['total_time_estimated']) / 
                                           stats['total_time_estimated'] * 100)
        else:
            stats['avg_overestimation'] = 0 # Cannot calculate if estimated time is zero
        stats['completion_rate'] = (stats['completed_count'] / stats['total_sessions'] * 100)
    else:
        stats['avg_overestimation'] = 0
        stats['completion_rate'] = 0
        
    # Find most active category
    most_active_cat = None
    max_time = -1
    for cat, data in stats['by_category'].items():
        if data['time_spent'] > max_time:
            max_time = data['time_spent']
            most_active_cat = (cat, data)
    stats['most_active_category'] = most_active_cat
    
    conn.close()
    
    return render_template('dashboard.html', sessions=sessions, stats=stats)

@app.route('/api/stats')
@login_required
def api_stats():
    """API endpoint for chart data"""
    conn = get_db()
    sessions = conn.execute(
        '''SELECT * FROM sessions 
           WHERE user_id = ? AND end_time IS NOT NULL
           ORDER BY start_time ASC''',
        (session['user_id'],)
    ).fetchall()
    conn.close()
    
    # Prepare data for charts
    data = {
        'labels': [],
        'estimated': [],
        'actual': [],
        'completion': {
            'Yes': 0,
            'Partially': 0,
            'No': 0
        },
        'by_category': {}
    }
    
    for sess in sessions:
        # Time comparison data (limit to last 20 sessions)
        if len(data['labels']) < 20:
            data['labels'].append(sess['intent_text'][:20] + '...' if len(sess['intent_text']) > 20 else sess['intent_text'])
            data['estimated'].append(sess['estimated_minutes'])
            data['actual'].append(sess['actual_minutes'])
        
        # Completion data
        data['completion'][sess['completion_status']] += 1
        
        # Category data
        cat = sess['category']
        if cat not in data['by_category']:
            data['by_category'][cat] = 0
        data['by_category'][cat] += sess['actual_minutes']
    
    return jsonify(data)

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)
