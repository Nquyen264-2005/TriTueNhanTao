-- ============================================
-- DATABASE SCHEMA - MERGED VERSION (FULL FEATURES + SQLITE COMPATIBLE)
-- ============================================

-- 1. TABLES (Full Attributes from First Version + Fixed Types)
-- ============================================

CREATE TABLE projects (
    id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    start_date DATE,
    end_date DATE,
    status VARCHAR(50) DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    budget DECIMAL(15,2) CHECK (budget >= 0),
    client_name VARCHAR(255),
    CONSTRAINT chk_status CHECK (status IN ('active', 'completed', 'on_hold', 'cancelled')),
    CONSTRAINT chk_dates CHECK (end_date IS NULL OR end_date >= start_date)
);

CREATE TABLE employees (
    id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    position VARCHAR(100),
    phone VARCHAR(20),
    max_hours INTEGER DEFAULT 40 CHECK (max_hours > 0),
    assigned_hours DECIMAL(10,2) DEFAULT 0 CHECK (assigned_hours >= 0),
    hourly_rate DECIMAL(10,2) CHECK (hourly_rate >= 0),
    hire_date DATE,
    status VARCHAR(50) DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_employee_status CHECK (status IN ('active', 'inactive', 'on_leave')),
    CONSTRAINT chk_workload CHECK (assigned_hours <= max_hours)
);

CREATE TABLE skill_catalog (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    skill_name VARCHAR(100) UNIQUE NOT NULL,
    category VARCHAR(50),
    description TEXT
);

CREATE TABLE employee_skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_id VARCHAR(50) NOT NULL,
    skill_name VARCHAR(100) NOT NULL,
    proficiency_level VARCHAR(50) DEFAULT 'intermediate',
    years_experience INTEGER DEFAULT 0 CHECK (years_experience >= 0),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE,
    FOREIGN KEY (skill_name) REFERENCES skill_catalog(skill_name) ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT chk_proficiency CHECK (proficiency_level IN ('beginner', 'intermediate', 'advanced', 'expert')),
    UNIQUE(employee_id, skill_name)
);

CREATE TABLE tasks (
    id VARCHAR(50) PRIMARY KEY,
    project_id VARCHAR(50) NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    estimated_hours DECIMAL(10,2) NOT NULL CHECK (estimated_hours > 0),
    actual_hours DECIMAL(10,2) DEFAULT 0 CHECK (actual_hours >= 0),
    deadline TIMESTAMP,
    priority INTEGER DEFAULT 3,
    status VARCHAR(50) DEFAULT 'pending',
    assigned_to VARCHAR(50),
    progress INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
    FOREIGN KEY (assigned_to) REFERENCES employees(id) ON DELETE SET NULL,
    CONSTRAINT chk_priority CHECK (priority BETWEEN 1 AND 5),
    CONSTRAINT chk_status_task CHECK (status IN ('pending', 'assigned', 'in_progress', 'completed', 'blocked', 'cancelled')),
    CONSTRAINT chk_progress CHECK (progress BETWEEN 0 AND 100)
);

CREATE TABLE task_skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id VARCHAR(50) NOT NULL,
    skill_name VARCHAR(100) NOT NULL,
    required_level VARCHAR(50) DEFAULT 'intermediate',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE,
    FOREIGN KEY (skill_name) REFERENCES skill_catalog(skill_name) ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT chk_required_level CHECK (required_level IN ('beginner', 'intermediate', 'advanced', 'expert')),
    UNIQUE(task_id, skill_name)
);

CREATE TABLE assignments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id VARCHAR(50) NOT NULL,
    employee_id VARCHAR(50) NOT NULL,
    assigned_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    unassigned_date TIMESTAMP,
    assignment_method VARCHAR(50),
    skill_match_percentage DECIMAL(5,2) CHECK (skill_match_percentage BETWEEN 0 AND 100),
    notes TEXT,
    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE,
    FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE,
    CONSTRAINT chk_method CHECK (assignment_method IN ('manual', 'csp', 'heuristic', 'hybrid')),
    CONSTRAINT chk_assignment_dates CHECK (unassigned_date IS NULL OR unassigned_date >= assigned_date)
);

CREATE TABLE project_documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id VARCHAR(50) NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    file_type VARCHAR(50),
    file_size INTEGER CHECK (file_size >= 0),
    uploaded_by VARCHAR(50),
    upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    description TEXT,
    version VARCHAR(20) DEFAULT '1.0',
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
    FOREIGN KEY (uploaded_by) REFERENCES employees(id) ON DELETE SET NULL
);

