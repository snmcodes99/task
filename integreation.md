# 🔗 Complete Integration Guide

## Full Stack Flow: Frontend → Flask → C → Database

This document traces a complete request through all layers of the application.

---

## 📋 Example: Assigning a Task

### Step 1: User Action (Frontend)

**File:** `static/js/admin.js`

```javascript
async function assignTask() {
    const title = document.getElementById('taskTitle').value;
    const description = document.getElementById('taskDesc').value;
    const priority = document.getElementById('taskPriority').value;
    const department_id = document.getElementById('taskDept').value;
    
    const response = await fetch('/admin/tasks/assign', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ 
            title, 
            description, 
            priority, 
            department_id 
        })
    });
    
    const data = await response.json();
    // Handle response
}
```

**What happens:**
- User fills form on admin dashboard
- JavaScript captures form data
- Sends POST request to Flask backend
- Waits for response

---

### Step 2: Flask Receives Request

**File:** `flask_app/app.py`

```python
@app.route('/admin/tasks/assign', methods=['POST'])
@login_required
@admin_required
def assign_task():
    # Get JSON data from request
    data = request.get_json()
    title = data.get('title')
    description = data.get('description', '')
    priority = data.get('priority', 1)
    dept_id = data.get('department_id')
    
    # Validate input
    if not all([title, dept_id]):
        return jsonify({'error': 'Title and department required'}), 400
    
    # Call C backend via ctypes
    result = c_backend.assign_task(
        title.encode('utf-8'),           # Convert to bytes
        description.encode('utf-8'),     # Convert to bytes
        int(priority),                   # Ensure integer
        int(dept_id)                     # Ensure integer
    )
    
    # Check result
    if result > 0:
        return jsonify({
            'success': True, 
            'task_id': result, 
            'message': 'Task assigned to least loaded faculty'
        })
    else:
        return jsonify({'error': 'Failed to assign task'}), 500
```

**What happens:**
- Flask route receives HTTP POST
- Validates user is admin
- Extracts JSON data
- Converts Python strings to C-compatible bytes
- Calls C function via ctypes
- Returns JSON response

---

### Step 3: C Backend Processes Request

**File:** `backend_c/backend_interface.c`

```c
int assign_task(const char* title, const char* description, 
                int priority, int dept_id) {
    if (!db) return -1;
    
    // STEP 3A: Find least loaded faculty
    int faculty_id = find_least_loaded_faculty(dept_id);
    if (faculty_id == -1) {
        fprintf(stderr, "No faculty found in department %d\n", dept_id);
        return -1;
    }
    
    // STEP 3B: Insert task into database
    const char* sql = 
        "INSERT INTO tasks (title, description, priority, faculty_id) "
        "VALUES (?, ?, ?, ?);";
    
    sqlite3_stmt* stmt;
    int rc = sqlite3_prepare_v2(db, sql, -1, &stmt, NULL);
    if (rc != SQLITE_OK) {
        return -1;
    }
    
    // Bind parameters
    sqlite3_bind_text(stmt, 1, title, -1, SQLITE_STATIC);
    sqlite3_bind_text(stmt, 2, description, -1, SQLITE_STATIC);
    sqlite3_bind_int(stmt, 3, priority);
    sqlite3_bind_int(stmt, 4, faculty_id);
    
    // Execute
    rc = sqlite3_step(stmt);
    sqlite3_finalize(stmt);
    
    if (rc != SQLITE_DONE) {
        return -1;
    }
    
    // Return new task ID
    return (int)sqlite3_last_insert_rowid(db);
}
```

**What happens:**
- C function receives parameters from Flask
- Finds faculty with least workload (DSA algorithm)
- Prepares SQL statement
- Inserts task into SQLite database
- Returns task_id to Flask

---

### Step 3A: Workload Balancing (DSA Logic)

**File:** `backend_c/backend_interface.c`

