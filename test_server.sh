#!/bin/bash
# Comprehensive test: start server, test endpoints, report.

set -e

cd /home/z/my-project/chatapp

# Kill existing daphne
pkill -f daphne 2>/dev/null || true
sleep 1

# Start daphne in background
setsid /home/z/.venv/bin/daphne -b 0.0.0.0 -p 8000 chatapp.asgi:application > /home/z/my-project/chatapp/server.log 2>&1 < /dev/null &
SERVER_PID=$!
disown

# Wait for server to be ready
echo "Waiting for server to start (PID $SERVER_PID)..."
for i in {1..20}; do
    if curl -s -o /dev/null http://localhost:8000/auth/login/ 2>/dev/null; then
        echo "Server is up after $i attempts"
        break
    fi
    sleep 1
done

# Test 1: Login page loads
echo ""
echo "=== Test 1: Login page ==="
rm -f /tmp/cookies.txt
LOGIN_STATUS=$(curl -s -c /tmp/cookies.txt -o /tmp/login.html -w "%{http_code}" http://localhost:8000/auth/login/)
echo "Status: $LOGIN_STATUS"
echo "Contains 'Bienvenido': $(grep -c 'Bienvenido' /tmp/login.html)"

# Extract CSRF token from cookie file AND from form
CSRF_COOKIE=$(grep csrftoken /tmp/cookies.txt | awk '{print $7}')
CSRF_FORM=$(grep csrfmiddlewaretoken /tmp/login.html | head -1 | sed 's/.*value="\([^"]*\)".*/\1/')
echo "CSRF cookie: ${CSRF_COOKIE:0:30}..."
echo "CSRF form:   ${CSRF_FORM:0:30}..."

# Test 2: Login (using the same cookie jar so CSRF cookie is sent)
echo ""
echo "=== Test 2: Login as admin ==="
# POST without -L to avoid following the redirect; we check the Location header
LOGIN_RESULT=$(curl -s -b /tmp/cookies.txt -c /tmp/cookies.txt -X POST \
    -H "Referer: http://localhost:8000/auth/login/" \
    -d "csrfmiddlewaretoken=$CSRF_FORM&username=admin&password=admin1234" \
    http://localhost:8000/auth/login/ -o /dev/null -w "%{http_code}")
echo "Login POST status: $LOGIN_RESULT (302 = success)"

# Now fetch the home page (with the session cookie we just got)
HOME_RESULT=$(curl -s -b /tmp/cookies.txt -c /tmp/cookies.txt http://localhost:8000/ -o /tmp/home.html -w "%{http_code}|%{size_download}")
echo "Home: $HOME_RESULT"
echo "Page contains 'Chat' title: $(grep -c 'sidebar-title' /tmp/home.html)"
echo "Conversation items: $(grep -c 'conversation-item' /tmp/home.html)"
echo "Conversation names:"
grep -o '<span class="name-text">[^<]*' /tmp/home.html | sed 's/<span class="name-text">/  - /' | head -10

# Test 3: Open a conversation
echo ""
echo "=== Test 3: Conversation 1 ==="
CONV_STATUS=$(curl -s -b /tmp/cookies.txt http://localhost:8000/chat/1/ -o /tmp/conv.html -w "%{http_code}|%{size_download}")
echo "Conversation: $CONV_STATUS"
echo "Messages in view: $(grep -c 'message-bubble' /tmp/conv.html)"
echo "Composer present: $(grep -c 'composer-input' /tmp/conv.html)"

# Test 4: Search users API
echo ""
echo "=== Test 4: Search users API ==="
SEARCH_RESPONSE=$(curl -s -b /tmp/cookies.txt "http://localhost:8000/api/search-users/?q=an")
echo "Search response: $SEARCH_RESPONSE"

# Test 5: Static files (now with whitenoise)
echo ""
echo "=== Test 5: Static files ==="
CSS_STATUS=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/static/css/style.css)
JS_STATUS=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/static/js/chat.js)
echo "CSS: $CSS_STATUS | JS: $JS_STATUS"

# Test 6: Unread count API
echo ""
echo "=== Test 6: Unread count API ==="
UNREAD=$(curl -s -b /tmp/cookies.txt "http://localhost:8000/api/unread/")
echo "Unread: $UNREAD"

# Test 7: New chat page
echo ""
echo "=== Test 7: New chat page ==="
NEW_CHAT=$(curl -s -b /tmp/cookies.txt http://localhost:8000/chat/new/ -o /tmp/new_chat.html -w "%{http_code}|%{size_download}")
echo "New chat page: $NEW_CHAT"
echo "User list items: $(grep -c 'user-list-item' /tmp/new_chat.html)"

# Test 8: Group info
echo ""
echo "=== Test 8: Group info page ==="
# First find a group conversation id
GROUP_ID=$(grep -o 'href="/chat/[0-9]*/info/"' /tmp/home.html | head -1 | grep -o '[0-9]*')
if [ -n "$GROUP_ID" ]; then
    GROUP_INFO=$(curl -s -b /tmp/cookies.txt "http://localhost:8000/chat/$GROUP_ID/info/" -o /tmp/group_info.html -w "%{http_code}|%{size_download}")
    echo "Group info (id=$GROUP_ID): $GROUP_INFO"
    echo "Participant count: $(grep -c 'participant-item' /tmp/group_info.html)"
else
    echo "No group conversation found"
fi

# Final state
echo ""
echo "=== Server status ==="
ps aux | grep daphne | grep -v grep | awk '{print "PID:", $2, "Status:", $8}' || echo "Server is NOT running"