CREATE TABLE task_comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id VARCHAR(50) NOT NULL,
    employee_id VARCHAR(50),
    comment TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE,
    FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE SET NULL
);

CREATE TABLE time_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id VARCHAR(50) NOT NULL,
    employee_id VARCHAR(50) NOT NULL,
    hours_logged DECIMAL(10,2) NOT NULL CHECK (hours_logged >= 0),
    log_date DATE NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE,
    FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE
);

-- 2. INDEXES
-- ============================================
CREATE INDEX idx_tasks_project ON tasks(project_id);
CREATE INDEX idx_tasks_assigned ON tasks(assigned_to);
CREATE INDEX idx_tasks_status ON tasks(status);
CREATE INDEX idx_tasks_priority ON tasks(priority);
CREATE INDEX idx_tasks_deadline_priority ON tasks(deadline, priority, status);
CREATE INDEX idx_employee_skills_emp ON employee_skills(employee_id);
CREATE INDEX idx_employee_skills_proficiency ON employee_skills(skill_name, proficiency_level);
CREATE INDEX idx_assignments_task ON assignments(task_id);
CREATE INDEX idx_assignments_employee ON assignments(employee_id);

-- 3. TRIGGERS (SQLite Compatible - Split Strategy)
-- ============================================

CREATE TRIGGER trg_projects_updated AFTER UPDATE ON projects BEGIN
    UPDATE projects SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER trg_employees_updated AFTER UPDATE ON employees BEGIN
    UPDATE employees SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER trg_tasks_updated AFTER UPDATE ON tasks BEGIN
    UPDATE tasks SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER trg_task_complete AFTER UPDATE ON tasks
WHEN NEW.progress = 100 AND NEW.status != 'completed' BEGIN
    UPDATE tasks SET status = 'completed', completed_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

-- --- MANAGE ASSIGNED HOURS ---
CREATE TRIGGER trg_task_assignment_insert AFTER INSERT ON tasks
WHEN NEW.assigned_to IS NOT NULL BEGIN
    UPDATE employees SET assigned_hours = assigned_hours + NEW.estimated_hours WHERE id = NEW.assigned_to;
    INSERT INTO assignments (task_id, employee_id, assignment_method, notes)
    VALUES (NEW.id, NEW.assigned_to, 'manual', 'Initial assignment');
END;

CREATE TRIGGER trg_task_assignment_update_remove_old AFTER UPDATE OF assigned_to, estimated_hours ON tasks
WHEN OLD.assigned_to IS NOT NULL BEGIN
    UPDATE employees SET assigned_hours = assigned_hours - OLD.estimated_hours WHERE id = OLD.assigned_to;
    UPDATE assignments SET unassigned_date = CURRENT_TIMESTAMP 
    WHERE task_id = OLD.id AND employee_id = OLD.assigned_to AND unassigned_date IS NULL;
END;

CREATE TRIGGER trg_task_assignment_update_add_new AFTER UPDATE OF assigned_to, estimated_hours ON tasks
WHEN NEW.assigned_to IS NOT NULL BEGIN
    UPDATE employees SET assigned_hours = assigned_hours + NEW.estimated_hours WHERE id = NEW.assigned_to;
    INSERT INTO assignments (task_id, employee_id, assignment_method, notes)
    SELECT NEW.id, NEW.assigned_to, 'manual', 'Re-assignment'
    WHERE NEW.assigned_to IS NOT NULL AND (OLD.assigned_to IS NULL OR OLD.assigned_to != NEW.assigned_to);
END;

CREATE TRIGGER trg_task_assignment_delete AFTER DELETE ON tasks
WHEN OLD.assigned_to IS NOT NULL BEGIN
    UPDATE employees SET assigned_hours = assigned_hours - OLD.estimated_hours WHERE id = OLD.assigned_to;
END;

-- 4. VIEWS
-- ============================================

CREATE VIEW vw_employee_details AS
SELECT 
    e.*,
    (e.max_hours - e.assigned_hours) as available_hours,
    GROUP_CONCAT(es.skill_name || ' (' || es.proficiency_level || ')', ', ') as skills_list
FROM employees e
LEFT JOIN employee_skills es ON e.id = es.employee_id
GROUP BY e.id;

