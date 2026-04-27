import sqlite3
import pathlib
import streamlit as st
import pandas as pd
import altair as alt
import datetime
import random
import textwrap
import os
import time

st.set_page_config(page_title="Hệ thống Quản lý Dự án", layout="wide")

DB_PATH = "pm.sqlite"
SQL_SCHEMA_FILE = "database.sql"

# --- DATABASE SETUP ---
def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='projects'")
        table_exists = cur.fetchone()
        
        # Chỉ chạy script nếu chưa có bảng
        if not table_exists and os.path.exists(SQL_SCHEMA_FILE):
            with st.spinner("Đang khởi tạo cơ sở dữ liệu..."):
                with open(SQL_SCHEMA_FILE, "r", encoding="utf-8") as f:
                    sql_script = f.read()
                cur.executescript(sql_script)
                conn.commit()
                st.success("Khởi tạo database thành công!")
                time.sleep(1)
        return conn
    except Exception as e:
        st.error(f"Lỗi khởi tạo DB: {e}")
        return None

conn = init_db()

def rerun_app():
    try:
        st.rerun()
    except AttributeError:
        st.experimental_rerun()

def df(query, params=()):
    if conn is None: return pd.DataFrame()
    return pd.read_sql_query(query, conn, params=params)

def make_id(prefix, table_name):
    if conn is None: return prefix + "001"
    cur = conn.cursor()
    try:
        cur.execute(f"SELECT COUNT(*) as c FROM {table_name}")
        return f"{prefix}{str(cur.fetchone()['c'] + 1).zfill(3)}"
    except:
        return f"{prefix}{str(random.randint(1,1000)).zfill(3)}"

# --- FETCH DATA (UPDATED: ASCENDING ORDER) ---
def fetch_projects(): 
    # [UPDATE] Sắp xếp tăng dần theo ngày tạo (Cũ -> Mới)
    return df("SELECT * FROM projects ORDER BY created_at ASC")

def fetch_employees(): 
    try:
        return df("SELECT * FROM vw_employee_details ORDER BY name ASC")
    except:
        return df("SELECT * FROM employees ORDER BY name ASC")

def fetch_tasks(): 
    # [UPDATE] Sắp xếp tăng dần theo ngày tạo
    return df("SELECT * FROM tasks ORDER BY created_at ASC")

def fetch_assignments(): 
    # [UPDATE] Sắp xếp tăng dần theo ngày phân công
    return df("""
        SELECT a.*, t.name as task_name, e.name as employee_name 
        FROM assignments a 
        LEFT JOIN tasks t ON t.id = a.task_id 
        LEFT JOIN employees e ON e.id = a.employee_id 
        ORDER BY a.assigned_date ASC
    """)

def fetch_employee_skills_details(emp_id):
    if conn is None: return pd.DataFrame()
    # [UPDATE] Sắp xếp kinh nghiệm tăng dần (Thấp -> Cao)
    return df("""
        SELECT id, skill_name, proficiency_level, years_experience
        FROM employee_skills 
        WHERE employee_id = ?
        ORDER BY years_experience ASC
    """, params=(emp_id,))

def fetch_skill_catalog():
    # [UPDATE] Sắp xếp Category và Name tăng dần
    return df("SELECT * FROM skill_catalog ORDER BY category ASC, skill_name ASC")

# [NEW] Lấy dữ liệu tổng hợp cho Dashboard: Dự án - Task - Nhân viên
def fetch_project_assignments_summary():
    return df("""
        SELECT 
            p.name as Project,
            t.name as Task,
            CASE WHEN e.name IS NULL THEN '🛠️ Chưa phân công' ELSE '👤 ' || e.name END as Employee,
            t.status as Status,
            t.deadline as Deadline,
            t.progress as Progress
        FROM tasks t
        JOIN projects p ON t.project_id = p.id
        LEFT JOIN employees e ON t.assigned_to = e.id
        ORDER BY p.created_at ASC, t.deadline ASC
    """)

# --- CRUD OPERATIONS ---
def insert_project(p):
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO projects (id, name, description, start_date, end_date, budget, client_name, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (p["id"], p["name"], p["description"], p["start_date"], p["end_date"], p["budget"], p["client_name"], p["status"]),
    )
    conn.commit()

def insert_employee(e):
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO employees (id, name, email, position, phone, max_hours, hourly_rate, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (e["id"], e["name"], e["email"], e["position"], e["phone"], e["max_hours"], e["hourly_rate"], e["status"]),
    )
    conn.commit()

