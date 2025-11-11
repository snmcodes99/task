// Faculty Dashboard JavaScript
// Handles task viewing and status updates

// Utility function to show alerts
function showAlert(message, type = 'success') {
    const alertBox = document.getElementById('alertBox');
    alertBox.className = `alert alert-${type}`;
    alertBox.textContent = message;
    alertBox.style.display = 'block';
    
    setTimeout(() => {
        alertBox.style.display = 'none';
    }, 3000);
}

// Load all tasks for logged-in faculty
async function loadTasks() {
    const container = document.getElementById('tasksContainer');
    container.innerHTML = '<div class="loading">Loading tasks...</div>';
    
    try {
        const response = await fetch('/faculty/tasks');
        const tasks = await response.json();
        
        if (tasks.length === 0) {
            container.innerHTML = '<p style="text-align: center; color: #718096; padding: 2rem;">No tasks assigned yet. Your admin will assign tasks soon!</p>';
            updateCounts(0, 0, 0);
            return;
        }
        
        // Update counts
        const pending = tasks.filter(t => t.status === 'Pending').length;
        const progress = tasks.filter(t => t.status === 'In Progress').length;
        const done = tasks.filter(t => t.status === 'Done').length;
        updateCounts(pending, progress, done);
        
        // Render tasks
        let html = '';
        tasks.forEach(task => {
            html += renderTask(task);
        });
        
        container.innerHTML = html;
    } catch (error) {
        container.innerHTML = '<p style="color: #e53e3e; text-align: center;">Failed to load tasks. Please refresh.</p>';
        console.error('Failed to load tasks:', error);
    }
}

// Update task counts
function updateCounts(pending, progress, done) {
    document.getElementById('pendingCount').textContent = pending;
    document.getElementById('progressCount').textContent = progress;
    document.getElementById('doneCount').textContent = done;
}

// Render a single task card
function renderTask(task) {
    const priorityClass = task.priority === 3 ? 'priority-high' : 
                         task.priority === 2 ? 'priority-medium' : 'priority-low';
    const priorityText = task.priority === 3 ? 'High' : 
                        task.priority === 2 ? 'Medium' : 'Low';
    
    const statusBadgeClass = task.status === 'Pending' ? 'badge-pending' :
                             task.status === 'In Progress' ? 'badge-progress' : 'badge-done';
    
    const date = new Date(task.assigned_date).toLocaleDateString();
    
    // Determine available actions based on current status
    let actions = '';
    if (task.status === 'Pending') {
        actions = `<button class="task-btn btn" onclick="updateStatus(${task.id}, 'In Progress')">▶️ Start Task</button>`;
    } else if (task.status === 'In Progress') {
        actions = `
            <button class="task-btn btn-secondary" onclick="updateStatus(${task.id}, 'Done')">✅ Mark as Done</button>
            <button class="task-btn" style="background: #ed8936; color: white;" onclick="updateStatus(${task.id}, 'Pending')">⏸️ Pause</button>
        `;
    } else {
        actions = `<button class="task-btn" style="background: #a0aec0; color: white;" onclick="updateStatus(${task.id}, 'In Progress')">🔄 Reopen</button>`;
    }
    
    return `
        <div class="task-card ${priorityClass}">
            <div class="task-header">
                <div class="task-title">${task.title}</div>
                <span class="badge ${statusBadgeClass}">${task.status}</span>
            </div>
            
            <div class="task-meta">
                <span class="badge" style="background: #e2e8f0; color: #2d3748;">
                    Priority: ${priorityText}
                </span>
                <span class="badge" style="background: #e2e8f0; color: #2d3748;">
                    📅 ${date}
                </span>
            </div>
            
            ${task.description ? `<div class="task-description">${task.description}</div>` : ''}
            
            <div class="task-actions">
                ${actions}
            </div>
        </div>
    `;
}

// Update task status
async function updateStatus(taskId, newStatus) {
    try {
        const response = await fetch(`/faculty/tasks/${taskId}/status`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ status: newStatus })
        });
        
        const data = await response.json();
        
        if (data.success) {
            showAlert(`Task updated to: ${newStatus}`);
            loadTasks(); // Reload to show updated status
        } else {
            showAlert(data.error || 'Failed to update status', 'error');
        }
    } catch (error) {
        showAlert('Connection error', 'error');
        console.error('Failed to update status:', error);
    }
}