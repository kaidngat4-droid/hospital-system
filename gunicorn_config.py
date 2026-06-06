"""Gunicorn Configuration"""
import multiprocessing

# العنوان والمنفذ
bind = "0.0.0.0:8000"

# عدد العمال (2-4 × عدد المعالجات)
workers = multiprocessing.cpu_count() * 2 + 1

# نوع العامل
worker_class = "sync"

# عدد الخيوط لكل عامل
threads = 2

# إعادة التشغيل التلقائي عند تغيير الكود (للتطوير فقط)
reload = True

# مستوى السجل
loglevel = "info"

# ملف السجل
accesslog = "logs/access.log"
errorlog = "logs/error.log"

# اسم العملية
proc_name = "hospital_system"

# مهلة الطلب
timeout = 120