def insert_task(t):
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO tasks (id, project_id, name, description, estimated_hours, deadline, priority, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (t["id"], t["project_id"], t["name"], t["description"], t["estimated_hours"], t["deadline"], t["priority"], t["status"]),
    )
    conn.commit()

def insert_skill_catalog(skill_name, category, description):
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO skill_catalog (skill_name, category, description) VALUES (?, ?, ?)", (skill_name, category, description))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False

def insert_employee_skill(emp_id, skill_name, level, years):
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO employee_skills (employee_id, skill_name, proficiency_level, years_experience) VALUES (?, ?, ?, ?)",
            (emp_id, skill_name, level, years)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False

def delete_employee_skill(skill_id):
    cur = conn.cursor()
    cur.execute("DELETE FROM employee_skills WHERE id = ?", (skill_id,))
    conn.commit()

def update_task_assignment(task_id, employee_id):
    cur = conn.cursor()
    cur.execute("UPDATE tasks SET assigned_to = ?, status = ? WHERE id = ?", (employee_id, "assigned" if employee_id else "pending", task_id))
    conn.commit()

def update_employee_assigned_hours(emp_id, new_hours):
    cur = conn.cursor()
    cur.execute("UPDATE employees SET assigned_hours = ? WHERE id = ?", (new_hours, emp_id))
    conn.commit()

def add_assignment_record(task_id, employee_id, skill_match, method="heuristic"):
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO assignments (task_id, employee_id, skill_match_percentage, assignment_method, assigned_date) VALUES (?, ?, ?, ?, ?)",
        (task_id, employee_id, float(skill_match), method, datetime.datetime.now().isoformat()),
    )
    conn.commit()

# --- ALGORITHM ---
def run_optimal_assignment():
    with st.spinner("Đang chạy thuật toán phân công..."):
        tasks = fetch_tasks()
        employees = fetch_employees() 

        unassigned = tasks[(tasks["assigned_to"].isnull()) & (tasks["status"] != "completed")]
        active_emps = employees[employees["status"] == "active"]

        if unassigned.empty:
            st.info("Tất cả task đã được phân công!")
            return
        if active_emps.empty:
            st.error("Không có nhân viên 'active'.")
            return

        emp_load = {row["id"]: float(row["assigned_hours"] or 0.0) for _, row in active_emps.iterrows()}
        new_count = 0
        unassigned = unassigned.sort_values(by=["priority", "deadline"], ascending=[True, True])

        for _, task in unassigned.iterrows():
            best_emp = None
            best_score = -1
            est = float(task["estimated_hours"] or 0)
            
            for _, emp in active_emps.iterrows():
                eid = emp["id"]
                current_load = emp_load.get(eid, 0.0)
                max_h = float(emp["max_hours"])
                available = max_h - current_load
                
                if available >= est:
                    workload_score = available / max_h 
                    skill_match_score = random.uniform(0.6, 1.0) 
                    final_score = (workload_score * 0.6) + (skill_match_score * 0.4)
                    
                    if final_score > best_score:
                        best_score = final_score
                        best_emp = emp

            if best_emp is not None:
                eid = best_emp["id"]
                update_task_assignment(task["id"], eid)
                emp_load[eid] += est
                update_employee_assigned_hours(eid, emp_load[eid])
                add_assignment_record(task["id"], eid, round(best_score * 100, 1))
                new_count += 1
        
        if new_count > 0:
            st.success(f"Đã phân công tự động {new_count} tasks!")
            time.sleep(1)
            rerun_app()
        else:
            st.warning("Không tìm thấy nhân viên phù hợp.")

# --- UI PAGES ---

