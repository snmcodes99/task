/*
 * Backend Interface for Flask Integration
 * Exposes C functions as a shared library (.dll or .so)
 * Compile (Windows):
 *   gcc backend_interface.c sqlite3.c -shared -o backend.dll -m64
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "sqlite3.h"

#define DB_PATH "organization.db"

// ===========================
// Data Structures
// ===========================
typedef struct Faculty {
    int id;
    char name[100];
    char email[100];
    char department[100];
    int task_count;
    struct Faculty* next;
} Faculty;

typedef struct Department {
    int id;
    char name[100];
    Faculty* faculty_head;
    struct Department* next;
} Department;

typedef struct Task {
    int id;
    char title[200];
    char description[500];
    int priority;
    char status[20];
    int faculty_id;
    char assigned_date[50];
} Task;

static sqlite3* db = NULL;

// ===========================
// Database Setup
// ===========================
int init_backend() {
    int rc = sqlite3_open(DB_PATH, &db);
    if (rc != SQLITE_OK) {
        fprintf(stderr, "Cannot open database: %s\n", sqlite3_errmsg(db));
        return -1;
    }

    const char* sql_departments =
        "CREATE TABLE IF NOT EXISTS departments ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "name TEXT UNIQUE NOT NULL);";

    const char* sql_faculty =
        "CREATE TABLE IF NOT EXISTS faculty ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "name TEXT NOT NULL,"
        "email TEXT UNIQUE NOT NULL,"
        "password TEXT NOT NULL,"
        "department_id INTEGER,"
        "FOREIGN KEY(department_id) REFERENCES departments(id));";

    const char* sql_tasks =
        "CREATE TABLE IF NOT EXISTS tasks ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "title TEXT NOT NULL,"
        "description TEXT,"
        "priority INTEGER DEFAULT 1,"
        "status TEXT DEFAULT 'Pending',"
        "faculty_id INTEGER,"
        "assigned_date DATETIME DEFAULT CURRENT_TIMESTAMP,"
        "FOREIGN KEY(faculty_id) REFERENCES faculty(id));";

    char* err_msg = NULL;

    if (sqlite3_exec(db, sql_departments, NULL, NULL, &err_msg) != SQLITE_OK) {
        fprintf(stderr, "SQL error: %s\n", err_msg);
        sqlite3_free(err_msg);
        return -1;
    }

    if (sqlite3_exec(db, sql_faculty, NULL, NULL, &err_msg) != SQLITE_OK) {
        fprintf(stderr, "SQL error: %s\n", err_msg);
        sqlite3_free(err_msg);
        return -1;
    }

    if (sqlite3_exec(db, sql_tasks, NULL, NULL, &err_msg) != SQLITE_OK) {
        fprintf(stderr, "SQL error: %s\n", err_msg);
        sqlite3_free(err_msg);
        return -1;
    }

    return 0;
}

void cleanup_backend() {
    if (db) {
        sqlite3_close(db);
        db = NULL;
    }
}

// ===========================
// Department Functions
// ===========================
int add_department(const char* dept_name) {
    if (!db) return -1;

    const char* sql = "INSERT OR IGNORE INTO departments (name) VALUES (?);";
    sqlite3_stmt* stmt;

    int rc = sqlite3_prepare_v2(db, sql, -1, &stmt, NULL);
    if (rc != SQLITE_OK) {
        fprintf(stderr, "SQL error in add_department: %s\n", sqlite3_errmsg(db));
        return -1;
    }

    sqlite3_bind_text(stmt, 1, dept_name, -1, SQLITE_STATIC);
    rc = sqlite3_step(stmt);
    sqlite3_finalize(stmt);

    if (rc != SQLITE_DONE) return -1;

    return (int)sqlite3_last_insert_rowid(db);
}

// ===========================
// Faculty Functions
// ===========================
int add_faculty(const char* name, const char* email, const char* password, int dept_id) {
    if (!db) return -1;

    const char* sql =
        "INSERT INTO faculty (name, email, password, department_id) VALUES (?, ?, ?, ?);";
    sqlite3_stmt* stmt;

    int rc = sqlite3_prepare_v2(db, sql, -1, &stmt, NULL);
    if (rc != SQLITE_OK) {
        fprintf(stderr, "SQL error in add_faculty: %s\n", sqlite3_errmsg(db));
        return -1;
    }

    sqlite3_bind_text(stmt, 1, name, -1, SQLITE_STATIC);
    sqlite3_bind_text(stmt, 2, email, -1, SQLITE_STATIC);
    sqlite3_bind_text(stmt, 3, password, -1, SQLITE_STATIC);
    sqlite3_bind_int(stmt, 4, dept_id);

    rc = sqlite3_step(stmt);
    sqlite3_finalize(stmt);

    if (rc != SQLITE_DONE) {
        fprintf(stderr, "Failed to insert faculty: %s\n", sqlite3_errmsg(db));
        return -1;
    }

    return (int)sqlite3_last_insert_rowid(db);
}

// ===========================
// Task Functions
// ===========================
int find_least_loaded_faculty(int dept_id) {
    if (!db) return -1;

    const char* sql =
        "SELECT f.id, COUNT(t.id) as task_count "
        "FROM faculty f "
        "LEFT JOIN tasks t ON f.id = t.faculty_id AND t.status != 'Done' "
        "WHERE f.department_id = ? "
        "GROUP BY f.id "
        "ORDER BY task_count ASC LIMIT 1;";

    sqlite3_stmt* stmt;
    int rc = sqlite3_prepare_v2(db, sql, -1, &stmt, NULL);
    if (rc != SQLITE_OK) {
        fprintf(stderr, "SQL error in find_least_loaded_faculty: %s\n", sqlite3_errmsg(db));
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

int assign_task(const char* title, const char* description, int priority, int dept_id) {
    if (!db) return -2;

    int faculty_id = find_least_loaded_faculty(dept_id);
    if (faculty_id == -1) {
        fprintf(stderr, "⚠️ No faculty found in department %d\n", dept_id);
        return -1;
    }

    const char* sql =
        "INSERT INTO tasks (title, description, priority, faculty_id) VALUES (?, ?, ?, ?);";
    sqlite3_stmt* stmt;

    int rc = sqlite3_prepare_v2(db, sql, -1, &stmt, NULL);
    if (rc != SQLITE_OK) {
        fprintf(stderr, "SQL error in assign_task: %s\n", sqlite3_errmsg(db));
        return -2;
    }

    sqlite3_bind_text(stmt, 1, title, -1, SQLITE_STATIC);
    sqlite3_bind_text(stmt, 2, description, -1, SQLITE_STATIC);
    sqlite3_bind_int(stmt, 3, priority);
    sqlite3_bind_int(stmt, 4, faculty_id);

    rc = sqlite3_step(stmt);
    sqlite3_finalize(stmt);

    if (rc != SQLITE_DONE) {
        fprintf(stderr, "SQL insert failed in assign_task: %s\n", sqlite3_errmsg(db));
        return -2;
    }

    return (int)sqlite3_last_insert_rowid(db);
}

int delete_task(int task_id) {
    if (!db) return -1;

    const char* sql = "DELETE FROM tasks WHERE id = ?;";
    sqlite3_stmt* stmt;

    int rc = sqlite3_prepare_v2(db, sql, -1, &stmt, NULL);
    if (rc != SQLITE_OK) return -1;

    sqlite3_bind_int(stmt, 1, task_id);
    rc = sqlite3_step(stmt);
    sqlite3_finalize(stmt);

    return (rc == SQLITE_DONE) ? 0 : -1;
}

// ===========================
// JSON Hierarchy and Stats
// ===========================
char* get_hierarchy() {
    if (!db) return NULL;

    const char* sql =
        "SELECT d.id, d.name, f.id, f.name, COUNT(t.id) as task_count "
        "FROM departments d "
        "LEFT JOIN faculty f ON d.id = f.department_id "
        "LEFT JOIN tasks t ON f.id = t.faculty_id AND t.status != 'Done' "
        "GROUP BY d.id, f.id ORDER BY d.name, f.name;";

    sqlite3_stmt* stmt;
    int rc = sqlite3_prepare_v2(db, sql, -1, &stmt, NULL);
    if (rc != SQLITE_OK) return NULL;

    char* json = (char*)malloc(10000);
    strcpy(json, "[");
    int first_dept = 1;
    int current_dept_id = -1;

    while (sqlite3_step(stmt) == SQLITE_ROW) {
        int dept_id = sqlite3_column_int(stmt, 0);
        const char* dept_name = (const char*)sqlite3_column_text(stmt, 1);

        if (dept_id != current_dept_id) {
            if (!first_dept) strcat(json, "]},");

            sprintf(json + strlen(json),
                    "{\"id\":%d,\"name\":\"%s\",\"faculty\":[",
                    dept_id, dept_name);
            current_dept_id = dept_id;
            first_dept = 0;
        } else {
            strcat(json, ",");
        }

        if (sqlite3_column_type(stmt, 2) != SQLITE_NULL) {
            int fac_id = sqlite3_column_int(stmt, 2);
            const char* fac_name = (const char*)sqlite3_column_text(stmt, 3);
            int task_count = sqlite3_column_int(stmt, 4);

            sprintf(json + strlen(json),
                    "{\"id\":%d,\"name\":\"%s\",\"tasks\":%d}",
                    fac_id, fac_name, task_count);
        }
    }

    if (!first_dept) strcat(json, "]}");
    strcat(json, "]");

    sqlite3_finalize(stmt);
    return json;
}

char* get_workload_stats() {
    if (!db) return NULL;

    const char* sql =
        "SELECT "
        "IFNULL(COUNT(DISTINCT f.id), 0), "
        "IFNULL(SUM(CASE WHEN tk.status != 'Done' THEN 1 ELSE 0 END), 0), "
        "IFNULL(AVG(sub.task_count), 0) "
        "FROM faculty f "
        "LEFT JOIN (SELECT faculty_id, COUNT(*) AS task_count FROM tasks WHERE status != 'Done' GROUP BY faculty_id) sub "
        "ON f.id = sub.faculty_id "
        "LEFT JOIN tasks tk ON f.id = tk.faculty_id;";

    sqlite3_stmt* stmt;
    int rc = sqlite3_prepare_v2(db, sql, -1, &stmt, NULL);
    if (rc != SQLITE_OK) {
        fprintf(stderr, "SQL error in get_workload_stats: %s\n", sqlite3_errmsg(db));
        return NULL;
    }

    char* json = (char*)malloc(256);
    if (sqlite3_step(stmt) == SQLITE_ROW) {
        int total_faculty = sqlite3_column_int(stmt, 0);
        int active_tasks = sqlite3_column_int(stmt, 1);
        double avg_tasks = sqlite3_column_double(stmt, 2);

        sprintf(json,
                "{\"total_faculty\":%d,\"active_tasks\":%d,\"avg_tasks\":%.2f}",
                total_faculty, active_tasks, avg_tasks);
    } else {
        strcpy(json, "{\"total_faculty\":0,\"active_tasks\":0,\"avg_tasks\":0.00}");
    }

    sqlite3_finalize(stmt);
    return json;
}