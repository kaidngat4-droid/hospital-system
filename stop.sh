#!/bin/bash
echo "⏹️ إيقاف النظام..."
pkill -f "gunicorn.*app:app"
echo "✅ تم الإيقاف"