def page_dashboard():
    st.title("📊 Dashboard Tổng quan")
    if conn is None:
        st.error("Lỗi kết nối DB.")
        return

    projects = fetch_projects()
    employees = fetch_employees()
    tasks = fetch_tasks()

    if projects.empty: st.warning("Database đang trống.")

    # 1. Metrics Cards
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Dự án", len(projects))
    c2.metric("Nhân viên", len(employees))
    c3.metric("Tasks", len(tasks))
    completed = len(tasks[tasks["status"] == "completed"]) if not tasks.empty else 0
    total = len(tasks)
    pct = (completed/total*100) if total > 0 else 0
    c4.metric("Hoàn thành", f"{pct:.1f}%")
    
    st.divider()
    
    # 2. Charts Section
    c1, c2 = st.columns([2, 1])
    with c1:
        st.subheader("Tải công việc nhân sự")
        if not employees.empty:
            emp_data = employees.copy()
            emp_data["assigned_hours"] = emp_data["assigned_hours"].fillna(0).astype(float)
            emp_data["available"] = emp_data["max_hours"].astype(float) - emp_data["assigned_hours"]
            emp_data["available"] = emp_data["available"].apply(lambda x: max(0, x))
            
            df_chart = emp_data[["name", "assigned_hours", "available"]].sort_values("name").melt("name", var_name="Type", value_name="Hours")
            chart = alt.Chart(df_chart).mark_bar().encode(
                x=alt.X("name", title="Nhân viên", sort="ascending"),
                y="Hours",
                color=alt.Color("Type", scale=alt.Scale(range=["#e74c3c", "#2ecc71"]), legend=alt.Legend(title="Trạng thái")),
                tooltip=["name", "Type", "Hours"]
            )
            st.altair_chart(chart, use_container_width=True)
            
    with c2:
        st.subheader("Trạng thái Task")
        if not tasks.empty:
            pie = alt.Chart(tasks).mark_arc(innerRadius=40).encode(
                theta="count()", 
                color=alt.Color("status", legend=alt.Legend(title="Status")),
                tooltip=["status", "count()"]
            )
            st.altair_chart(pie, use_container_width=True)

    # 3. [NEW] Project & Assignment Details Section
    st.divider()
    st.subheader("📋 Chi tiết Phân công theo Dự án")
    
    assignment_data = fetch_project_assignments_summary()
    if not assignment_data.empty:
        # Nhóm dữ liệu để hiển thị hoặc hiển thị dạng bảng tổng hợp có filter
        st.dataframe(
            assignment_data,
            column_config={
                "Project": st.column_config.TextColumn("Dự án", width="medium"),
                "Task": st.column_config.TextColumn("Công việc", width="medium"),
                "Employee": st.column_config.TextColumn("Người thực hiện", width="medium"),
                "Status": st.column_config.SelectboxColumn(
                    "Trạng thái",
                    options=["pending", "assigned", "in_progress", "completed", "blocked"],
                    disabled=True # Read-only view
                ),
                "Deadline": st.column_config.DateColumn("Hạn chót", format="DD/MM/YYYY"),
                "Progress": st.column_config.ProgressColumn("Tiến độ", min_value=0, max_value=100, format="%f%%")
            },
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("Chưa có dữ liệu dự án hoặc task nào.")

def page_projects():
    st.title("📁 Quản lý Dự án")
    with st.expander("➕ Tạo dự án mới"):
        with st.form("add_proj"):
            name = st.text_input("Tên dự án")
            desc = st.text_area("Mô tả")
            start = st.date_input("Ngày bắt đầu")
            end = st.date_input("Ngày kết thúc")
            budget = st.number_input("Ngân sách", min_value=0.0)
            client = st.text_input("Khách hàng")
            if st.form_submit_button("Lưu"):
                pid = make_id("PROJ", "projects")
                insert_project({
                    "id": pid, "name": name, "description": desc,
                    "start_date": start.isoformat(), "end_date": end.isoformat(),
                    "budget": budget, "client_name": client, "status": "active"
                })
                st.success("Đã thêm dự án!")
                rerun_app()
    st.dataframe(fetch_projects(), use_container_width=True)

def page_skill_catalog():
    st.title("📚 Danh mục Kỹ năng (Skill Catalog)")
    
    c1, c2 = st.columns([1, 2])
    
    with c1:
        st.subheader("Thêm Kỹ năng mới")
        with st.form("add_skill_cat"):
            s_name = st.text_input("Tên Kỹ năng (VD: Python)")
            s_cat = st.selectbox("Danh mục", ["Backend", "Frontend", "Database", "DevOps", "Mobile", "AI/ML", "Soft Skill", "Other"])
            s_desc = st.text_area("Mô tả")
            if st.form_submit_button("Lưu vào Catalog"):
                if s_name:
                    success = insert_skill_catalog(s_name, s_cat, s_desc)
                    if success:
                        st.success(f"Đã thêm {s_name}!")
                        rerun_app()
                    else:
                        st.error("Kỹ năng này đã tồn tại!")
                else:
                    st.warning("Vui lòng nhập tên kỹ năng.")
                    
    with c2:
        st.subheader("Danh sách Kỹ năng hiện có")
        skills = fetch_skill_catalog()
        if not skills.empty:
            st.dataframe(skills, use_container_width=True)
        else:
            st.info("Chưa có dữ liệu catalog.")

def page_employees():
    st.title("👥 Quản lý Nhân sự & Kỹ năng")
    
    with st.expander("➕ Thêm nhân viên mới"):
        with st.form("add_emp"):
            st.info("Lưu ý: Sau khi thêm nhân viên, hãy chọn nhân viên đó ở danh sách bên dưới để gán kỹ năng chi tiết.")
            c1, c2 = st.columns(2)
            name = c1.text_input("Tên")
            email = c2.text_input("Email")
            pos = c1.text_input("Vị trí")
            phone = c2.text_input("SĐT")
            max_h = c1.number_input("Max giờ/tuần", value=40)
            rate = c2.number_input("Lương/giờ", value=0.0)
            if st.form_submit_button("Lưu nhân viên"):
                eid = make_id("EMP", "employees")
                insert_employee({
                    "id": eid, "name": name, "email": email, "position": pos,
                    "phone": phone, "max_hours": max_h, "hourly_rate": rate, "status": "active"
                })
                st.success("Đã thêm nhân viên! Hãy chọn họ bên dưới để thêm kỹ năng.")
                rerun_app()
    
    emps = fetch_employees()
    if not emps.empty:
        col_list, col_detail = st.columns([2, 1.2])
        
        with col_list:
            st.subheader("Danh sách nhân viên")
            
            emp_dict = {row["id"]: f"{row['name']} ({row['position']})" for _, row in emps.iterrows()}
            selected_emp_id = st.selectbox("🔍 Chọn nhân viên để xem/sửa kỹ năng:", list(emp_dict.keys()), format_func=lambda x: emp_dict[x])
            
            emps["workload"] = (emps["assigned_hours"]/emps["max_hours"] * 100).fillna(0).round(1)
            
            st.dataframe(
                emps[["id", "name", "position", "workload"]],
                column_config={
                    "workload": st.column_config.ProgressColumn("Tải (%)", min_value=0, max_value=100)
                },
                use_container_width=True,
                hide_index=True
            )

        with col_detail:
            if selected_emp_id:
                curr_emp = emps[emps["id"] == selected_emp_id].iloc[0]
                st.markdown(f"### 👤 {curr_emp['name']}")
                st.caption(f"Vị trí: {curr_emp['position']} | ID: {selected_emp_id}")
                
                with st.expander("➕ Gán kỹ năng mới", expanded=True):
                    skill_cat = fetch_skill_catalog()
                    if not skill_cat.empty:
                        existing_skills = fetch_employee_skills_details(selected_emp_id)
                        existing_skill_names = existing_skills["skill_name"].tolist() if not existing_skills.empty else []
                        
                        avail_skills = [s["skill_name"] for _, s in skill_cat.iterrows() if s["skill_name"] not in existing_skill_names]
                        
                        if avail_skills:
                            with st.form("add_emp_skill"):
                                s_name = st.selectbox("Chọn kỹ năng", avail_skills)
                                c_lvl, c_exp = st.columns(2)
                                # Các mức độ hiển thị tăng dần trong list
                                s_level = c_lvl.selectbox("Trình độ", ["beginner", "intermediate", "advanced", "expert"], index=0)
                                s_exp = c_exp.number_input("Năm kinh nghiệm", min_value=0, value=0)
                                
                                if st.form_submit_button("Thêm"):
                                    if insert_employee_skill(selected_emp_id, s_name, s_level, s_exp):
                                        st.success("Đã thêm!")
                                        rerun_app()
                                    else:
                                        st.error("Lỗi khi thêm.")
                        else:
                            st.info("Nhân viên này đã có đủ tất cả kỹ năng trong Catalog.")
                    else:
                        st.warning("Catalog trống. Hãy vào menu 'Skill Catalog' để tạo skill trước.")

                st.subheader("Kỹ năng hiện tại")
                skills_df = fetch_employee_skills_details(selected_emp_id)
                
                if not skills_df.empty:
                    for _, row in skills_df.iterrows():
                        c_txt, c_btn = st.columns([4, 1])
                        c_txt.markdown(f"**{row['skill_name']}** - {row['proficiency_level']} ({row['years_experience']} năm)")
                        if c_btn.button("🗑️", key=f"del_{row['id']}"):
                            delete_employee_skill(row['id'])
                            st.toast(f"Đã xóa {row['skill_name']}")
                            time.sleep(0.5)
                            rerun_app()

                    # Biểu đồ kỹ năng (Cập nhật sort tăng dần theo level)
                    level_map = {'beginner': 1, 'intermediate': 2, 'advanced': 3, 'expert': 4}
                    chart_data = skills_df.copy()
                    chart_data["level_score"] = chart_data["proficiency_level"].map(level_map).fillna(0)
                    
                    bar_chart = alt.Chart(chart_data).mark_bar().encode(
                        x=alt.X('level_score', scale=alt.Scale(domain=[0, 4]), title="Level (1-4)"),
                        # [UPDATE] Sort 'x' (Ascending) để mức thấp nằm dưới/trước, mức cao nằm trên/sau
                        y=alt.Y('skill_name', sort='x', title=""),
                        color=alt.Color('proficiency_level', legend=None),
                        tooltip=['skill_name', 'proficiency_level', 'years_experience']
                    ).properties(height=150)
                    st.altair_chart(bar_chart, use_container_width=True)
                else:
                    st.warning("Chưa có dữ liệu kỹ năng.")
    else:
        st.info("Chưa có nhân viên.")

def page_tasks():
    st.title("✅ Quản lý Tasks")
    projects = fetch_projects()
    if projects.empty:
        st.warning("Cần tạo dự án trước.")
    else:
        with st.expander("➕ Tạo Task mới"):
            with st.form("add_task"):
                proj_opts = {r["id"]: r["name"] for _, r in projects.iterrows()}
                pid = st.selectbox("Dự án", options=list(proj_opts.keys()), format_func=lambda x: proj_opts[x])
                name = st.text_input("Tên Task")
                desc = st.text_area("Mô tả")
                hours = st.number_input("Giờ ước tính", min_value=1.0)
                deadline = st.date_input("Hạn chót")
                prio = st.selectbox("Độ ưu tiên (1=Cao nhất)", [1,2,3,4,5], index=2)
                
                if st.form_submit_button("Lưu"):
                    tid = make_id("TASK", "tasks")
                    insert_task({
                        "id": tid, "project_id": pid, "name": name, "description": desc,
                        "estimated_hours": hours, "deadline": deadline.isoformat(),
                        "priority": prio, "status": "pending"
                    })
                    st.success("Đã tạo Task!")
                    rerun_app()
    st.dataframe(fetch_tasks(), use_container_width=True)

def page_assignments():
    st.title("🤝 Phân công công việc")
    
    c1, c2 = st.columns([1, 3])
    with c1:
        st.markdown("### Công cụ")
        if st.button("🚀 Chạy phân công tối ưu", type="primary"):
            run_optimal_assignment()
        
        st.divider()
        if st.button("⚠️ Reset Phân công"):
            cur = conn.cursor()
            cur.execute("DELETE FROM assignments")
            cur.execute("UPDATE tasks SET assigned_to = NULL, status = 'pending'")
            cur.execute("UPDATE employees SET assigned_hours = 0")
            conn.commit()
            st.toast("Đã Reset toàn bộ!")
            time.sleep(1)
            rerun_app()
            
    with c2:
        st.subheader("Lịch sử phân công")
        st.dataframe(fetch_assignments(), use_container_width=True)

def page_database():
    st.title("🛠️ Database")
    if os.path.exists(DB_PATH):
        with open(DB_PATH, "rb") as f:
            st.download_button("📥 Tải SQLite File", f, "pm.sqlite")
    
    q = st.text_area("SQL Query", "SELECT * FROM vw_employee_details")
    if st.button("Run"):
        try:
            st.dataframe(df(q))
        except Exception as e:
            st.error(e)

st.sidebar.title("Quản lý Dự án")
menu = ["Dashboard", "Projects", "Employees", "Skill Catalog", "Tasks", "Assignments", "Database"]
choice = st.sidebar.radio("Menu", menu)

if choice == "Dashboard": page_dashboard()
elif choice == "Projects": page_projects()
elif choice == "Employees": page_employees()
elif choice == "Skill Catalog": page_skill_catalog()
elif choice == "Tasks": page_tasks()
elif choice == "Assignments": page_assignments()
elif choice == "Database": page_database()