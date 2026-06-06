#!/bin/bash
echo "🏥 بدء تشغيل نظام إدارة المستشفى..."
echo "═══════════════════════════════════"

IP=$(hostname -I | awk '{print $1}')

echo ""
echo "🌐 روابط الوصول:"
echo "   محلي:   http://127.0.0.1:8000"
echo "   شبكة:   http://$IP:8000"
echo ""
echo "👤 admin | 🔑 admin123"
echo "═══════════════════════════════════"

# تشغيل Gunicorn
gunicorn --bind 0.0.0.0:8000 --workers 4 --reload app:app
