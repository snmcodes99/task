# 🎯 Hybrid Task Management System

A full-stack task management application demonstrating integration between **C (DSA logic)**, **Flask (Python API)**, and **Vanilla JavaScript** frontend.

## 🏗️ Architecture

```
Frontend (HTML/CSS/JS)
    ↓ (fetch API)
Flask Backend (Python)
    ↓ (ctypes)
C Backend (.so library)
    ↓
SQLite3 Database
```

## ✨ Features

### Admin Dashboard
- ➕ Create departments
- 👥 Add faculty members
- 📋 Assign tasks with automatic workload balancing
- 📊 View organization hierarchy
- 📈 Monitor workload statistics

### Faculty Dashboard
- 📝 View assigned tasks
- 🔄 Update task status (Pending → In Progress → Done)
- 📊 Track task completion statistics

### Backend Features (C Layer)
- 🌳 Organization tree structure
- ⚖️ Automatic workload balancing (assigns to least loaded faculty)
- 💾 Direct SQLite operations
- 🔄 Shared database between Flask and C

## 📁 Project Structure

```
project_root/
├── backend_c/
│   ├── backend_interface.c    # C wrapper functions
│   ├── backend.so              # Compiled shared library
│   └── Makefile                # Build automation
│
├── flask_app/
│   ├── app.py                  # Flask application
│   ├── organization.db         # SQLite database
│   │
│   ├── templates/
│   │   ├── base.html
│   │   ├── login.html
│   │   ├── setup.html
│   │   ├── admin/
│   │   │   └── dashboard.html
│   │   └── faculty/
│   │       └── dashboard.html
│   │
│   └── static/
│       └── js/
│           ├── admin.js
│           └── faculty.js
│
├── requirements.txt
└── README.md
```

## 🚀 Setup Instructions

### Prerequisites
- GCC compiler
- Python 3.8+
- SQLite3 development libraries

```bash
# Ubuntu/Debian
sudo apt-get install gcc sqlite3 libsqlite3-dev python3-pip

# macOS
brew install gcc sqlite3
```

### Step 1: Compile C Backend

```bash
cd backend_c
make

# Or manually:
gcc -shared -fPIC -o backend.so backend_interface.c -lsqlite3
```

**Verify compilation:**
```bash
ls -lh backend.so
# Should show the compiled shared library
```

### Step 2: Install Python Dependencies

```bash
cd flask_app
pip install -r ../requirements.txt
```

### Step 3: Run the Application

```bash
python app.py
```

The server will start at `http://localhost:5000`

### Step 4: Initial Setup

1. Navigate to `http://localhost:5000/setup`
2. Create your admin account
3. Login with `admin@org.com` and your password

## 🔧 API Integration Example

### Flask → C Backend via ctypes

```python
# In Flask (app.py)
import ctypes

# Load C library
c_backend = ctypes.CDLL("./backend_c/backend.so")

# Define function signatures
c_backend.assign_task.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int, ctypes.c_int]
c_backend.assign_task.restype = ctypes.c_int

# Call C function
task_id = c_backend.assign_task(
    b"Task Title",
    b"Description",
    3,  # priority
    1   # department_id
)
```

### C Backend Functions

| Function | Purpose | Returns |
|----------|---------|---------|
| `init_backend()` | Initialize database | 0 on success |
| `add_department(name)` | Add department | department_id |
| `add_faculty(...)` | Add faculty member | faculty_id |
| `assign_task(...)` | Auto-assign task | task_id |
| `delete_task(id)` | Delete task | 0 on success |
| `get_hierarchy()` | Get org structure | JSON string |
| `get_workload_stats()` | Get statistics | JSON string |

## 📊 Database Schema

### Departments
```sql
CREATE TABLE departments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL
);
```

### Faculty
```sql
CREATE TABLE faculty (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    department_id INTEGER,
    FOREIGN KEY(department_id) REFERENCES departments(id)
);
```

### Tasks
```sql
CREATE TABLE tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    priority INTEGER DEFAULT 1,
    status TEXT DEFAULT 'Pending',
    faculty_id INTEGER,
    assigned_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(faculty_id) REFERENCES faculty(id)
);
```

## 🔄 Complete Workflow Example

### Assigning a Task

**1. Frontend (admin.js):**
```javascript
const response = await fetch('/admin/tasks/assign', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
        title: "Complete Project Report",
        description: "Prepare Q4 analysis",
        priority: 3,
        department_id: 1
    })
});
```

**2. Flask Backend (app.py):**
```python
@app.route('/admin/tasks/assign', methods=['POST'])
def assign_task():
    data = request.get_json()
    
    # Call C backend
    result = c_backend.assign_task(
        data['title'].encode('utf-8'),
        data['description'].encode('utf-8'),
        int(data['priority']),
        int(data['department_id'])
    )
    
    return jsonify({'success': True, 'task_id': result})
```

**3. C Backend (backend_interface.c):**
```c
int assign_task(const char* title, const char* description, 
                int priority, int dept_id) {
    // Find least loaded faculty
    int faculty_id = find_least_loaded_faculty(dept_id);
    
    // Insert task into SQLite
    const char* sql = "INSERT INTO tasks (...) VALUES (?, ?, ?, ?);";
    // Execute SQL and return task_id
}
```

**4. Database Update:**
- Task inserted into `tasks` table
- Auto-assigned to faculty with fewest active tasks
- Returned task_id sent back through the chain

## 🎨 Frontend Features

### Vanilla JavaScript
- No frameworks required
- Pure `fetch()` API for AJAX
- Real-time updates
- Responsive design

### Dynamic Updates
```javascript
// Auto-refresh every 30 seconds
setInterval(loadStats, 30000);
```

## 🔒 Security Notes

**For Production:**
1. Change `app.secret_key` in `app.py`
2. Use environment variables for sensitive data
3. Implement proper password hashing (bcrypt/argon2)
4. Add CSRF protection
5. Use HTTPS
6. Add input validation and sanitization

## 🐛 Troubleshooting

### C Library not found
```bash
# Check library path
export LD_LIBRARY_PATH=$LD_LIBRARY_PATH:./backend_c
```

### Database locked error
```bash
# Reset database
rm flask_app/organization.db
# Restart application
```

### Compilation errors
```bash
# Check SQLite3 development libraries
pkg-config --libs sqlite3
```

## 📝 Usage Examples

### Add Department
```bash
curl -X POST http://localhost:5000/admin/departments/add \
  -H "Content-Type: application/json" \
  -d '{"name": "Computer Science"}'
```

### Assign Task
```bash
curl -X POST http://localhost:5000/admin/tasks/assign \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Review Code",
    "description": "Review pull requests",
    "priority": 2,
    "department_id": 1
  }'
```

### Update Task Status
```bash
curl -X PUT http://localhost:5000/faculty/tasks/1/status \
  -H "Content-Type: application/json" \
  -d '{"status": "In Progress"}'
```

## 🎓 Learning Outcomes

This project demonstrates:
- ✅ C/Python integration via ctypes
- ✅ Shared library compilation
- ✅ RESTful API design
- ✅ Database operations from C
- ✅ Frontend-backend communication
- ✅ Workload balancing algorithms
- ✅ Role-based access control

## 📄 License

MIT License - Free to use for educational purposes

## 🤝 Contributing

Feel free to submit issues and enhancement requests!

---

**Built with** ❤️ **using C, Python, and JavaScript**