"""
CHẠY DATABASE - Tạo database từ file SQL
"""

import sqlite3
import os

def create_database():
    """Tạo database từ file SQL"""
    
    db_file = "pm.sqlite"
    sql_file = "database.sql"
    
    print(f"📦 TẠO DATABASE: {db_file}")
    print(f"📄 Từ file: {sql_file}")
    
    # Kiểm tra file SQL có tồn tại không
    if not os.path.exists(sql_file):
        print(f"❌ Lỗi: Không tìm thấy file {sql_file}")
        return
    
    # Xóa file cũ nếu có
    if os.path.exists(db_file):
        print(f"⚠️  File {db_file} đã tồn tại, xóa file cũ...")
        os.remove(db_file)
    
    # Kết nối và tạo database
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    
    try:
        # Đọc file SQL
        with open(sql_file, 'r', encoding='utf-8') as f:
            sql_script = f.read()
        
        print("🔨 Đang tạo database...")
        
        # Chia nhỏ script thành các câu lệnh
        statements = sql_script.split(';')
        
        for i, stmt in enumerate(statements):
            stmt = stmt.strip()
            if stmt:
                try:
                    cursor.execute(stmt)
                    print(f"  ✓ {i+1}. Đã thực thi: {stmt[:50]}...")
                except sqlite3.Error as e:
                    print(f"  ⚠️  Lỗi ở lệnh {i+1}: {e}")
                    print(f"  Câu lệnh: {stmt[:100]}")
        
        conn.commit()
        
        # Kiểm tra các bảng đã tạo
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()
        
        print("\n✅ DATABASE ĐÃ ĐƯỢC TẠO THÀNH CÔNG!")
        print(f"📊 Số bảng: {len(tables)}")
        
        for table in tables:
            cursor.execute(f"SELECT COUNT(*) FROM {table[0]}")
            count = cursor.fetchone()[0]
            print(f"  • {table[0]}: {count} bản ghi")
        
        print(f"\n🎯 Database sẵn sàng: {db_file}")
        
    except Exception as e:
        print(f"❌ Lỗi khi tạo database: {e}")
    
    finally:
        conn.close()

def test_database():
    """Kiểm tra database đã tạo"""
    
    db_file = "pm.sqlite"
    
    if not os.path.exists(db_file):
        print(f"❌ Không tìm thấy file {db_file}")
        return
    
    print(f"\n🔍 KIỂM TRA DATABASE: {db_file}")
    
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    
    try:
        # Kiểm tra các bảng
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()
        
        print(f"📋 Danh sách bảng:")
        for table in tables:
            print(f"  • {table[0]}")
        
        # Thống kê tổng quan
        print("\n📊 THỐNG KÊ:")
        
        # Đếm nhân viên
        cursor.execute("SELECT COUNT(*) FROM employees")
        emp_count = cursor.fetchone()[0]
        print(f"  👥 Nhân viên: {emp_count}")
        
        # Đếm dự án
        cursor.execute("SELECT COUNT(*) FROM projects")
        proj_count = cursor.fetchone()[0]
        print(f"  📁 Dự án: {proj_count}")
        
        # Đếm task
        cursor.execute("SELECT COUNT(*) FROM tasks")
        task_count = cursor.fetchone()[0]
        print(f"  ✅ Tasks: {task_count}")
        
        # Đếm task chưa giao
        cursor.execute("SELECT COUNT(*) FROM tasks WHERE assigned_to IS NULL")
        unassigned = cursor.fetchone()[0]
        print(f"  ⏳ Task chưa giao: {unassigned}")
        
        print(f"\n🎯 Database hoạt động tốt!")
        
    except sqlite3.Error as e:
        print(f"❌ Lỗi khi kiểm tra: {e}")
    
    finally:
        conn.close()

def add_sample_query():
    """Thêm truy vấn mẫu để test"""
    
    db_file = "pm.sqlite"
    
    if not os.path.exists(db_file):
        print("❌ Chưa có database!")
        return
    
    conn = sqlite3.connect(db_file)
    
    print("\n🔎 TRUY VẤN MẪU:")
    
    # Truy vấn 1: Nhân viên và kỹ năng
    print("1. Nhân viên có kỹ năng Python:")
    df = pd.read_sql_query("""
        SELECT e.name, e.position, es.proficiency_level
        FROM employees e
        JOIN employee_skills es ON e.id = es.employee_id
        WHERE es.skill_name = 'Python'
        ORDER BY es.proficiency_level DESC
    """, conn)
    print(df.to_string(index=False))
    
    # Truy vấn 2: Task cần phân công
    print("\n2. Task chưa được phân công:")
    df = pd.read_sql_query("""
        SELECT t.name, t.estimated_hours, t.priority, p.name as project
        FROM tasks t
        JOIN projects p ON t.project_id = p.id
        WHERE t.assigned_to IS NULL
        ORDER BY t.priority, t.deadline
    """, conn)
    print(df.to_string(index=False))
    
    conn.close()

if __name__ == "__main__":
    import pandas as pd
    
    print("="*50)
    print("CÔNG CỤ QUẢN LÝ DATABASE")
    print("="*50)
    
    while True:
        print("\nChọn chức năng:")
        print("1. Tạo database mới")
        print("2. Kiểm tra database hiện tại")
        print("3. Chạy truy vấn mẫu")
        print("4. Thoát")
        
        choice = input("Chọn (1-4): ").strip()
        
        if choice == '1':
            create_database()
        elif choice == '2':
            test_database()
        elif choice == '3':
            add_sample_query()
        elif choice == '4':
            print("👋 Tạm biệt!")
            break
        else:
            print("❌ Lựa chọn không hợp lệ!")