```c
int find_least_loaded_faculty(int dept_id) {
    if (!db) return -1;
    
    // Query to find faculty with fewest active tasks
    const char* sql = 
        "SELECT f.id, COUNT(t.id) as task_count "
        "FROM faculty f "
        "LEFT JOIN tasks t ON f.id = t.faculty_id AND t.status != 'Done' "
        "WHERE f.department_id = ? "
        "GROUP BY f.id "
        "ORDER BY task_count ASC "    // Least loaded first
        "LIMIT 1;";
    
    sqlite3_stmt* stmt;
    int rc = sqlite3_prepare_v2(db, sql, -1, &stmt, NULL);
    if (rc != SQLITE_OK) {
        return -1;
    }
    
    sqlite3_bind_int(stmt, 1, dept_id);
    
    int faculty_id = -1;
    if (sqlite3_step(stmt) == SQLITE_ROW) {
        faculty_id = sqlite3_column_int(stmt, 0);
    }
    
    sqlite3_finalize(stmt);
    return faculty_id;
}
```

**Algorithm:**
1. Join faculty and tasks tables
2. Count active tasks per faculty
3. Filter by department
4. Sort by task count (ascending)
5. Return faculty with minimum load

---

### Step 4: Database Operation

**SQLite Database:** `organization.db`

```sql
-- Before assignment:
SELECT f.name, COUNT(t.id) as tasks 
FROM faculty f 
LEFT JOIN tasks t ON f.id = t.faculty_id 
WHERE f.department_id = 1 AND t.status != 'Done'
GROUP BY f.id;

-- Results:
-- Alice Johnson  | 2 tasks  ← SELECTED (least loaded)
-- Bob Smith      | 5 tasks
-- Carol Davis    | 3 tasks

-- After assignment:
INSERT INTO tasks 
  (title, description, priority, faculty_id) 
VALUES 
  ('Complete Report', 'Q4 Analysis', 3, 1);

-- New state:
-- Alice Johnson  | 3 tasks
-- Bob Smith      | 5 tasks
-- Carol Davis    | 3 tasks
```

---

### Step 5: Response Chain (Return Path)

**C → Flask → Frontend**

```
C Backend:
    return task_id = 42;
    ↓
Flask Backend:
    result = 42
    return jsonify({'success': True, 'task_id': 42})
    ↓
Frontend JavaScript:
    const data = await response.json();
    // data = {success: true, task_id: 42}
    showAlert('Task assigned to least loaded faculty!');
    loadHierarchy(); // Refresh UI
```

---

## 🔄 Data Flow Diagram

```
┌─────────────────┐
│   User clicks   │
│  "Assign Task"  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   admin.js      │ ← JavaScript captures form data
│  assignTask()   │
└────────┬────────┘
         │ fetch('/admin/tasks/assign', {...})
         ▼
┌─────────────────┐
│   Flask app.py  │ ← Python validates & routes
│  @app.route()   │
└────────┬────────┘
         │ c_backend.assign_task(...)
         ▼
┌─────────────────┐
│ backend.so (C)  │ ← C executes DSA logic
│  assign_task()  │
└────────┬────────┘
         │ find_least_loaded_faculty()
         ▼
┌─────────────────┐
│  SQLite Query   │ ← Database finds least loaded
│  JOIN + ORDER   │
└────────┬────────┘
         │ faculty_id = 1
         ▼
┌─────────────────┐
│  SQLite Insert  │ ← Database stores task
│  INSERT INTO    │
└────────┬────────┘
         │ task_id = 42
         ▼
┌─────────────────┐
│   Return to C   │ ← C returns task_id
└────────┬────────┘
         │ return 42;
         ▼
┌─────────────────┐
│  Return to Flask│ ← Flask wraps in JSON
└────────┬────────┘
         │ {'success': true, 'task_id': 42}
         ▼
┌─────────────────┐
│  Return to JS   │ ← JavaScript updates UI
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   UI Updates    │
│ "Task assigned!"│
└─────────────────┘
```

---

## 🧪 Testing the Integration

### 1. Test C Backend Independently