CREATE VIEW vw_project_summary AS
SELECT 
    p.id, p.name, p.status, p.start_date, p.end_date, p.budget, p.client_name,
    COUNT(DISTINCT t.id) as total_tasks,
    COUNT(DISTINCT CASE WHEN t.status = 'completed' THEN t.id END) as completed_tasks,
    SUM(t.estimated_hours) as total_estimated_hours,
    SUM(t.actual_hours) as total_actual_hours,
    ROUND(COUNT(DISTINCT CASE WHEN t.status = 'completed' THEN t.id END) * 100.0 / NULLIF(COUNT(DISTINCT t.id), 0), 2) as completion_percentage
FROM projects p
LEFT JOIN tasks t ON p.id = t.project_id
GROUP BY p.id;

CREATE VIEW vw_employee_workload AS
SELECT 
    e.id, e.name, e.position, e.max_hours, e.assigned_hours,
    (e.max_hours - e.assigned_hours) as available_hours,
    COUNT(DISTINCT t.id) as active_tasks,
    CASE 
        WHEN e.assigned_hours > e.max_hours THEN 'overloaded'
        WHEN e.assigned_hours > e.max_hours * 0.8 THEN 'high'
        ELSE 'normal'
    END as workload_status
FROM employees e
LEFT JOIN tasks t ON e.id = t.assigned_to AND t.status IN ('assigned', 'in_progress')
WHERE e.status = 'active'
GROUP BY e.id;

CREATE VIEW vw_skill_matching AS
SELECT 
    t.id as task_id, t.name as task_name,
    e.id as employee_id, e.name as employee_name,
    ts.skill_name, ts.required_level, es.proficiency_level
FROM tasks t
JOIN task_skills ts ON t.id = ts.task_id
JOIN employees e ON e.status = 'active'
LEFT JOIN employee_skills es ON e.id = es.employee_id AND ts.skill_name = es.skill_name;

-- 5. SAMPLE DATA (ENRICHED)
-- ============================================

-- Skills (Rich Catalog)
INSERT OR IGNORE INTO skill_catalog (skill_name, category) VALUES 
-- Existing
('Python', 'Backend'), ('JavaScript', 'Frontend'), ('React', 'Frontend'), 
('Node.js', 'Backend'), ('SQL', 'Database'), ('Docker', 'DevOps'), ('AWS', 'Cloud'),
('Django', 'Backend'), ('Java', 'Backend'), ('Spring Boot', 'Backend'), ('CI/CD', 'DevOps'),
-- New Rich Skills
('TensorFlow', 'AI/ML'), ('PyTorch', 'AI/ML'), ('NLP', 'AI/ML'),
('Flutter', 'Mobile'), ('Swift', 'Mobile'), ('Kotlin', 'Mobile'),
('Figma', 'Design'), ('Adobe XD', 'Design'), ('UI/UX', 'Design'),
('Selenium', 'QA'), ('Jira', 'Management'), ('Kubernetes', 'DevOps'), ('Terraform', 'DevOps'),
('Go', 'Backend'), ('Vue.js', 'Frontend'), ('GraphQL', 'Backend');

