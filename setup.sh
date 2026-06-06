#!/data/data/com.termux/files/usr/bin/bash
# ═══════════════════════════════════════════
# Hospital Management System - Setup
# ═══════════════════════════════════════════

set -e

clear
echo "╔══════════════════════════════════════════╗"
echo "║   🏥 Hospital Management System        ║"
echo "║   Termux Installation                  ║"
echo "╚══════════════════════════════════════════╝"
echo ""

# تحديث الحزم
echo "📦 [1/4] تحديث الحزم..."
pkg update -y && pkg upgrade -y

# تثبيت Python
echo "🐍 [2/4] تثبيت Python..."
pkg install python -y
pip install --upgrade pip

# تثبيت المكتبات
echo "📚 [3/4] تثبيت المكتبات..."
pip install flask werkzeug

# تهيئة قاعدة البيانات
echo "🗄️ [4/4] تهيئة قاعدة البيانات..."
python init_db.py

echo ""
echo "╔══════════════════════════════════════════╗"
echo "║   ✅ التثبيت اكتمل بنجاح!              ║"
echo "╠══════════════════════════════════════════╣"
echo "║   🔗 الرابط: http://127.0.0.1:5000    ║"
echo "║   👤 المدير: admin                     ║"
echo "║   🔑 كلمة المرور: admin123            ║"
echo "╚══════════════════════════════════════════╝"
echo ""

python app.py
