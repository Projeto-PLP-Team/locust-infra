#!/bin/bash
# Quick start script for Locust load testing

set -e

echo "🔧 Installing Locust dependencies..."
pip install -r requirements-locust.txt

echo ""
echo " Available test profiles:"
echo ""
echo "  1. UI Mode (interactive):"
echo "     locust -f locustfile.py --host http://localhost:8080"
echo ""
echo "  2. Headless - Light load (10 users, 60s):"
echo "     locust -f locustfile.py --headless -u 10 -r 2 -t 60s --host http://localhost:8080"
echo ""
echo "  3. Headless - Medium load (50 users, 2min):"
echo "     locust -f locustfile.py --headless -u 50 -r 5 -t 120s --host http://localhost:8080"
echo ""
echo "  4. Headless - Stress test (100 users, 3min):"
echo "     locust -f locustfile.py --headless -u 100 -r 10 -t 180s --host http://localhost:8080"
echo ""
echo "  5. Staged load profile (warmup → ramp → stress → spike → cooldown):"
echo "     locust -f locustfile.py --host http://localhost:8080 --class-picker"
echo "     # Then select 'StagesShape' in UI, or run headless:"
echo "     locust -f locustfile.py --headless --host http://localhost:8080 -u 1 --run-time 210s"
echo ""
echo "  6. Specific user classes:"
echo "     # Read-only users (high volume):"
echo "     locust -f locustfile.py --headless -u 200 -r 20 -t 60s --host http://localhost:8080 ReadOnlyUser"
echo ""
echo "     # Championship managers (complex flows):"
echo "     locust -f locustfile.py --headless -u 20 -r 2 -t 120s --host http://localhost:8080 ChampionshipManagerUser"
echo ""

# Check if API is reachable
echo "🔍 Checking API availability at http://localhost:8080/api/cities..."
if curl -s -f http://localhost:8080/api/cities > /dev/null; then
    echo " API is reachable!"
else
    echo "  API not reachable. Make sure the backend is running:"
    echo "   docker compose up backend"
    echo "   # or locally: cd Backend && cabal run matchmaking-api"
fi

echo ""
echo "  Ready to run! Choose a command above or run:"
echo "   locust -f locustfile.py --host http://localhost:8080"