-- Employees (15 Employees with diverse roles)
INSERT OR IGNORE INTO employees (id, name, email, position, phone, max_hours, assigned_hours, hourly_rate, hire_date) VALUES
('EMP001', 'Nguyen Van A', 'nva@dev.com', 'Senior Backend', '0912345678', 40, 0, 30.00, '2020-01-15'),
('EMP002', 'Tran Thi B', 'ttb@dev.com', 'Frontend Lead', '0912345679', 40, 0, 28.00, '2021-03-20'),
('EMP003', 'Le Van C', 'lvc@dev.com', 'Fullstack Dev', '0912345680', 45, 0, 25.00, '2019-11-10'),
('EMP004', 'Pham Thi D', 'ptd@dev.com', 'DevOps Engineer', '0912345681', 40, 0, 35.00, '2022-06-05'),
('EMP005', 'Hoang Van E', 'hve@dev.com', 'Junior Dev', '0912345682', 30, 0, 15.00, '2023-01-01'),
-- New Employees
('EMP006', 'Doan Thi F', 'dtf@dev.com', 'AI Engineer', '0912345683', 40, 0, 45.00, '2023-05-15'),
('EMP007', 'Vo Van G', 'vvg@dev.com', 'Mobile Developer', '0912345684', 40, 0, 27.00, '2022-09-01'),
('EMP008', 'Ngo Thi H', 'nth@dev.com', 'UI/UX Designer', '0912345685', 35, 0, 25.00, '2021-12-12'),
('EMP009', 'Bui Van I', 'bvi@dev.com', 'QA Automation', '0912345686', 40, 0, 22.00, '2023-02-28'),
('EMP010', 'Dang Van K', 'dvk@dev.com', 'Senior Java Dev', '0912345687', 40, 0, 32.00, '2020-08-15'),
('EMP011', 'Ly Thi L', 'ltl@dev.com', 'Business Analyst', '0912345688', 40, 0, 26.00, '2021-06-10'),
('EMP012', 'Hoang Van M', 'hvm@dev.com', 'Golang Engineer', '0912345689', 40, 0, 38.00, '2022-11-01'),
('EMP013', 'Tran Van N', 'tvn@dev.com', 'Cloud Architect', '0912345690', 40, 0, 50.00, '2019-05-20'),
('EMP014', 'Nguyen Thi P', 'ntp@dev.com', 'Junior Frontend', '0912345691', 40, 0, 12.00, '2023-10-01'),
('EMP015', 'Le Van Q', 'lvq@dev.com', 'Product Owner', '0912345692', 40, 0, 40.00, '2020-03-01');

-- Employee Skills (Rich Mapping)
INSERT OR IGNORE INTO employee_skills (employee_id, skill_name, proficiency_level, years_experience) VALUES
('EMP001', 'Python', 'expert', 5), ('EMP001', 'SQL', 'advanced', 4), ('EMP001', 'Django', 'advanced', 3),
('EMP002', 'React', 'expert', 4), ('EMP002', 'JavaScript', 'advanced', 5), ('EMP002', 'Figma', 'intermediate', 2),
('EMP003', 'Node.js', 'advanced', 3), ('EMP003', 'React', 'intermediate', 2), ('EMP003', 'SQL', 'intermediate', 2),
('EMP004', 'Docker', 'expert', 4), ('EMP004', 'AWS', 'advanced', 3), ('EMP004', 'CI/CD', 'expert', 3), ('EMP004', 'Terraform', 'advanced', 2),
('EMP005', 'JavaScript', 'intermediate', 1), ('EMP005', 'HTML/CSS', 'advanced', 1),
-- New Assignments
('EMP006', 'TensorFlow', 'expert', 3), ('EMP006', 'Python', 'expert', 4), ('EMP006', 'NLP', 'advanced', 2),
('EMP007', 'Flutter', 'advanced', 3), ('EMP007', 'Swift', 'intermediate', 2), ('EMP007', 'Mobile', 'advanced', 3),
('EMP008', 'Figma', 'expert', 4), ('EMP008', 'UI/UX', 'expert', 5), ('EMP008', 'Adobe XD', 'advanced', 3),
('EMP009', 'Selenium', 'advanced', 3), ('EMP009', 'Python', 'intermediate', 2), ('EMP009', 'Java', 'intermediate', 2),
('EMP010', 'Java', 'expert', 6), ('EMP010', 'Spring Boot', 'expert', 5), ('EMP010', 'SQL', 'advanced', 6),
('EMP011', 'Jira', 'expert', 4), ('EMP011', 'SQL', 'intermediate', 2), ('EMP011', 'Communication', 'expert', 5),
('EMP012', 'Go', 'advanced', 3), ('EMP012', 'Docker', 'intermediate', 2), ('EMP012', 'SQL', 'advanced', 3),
('EMP013', 'AWS', 'expert', 7), ('EMP013', 'Kubernetes', 'expert', 5), ('EMP013', 'Docker', 'expert', 6), ('EMP013', 'Python', 'advanced', 4),
('EMP014', 'Vue.js', 'intermediate', 1), ('EMP014', 'JavaScript', 'intermediate', 1),
('EMP015', 'Jira', 'expert', 6), ('EMP015', 'Management', 'expert', 8);

-- Projects
INSERT OR IGNORE INTO projects (id, name, description, start_date, budget, client_name) VALUES
('PROJ001', 'E-commerce SuperApp', 'Nền tảng thương mại điện tử tích hợp AI', '2024-01-10', 50000.00, 'Client A'),
('PROJ002', 'Banking Core v2', 'Nâng cấp hệ thống lõi ngân hàng', '2024-02-01', 120000.00, 'Client B'),
('PROJ003', 'Internal HR System', 'Hệ thống quản lý nhân sự nội bộ', '2024-03-15', 15000.00, 'Client C');

