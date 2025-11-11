"""
Flask Backend with C Integration via ctypes
Task Management System with Admin and Faculty Roles
"""

from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import sqlite3
import ctypes
import os
import json
from functools import wraps
from datetime import datetime
import hashlib

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-in-production'  # Change this!

# ===========================
# C Backend Integration
# ===========================

# Load the C shared library
# lib_path = os.path.join(os.path.dirname(__file__), '..', 'backend_c', 'backend.so')
if os.name == 'nt':  # Windows
    lib_path = os.path.join(os.path.dirname(__file__), '..', 'backend_c', 'backend.dll')
else:                # Linux/Mac
    lib_path = os.path.join(os.path.dirname(__file__), '..', 'backend_c', 'backend.so')

c_backend = ctypes.CDLL(lib_path)

c_backend = ctypes.CDLL(lib_path)

# Define function signatures
c_backend.init_backend.argtypes = []
c_backend.init_backend.restype = ctypes.c_int

c_backend.add_department.argtypes = [ctypes.c_char_p]
c_backend.add_department.restype = ctypes.c_int

c_backend.add_faculty.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int]
c_backend.add_faculty.restype = ctypes.c_int

c_backend.assign_task.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int, ctypes.c_int]
c_backend.assign_task.restype = ctypes.c_int

c_backend.delete_task.argtypes = [ctypes.c_int]
c_backend.delete_task.restype = ctypes.c_int

c_backend.get_hierarchy.argtypes = []
c_backend.get_hierarchy.restype = ctypes.c_char_p

c_backend.get_workload_stats.argtypes = []
c_backend.get_workload_stats.restype = ctypes.c_char_p

c_backend.cleanup_backend.argtypes = []
c_backend.cleanup_backend.restype = None

# Initialize backend
if c_backend.init_backend() != 0:
    raise Exception("Failed to initialize C backend")

# ===========================
# Database Helper
# ===========================

DB_PATH = 'organization.db'

