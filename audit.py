#!/usr/bin/env python3
"""نظام سجل التدقيق (Audit Log)"""
import sqlite3
from datetime import datetime
from flask import request, session

DB_PATH = 'database/hospital.db'

def log_activity(action, module='system', record_id=None, details=None, old_values=None, new_values=None):
    """تسجيل نشاط في سجل التدقيق"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        user_id = session.get('user_id') if session else None
        ip = request.remote_addr if request else None
        user_agent = request.headers.get('User-Agent', '')[:200] if request else None
        
        cursor.execute("""
            INSERT INTO activity_log 
            (user_id, action, module, record_id, details, ip_address, user_agent, old_values, new_values)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id, str(action)[:200], str(module)[:50], record_id,
            str(details)[:500] if details else None,
            str(ip)[:45] if ip else None,
            str(user_agent)[:200] if user_agent else None,
            str(old_values)[:1000] if old_values else None,
            str(new_values)[:1000] if new_values else None
        ))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"خطأ في تسجيل النشاط: {e}")
        return False

def get_audit_log(page=1, per_page=50, filters=None):
    """جلب سجل التدقيق مع فلترة"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    query = """SELECT al.*, u.full_name as user_name, u.username
               FROM activity_log al
               LEFT JOIN users u ON al.user_id = u.id
               WHERE 1=1"""
    params = []
    
    if filters:
        if filters.get('user_id'):
            query += " AND al.user_id = ?"
            params.append(filters['user_id'])
        if filters.get('module'):
            query += " AND al.module = ?"
            params.append(filters['module'])
        if filters.get('action'):
            query += " AND al.action LIKE ?"
            params.append(f'%{filters["action"]}%')
        if filters.get('date_from'):
            query += " AND date(al.created_at) >= ?"
            params.append(filters['date_from'])
        if filters.get('date_to'):
            query += " AND date(al.created_at) <= ?"
            params.append(filters['date_to'])
    
    # إجمالي السجلات
    count_query = query.replace("SELECT al.*, u.full_name as user_name, u.username", "SELECT COUNT(*)")
    cursor.execute(count_query, params)
    total = cursor.fetchone()[0]
    
    # جلب البيانات
    query += " ORDER BY al.created_at DESC LIMIT ? OFFSET ?"
    params.extend([per_page, (page - 1) * per_page])
    
    cursor.execute(query, params)
    logs = cursor.fetchall()
    
    conn.close()
    
    return {
        'logs': logs,
        'total': total,
        'page': page,
        'per_page': per_page,
        'total_pages': (total + per_page - 1) // per_page
    }

def get_audit_stats():
    """إحصائيات سجل التدقيق"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    stats = {}
    
    cursor.execute("SELECT COUNT(*) FROM activity_log")
    stats['total'] = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM activity_log WHERE date(created_at) = date('now')")
    stats['today'] = cursor.fetchone()[0]
    
    cursor.execute("SELECT module, COUNT(*) as count FROM activity_log GROUP BY module ORDER BY count DESC LIMIT 5")
    stats['by_module'] = cursor.fetchall()
    
    cursor.execute("SELECT action, COUNT(*) as count FROM activity_log GROUP BY action ORDER BY count DESC LIMIT 10")
    stats['by_action'] = cursor.fetchall()
    
    cursor.execute("""SELECT u.full_name, COUNT(*) as count 
                      FROM activity_log al 
                      JOIN users u ON al.user_id = u.id 
                      GROUP BY al.user_id 
                      ORDER BY count DESC LIMIT 10""")
    stats['by_user'] = cursor.fetchall()
    
    conn.close()
    return stats

def cleanup_old_logs(days=90):
    """حذف السجلات القديمة"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM activity_log WHERE date(created_at) < date('now', ?)", (f'-{days} days',))
    deleted = cursor.rowcount
    conn.commit()
    conn.close()
    return deleted
