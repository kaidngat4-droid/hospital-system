import sqlite3
import os
from datetime import datetime
from werkzeug.security import generate_password_hash

DB_PATH = os.path.join(os.path.dirname(__file__), "hospital.db")

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_database():
    conn = get_connection()
    cursor = conn.cursor()
    
    # ══════════════ TABLES ══════════════
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT DEFAULT 'user',
            department TEXT,
            phone TEXT,
            email TEXT,
            is_active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS departments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            name_en TEXT,
            description TEXT,
            floor TEXT,
            capacity INTEGER DEFAULT 20
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            specialty TEXT NOT NULL,
            department_id INTEGER,
            phone TEXT,
            email TEXT,
            license_number TEXT,
            experience_years INTEGER DEFAULT 0,
            is_active INTEGER DEFAULT 1,
            FOREIGN KEY (department_id) REFERENCES departments(id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            birth_date TEXT,
            gender TEXT,
            phone TEXT,
            address TEXT,
            blood_type TEXT,
            allergies TEXT,
            chronic_diseases TEXT,
            emergency_contact TEXT,
            emergency_phone TEXT,
            is_active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            doctor_id INTEGER NOT NULL,
            department_id INTEGER,
            appointment_date TEXT NOT NULL,
            appointment_time TEXT NOT NULL,
            status TEXT DEFAULT 'scheduled',
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients(id),
            FOREIGN KEY (doctor_id) REFERENCES doctors(id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS visits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            doctor_id INTEGER NOT NULL,
            appointment_id INTEGER,
            visit_date TEXT NOT NULL,
            chief_complaint TEXT,
            diagnosis TEXT,
            treatment TEXT,
            notes TEXT,
            status TEXT DEFAULT 'active',
            FOREIGN KEY (patient_id) REFERENCES patients(id),
            FOREIGN KEY (doctor_id) REFERENCES doctors(id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS medications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            generic_name TEXT,
            category TEXT,
            dosage_form TEXT,
            stock_quantity INTEGER DEFAULT 0,
            unit_price REAL DEFAULT 0,
            expiry_date TEXT
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS prescriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            visit_id INTEGER NOT NULL,
            medication_id INTEGER NOT NULL,
            dosage TEXT,
            frequency TEXT,
            duration TEXT,
            instructions TEXT,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (visit_id) REFERENCES visits(id),
            FOREIGN KEY (medication_id) REFERENCES medications(id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS lab_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            visit_id INTEGER NOT NULL,
            test_name TEXT NOT NULL,
            test_category TEXT,
            result TEXT,
            normal_range TEXT,
            status TEXT DEFAULT 'pending',
            test_date TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (visit_id) REFERENCES visits(id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS rooms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_number TEXT NOT NULL,
            room_type TEXT,
            department_id INTEGER,
            capacity INTEGER DEFAULT 1,
            occupied INTEGER DEFAULT 0,
            status TEXT DEFAULT 'available',
            FOREIGN KEY (department_id) REFERENCES departments(id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            room_id INTEGER,
            doctor_id INTEGER,
            admission_date TEXT NOT NULL,
            discharge_date TEXT,
            diagnosis TEXT,
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients(id),
            FOREIGN KEY (room_id) REFERENCES rooms(id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            visit_id INTEGER,
            admission_id INTEGER,
            total_amount REAL DEFAULT 0,
            paid_amount REAL DEFAULT 0,
            discount REAL DEFAULT 0,
            status TEXT DEFAULT 'unpaid',
            payment_method TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients(id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS invoice_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_id INTEGER NOT NULL,
            item_name TEXT NOT NULL,
            item_type TEXT,
            quantity INTEGER DEFAULT 1,
            unit_price REAL DEFAULT 0,
            total_price REAL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (invoice_id) REFERENCES invoices(id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS activity_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action TEXT NOT NULL,
            details TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    

    # جدول العمليات الجراحية
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS operations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            surgeon_id INTEGER NOT NULL,
            assistant_surgeon_id INTEGER,
            department_id INTEGER,
            room_id INTEGER,
            operation_name TEXT NOT NULL,
            operation_type TEXT,
            operation_date TEXT NOT NULL,
            operation_time TEXT,
            estimated_duration TEXT,
            anesthesia_type TEXT,
            pre_op_notes TEXT,
            post_op_notes TEXT,
            complications TEXT,
            status TEXT DEFAULT \'scheduled\',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients(id),
            FOREIGN KEY (surgeon_id) REFERENCES doctors(id),
            FOREIGN KEY (assistant_surgeon_id) REFERENCES doctors(id),
            FOREIGN KEY (room_id) REFERENCES rooms(id)
        )
    ''')

    # ══════════ EMR & E-Prescriptions ══════════
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS medical_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            visit_id INTEGER,
            record_type TEXT NOT NULL,
            title TEXT NOT NULL,
            content TEXT,
            vital_signs TEXT,
            symptoms TEXT,
            physical_exam TEXT,
            medical_history TEXT,
            family_history TEXT,
            notes TEXT,
            created_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients(id)
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS vital_signs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            visit_id INTEGER,
            blood_pressure TEXT,
            heart_rate INTEGER,
            temperature REAL,
            oxygen_saturation REAL,
            weight REAL,
            height REAL,
            bmi REAL,
            blood_sugar REAL,
            pain_scale INTEGER,
            recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients(id)
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS e_prescriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            prescription_code TEXT UNIQUE NOT NULL,
            patient_id INTEGER NOT NULL,
            doctor_id INTEGER NOT NULL,
            visit_id INTEGER,
            diagnosis TEXT,
            instructions TEXT,
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients(id),
            FOREIGN KEY (doctor_id) REFERENCES doctors(id)
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS e_prescription_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            prescription_id INTEGER NOT NULL,
            medication_id INTEGER NOT NULL,
            dosage TEXT,
            frequency TEXT,
            duration TEXT,
            route TEXT,
            instructions TEXT,
            quantity INTEGER DEFAULT 1,
            status TEXT DEFAULT 'pending',
            FOREIGN KEY (prescription_id) REFERENCES e_prescriptions(id),
            FOREIGN KEY (medication_id) REFERENCES medications(id)
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS medication_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            medication_name TEXT NOT NULL,
            dosage TEXT,
            start_date TEXT,
            end_date TEXT,
            prescribed_by INTEGER,
            reason TEXT,
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients(id)
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS vaccinations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            vaccine_name TEXT NOT NULL,
            dose_number INTEGER DEFAULT 1,
            administration_date TEXT NOT NULL,
            next_dose_date TEXT,
            batch_number TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients(id)
        )
    ''')

    # ══════════════ DEFAULT DATA ══════════════
    
    # Admin user
    cursor.execute('''
        INSERT OR IGNORE INTO users (id, username, password, full_name, role, department)
        VALUES (1, 'admin', ?, 'مدير النظام', 'admin', 'الإدارة')
    ''', (generate_password_hash('admin123'),))
    
    # Departments
    depts = [
        (1, 'الطوارئ', 'Emergency', 'قسم الطوارئ والإسعاف', 'الطابق الأرضي', 20),
        (2, 'الباطنية', 'Internal Medicine', 'الأمراض الباطنية', 'الطابق الأول', 30),
        (3, 'الجراحة', 'Surgery', 'الجراحة العامة', 'الطابق الثاني', 25),
        (4, 'الأطفال', 'Pediatrics', 'طب الأطفال', 'الطابق الأول', 25),
        (5, 'النساء والتوليد', 'OB/GYN', 'أمراض النساء والولادة', 'الطابق الثالث', 20),
        (6, 'العظام', 'Orthopedics', 'جراحة العظام', 'الطابق الثاني', 15),
        (7, 'القلب', 'Cardiology', 'أمراض القلب', 'الطابق الأول', 15),
        (8, 'المختبر', 'Laboratory', 'المختبر الطبي', 'الطابق الأرضي', 10),
    ]
    for d in depts:
        cursor.execute('''
            INSERT OR IGNORE INTO departments (id, name, name_en, description, floor, capacity)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', d)
    
    # Doctors
    docs = [
        (1, 'د. أحمد محمد', 'باطنية', 2, '777111222', 'ahmed@hospital.com', 'DOC001', 10),
        (2, 'د. سارة علي', 'نساء وتوليد', 5, '777333444', 'sara@hospital.com', 'DOC002', 8),
        (3, 'د. خالد عبدالله', 'جراحة', 3, '777555666', 'khaled@hospital.com', 'DOC003', 12),
        (4, 'د. فاطمة أحمد', 'أطفال', 4, '777777888', 'fatima@hospital.com', 'DOC004', 6),
        (5, 'د. محمد سعيد', 'عظام', 6, '777999000', 'mohammed@hospital.com', 'DOC005', 9),
    ]
    for doc in docs:
        cursor.execute('''
            INSERT OR IGNORE INTO doctors (id, full_name, specialty, department_id, phone, email, license_number, experience_years)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', doc)
    
    # Medications
    meds = [
        (1, 'باراسيتامول', 'Paracetamol', 'مسكنات', 'أقراص', 500, 500, '2027-12-01'),
        (2, 'أموكسيسيلين', 'Amoxicillin', 'مضادات حيوية', 'كبسولات', 300, 1200, '2027-06-01'),
        (3, 'إيبوبروفين', 'Ibuprofen', 'مسكنات', 'أقراص', 400, 800, '2027-09-01'),
        (4, 'أوميبرازول', 'Omeprazole', 'مضادات حموضة', 'كبسولات', 200, 1500, '2027-03-01'),
        (5, 'ميتفورمين', 'Metformin', 'سكري', 'أقراص', 250, 2000, '2027-11-01'),
    ]
    for med in meds:
        cursor.execute('''
            INSERT OR IGNORE INTO medications (id, name, generic_name, category, dosage_form, stock_quantity, unit_price, expiry_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', med)
    
    # Rooms
    rooms = [
        (1, '101', 'عامة', 2, 2, 0, 'available'),
        (2, '102', 'عامة', 2, 2, 0, 'available'),
        (3, '201', 'عامة', 3, 2, 0, 'available'),
        (4, '202', 'خاصة', 3, 1, 0, 'available'),
        (5, '301', 'خاصة', 5, 1, 0, 'available'),
    ]
    for room in rooms:
        cursor.execute('''
            INSERT OR IGNORE INTO rooms (id, room_number, room_type, department_id, capacity, occupied, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', room)
    
    conn.commit()
    conn.close()

def execute_query(query, params=(), fetchone=False, fetchall=False):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(query, params)
    
    if fetchone:
        result = cursor.fetchone()
    elif fetchall:
        result = cursor.fetchall()
    else:
        result = None
    
    conn.commit()
    conn.close()
    return result

def execute_many(query, params_list):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.executemany(query, params_list)
    conn.commit()
    conn.close()

def get_stats():
    conn = get_connection()
    cursor = conn.cursor()
    
    stats = {}
    
    cursor.execute("SELECT COUNT(*) FROM patients")
    stats['total_patients'] = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM doctors WHERE is_active = 1")
    stats['total_doctors'] = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM appointments WHERE date(appointment_date) = date('now')")
    stats['today_appointments'] = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM visits WHERE status = 'active'")
    stats['active_visits'] = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM admissions WHERE status = 'active'")
    stats['active_admissions'] = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM rooms WHERE status = 'available'")
    stats['available_rooms'] = cursor.fetchone()[0]
    
    cursor.execute("SELECT SUM(total_amount - paid_amount) FROM invoices WHERE status != 'paid'")
    result = cursor.fetchone()[0]
    stats['pending_payments'] = result or 0
    
    cursor.execute("SELECT COUNT(*) FROM medications WHERE stock_quantity < 50")
    stats['low_stock'] = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM lab_tests WHERE status = 'pending'")
    stats['pending_lab_tests'] = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM operations WHERE status = 'scheduled'")
    stats['scheduled_operations'] = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM operations WHERE status = 'in_progress'")
    stats['in_progress_operations'] = cursor.fetchone()[0]

    conn.close()
    return stats
