#!/usr/bin/env python3
"""إضافة بيانات تجريبية للنظام"""
import sqlite3
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash
import random

DB_PATH = 'database/hospital.db'
conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")
cursor = conn.cursor()

# ═══════════════════════════════════════
# 1. مستخدمين إضافيين
# ═══════════════════════════════════════
users = [
    ('dr.ahmed', generate_password_hash('123456'), 'د. أحمد محمد', 'user', 'الباطنية'),
    ('dr.sara', generate_password_hash('123456'), 'د. سارة علي', 'user', 'النساء والتوليد'),
    ('dr.khaled', generate_password_hash('123456'), 'د. خالد عبدالله', 'user', 'الجراحة'),
    ('nurse.fatima', generate_password_hash('123456'), 'فاطمة حسن', 'user', 'التمريض'),
    ('lab.mohammed', generate_password_hash('123456'), 'محمد علي', 'user', 'المختبر'),
    ('reception.sara', generate_password_hash('123456'), 'سارة عبدالرحمن', 'user', 'الاستقبال'),
]
for u in users:
    try:
        cursor.execute(
            "INSERT INTO users (username, password, full_name, role, department) VALUES (?,?,?,?,?)", u)
    except:
        pass

# ═══════════════════════════════════════
# 2. مرضى إضافيين (10 مرضى)
# ═══════════════════════════════════════
patients = [
    ('P-2026-00002', 'محمد عبدالله العمري', '1985-03-15', 'ذكر', '0501112233', 'جدة - حي الروضة', 'O+', 'بنسلين', 'سكري', 'نورة العمري', '0501112244'),
    ('P-2026-00003', 'فاطمة سعيد الغامدي', '1990-07-22', 'أنثى', '0552223344', 'الرياض - حي النرجس', 'A+', 'لا يوجد', 'ربو', 'سعيد الغامدي', '0552223355'),
    ('P-2026-00004', 'عمر خالد العنزي', '1978-11-08', 'ذكر', '0563334455', 'مكة - العزيزية', 'B+', 'لا يوجد', 'ضغط دم', 'منى العنزي', '0563334466'),
    ('P-2026-00005', 'نورة عبدالرحمن الحربي', '1995-05-30', 'أنثى', '0544445566', 'الدمام - الفيصلية', 'AB+', 'أسبرين', 'لا يوجد', 'عبدالرحمن الحربي', '0544445577'),
    ('P-2026-00006', 'خالد فهد المطيري', '1982-09-14', 'ذكر', '0535556677', 'المدينة - قباء', 'A-', 'لا يوجد', 'كوليسترول', 'فهد المطيري', '0535556688'),
    ('P-2026-00007', 'سارة محمد الشمري', '1998-01-25', 'أنثى', '0566667788', 'الرياض - الملقا', 'O-', 'يود', 'غدة درقية', 'محمد الشمري', '0566667799'),
    ('P-2026-00008', 'عبدالله تركي الدوسري', '1975-06-18', 'ذكر', '0557778899', 'الخبر - الشاطئ', 'B-', 'لا يوجد', 'سكري وضغط', 'تركي الدوسري', '0557778800'),
    ('P-2026-00009', 'مريم أحمد الزهراني', '1992-12-03', 'أنثى', '0548889900', 'جدة - الشاطئ', 'O+', 'بنسلين', 'حساسية صدر', 'أحمد الزهراني', '0548889911'),
    ('P-2026-00010', 'سلطان نايف العتيبي', '1988-04-20', 'ذكر', '0509990011', 'الطائف - الشهداء', 'AB-', 'لا يوجد', 'لا يوجد', 'نايف العتيبي', '0509990022'),
    ('P-2026-00011', 'هند خالد القحطاني', '1996-08-12', 'أنثى', '0530001122', 'أبها - النسيم', 'A+', 'لا يوجد', 'أنيميا', 'خالد القحطاني', '0530001133'),
]