def get_db():
    """Get database connection"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password):
    """Simple password hashing"""
    return hashlib.sha256(password.encode()).hexdigest()

# ===========================
# Authentication Decorators
# ===========================

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'admin':
            return jsonify({'error': 'Admin access required'}), 403
        return f(*args, **kwargs)
    return decorated_function

def faculty_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'faculty':
            return jsonify({'error': 'Faculty access required'}), 403
        return f(*args, **kwargs)
    return decorated_function

# ===========================
# Authentication Routes
# ===========================

@app.route('/')
def index():
    if 'user_id' in session:
        if session['role'] == 'admin':
            return redirect(url_for('admin_dashboard'))
        else:
            return redirect(url_for('faculty_dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        return render_template('login.html')
    
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')
    
    if not email or not password:
        return jsonify({'error': 'Email and password required'}), 400
    
    # Check if admin
    if email == 'admin@org.com':
        conn = get_db()
        cur = conn.execute('SELECT * FROM faculty WHERE email = ? LIMIT 1', (email,))
        admin = cur.fetchone()
        conn.close()
        
        if admin and admin['password'] == hash_password(password):
            session['user_id'] = admin['id']
            session['role'] = 'admin'
            session['name'] = admin['name']
            return jsonify({'success': True, 'role': 'admin', 'redirect': '/admin/dashboard'})
    
    # Check faculty
    conn = get_db()
    cur = conn.execute('SELECT * FROM faculty WHERE email = ?', (email,))
    user = cur.fetchone()
    conn.close()
    
    if user and user['password'] == hash_password(password):
        session['user_id'] = user['id']
        session['role'] = 'faculty'
        session['name'] = user['name']
        return jsonify({'success': True, 'role': 'faculty', 'redirect': '/faculty/dashboard'})
    
    return jsonify({'error': 'Invalid credentials'}), 401

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/setup', methods=['GET', 'POST'])
def setup():
    """Initial setup to create admin account"""
    if request.method == 'GET':
        return render_template('setup.html')
    
    data = request.get_json()
    name = data.get('name')
    email = data.get('email', 'admin@org.com')
    password = data.get('password')
    
    if not name or not password:
        return jsonify({'error': 'Name and password required'}), 400
    
    # Create admin department first
    dept_id = c_backend.add_department(b"Administration")
    
    # Add admin user
    result = c_backend.add_faculty(
        name.encode('utf-8'),
        email.encode('utf-8'),
        hash_password(password).encode('utf-8'),
        dept_id
    )
    
    if result > 0:
        return jsonify({'success': True, 'message': 'Admin account created'})
    else:
        return jsonify({'error': 'Failed to create admin'}), 500

# ===========================
# Admin Routes
# ===========================

@app.route('/admin/dashboard')
@login_required
@admin_required
def admin_dashboard():
    return render_template('admin/dashboard.html', user=session)

@app.route('/admin/departments', methods=['GET'])
@login_required
@admin_required
def get_departments():
    """Get all departments"""
    conn = get_db()
    cur = conn.execute('SELECT * FROM departments ORDER BY name')
    departments = [dict(row) for row in cur.fetchall()]
    conn.close()
    return jsonify(departments)

@app.route('/admin/departments/add', methods=['POST'])
@login_required
@admin_required
def add_department():
    """Add new department using C backend"""
    data = request.get_json()
    dept_name = data.get('name')
    
    if not dept_name:
        return jsonify({'error': 'Department name required'}), 400
    
    result = c_backend.add_department(dept_name.encode('utf-8'))
    
    if result > 0:
        return jsonify({'success': True, 'id': result, 'message': 'Department added'})
    else:
        return jsonify({'error': 'Failed to add department'}), 500

@app.route('/admin/faculty', methods=['GET'])
@login_required
@admin_required
def get_faculty():
    """Get all faculty members"""
    conn = get_db()
    cur = conn.execute('''
        SELECT f.*, d.name as department_name,
               COUNT(t.id) as task_count
        FROM faculty f
        LEFT JOIN departments d ON f.department_id = d.id
        LEFT JOIN tasks t ON f.id = t.faculty_id AND t.status != 'Done'
        GROUP BY f.id
        ORDER BY f.name
    ''')
    faculty = [dict(row) for row in cur.fetchall()]
    conn.close()
    return jsonify(faculty)

@app.route('/admin/faculty/add', methods=['POST'])
@login_required
@admin_required
def add_faculty():
    """Add new faculty member using C backend"""
    data = request.get_json()
    name = data.get('name')
    email = data.get('email')
    password = data.get('password')
    dept_id = data.get('department_id')
    
    if not all([name, email, password, dept_id]):
        return jsonify({'error': 'All fields required'}), 400
    
    result = c_backend.add_faculty(
        name.encode('utf-8'),
        email.encode('utf-8'),
        hash_password(password).encode('utf-8'),
        int(dept_id)
    )
    
    if result > 0:
        return jsonify({'success': True, 'id': result, 'message': 'Faculty added'})
    else:
        return jsonify({'error': 'Failed to add faculty (email might exist)'}), 500

@app.route('/admin/tasks/assign', methods=['POST'])
@login_required
@admin_required
def assign_task():
    """Assign task using C backend (auto-balances workload)"""
    data = request.get_json()
    title = data.get('title')
    description = data.get('description', '')
    priority = data.get('priority', 1)
    dept_id = data.get('department_id')

    # Validation
    if not title or not dept_id:
        return jsonify({'error': 'Title and Department ID are required'}), 400

    # Call C backend
    result = c_backend.assign_task(
        title.encode('utf-8'),
        description.encode('utf-8'),
        int(priority),
        int(dept_id)
    )

    # Handle backend responses clearly
    if result == -1:
        return jsonify({
            'error': f'No faculty found in department {dept_id}. Please add a faculty member first.'
        }), 400

    elif result == -2:
        return jsonify({
            'error': 'Database error occurred while assigning the task.'
        }), 500

    elif result > 0:
        return jsonify({
            'success': True,
            'task_id': result,
            'message': '✅ Task successfully assigned to the least-loaded faculty.'
        })

    else:
        return jsonify({'error': 'Unknown backend error.'}), 500

@app.route('/admin/tasks/<int:task_id>', methods=['DELETE'])
@login_required
@admin_required
def delete_task_route(task_id):
    """Delete task using C backend"""
    result = c_backend.delete_task(task_id)
    
    if result == 0:
        return jsonify({'success': True, 'message': 'Task deleted'})
    else:
        return jsonify({'error': 'Failed to delete task'}), 500

@app.route('/admin/hierarchy', methods=['GET'])
@login_required
@admin_required
def get_hierarchy():
    """Get organization hierarchy from C backend"""
    json_str = c_backend.get_hierarchy()
    
    if json_str:
        hierarchy = json.loads(json_str.decode('utf-8'))
        return jsonify(hierarchy)
    else:
        return jsonify([])

@app.route('/admin/workload-stats', methods=['GET'])
@login_required
@admin_required
def get_workload_stats_route():
    """Get workload statistics from C backend"""
    json_str = c_backend.get_workload_stats()
    
    if json_str:
        stats = json.loads(json_str.decode('utf-8'))
        return jsonify(stats)
    else:
        return jsonify({'error': 'Failed to get stats'}), 500

# ===========================
# Faculty Routes
# ===========================

@app.route('/faculty/dashboard')
@login_required
@faculty_required
def faculty_dashboard():
    return render_template('faculty/dashboard.html', user=session)

@app.route('/faculty/tasks', methods=['GET'])
@login_required
@faculty_required
def get_my_tasks():
    """Get tasks assigned to logged-in faculty"""
    faculty_id = session['user_id']
    
    conn = get_db()
    cur = conn.execute('''
        SELECT * FROM tasks 
        WHERE faculty_id = ? 
        ORDER BY 
            CASE status 
                WHEN 'Pending' THEN 1 
                WHEN 'In Progress' THEN 2 
                WHEN 'Done' THEN 3 
            END,
            priority DESC,
            assigned_date DESC
    ''', (faculty_id,))
    
    tasks = [dict(row) for row in cur.fetchall()]
    conn.close()
    
    return jsonify(tasks)

@app.route('/faculty/tasks/<int:task_id>/status', methods=['PUT'])
@login_required
@faculty_required
def update_task_status(task_id):
    """Update task status (Pending → In Progress → Done)"""
    faculty_id = session['user_id']
    data = request.get_json()
    new_status = data.get('status')
    
    if new_status not in ['Pending', 'In Progress', 'Done']:
        return jsonify({'error': 'Invalid status'}), 400
    
    conn = get_db()
    
    # Verify task belongs to this faculty
    cur = conn.execute('SELECT faculty_id FROM tasks WHERE id = ?', (task_id,))
    task = cur.fetchone()
    
    if not task or task['faculty_id'] != faculty_id:
        conn.close()
        return jsonify({'error': 'Task not found or unauthorized'}), 404
    
    # Update status
    conn.execute('UPDATE tasks SET status = ? WHERE id = ?', (new_status, task_id))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Status updated'})

# ===========================
# Cleanup on Shutdown
# ===========================

@app.teardown_appcontext
def cleanup(error):
    """Clean up resources"""
    # Database connections are closed per-request
    pass

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)