-- Tasks (Mix of Assigned & Unassigned, diverse skills)
INSERT OR IGNORE INTO tasks (id, project_id, name, description, estimated_hours, deadline, priority, status, assigned_to) VALUES
-- PROJ001 (E-commerce + AI + Mobile)
('TASK001', 'PROJ001', 'Thiết kế DB Schema', 'Thiết kế ERD và tạo migration', 15.0, '2024-04-01', 1, 'pending', NULL),
('TASK002', 'PROJ001', 'AI Product Recommender', 'Xây dựng model gợi ý sản phẩm dùng TensorFlow', 40.0, '2024-04-20', 1, 'pending', NULL),
('TASK003', 'PROJ001', 'Mobile App UI (Flutter)', 'Code giao diện app mobile', 30.0, '2024-04-15', 2, 'pending', NULL),
('TASK004', 'PROJ001', 'Web Homepage', 'Giao diện trang chủ React', 20.0, '2024-04-10', 2, 'pending', NULL),
('TASK005', 'PROJ001', 'UX Review', 'Đánh giá trải nghiệm người dùng trên Mobile', 10.0, '2024-04-05', 3, 'pending', NULL),

-- PROJ002 (Banking - High Security, Backend Heavy)
('TASK006', 'PROJ002', 'Core Transaction API', 'API chuyển tiền bảo mật cao (Java)', 35.0, '2024-04-25', 1, 'pending', NULL),
('TASK007', 'PROJ002', 'Automated Testing', 'Viết kịch bản test tự động luồng thanh toán', 25.0, '2024-04-22', 2, 'pending', NULL),
('TASK008', 'PROJ002', 'Infrastructure Setup', 'Cấu hình K8s cluster và VPC trên AWS', 30.0, '2024-04-12', 1, 'pending', NULL),
('TASK009', 'PROJ002', 'Audit Log Service', 'Microservice ghi log bằng Go', 20.0, '2024-04-18', 2, 'pending', NULL),

-- PROJ003 (Internal Tool - Vue, Simple Backend)
('TASK010', 'PROJ003', 'Employee Dashboard', 'Trang dashboard cho nhân viên (Vue.js)', 15.0, '2024-05-01', 3, 'pending', NULL),
('TASK011', 'PROJ003', 'Payroll Export', 'Chức năng xuất lương ra Excel', 10.0, '2024-05-05', 3, 'pending', NULL),
('TASK012', 'PROJ003', 'BA Requirement Gathering', 'Thu thập yêu cầu module chấm công', 20.0, '2024-03-30', 2, 'assigned', 'EMP011'),

-- Extra Tasks
('TASK013', 'PROJ001', 'Chatbot CS', 'Tích hợp Chatbot trả lời tự động (NLP)', 30.0, '2024-04-28', 2, 'pending', NULL),
('TASK014', 'PROJ002', 'Security Audit', 'Rà soát lỗ hổng bảo mật', 25.0, '2024-04-30', 1, 'pending', NULL);

-- Task Skills Mapping
INSERT OR IGNORE INTO task_skills (task_id, skill_name, required_level) VALUES
('TASK001', 'SQL', 'advanced'),
('TASK002', 'TensorFlow', 'advanced'), ('TASK002', 'Python', 'expert'),
('TASK003', 'Flutter', 'intermediate'),
('TASK004', 'React', 'advanced'),
('TASK005', 'Figma', 'expert'), ('TASK005', 'UI/UX', 'advanced'),
('TASK006', 'Java', 'expert'), ('TASK006', 'Spring Boot', 'advanced'),
('TASK007', 'Selenium', 'intermediate'), ('TASK007', 'Java', 'intermediate'),
('TASK008', 'Kubernetes', 'advanced'), ('TASK008', 'AWS', 'expert'),
('TASK009', 'Go', 'intermediate'),
('TASK010', 'Vue.js', 'intermediate'),
('TASK011', 'Python', 'beginner'),
('TASK012', 'Jira', 'intermediate'),
('TASK013', 'NLP', 'advanced'), ('TASK013', 'Python', 'advanced'),
('TASK014', 'CI/CD', 'advanced');