for p in patients:
    try:
        cursor.execute("""
            INSERT INTO patients (patient_id, full_name, birth_date, gender, phone, address,
                                blood_type, allergies, chronic_diseases, emergency_contact, emergency_phone)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)""", p)
    except Exception as e:
        print(f"خطأ في إضافة مريض {p[1]}: {e}")

# ═══════════════════════════════════════
# 3. أطباء إضافيين
# ═══════════════════════════════════════
doctors = [
    ('د. عبدالرحمن العمري', 'قلب وأوعية', 7, '0501111001', 'abdulrahman@hospital.com', 'DOC006', 15),
    ('د. منى الشمري', 'أطفال', 4, '0552222002', 'mona@hospital.com', 'DOC007', 7),
    ('د. تركي الحربي', 'عظام', 6, '0563333003', 'turki@hospital.com', 'DOC008', 11),
    ('د. هالة الزهراني', 'مختبر', 8, '0544444004', 'hala@hospital.com', 'DOC009', 9),
]

for d in doctors:
    try:
        cursor.execute(
            "INSERT INTO doctors (full_name, specialty, department_id, phone, email, license_number, experience_years) VALUES (?,?,?,?,?,?,?)", d)
    except:
        pass

# ═══════════════════════════════════════
# 4. أدوية إضافية
# ═══════════════════════════════════════
medications = [
    ('سيبروفلوكساسين', 'Ciprofloxacin', 'مضادات حيوية', 'أقراص', 200, 35.50, '2027-08-01', 'شركة الدواء'),
    ('ديكلوفيناك', 'Diclofenac', 'مسكنات', 'أمبولات', 150, 12.75, '2027-05-15', 'فارما العربية'),
    ('لوراتادين', 'Loratadine', 'مضادات هيستامين', 'أقراص', 300, 22.00, '2027-11-30', 'صن رايز'),
    ('أوميبرازول', 'Omeprazole', 'مضادات حموضة', 'كبسولات', 400, 45.00, '2027-03-20', 'جلوبال فارما'),
    ('سيمفاستاتين', 'Simvastatin', 'خافض كوليسترول', 'أقراص', 250, 55.00, '2027-09-10', 'مودرن ميد'),
    ('ليفوثيروكسين', 'Levothyroxine', 'هرمونات', 'أقراص', 180, 28.00, '2027-07-25', 'تيرا فارما'),
    ('سالبيوتامول', 'Salbutamol', 'موسع شعب', 'بخاخ', 120, 65.00, '2027-04-15', 'صن رايز'),
    ('جليبنكلاميد', 'Glibenclamide', 'خافض سكر', 'أقراص', 300, 18.50, '2027-12-01', 'فارما العربية'),
    ('أملوديبين', 'Amlodipine', 'خافض ضغط', 'أقراص', 350, 42.00, '2027-06-20', 'جلوبال فارما'),
    ('سيفاليكسين', 'Cephalexin', 'مضادات حيوية', 'كبسولات', 200, 30.00, '2027-10-05', 'مودرن ميد'),
]

for m in medications:
    try:
        cursor.execute(
            "INSERT INTO medications (name, generic_name, category, dosage_form, stock_quantity, unit_price, expiry_date, supplier) VALUES (?,?,?,?,?,?,?,?)", m)
    except Exception as e:
        print(f"خطأ: {e}")

# ═══════════════════════════════════════
# 5. مواعيد (10 مواعيد)
# ═══════════════════════════════════════
today = datetime.now().strftime('%Y-%m-%d')
appointments_data = [
    (2, 1, 2, today, '08:30', 'scheduled', 'متابعة سكري'),
    (3, 2, 5, today, '09:00', 'scheduled', 'متابعة حمل'),
    (4, 3, 3, today, '09:30', 'scheduled', 'ألم في البطن'),
    (5, 4, 4, today, '10:00', 'completed', 'تطعيم'),
    (6, 1, 2, today, '10:30', 'scheduled', 'فحص كوليسترول'),
    (7, 5, 6, today, '11:00', 'scheduled', 'ألم في المفاصل'),
    (8, 2, 5, today, '11:30', 'cancelled', ''),
    (9, 1, 2, today, '12:00', 'scheduled', 'فحص دوري'),
    (10, 3, 3, today, '12:30', 'scheduled', 'استشارة جراحية'),
    (11, 4, 4, today, '13:00', 'completed', 'كشف أطفال'),
]

