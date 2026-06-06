import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, render_template, request, redirect, url_for, flash, session, send_file
from werkzeug.security import check_password_hash, generate_password_hash
from functools import wraps
from datetime import datetime, timedelta

import backup
import audit
from database.db import get_connection, execute_query, get_stats, init_database, DB_PATH

app = Flask(__name__)
app.secret_key = 'hospital-secret-2024'
app.config['JSON_AS_ASCII'] = False

# ═══════ Decorators ═══════
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('يرجى تسجيل الدخول أولاً', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        if session.get('role') != 'admin':
            flash('غير مصرح', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated

# ═══════ Auth Routes ═══════
@app.route('/')
def index():
    return redirect(url_for('dashboard') if 'user_id' in session else url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        user = execute_query(
            "SELECT * FROM users WHERE username = ? AND is_active = 1",
            (username,), fetchone=True
        )
        
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['full_name'] = user['full_name']
            session['role'] = user['role']
            session['department'] = user['department']
            audit.log_activity('login', 'auth', details=f"تسجيل دخول: {username}")
            flash(f'مرحباً {user["full_name"]}', 'success')
            return redirect(url_for('dashboard'))
        
        flash('خطأ في اسم المستخدم أو كلمة المرور', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    audit.log_activity('logout', 'auth', details=f"تسجيل خروج: {session.get('username', '')}")
    session.clear()
    flash('تم تسجيل الخروج', 'info')
    return redirect(url_for('login'))

# ═══════ Dashboard ═══════
@app.route('/dashboard')
@login_required
def dashboard():
    stats = get_stats()
    today = datetime.now().strftime('%Y-%m-%d')
    
    today_appointments = execute_query(
        """SELECT a.*, p.full_name as patient_name, d.full_name as doctor_name
           FROM appointments a
           JOIN patients p ON a.patient_id = p.id
           JOIN doctors d ON a.doctor_id = d.id
           WHERE a.appointment_date = ?
           ORDER BY a.appointment_time""",
        (today,), fetchall=True
    )
    
    return render_template('dashboard.html', stats=stats, today_appointments=today_appointments)

# ═══════ Patients ═══════
@app.route('/patients')
@login_required
def patients_list():
    search = request.args.get('search', '').strip()
    patient_id = request.args.get('patient_id', '').strip()
    phone = request.args.get('phone', '').strip()
    blood_type = request.args.get('blood_type', '').strip()
    gender = request.args.get('gender', '').strip()
    date_from = request.args.get('date_from', '').strip()
    date_to = request.args.get('date_to', '').strip()
    
    query = "SELECT * FROM patients WHERE 1=1"
    params = []
    
    if search:
        query += " AND full_name LIKE ?"
        params.append(f'%{search}%')
    if patient_id:
        query += " AND patient_id LIKE ?"
        params.append(f'%{patient_id}%')
    if phone:
        query += " AND phone LIKE ?"
        params.append(f'%{phone}%')
    if blood_type:
        query += " AND blood_type = ?"
        params.append(blood_type)
    if gender:
        query += " AND gender = ?"
        params.append(gender)
    if date_from:
        query += " AND date(created_at) >= ?"
        params.append(date_from)
    if date_to:
        query += " AND date(created_at) <= ?"
        params.append(date_to)
    
    query += " ORDER BY created_at DESC"
    
    patients = execute_query(query, tuple(params), fetchall=True)
    
    return render_template('patients/list.html', patients=patients, search=search)


@app.route('/patients/<int:id>')
@login_required
def patient_detail(id):
    patient = execute_query("SELECT * FROM patients WHERE id = ?", (id,), fetchone=True)
    if not patient:
        flash('المريض غير موجود', 'danger')
        return redirect(url_for('patients_list'))
    
    visits = execute_query(
        """SELECT v.*, d.full_name as doctor_name
           FROM visits v JOIN doctors d ON v.doctor_id = d.id
           WHERE v.patient_id = ? ORDER BY v.visit_date DESC""",
        (id,), fetchall=True
    )
    
    appointments = execute_query(
        """SELECT a.*, d.full_name as doctor_name
           FROM appointments a JOIN doctors d ON a.doctor_id = d.id
           WHERE a.patient_id = ? ORDER BY a.appointment_date DESC""",
        (id,), fetchall=True
    )
    
    return render_template('patients/detail.html', patient=patient, visits=visits, appointments=appointments)

@app.route('/patients/add', methods=['GET', 'POST'])
@login_required
def patient_add():
    if request.method == 'POST':
        year = datetime.now().strftime('%Y')
        count = execute_query("SELECT COUNT(*) FROM patients", fetchone=True)[0] + 1
        patient_id = f"P-{year}-{count:05d}"
        
        execute_query("""
            INSERT INTO patients (patient_id, full_name, birth_date, gender, phone, 
                                address, blood_type, allergies, chronic_diseases,
                                emergency_contact, emergency_phone)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            patient_id,
            request.form.get('full_name', ''),
            request.form.get('birth_date', ''),
            request.form.get('gender', ''),
            request.form.get('phone', ''),
            request.form.get('address', ''),
            request.form.get('blood_type', ''),
            request.form.get('allergies', ''),
            request.form.get('chronic_diseases', ''),
            request.form.get('emergency_contact', ''),
            request.form.get('emergency_phone', ''),
        ))
        
        flash('تم إضافة المريض بنجاح', 'success')
        return redirect(url_for('patients_list'))
    
    return render_template('patients/add.html')

# ═══════ Appointments ═══════
@app.route('/appointments')
@login_required
def appointments_list():
    date_filter = request.args.get('date', datetime.now().strftime('%Y-%m-%d'))
    
    appointments = execute_query(
        """SELECT a.*, p.full_name as patient_name, p.patient_id, d.full_name as doctor_name
           FROM appointments a
           JOIN patients p ON a.patient_id = p.id
           JOIN doctors d ON a.doctor_id = d.id
           WHERE a.appointment_date = ?
           ORDER BY a.appointment_time""",
        (date_filter,), fetchall=True
    )
    
    patients = execute_query("SELECT id, full_name, patient_id FROM patients", fetchall=True)
    doctors = execute_query("SELECT * FROM doctors WHERE is_active = 1", fetchall=True)
    
    return render_template('appointments/list.html', 
                         appointments=appointments, patients=patients, 
                         doctors=doctors, date_filter=date_filter)

@app.route('/appointments/add', methods=['POST'])
@login_required
def appointment_add():
    execute_query("""
        INSERT INTO appointments (patient_id, doctor_id, appointment_date, appointment_time, notes)
        VALUES (?, ?, ?, ?, ?)
    """, (
        request.form.get('patient_id'),
        request.form.get('doctor_id'),
        request.form.get('appointment_date'),
        request.form.get('appointment_time'),
        request.form.get('notes', ''),
    ))
    
    flash('تم حجز الموعد بنجاح', 'success')
    return redirect(url_for('appointments_list'))

# ═══════ Visits ═══════
@app.route('/visits')
@login_required
def visits_list():
    visits = execute_query(
        """SELECT v.*, p.full_name as patient_name, d.full_name as doctor_name
           FROM visits v
           JOIN patients p ON v.patient_id = p.id
           JOIN doctors d ON v.doctor_id = d.id
           ORDER BY v.visit_date DESC LIMIT 50""",
        fetchall=True
    )
    return render_template('visits/list.html', visits=visits)


@app.route('/visits/<int:id>')
@login_required
def visit_detail(id):
    visit = execute_query(
        """SELECT v.*, p.full_name as patient_name, p.patient_id, p.blood_type,
                  d.full_name as doctor_name, d.specialty
           FROM visits v
           JOIN patients p ON v.patient_id = p.id
           JOIN doctors d ON v.doctor_id = d.id
           WHERE v.id = ?""",
        (id,), fetchone=True
    )
    
    if not visit:
        flash('الزيارة غير موجودة', 'danger')
        return redirect(url_for('visits_list'))
    
    prescriptions = execute_query(
        """SELECT pr.*, m.name as medication_name, m.dosage_form
           FROM prescriptions pr
           JOIN medications m ON pr.medication_id = m.id
           WHERE pr.visit_id = ?""",
        (id,), fetchall=True
    )
    
    lab_tests = execute_query(
        "SELECT * FROM lab_tests WHERE visit_id = ?",
        (id,), fetchall=True
    )
    
    medications = execute_query("SELECT * FROM medications WHERE stock_quantity > 0", fetchall=True)
    
    return render_template('visits/detail.html',
                         visit=visit,
                         prescriptions=prescriptions,
                         lab_tests=lab_tests,
                         medications=medications)

@app.route('/visits/add', methods=['GET', 'POST'])
@login_required
def visit_add():
    if request.method == 'POST':
        execute_query("""
            INSERT INTO visits (patient_id, doctor_id, visit_date, chief_complaint, diagnosis, treatment, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            request.form.get('patient_id'),
            request.form.get('doctor_id'),
            request.form.get('visit_date', datetime.now().strftime('%Y-%m-%d')),
            request.form.get('chief_complaint', ''),
            request.form.get('diagnosis', ''),
            request.form.get('treatment', ''),
            request.form.get('notes', ''),
        ))
        flash('تمت إضافة الزيارة بنجاح', 'success')
        return redirect(url_for('visits_list'))
    
    patients = execute_query("SELECT id, full_name, patient_id FROM patients", fetchall=True)
    doctors = execute_query("SELECT * FROM doctors WHERE is_active = 1", fetchall=True)
    return render_template('visits/add.html', patients=patients, doctors=doctors)

# ═══════ Doctors ═══════
@app.route('/doctors')
@login_required
def doctors_list():
    doctors = execute_query(
        """SELECT d.*, dep.name as department_name
           FROM doctors d
           LEFT JOIN departments dep ON d.department_id = dep.id
           ORDER BY d.full_name""",
        fetchall=True
    )
    return render_template('doctors/list.html', doctors=doctors)

# ═══════ Departments ═══════
@app.route('/departments')
@login_required
def departments_list():
    departments = execute_query(
        """SELECT d.*, COUNT(DISTINCT doc.id) as doctors_count,
                  COUNT(DISTINCT r.id) as rooms_count
           FROM departments d
           LEFT JOIN doctors doc ON d.id = doc.department_id
           LEFT JOIN rooms r ON d.id = r.department_id
           GROUP BY d.id""",
        fetchall=True
    )
    return render_template('departments/list.html', departments=departments)

# ═══════ Medications ═══════
@app.route('/medications')
@login_required
def medications_list():
    medications = execute_query("SELECT * FROM medications ORDER BY name", fetchall=True)
    return render_template('medications/list.html', medications=medications)

# ═══════ Rooms ═══════
@app.route('/rooms')
@login_required
def rooms_list():
    rooms = execute_query(
        """SELECT r.*, d.name as department_name,
                  p.full_name as patient_name
           FROM rooms r
           LEFT JOIN departments d ON r.department_id = d.id
           LEFT JOIN admissions a ON r.id = a.room_id AND a.status = 'active'
           LEFT JOIN patients p ON a.patient_id = p.id
           ORDER BY r.room_number""",
        fetchall=True
    )
    return render_template('rooms/list.html', rooms=rooms)

# ═══════ Admissions ═══════
@app.route('/admissions')
@login_required
def admissions_list():
    admissions = execute_query(
        """SELECT a.*, p.full_name as patient_name, p.patient_id,
                  r.room_number, d.full_name as doctor_name
           FROM admissions a
           JOIN patients p ON a.patient_id = p.id
           LEFT JOIN rooms r ON a.room_id = r.id
           LEFT JOIN doctors d ON a.doctor_id = d.id
           ORDER BY a.admission_date DESC""",
        fetchall=True
    )
    return render_template('admissions/list.html', admissions=admissions)

# ═══════ Invoices ═══════
@app.route('/invoices')
@login_required
def invoices_list():
    invoices = execute_query(
        """SELECT i.*, p.full_name as patient_name, p.patient_id
           FROM invoices i
           JOIN patients p ON i.patient_id = p.id
           ORDER BY i.created_at DESC""",
        fetchall=True
    )
    return render_template('invoices/list.html', invoices=invoices)

# ═══════ Reports ═══════
@app.route('/reports')
@login_required
def reports():
    return render_template('reports/index.html')

# ═══════ Settings ═══════
@app.route('/settings')
@admin_required
def settings():
    users = execute_query("SELECT * FROM users ORDER BY created_at DESC", fetchall=True)
    return render_template('settings/index.html', users=users)

@app.route('/settings/users/add', methods=['POST'])
@admin_required
def add_user():
    try:
        execute_query(
            "INSERT INTO users (username, password, full_name, role, department) VALUES (?, ?, ?, ?, ?)",
            (
                request.form.get('username', ''),
                generate_password_hash(request.form.get('password', '')),
                request.form.get('full_name', ''),
                request.form.get('role', 'user'),
                request.form.get('department', ''),
            )
        )
        flash('تم إضافة المستخدم', 'success')
    except:
        flash('اسم المستخدم موجود مسبقاً', 'danger')
    return redirect(url_for('settings'))

# ═══════ Error Handlers ═══════

@app.route('/patients/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def patient_edit(id):
    patient = execute_query("SELECT * FROM patients WHERE id = ?", (id,), fetchone=True)
    if not patient:
        flash('المريض غير موجود', 'danger')
        return redirect(url_for('patients_list'))
    
    if request.method == 'POST':
        execute_query(
            """UPDATE patients SET full_name=?, birth_date=?, gender=?, phone=?, address=?,
               blood_type=?, allergies=?, chronic_diseases=?, emergency_contact=?, emergency_phone=?
               WHERE id=?""",
            (request.form.get('full_name',''), request.form.get('birth_date',''),
             request.form.get('gender',''), request.form.get('phone',''),
             request.form.get('address',''), request.form.get('blood_type',''),
             request.form.get('allergies',''), request.form.get('chronic_diseases',''),
             request.form.get('emergency_contact',''), request.form.get('emergency_phone',''), id)
        )
        flash('تم تحديث بيانات المريض بنجاح', 'success')
        return redirect(url_for('patient_detail', id=id))
    
    return render_template('patients/edit.html', patient=patient)

@app.errorhandler(404)
def not_found(e):
    return render_template('errors/404.html'), 404

@app.errorhandler(500)
def server_error(e):
    return render_template('errors/500.html'), 500

# ═══════ Main ═══════

# ═══════ Lab Tests Routes ═══════
@app.route('/lab-tests')
@login_required
def lab_tests_list():
    status_filter = request.args.get('status', '')
    
    query = """SELECT lt.*, p.full_name as patient_name, p.patient_id
               FROM lab_tests lt
               JOIN visits v ON lt.visit_id = v.id
               JOIN patients p ON v.patient_id = p.id
               WHERE 1=1"""
    params = []
    
    if status_filter:
        query += " AND lt.status = ?"
        params.append(status_filter)
    
    query += " ORDER BY lt.created_at DESC"
    
    lab_tests = execute_query(query, tuple(params), fetchall=True)
    
    stats = execute_query(
        """SELECT COUNT(*) as total,
                  SUM(CASE WHEN status='pending' THEN 1 ELSE 0 END) as pending,
                  SUM(CASE WHEN status='completed' THEN 1 ELSE 0 END) as completed
           FROM lab_tests""", fetchone=True)
    
    return render_template('lab_tests/list.html', lab_tests=lab_tests, stats=stats,
                         status_filter=status_filter)

@app.route('/lab-tests/<int:id>')
@login_required
def lab_test_detail(id):
    lab_test = execute_query(
        """SELECT lt.*, p.full_name as patient_name, p.patient_id,
                  d.full_name as doctor_name
           FROM lab_tests lt
           JOIN visits v ON lt.visit_id = v.id
           JOIN patients p ON v.patient_id = p.id
           JOIN doctors d ON v.doctor_id = d.id
           WHERE lt.id = ?""", (id,), fetchone=True)
    
    if not lab_test:
        flash('التحليل غير موجود', 'danger')
        return redirect(url_for('lab_tests_list'))
    
    return render_template('lab_tests/detail.html', lab_test=lab_test)

@app.route('/lab-tests/<int:id>/update', methods=['POST'])
@login_required
def lab_test_update(id):
    result = request.form.get('result', '')
    normal_range = request.form.get('normal_range', '')
    status = request.form.get('status', 'completed')
    notes = request.form.get('notes', '')
    
    execute_query(
        "UPDATE lab_tests SET result=?, normal_range=?, status=?, notes=? WHERE id=?",
        (result, normal_range, status, notes, id))
    
    flash('تم تحديث نتيجة التحليل', 'success')
    return redirect(url_for('lab_test_detail', id=id))

# ═══════ Operations Routes ═══════
@app.route('/operations')
@login_required
def operations_list():
    status_filter = request.args.get('status', '')
    
    query = """SELECT o.*, p.full_name as patient_name, p.patient_id,
                      d.full_name as surgeon_name
               FROM operations o
               JOIN patients p ON o.patient_id = p.id
               JOIN doctors d ON o.surgeon_id = d.id
               WHERE 1=1"""
    params = []
    
    if status_filter:
        query += " AND o.status = ?"
        params.append(status_filter)
    
    query += " ORDER BY o.operation_date DESC"
    
    operations = execute_query(query, tuple(params), fetchall=True)
    
    stats = execute_query(
        """SELECT COUNT(*) as total,
                  SUM(CASE WHEN status='scheduled' THEN 1 ELSE 0 END) as scheduled,
                  SUM(CASE WHEN status='completed' THEN 1 ELSE 0 END) as completed
           FROM operations""", fetchone=True)
    
    doctors = execute_query("SELECT * FROM doctors WHERE is_active=1", fetchall=True)
    patients = execute_query("SELECT id, full_name, patient_id FROM patients", fetchall=True)
    
    return render_template('operations/list.html', operations=operations, stats=stats,
                         status_filter=status_filter, doctors=doctors, patients=patients)

@app.route('/operations/add', methods=['POST'])
@login_required
def operation_add():
    execute_query("""
        INSERT INTO operations (patient_id, surgeon_id, operation_name, operation_type,
                              operation_date, operation_time, estimated_duration,
                              anesthesia_type, pre_op_notes, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'scheduled')
    """, (
        request.form.get('patient_id'),
        request.form.get('surgeon_id'),
        request.form.get('operation_name', ''),
        request.form.get('operation_type', ''),
        request.form.get('operation_date'),
        request.form.get('operation_time'),
        request.form.get('estimated_duration', ''),
        request.form.get('anesthesia_type', ''),
        request.form.get('pre_op_notes', '')
    ))
    
    flash('تم جدولة العملية بنجاح', 'success')
    return redirect(url_for('operations_list'))

@app.route('/operations/<int:id>')
@login_required
def operation_detail(id):
    operation = execute_query(
        """SELECT o.*, p.full_name as patient_name, p.patient_id, p.blood_type,
                  d.full_name as surgeon_name,
                  dep.name as department_name, r.room_number
           FROM operations o
           JOIN patients p ON o.patient_id = p.id
           JOIN doctors d ON o.surgeon_id = d.id
           LEFT JOIN departments dep ON o.department_id = dep.id
           LEFT JOIN rooms r ON o.room_id = r.id
           WHERE o.id = ?""", (id,), fetchone=True)
    
    if not operation:
        flash('العملية غير موجودة', 'danger')
        return redirect(url_for('operations_list'))
    
    return render_template('operations/detail.html', operation=operation)

@app.route('/operations/<int:id>/update', methods=['POST'])
@login_required
def operation_update(id):
    status = request.form.get('status')
    post_op_notes = request.form.get('post_op_notes', '')
    
    execute_query(
        "UPDATE operations SET status=?, post_op_notes=? WHERE id=?",
        (status, post_op_notes, id))
    
    flash('تم تحديث العملية', 'success')
    return redirect(url_for('operation_detail', id=id))


@app.route('/notifications')
@login_required
def notifications():
    today = datetime.now().strftime('%Y-%m-%d')
    
    # أدوية منخفضة المخزون
    low_stock_meds = execute_query(
        "SELECT * FROM medications WHERE stock_quantity < 50 ORDER BY stock_quantity ASC",
        fetchall=True
    )
    
    # أدوية قريبة من الصلاحية
    expiring_meds = execute_query(
        """SELECT *, CAST(julianday(expiry_date) - julianday('now') AS INTEGER) as days_left
           FROM medications 
           WHERE expiry_date IS NOT NULL 
           AND CAST(julianday(expiry_date) - julianday('now') AS INTEGER) < 90
           ORDER BY days_left ASC""",
        fetchall=True
    )
    
    # مواعيد اليوم
    today_appointments = execute_query(
        """SELECT a.*, p.full_name as patient_name, d.full_name as doctor_name
           FROM appointments a
           JOIN patients p ON a.patient_id = p.id
           JOIN doctors d ON a.doctor_id = d.id
           WHERE a.appointment_date = ?
           ORDER BY a.appointment_time""",
        (today,), fetchall=True
    )
    
    # تحاليل معلقة
    pending_lab_tests = execute_query(
        """SELECT lt.*, p.full_name as patient_name
           FROM lab_tests lt
           JOIN visits v ON lt.visit_id = v.id
           JOIN patients p ON v.patient_id = p.id
           WHERE lt.status = 'pending'
           ORDER BY lt.test_date DESC""",
        fetchall=True
    )
    
    return render_template('notifications.html',
                         low_stock_meds=low_stock_meds,
                         expiring_meds=expiring_meds,
                         today_appointments=today_appointments,
                         pending_lab_tests=pending_lab_tests)


@app.route('/api/stock-status')
@login_required
def api_stock_status():
    available = execute_query("SELECT COUNT(*) FROM medications WHERE stock_quantity >= 50", fetchone=True)[0]
    low = execute_query("SELECT COUNT(*) FROM medications WHERE stock_quantity > 0 AND stock_quantity < 50", fetchone=True)[0]
    out = execute_query("SELECT COUNT(*) FROM medications WHERE stock_quantity <= 0", fetchone=True)[0]
    return jsonify({'available': available, 'low': low, 'out': out})

@app.route('/api/operations-status')
@login_required
def api_operations_status():
    data = execute_query(
        """SELECT status, COUNT(*) as count FROM operations
           WHERE date(operation_date) >= date('now', '-30 days')
           GROUP BY status""",
        fetchall=True
    )
    result = {}
    for row in data:
        result[row['status']] = row['count']
    return jsonify(result)

@app.route('/api/report/<report_type>')
@login_required
def api_report(report_type):
    if report_type == 'patients':
        patients = execute_query("SELECT * FROM patients ORDER BY created_at DESC", fetchall=True)
        html = '<html dir="rtl"><head><meta charset="UTF-8"><title>تقرير المرضى</title>'
        html += '<style>body{font-family:Tahoma;padding:20px;}table{width:100%;border-collapse:collapse;}th,td{border:1px solid #ddd;padding:8px;text-align:right;}th{background:#1a73e8;color:white;}</style></head><body>'
        html += '<h1>🏥 تقرير المرضى</h1><table><tr><th>رقم المريض</th><th>الاسم</th><th>الهاتف</th><th>فصيلة الدم</th><th>تاريخ التسجيل</th></tr>'
        for p in patients:
            html += f'<tr><td>{p["patient_id"]}</td><td>{p["full_name"]}</td><td>{p["phone"] or "-"}</td><td>{p["blood_type"] or "-"}</td><td>{p["created_at"][:10] if p["created_at"] else "-"}</td></tr>'
        html += '</table><script>window.print();</script></body></html>'
        return html
    
    elif report_type == 'medications':
        meds = execute_query("SELECT * FROM medications ORDER BY stock_quantity ASC", fetchall=True)
        html = '<html dir="rtl"><head><meta charset="UTF-8"><title>تقرير المخزون</title>'
        html += '<style>body{font-family:Tahoma;padding:20px;}table{width:100%;border-collapse:collapse;}th,td{border:1px solid #ddd;padding:8px;}th{background:#e53935;color:white;}.low{background:#fff3cd;}.out{background:#f8d7da;}</style></head><body>'
        html += '<h1>💊 تقرير المخزون</h1><table><tr><th>الدواء</th><th>المخزون</th><th>السعر</th><th>الصلاحية</th></tr>'
        for m in meds:
            cls = 'out' if m['stock_quantity'] <= 0 else ('low' if m['stock_quantity'] < 50 else '')
            html += f'<tr class="{cls}"><td>{m["name"]}</td><td>{m["stock_quantity"]}</td><td>{m["unit_price"]}</td><td>{m["expiry_date"] or "-"}</td></tr>'
        html += '</table><script>window.print();</script></body></html>'
        return html
    
    elif report_type == 'operations':
        ops = execute_query("""SELECT o.*, p.full_name as patient_name, d.full_name as surgeon_name
                              FROM operations o JOIN patients p ON o.patient_id=p.id
                              JOIN doctors d ON o.surgeon_id=d.id
                              WHERE o.status='scheduled' ORDER BY o.operation_date""", fetchall=True)
        html = '<html dir="rtl"><head><meta charset="UTF-8"><title>تقرير العمليات</title>'
        html += '<style>body{font-family:Tahoma;padding:20px;}table{width:100%;border-collapse:collapse;}th,td{border:1px solid #ddd;padding:8px;}th{background:#7c4dff;color:white;}</style></head><body>'
        html += '<h1>🔪 تقرير العمليات المجدولة</h1><table><tr><th>العملية</th><th>المريض</th><th>الجراح</th><th>التاريخ</th></tr>'
        for op in ops:
            html += f'<tr><td>{op["operation_name"]}</td><td>{op["patient_name"]}</td><td>{op["surgeon_name"]}</td><td>{op["operation_date"]}</td></tr>'
        html += '</table><script>window.print();</script></body></html>'
        return html
    
    elif report_type == 'invoices':
        invoices = execute_query("""SELECT i.*, p.full_name as patient_name
                                   FROM invoices i JOIN patients p ON i.patient_id=p.id
                                   ORDER BY i.created_at DESC""", fetchall=True)
        html = '<html dir="rtl"><head><meta charset="UTF-8"><title>تقرير الفواتير</title>'
        html += '<style>body{font-family:Tahoma;padding:20px;}table{width:100%;border-collapse:collapse;}th,td{border:1px solid #ddd;padding:8px;}th{background:#00c853;color:white;}</style></head><body>'
        html += '<h1>💰 تقرير الفواتير</h1><table><tr><th>#</th><th>المريض</th><th>الإجمالي</th><th>المدفوع</th><th>الحالة</th></tr>'
        for inv in invoices:
            html += f'<tr><td>{inv["id"]}</td><td>{inv["patient_name"]}</td><td>{inv["total_amount"]}</td><td>{inv["paid_amount"]}</td><td>{inv["status"]}</td></tr>'
        html += '</table><script>window.print();</script></body></html>'
        return html
    
    elif report_type == 'doctors':
        doctors = execute_query("""SELECT d.*, dep.name as department_name
                                  FROM doctors d LEFT JOIN departments dep ON d.department_id=dep.id
                                  ORDER BY d.full_name""", fetchall=True)
        html = '<html dir="rtl"><head><meta charset="UTF-8"><title>تقرير الأطباء</title>'
        html += '<style>body{font-family:Tahoma;padding:20px;}table{width:100%;border-collapse:collapse;}th,td{border:1px solid #ddd;padding:8px;}th{background:#1a73e8;color:white;}</style></head><body>'
        html += '<h1>👨‍⚕️ تقرير الأطباء</h1><table><tr><th>الاسم</th><th>التخصص</th><th>القسم</th><th>الهاتف</th></tr>'
        for d in doctors:
            html += f'<tr><td>{d["full_name"]}</td><td>{d["specialty"]}</td><td>{d["department_name"] or "-"}</td><td>{d["phone"] or "-"}</td></tr>'
        html += '</table><script>window.print();</script></body></html>'
        return html
    
    elif report_type == 'appointments':
        today = datetime.now().strftime('%Y-%m-%d')
        apps = execute_query("""SELECT a.*, p.full_name as patient_name, d.full_name as doctor_name
                               FROM appointments a JOIN patients p ON a.patient_id=p.id
                               JOIN doctors d ON a.doctor_id=d.id
                               WHERE a.appointment_date=?
                               ORDER BY a.appointment_time""", (today,), fetchall=True)
        html = '<html dir="rtl"><head><meta charset="UTF-8"><title>تقرير المواعيد</title>'
        html += '<style>body{font-family:Tahoma;padding:20px;}table{width:100%;border-collapse:collapse;}th,td{border:1px solid #ddd;padding:8px;}th{background:#fb8c00;color:white;}</style></head><body>'
        html += f'<h1>📅 مواعيد اليوم ({today})</h1><table><tr><th>الوقت</th><th>المريض</th><th>الطبيب</th><th>الحالة</th></tr>'
        for a in apps:
            html += f'<tr><td>{a["appointment_time"]}</td><td>{a["patient_name"]}</td><td>{a["doctor_name"]}</td><td>{a["status"]}</td></tr>'
        html += '</table><script>window.print();</script></body></html>'
        return html
    
    return 'نوع تقرير غير معروف', 404


@app.route('/prescriptions')
@login_required
def prescriptions_list():
    prescriptions = execute_query(
        """SELECT ep.*, p.full_name as patient_name, d.full_name as doctor_name
           FROM e_prescriptions ep
           JOIN patients p ON ep.patient_id = p.id
           JOIN doctors d ON ep.doctor_id = d.id
           ORDER BY ep.created_at DESC""",
        fetchall=True
    )
    return render_template('prescriptions/list.html', prescriptions=prescriptions)


# ═══════ Backup Routes ═══════
@app.route('/backup')
@admin_required
def backup_manage():
    import backup as bk
    backups = bk.get_backup_list()
    config = bk.load_config()
    total_size = sum(b['size'] for b in backups)
    last = backups[0]['date'] if backups else None
    
    return render_template('backup/manage.html',
                         backups=backups,
                         config=config,
                         total_size_mb=round(total_size/1048576, 1),
                         last_backup=last)

@app.route('/backup/create')
@admin_required
def backup_create():
    import backup as bk
    file = bk.create_backup('full')
    if file:
        flash(f'✅ تم إنشاء النسخة: {os.path.basename(file)}', 'success')
    else:
        flash('❌ فشل إنشاء النسخة', 'danger')
    return redirect(url_for('backup_manage'))

@app.route('/backup/export/<table>')
@admin_required
def backup_export_csv(table):
    import backup as bk
    file = bk.export_table_to_csv(table, datetime.now().strftime('%Y%m%d_%H%M%S'))
    if file and os.path.exists(file):
        return send_file(file, as_attachment=True)
    flash('فشل التصدير', 'danger')
    return redirect(url_for('backup_manage'))

@app.route('/backup/export-all')
@admin_required
def backup_export_all():
    import backup as bk
    file = bk.export_all_to_json(datetime.now().strftime('%Y%m%d_%H%M%S'))
    if file and os.path.exists(file):
        return send_file(file, as_attachment=True)
    flash('فشل التصدير', 'danger')
    return redirect(url_for('backup_manage'))

@app.route('/backup/download/<filename>')
@admin_required
def backup_download(filename):
    path = os.path.join('backups', filename)
    if os.path.exists(path):
        return send_file(path, as_attachment=True)
    flash('الملف غير موجود', 'danger')
    return redirect(url_for('backup_manage'))

@app.route('/backup/restore/<filename>')
@admin_required
def backup_restore(filename):
    import backup as bk
    path = os.path.join('backups', filename)
    if bk.restore_backup(path):
        flash('✅ تمت استعادة النسخة بنجاح', 'success')
    else:
        flash('❌ فشلت الاستعادة', 'danger')
    return redirect(url_for('backup_manage'))

@app.route('/backup/delete/<filename>')
@admin_required
def backup_delete(filename):
    path = os.path.join('backups', filename)
    if os.path.exists(path):
        os.remove(path)
        flash('🗑️ تم حذف النسخة', 'info')
    return redirect(url_for('backup_manage'))

@app.route('/backup/settings', methods=['POST'])
@admin_required
def backup_settings():
    import backup as bk
    config = bk.load_config()
    config['auto_backup'] = request.form.get('auto_backup') == '1'
    config['backup_interval_hours'] = int(request.form.get('backup_interval', 24))
    config['max_backups'] = int(request.form.get('max_backups', 30))
    bk.save_config(config)
    flash('✅ تم حفظ الإعدادات', 'success')
    return redirect(url_for('backup_manage'))


@app.route('/appointments/calendar')
@login_required
def appointments_calendar():
    # جلب مواعيد الشهر الحالي
    today = datetime.now()
    first_day = today.replace(day=1).strftime('%Y-%m-%d')
    last_day = today.replace(day=28) + timedelta(days=4)
    last_day = last_day.replace(day=1) - timedelta(days=1)
    last_day = last_day.strftime('%Y-%m-%d')
    
    appointments = execute_query(
        """SELECT a.*, p.full_name as patient_name, p.patient_id,
                  d.full_name as doctor_name
           FROM appointments a
           JOIN patients p ON a.patient_id = p.id
           JOIN doctors d ON a.doctor_id = d.id
           WHERE a.appointment_date BETWEEN ? AND ?
           ORDER BY a.appointment_date, a.appointment_time""",
        (first_day, last_day), fetchall=True
    )
    
    # تحويل لـ JSON للـ JavaScript
    appointments_list = []
    for app in appointments:
        appointments_list.append({
            'id': app['id'],
            'appointment_date': app['appointment_date'],
            'appointment_time': app['appointment_time'],
            'status': app['status'],
            'patient_name': app['patient_name'],
            'patient_id': app['patient_id'],
            'doctor_name': app['doctor_name'],
            'notes': app['notes'] or ''
        })
    
    from flask import json
    return render_template('appointments/calendar.html',
                         appointments_json=json.dumps(appointments_list, ensure_ascii=False))


@app.route('/audit')
@admin_required
def audit_log():
    page = request.args.get('page', 1, type=int)
    filters = {
        'user_id': request.args.get('user_id', ''),
        'module': request.args.get('module', ''),
        'action': request.args.get('action', ''),
        'date_from': request.args.get('date_from', ''),
        'date_to': request.args.get('date_to', ''),
    }
    # إزالة الفلاتر الفارغة
    filters = {k: v for k, v in filters.items() if v}
    
    result = audit.get_audit_log(page=page, per_page=30, filters=filters)
    stats = audit.get_audit_stats()
    
    users = execute_query("SELECT id, full_name FROM users", fetchall=True)
    modules = execute_query("SELECT DISTINCT module FROM activity_log WHERE module IS NOT NULL", fetchall=True)
    modules = [m[0] for m in modules]
    
    return render_template('audit/log.html',
                         logs=result['logs'],
                         stats=stats,
                         users=users,
                         modules=modules,
                         filters=filters,
                         page=result['page'],
                         total_pages=result['total_pages'])

if __name__ == '__main__':
    if not os.path.exists(DB_PATH):
        print("🗄️ تهيئة قاعدة البيانات...")
        init_database()
    
    print("🏥 نظام إدارة المستشفى")
    print("🌐 http://127.0.0.1:5000")
    print("👤 admin | 🔑 admin123")
    app.run(host='0.0.0.0', port=5000, debug=True)
