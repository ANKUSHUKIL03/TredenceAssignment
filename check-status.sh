#!/bin/bash

# Simple status checker for backend and frontend

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  SERVICE STATUS CHECK"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Check Backend
echo "🔧 Backend:"
BACKEND_STATUS=$(sudo supervisorctl status backend | awk '{print $2}')
if [ "$BACKEND_STATUS" = "RUNNING" ]; then
    echo "  ✅ Status: RUNNING"
    if curl -s --max-time 2 http://localhost:8001/api/ >/dev/null 2>&1; then
        echo "  ✅ API: Responding"
        echo "  📍 URL: http://localhost:8001"
    else
        echo "  ⚠️  API: Not responding"
    fi
else
    echo "  ❌ Status: $BACKEND_STATUS"
fi
echo ""

# Check Frontend
echo "🎨 Frontend:"
FRONTEND_STATUS=$(sudo supervisorctl status frontend | awk '{print $2}')
if [ "$FRONTEND_STATUS" = "RUNNING" ]; then
    echo "  ✅ Status: RUNNING"
    if curl -s -I --max-time 2 http://localhost:3000 >/dev/null 2>&1; then
        echo "  ✅ Web: Responding"
        echo "  📍 URL: http://localhost:3000"
    else
        echo "  ⚠️  Web: Not responding"
    fi
else
    echo "  ❌ Status: $FRONTEND_STATUS"
fi
echo ""

# Check MongoDB
echo "💾 MongoDB:"
MONGO_STATUS=$(sudo supervisorctl status mongodb | awk '{print $2}')
if [ "$MONGO_STATUS" = "RUNNING" ]; then
    echo "  ✅ Status: RUNNING"
else
    echo "  ❌ Status: $MONGO_STATUS"
fi
echo ""

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "📚 Quick Commands:"
echo "  • View backend logs:  tail -f /var/log/supervisor/backend.*.log"
echo "  • View frontend logs: tail -f /var/log/supervisor/frontend.*.log"
echo "  • Restart backend:    sudo supervisorctl restart backend"
echo "  • Restart frontend:   sudo supervisorctl restart frontend"
echo "  • API docs:           http://localhost:8001/docs"
echo ""