for a in appointments_data:
    try:
        cursor.execute(
            "INSERT INTO appointments (patient_id, doctor_id, department_id, appointment_date, appointment_time, status, notes) VALUES (?,?,?,?,?,?,?)", a)
    except:
        pass

# ═══════════════════════════════════════
# 6. زيارات طبية
# ═══════════════════════════════════════
visits = [
    (2, 1, None, today, 'متابعة سكري - فحص دوري', 'سكري من النوع الثاني - مستقر', 'الاستمرار على ميتفورمين 500mg مرتين يومياً', 'يحتاج متابعة بعد 3 أشهر', 'active'),
    (3, 2, None, today, 'متابعة حمل في الشهر السادس', 'حمل طبيعي - الجنين بصحة جيدة', 'فيتامينات ومتابعة شهرية', '', 'active'),
    (5, 4, None, today, 'تطعيم روتيني', 'سليم - لا توجد مشاكل', 'تطعيم شلل الأطفال', '', 'completed'),
    (6, 1, None, today, 'فحص كوليسترول دوري', 'ارتفاع طفيف في الكوليسترول', 'سيمفاستاتين 20mg يومياً + حمية', 'متابعة بعد شهر', 'active'),
    (7, 5, None, today, 'ألم في الركبة اليمنى', 'خشونة مبكرة في المفصل', 'ديكلوفيناك عند اللزوم + علاج طبيعي', '', 'active'),
    (11, 4, None, today, 'كشف دوري للاطفال', 'نمو طبيعي - جميع المؤشرات جيدة', 'فيتامين دال', '', 'completed'),
]

for v in visits:
    try:
        cursor.execute(
            "INSERT INTO visits (patient_id, doctor_id, appointment_id, visit_date, chief_complaint, diagnosis, treatment, notes, status) VALUES (?,?,?,?,?,?,?,?,?)", v)
    except Exception as e:
        print(f"خطأ: {e}")

# ═══════════════════════════════════════
# 7. تحاليل مخبرية
# ═══════════════════════════════════════
lab_tests = [
    (1, 'سكر صائم', 'دم', 'pending', today, 'فحص مستوى السكر في الدم صائم'),
    (1, 'سكر تراكمي HbA1c', 'دم', 'completed', today, 'متابعة السكر التراكمي'),
    (2, 'تحليل بول كامل', 'بول', 'pending', today, 'فحص بول للحامل'),
    (2, 'صورة دم كاملة CBC', 'دم', 'completed', today, 'فحص نسبة الهيموجلوبين'),
    (4, 'دهون ثلاثية', 'دم', 'pending', today, 'فحص الدهون'),
    (4, 'كوليسترول كلي', 'دم', 'completed', today, 'فحص الكوليسترول'),
    (5, 'أشعة الركبة', 'صورة', 'pending', today, 'أشعة للركبة اليمنى'),
    (6, 'تحليل بول', 'بول', 'completed', today, 'فحص بول روتيني'),
]

for lt in lab_tests:
    try:
        cursor.execute(
            "INSERT INTO lab_tests (visit_id, test_name, test_category, status, test_date, notes) VALUES (?,?,?,?,?,?)", lt)
    except Exception as e:
        print(f"خطأ: {e}")

