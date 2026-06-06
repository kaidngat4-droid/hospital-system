#!/usr/bin/env python3
# Hospital Management System - Database Init
from database.db import init_database

if __name__ == "__main__":
    print("🗄️ جاري تهيئة قاعدة البيانات...")
    init_database()
    print("✅ تم تهيئة قاعدة البيانات بنجاح!")
