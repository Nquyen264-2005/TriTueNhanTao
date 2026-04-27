# chạy 2 lệnh:
# python -m pip install pandas openpyxl ortools matplotlib
# python PCTU.py

import sqlite3
import pandas as pd
from ortools.sat.python import cp_model
import matplotlib.pyplot as plt
from datetime import datetime

print("ĐANG CHẠY THUẬT TOÁN PHÂN CÔNG NHÂN SỰ TỐI ƯU...\n")

# db
conn = sqlite3.connect('database.sql')

# Lấy nhân viên active còn giờ làm
employees = pd.read_sql_query("""
    SELECT id, name, max_hours, assigned_hours, (max_hours - assigned_hours) AS available_hours
    FROM employees 
    WHERE status = 'active' AND (max_hours - assigned_hours) >= 8
""", conn)

# Lấy các task chưa giao (chưa có assigned_to)
tasks = pd.read_sql_query("""
    SELECT t.id, t.name AS task_name, t.estimated_hours, t.priority, t.deadline,
           p.name AS project_name
    FROM tasks t
    JOIN projects p ON t.project_id = p.id
    WHERE t.assigned_to IS NULL 
      AND t.status NOT IN ('completed', 'cancelled')
    ORDER BY t.priority ASC, t.deadline ASC
""", conn)

if tasks.empty:
    print("Tất cả task đã được phân công rồi!")
    exit()

# Kỹ năng task đòi:(((((  (k có thì nv nhịn) 
task_skills = pd.read_sql_query("SELECT task_id, skill_name, required_level FROM task_skills", conn)
# Kỹ năng nhân viên có
emp_skills = pd.read_sql_query("SELECT employee_id, skill_name, proficiency_level FROM employee_skills", conn)

conn.close()

# Hàm tính độ khớp kỹ năng (theo đúng logic view vw_skill_matching của bạn)
def skill_match(emp_level, req_level):
    scores = {
        ('expert', 'expert'): 1.0, ('expert', 'advanced'): 1.0, ('expert', 'intermediate'): 1.0, ('expert', 'beginner'): 1.0,
        ('advanced', 'expert'): 0.8, ('advanced', 'advanced'): 1.0, ('advanced', 'intermediate'): 1.0, ('advanced', 'beginner'): 1.0,
        ('intermediate', 'expert'): 0.4, ('intermediate', 'advanced'): 0.7, ('intermediate', 'intermediate'): 1.0, ('intermediate', 'beginner'): 1.0,
        ('beginner', 'expert'): 0.1, ('beginner', 'advanced'): 0.2, ('beginner', 'intermediate'): 0.5, ('beginner', 'beginner'): 1.0,
    }
    return scores.get((emp_level.lower(), req_level.lower()), 0.0)

# Tính điểm match(phù hợp) cho từng cặp (task, employee)
match_score = {}
for _, task in tasks.iterrows():
    req = task_skills[task_skills['task_id'] == task['id']]
    for _, emp in employees.iterrows():
        total = 0
        for _, r in req.iterrows():
            es = emp_skills[(emp_skills['employee_id'] == emp['id']) & 
                          (emp_skills['skill_name'] == r['skill_name'])]
            if len(es) > 0:
                total += skill_match(es.iloc[0]['proficiency_level'], r['required_level'])
        match_score[(task['id'], emp['id'])] = total / len(req) if len(req) > 0 else 0

# OR-Tools CP-SAT Solver
model = cp_model.CpModel()
solver = cp_model.CpSolver()
solver.parameters.max_time_in_seconds = 20.0

# Biến quyết định
x = {}
for _, t in tasks.iterrows():
    for _, e in employees.iterrows():
        # ít nhất 50% match mới được chọn
        if match_score.get((t['id'], e['id']), 0) >= 0.5:  
            x[(t['id'], e['id'])] = model.NewBoolVar(f"x_{t['id']}_{e['id']}")

# Ràng buộc 1: Mỗi task chỉ giao cho 1 ng
for _, t in tasks.iterrows():
    model.AddExactlyOne([x[(t['id'], e['id'])] 
                       for _, e in employees.iterrows() 
                       if (t['id'], e['id']) in x])

# Ràng buộc 2: K đc quá h
for _, e in employees.iterrows():
    model.Add(sum(x[(t['id'], e['id'])] * t['estimated_hours'] 
                 for _, t in tasks.iterrows() 
                 if (t['id'], e['id']) in x) <= e['available_hours'])

# Tối đa (skill_match × priority × 10) + tránh người quá tải
obj = []
for var in x.values():
    (tid, eid) = [k for k, v in x.items() if v == var][0]
    task_row = tasks[tasks['id'] == tid].iloc[0]
    emp_row = employees[employees['id'] == eid].iloc[0]
    priority_weight = 6 - task_row['priority']  # priority 1 nặng nhất
    obj.append(var * match_score[(tid, eid)] * priority_weight * 10)
model.Maximize(sum(obj))

status = solver.Solve(model)

# Xuất kết quả
if status in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
    print("THUẬT TOÁN TÌM THẤY LỜI GIẢI TỐI ƯU!\n")
    result = []
    new_load = employees.set_index('id')['assigned_hours'].to_dict()
    
    for (tid, eid), var in x.items():
        if solver.Value(var) == 1:
            t = tasks[tasks['id'] == tid].iloc[0]
            e = employees[employees['id'] == eid].iloc[0]
            match_pct = match_score[(tid, eid)] * 100
            new_load[eid] += t['estimated_hours']
            result.append({
                'Task': t['task_name'],
                'Dự án': t['project_name'],
                'Giờ': t['estimated_hours'],
                'Ưu tiên': t['priority'],
                'Deadline': t['deadline'][:10],
                '→ Giao cho': e['name'],
                'Skill Match': f"{match_pct:.1f}%",
                'Tải mới': f"{new_load[eid]}/{e['max_hours']}h"
            })
    
    df = pd.DataFrame(result)
    df.to_excel('PHAN_CONG_TOI_UU_KET_QUA.xlsx', index=False)
    
    print(df.to_string(index=False))
    #print("\nĐÃ XUẤT FILE: PHAN_CONG_TOI_UU_KET_QUA.xlsx")
    
    # Vẽ biểu đồ
    plt.figure(figsize=(10,6))
    names = employees['name'].tolist()
    before = employees['assigned_hours'].tolist()
    after = [new_load[eid] for eid in employees['id']]
    plt.bar(names, before, alpha=0.6, label='Trước phân công')
    plt.bar(names, [a-b for a,b in zip(after,before)], bottom=before, label='Sau phân công', color='green')
    plt.axhline(y=40, color='r', linestyle='--', alpha=0.5)
    plt.ylabel('Giờ làm việc')
    plt.title('TẢI NHÂN SỰ TRƯỚC & SAU KHI PHÂN CÔNG TỐI ƯU')
    plt.legend()
    plt.xticks(rotation=10)
    plt.tight_layout()
    plt.savefig('workload_chart.png', dpi=300)
    plt.show()
    
    print(f"\nSkill match trung bình: {df['Skill Match'].str.rstrip('%').astype(float).mean():.1f}%")
else:
    print("Không tìm thấy lời giải khả thi!")