# تحديث نتائج التحاليل المكتملة
cursor.execute("UPDATE lab_tests SET result='95 mg/dL', normal_range='70-110 mg/dL' WHERE id=2")
cursor.execute("UPDATE lab_tests SET result='12.5 g/dL', normal_range='12-16 g/dL' WHERE id=4")
cursor.execute("UPDATE lab_tests SET result='180 mg/dL', normal_range='<200 mg/dL' WHERE id=6")
cursor.execute("UPDATE lab_tests SET result='طبيعي', normal_range='طبيعي' WHERE id=8")

# ═══════════════════════════════════════
# 8. عمليات جراحية
# ═══════════════════════════════════════
tomorrow = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
next_week = (datetime.now() + timedelta(days=7)).strftime('%Y-%m-%d')
yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')

operations = [
    (4, 3, None, 3, 4, 'استئصال الزائدة الدودية', 'طارئة', yesterday, '14:00', '1.5 ساعة', 'عام', 'المريض يعاني من ألم حاد', '', '', 'completed'),
    (8, 3, None, 3, 3, 'إصلاح فتق إربي', 'مخططة', tomorrow, '09:00', '2 ساعة', 'نصفي', 'تحضيرات روتينية', '', '', 'scheduled'),
    (10, 5, None, 6, 4, 'تنظير الركبة', 'مخططة', next_week, '10:30', '1 ساعة', 'موضعي', '', '', '', 'scheduled'),
]

for op in operations:
    try:
        cursor.execute(
            """INSERT INTO operations (patient_id, surgeon_id, assistant_surgeon_id, department_id, room_id,
               operation_name, operation_type, operation_date, operation_time, estimated_duration,
               anesthesia_type, pre_op_notes, post_op_notes, complications, status)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", op)
    except Exception as e:
        print(f"خطأ: {e}")

# ═══════════════════════════════════════
# 9. فواتير
# ═══════════════════════════════════════
invoices = [
    (2, 1, None, 500.00, 500.00, 0, 'paid', 'نقداً'),
    (3, 2, None, 350.00, 200.00, 0, 'partial', 'بطاقة'),
    (4, 3, None, 1200.00, 0, 0, 'unpaid', None),
    (5, 4, None, 200.00, 200.00, 0, 'paid', 'تأمين'),
    (6, 5, None, 450.00, 450.00, 50, 'paid', 'نقداً'),
    (7, 6, None, 150.00, 0, 0, 'unpaid', None),
]

for inv in invoices:
    try:
        cursor.execute(
            "INSERT INTO invoices (patient_id, visit_id, admission_id, total_amount, paid_amount, discount, status, payment_method) VALUES (?,?,?,?,?,?,?,?)", inv)
    except Exception as e:
        print(f"خطأ: {e}")

# ═══════════════════════════════════════
# 10. إقامات
# ═══════════════════════════════════════
admissions = [
    (4, 1, 3, yesterday, None, 'التهاب الزائدة الدودية الحاد', 'active'),
    (8, 2, 1, today, None, 'فتق إربي', 'active'),
]

for adm in admissions:
    try:
        cursor.execute(
            "INSERT INTO admissions (patient_id, room_id, doctor_id, admission_date, discharge_date, diagnosis, status) VALUES (?,?,?,?,?,?,?)", adm)
    except Exception as e:
        print(f"خطأ: {e}")

# تحديث حالة الغرف
cursor.execute("UPDATE rooms SET status='occupied', occupied=1 WHERE id=1")
cursor.execute("UPDATE rooms SET status='occupied', occupied=1 WHERE id=3")

conn.commit()
conn.close()

print("✅ تمت إضافة جميع البيانات التجريبية بنجاح!")
print("""
📊 ملخص البيانات المضافة:
  👤 10 مرضى جدد
  👨‍⚕️ 4 أطباء جدد
  💊 10 أدوية جديدة
  📅 10 مواعيد
  🏥 6 زيارات طبية
  🧪 8 تحاليل مخبرية
  🔪 3 عمليات جراحية
  💰 6 فواتير
  🏨 2 إقامة
""")
