// ==============================
// Admin Dashboard JS (updated for HTML inputs)
// ==============================

// --- Run when page loads ---
window.addEventListener("DOMContentLoaded", () => {
    loadDepartments();
    loadFaculty();
    loadStats();
    loadHierarchy();
});

// ==============================
// Helper Alert Function
// ==============================
function showMessage(msg, type = "success") {
    const box = document.getElementById("alertBox");
    if (!box) return alert(msg); // fallback if alertBox not found

    box.innerText = msg;
    box.style.background = type === "error" ? "#e53e3e" : "#38a169";
    box.style.color = "white";
    box.style.padding = "10px 15px";
    box.style.borderRadius = "5px";
    box.style.display = "block";

    setTimeout(() => (box.style.display = "none"), 3000);
}

// ==============================
// Department Management
// ==============================

async function loadDepartments() {
    try {
        const res = await fetch("/admin/departments");
        const data = await res.json();

        const deptSelects = [document.getElementById("facultyDept"), document.getElementById("taskDept")];
        deptSelects.forEach((select) => {
            if (!select) return;
            select.innerHTML = '<option value="">Select Department</option>';
            data.forEach((d) => {
                const opt = document.createElement("option");
                opt.value = d.id;
                opt.textContent = d.name;
                select.appendChild(opt);
            });
        });
    } catch (err) {
        console.error("Failed to load departments", err);
    }
}

async function addDepartment() {
    const name = document.getElementById("deptName").value.trim();
    if (!name) {
        showMessage("Please enter a department name!", "error");
        return;
    }

    try {
        const res = await fetch("/admin/departments/add", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ name }),
        });

        const data = await res.json();
        if (data.success) {
            showMessage(`✅ Department "${name}" added successfully!`);
            document.getElementById("deptName").value = "";
            loadDepartments();
        } else {
            showMessage(`❌ ${data.error || "Failed to add department"}`, "error");
        }
    } catch (err) {
        showMessage("Error: " + err.message, "error");
    }
}

// ==============================
// Faculty Management
// ==============================

async function loadFaculty() {
    try {
        const res = await fetch("/admin/faculty");
        const data = await res.json();
        console.log("Faculty data:", data);
    } catch (err) {
        console.error("Failed to load faculty", err);
    }
}

async function addFaculty() {
    const name = document.getElementById("facultyName").value.trim();
    const email = document.getElementById("facultyEmail").value.trim();
    const password = document.getElementById("facultyPassword").value.trim();
    const deptId = document.getElementById("facultyDept").value;

    if (!name || !email || !password || !deptId) {
        showMessage("All faculty fields are required!", "error");
        return;
    }

    try {
        const res = await fetch("/admin/faculty/add", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ name, email, password, department_id: parseInt(deptId) }),
        });

        const data = await res.json();
        if (data.success) {
            showMessage(`✅ Faculty "${name}" added successfully!`);
            document.getElementById("facultyName").value = "";
            document.getElementById("facultyEmail").value = "";
            document.getElementById("facultyPassword").value = "";
            document.getElementById("facultyDept").value = "";
            loadFaculty();
        } else {
            showMessage(`❌ ${data.error || "Failed to add faculty"}`, "error");
        }
    } catch (err) {
        showMessage("Error: " + err.message, "error");
    }
}

// ==============================
// Task Management
// ==============================

async function assignTask() {
    const title = document.getElementById("taskTitle").value.trim();
    const description = document.getElementById("taskDesc").value.trim();
    const priority = document.getElementById("taskPriority").value;
    const deptId = document.getElementById("taskDept").value;

    if (!title || !deptId) {
        showMessage("Please fill Task Title and select Department!", "error");
        return;
    }

    try {
        const res = await fetch("/admin/tasks/assign", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                title,
                description,
                priority: parseInt(priority),
                department_id: parseInt(deptId),
            }),
        });

        const data = await res.json();
        if (data.success) {
            showMessage(`✅ Task "${title}" assigned successfully!`);
            document.getElementById("taskTitle").value = "";
            document.getElementById("taskDesc").value = "";
            document.getElementById("taskPriority").value = "1";
            document.getElementById("taskDept").value = "";
            loadStats();
        } else {
            showMessage(`❌ ${data.error || "Failed to assign task"}`, "error");
        }
    } catch (err) {
        showMessage("Error: " + err.message, "error");
    }
}

// ==============================
// Organization & Stats
// ==============================

async function loadHierarchy() {
    const container = document.getElementById("hierarchy");
    if (!container) return;
    container.innerHTML = "<p>Loading hierarchy...</p>";

    try {
        const res = await fetch("/admin/hierarchy");
        const data = await res.json();

        if (!data.length) {
            container.innerHTML = "<p>No hierarchy data available.</p>";
            return;
        }

        container.innerHTML = "";
        data.forEach((dept) => {
            const div = document.createElement("div");
            div.className = "dept-block";
            div.innerHTML = `<h4>${dept.name}</h4>`;

            const ul = document.createElement("ul");
            (dept.faculty || []).forEach((f) => {
                const li = document.createElement("li");
                li.textContent = `${f.name} (${f.tasks} tasks)`;
                ul.appendChild(li);
            });

            div.appendChild(ul);
            container.appendChild(div);
        });
    } catch (err) {
        container.innerHTML = "<p>Error loading hierarchy.</p>";
    }
}

async function loadStats() {
    try {
        const res = await fetch("/admin/workload-stats");
        const data = await res.json();

        document.getElementById("totalFaculty").textContent = data.total_faculty ?? "-";
        document.getElementById("activeTasks").textContent = data.active_tasks ?? "-";
        document.getElementById("avgTasks").textContent = data.avg_tasks?.toFixed(2) ?? "-";
    } catch (err) {
        console.error("Error loading stats", err);
    }
}