```c
// test_backend.c
#include <stdio.h>

int main() {
    init_backend();
    
    int dept_id = add_department("Engineering");
    printf("Created department: %d\n", dept_id);
    
    int fac_id = add_faculty("John Doe", "john@org.com", "pass123", dept_id);
    printf("Created faculty: %d\n", fac_id);
    
    int task_id = assign_task("Test Task", "Description", 2, dept_id);
    printf("Created task: %d\n", task_id);
    
    cleanup_backend();
    return 0;
}

// Compile and test:
// gcc -o test_backend test_backend.c backend_interface.c -lsqlite3
// ./test_backend
```

### 2. Test Flask API with curl

```bash
# Start Flask server
python app.py

# In another terminal:

# Test department creation
curl -X POST http://localhost:5000/admin/departments/add \
  -H "Content-Type: application/json" \
  -d '{"name": "Engineering"}'

# Test task assignment
curl -X POST http://localhost:5000/admin/tasks/assign \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Test Task",
    "description": "Test Description",
    "priority": 2,
    "department_id": 1
  }'
```

### 3. Test Full Stack Flow

```javascript
// Browser console
async function testFlow() {
    // 1. Add department
    let resp = await fetch('/admin/departments/add', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({name: 'Test Dept'})
    });
    console.log('Department:', await resp.json());
    
    // 2. Add faculty
    resp = await fetch('/admin/faculty/add', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
            name: 'Test Faculty',
            email: 'test@org.com',
            password: 'test123',
            department_id: 1
        })
    });
    console.log('Faculty:', await resp.json());
    
    // 3. Assign task
    resp = await fetch('/admin/tasks/assign', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
            title: 'Test Task',
            description: 'Testing',
            priority: 3,
            department_id: 1
        })
    });
    console.log('Task:', await resp.json());
}

testFlow();
```

---

## 🔍 Debugging Tips

### Check C Backend

```c
// Add debug prints in backend_interface.c
printf("[DEBUG] assign_task called: title=%s, dept=%d\n", title, dept_id);
printf("[DEBUG] Found faculty_id: %d\n", faculty_id);
printf("[DEBUG] Task created with id: %d\n", task_id);
```

### Check Flask Layer

```python
# Add logging in app.py
import logging
logging.basicConfig(level=logging.DEBUG)

@app.route('/admin/tasks/assign', methods=['POST'])
def assign_task():
    data = request.get_json()
    app.logger.debug(f"Received data: {data}")
    
    result = c_backend.assign_task(...)
    app.logger.debug(f"C backend returned: {result}")
```

### Check Database

```bash
# Open database
sqlite3 flask_app/organization.db

# Check tables
.tables

# View tasks
SELECT t.*, f.name as faculty_name 
FROM tasks t 
JOIN faculty f ON t.faculty_id = f.id;

# Check workload distribution
SELECT f.name, COUNT(t.id) as task_count
FROM faculty f
LEFT JOIN tasks t ON f.id = t.faculty_id
GROUP BY f.id;
```

---

## 🎯 Key Integration Points

| Layer | Technology | Responsibility |
|-------|-----------|----------------|
| **Frontend** | Vanilla JS | User interaction, form handling, display |
| **API Gateway** | Flask | Routing, authentication, data serialization |
| **Business Logic** | C (.so) | DSA algorithms, workload balancing |
| **Persistence** | SQLite3 | Data storage, querying |

### Why This Architecture?

1. **C for Performance**: DSA operations run at native speed
2. **Flask for Web**: Easy REST API development
3. **Shared Database**: Single source of truth
4. **Vanilla JS**: No framework overhead, pure web standards

---

## 📚 Further Enhancements

- Add WebSockets for real-time updates
- Implement Redis caching for hierarchy
- Add more DSA algorithms (task scheduling, priority queues)
- Create C++ wrapper for object-oriented design
- Add GraphQL API layer
- Implement task dependencies (graph algorithms)

---

**This architecture demonstrates enterprise-level integration patterns while maintaining simplicity and clarity.**