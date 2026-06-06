#!/data/data/com.termux/files/usr/bin/bash
clear
echo "╔══════════════════════════════════════╗"
echo "║   🏥 نظام إدارة المستشفى           ║"
echo "╚══════════════════════════════════════╝"
echo ""

# معرفة IP
IP=$(ifconfig wlan0 2>/dev/null | grep "inet " | awk '{print $2}')

echo "🌐 روابط الوصول:"
echo "   📱 محلي:  http://127.0.0.1:5000"
if [ -n "$IP" ]; then
    echo "   💻 شبكة:  http://$IP:5000"
fi
echo ""
echo "👤 admin | 🔑 admin123"
echo ""
echo "⏹️ للإيقاف: CTRL+C"
echo "══════════════════════════════════════"
echo ""

# تشغيل الخادم
python app.py
