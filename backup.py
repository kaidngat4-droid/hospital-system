#!/usr/bin/env python3
"""نظام النسخ الاحتياطي لقاعدة البيانات"""
import sqlite3
import os
import shutil
import json
import csv
from datetime import datetime, timedelta
from pathlib import Path

DB_PATH = 'database/hospital.db'
BACKUP_DIR = 'backups'
CONFIG_FILE = 'backups/config.json'

def load_config():
    """تحميل إعدادات النسخ الاحتياطي"""
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r') as f:
            return json.load(f)
    return {
        'auto_backup': True,
        'backup_interval_hours': 24,
        'max_backups': 30,
        'last_backup': None,
        'backup_types': ['full', 'patients', 'invoices', 'medications']
    }

def save_config(config):
    """حفظ الإعدادات"""
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=2)

def create_backup(backup_type='full'):
    """إنشاء نسخة احتياطية"""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    if backup_type == 'full':
        # نسخ كامل لقاعدة البيانات
        backup_file = f"{BACKUP_DIR}/full_backup_{timestamp}.db"
        shutil.copy2(DB_PATH, backup_file)
        
        # إنشاء ملف JSON مع البيانات
        export_all_to_json(timestamp)
        
        return backup_file
    
    elif backup_type == 'patients':
        return export_table_to_csv('patients', timestamp)
    elif backup_type == 'invoices':
        return export_table_to_csv('invoices', timestamp)
    elif backup_type == 'medications':
        return export_table_to_csv('medications', timestamp)
    
    return None

def export_all_to_json(timestamp):
    """تصدير جميع الجداول إلى JSON"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    tables = [
        'patients', 'doctors', 'departments', 'appointments', 'visits',
        'medications', 'prescriptions', 'lab_tests', 'rooms', 'admissions',
        'invoices', 'invoice_items', 'operations', 'vital_signs',
        'medical_records', 'e_prescriptions', 'e_prescription_items',
        'activity_log', 'users'
    ]
    
    all_data = {'export_date': datetime.now().isoformat(), 'tables': {}}
    
    for table in tables:
        try:
            cursor.execute(f"SELECT * FROM {table}")
            rows = [dict(row) for row in cursor.fetchall()]
            all_data['tables'][table] = rows
        except:
            pass
    
    json_file = f"{BACKUP_DIR}/export_{timestamp}.json"
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(all_data, f, ensure_ascii=False, indent=2, default=str)
    
    conn.close()
    return json_file

def export_table_to_csv(table_name, timestamp):
    """تصدير جدول إلى CSV"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    csv_file = f"{BACKUP_DIR}/{table_name}_{timestamp}.csv"
    
    cursor.execute(f"SELECT * FROM {table_name}")
    rows = cursor.fetchall()
    
    if rows:
        with open(csv_file, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(rows[0].keys())
            for row in rows:
                writer.writerow(row)
    
    conn.close()
    return csv_file

def restore_backup(backup_file):
    """استعادة نسخة احتياطية"""
    if not os.path.exists(backup_file):
        return False
    
    # نسخ احتياطي للحالي قبل الاستعادة
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    safety_backup = f"{BACKUP_DIR}/pre_restore_{timestamp}.db"
    shutil.copy2(DB_PATH, safety_backup)
    
    # استعادة
    shutil.copy2(backup_file, DB_PATH)
    return True

def cleanup_old_backups(max_backups=30):
    """حذف النسخ القديمة"""
    files = sorted(Path(BACKUP_DIR).glob('full_backup_*.db'))
    while len(files) > max_backups:
        oldest = files.pop(0)
        oldest.unlink()
        print(f"🗑️ حذف نسخة قديمة: {oldest.name}")

def get_backup_list():
    """قائمة النسخ الاحتياطية"""
    backups = []
    for f in sorted(Path(BACKUP_DIR).glob('full_backup_*.db'), reverse=True):
        backups.append({
            'filename': f.name,
            'size': f.stat().st_size,
            'date': datetime.fromtimestamp(f.stat().st_mtime).strftime('%Y-%m-%d %H:%M:%S'),
            'path': str(f)
        })
    return backups

def auto_backup():
    """نسخ احتياطي تلقائي"""
    config = load_config()
    
    if not config.get('auto_backup', True):
        return None
    
    last_backup = config.get('last_backup')
    if last_backup:
        last = datetime.fromisoformat(last_backup)
        hours = config.get('backup_interval_hours', 24)
        if datetime.now() - last < timedelta(hours=hours):
            return None
    
    backup_file = create_backup('full')
    config['last_backup'] = datetime.now().isoformat()
    save_config(config)
    cleanup_old_backups(config.get('max_backups', 30))
    
    return backup_file

if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 2:
        print("📋 استخدام:")
        print("  python backup.py create           # إنشاء نسخة احتياطية")
        print("  python backup.py list             # عرض النسخ")
        print("  python backup.py restore <file>   # استعادة نسخة")
        print("  python backup.py auto             # نسخ تلقائي")
        print("  python backup.py export-csv <table> # تصدير CSV")
        sys.exit(0)
    
    command = sys.argv[1]
    
    if command == 'create':
        backup_file = create_backup('full')
        print(f"✅ تم إنشاء النسخة: {backup_file}")
    
    elif command == 'list':
        backups = get_backup_list()
        print(f"📁 النسخ الاحتياطية ({len(backups)}):")
        for b in backups:
            size_mb = b['size'] / (1024*1024)
            print(f"  📦 {b['filename']}")
            print(f"     📅 {b['date']} | 📏 {size_mb:.1f} MB")
    
    elif command == 'restore' and len(sys.argv) > 2:
        if restore_backup(sys.argv[2]):
            print("✅ تمت الاستعادة بنجاح")
        else:
            print("❌ فشلت الاستعادة")
    
    elif command == 'auto':
        result = auto_backup()
        if result:
            print(f"✅ نسخ تلقائي: {result}")
        else:
            print("⏭️ لم يحن وقت النسخ بعد")
    
    elif command == 'export-csv' and len(sys.argv) > 2:
        file = export_table_to_csv(sys.argv[2], datetime.now().strftime('%Y%m%d_%H%M%S'))
        print(f"✅ تم التصدير: {file}")
