"""
WebSocket connection test - verifies real-time messaging works.
"""
import asyncio
import json
import websockets
import requests

BASE = "http://localhost:8000"
WS_BASE = "ws://localhost:8000"


def get_session_and_csrf():
    s = requests.Session()
    r = s.get(f"{BASE}/auth/login/")
    csrf = r.text.split('csrfmiddlewaretoken" value="')[1].split('"')[0]
    r = s.post(f"{BASE}/auth/login/", data={
        "csrfmiddlewaretoken": csrf,
        "username": "admin",
        "password": "admin1234",
    }, headers={"Referer": f"{BASE}/auth/login/"})
    print(f"Login: {r.status_code}")
    return s


async def test_websocket(session):
    # Get cookies from session
    cookies = session.cookies.get_dict()
    cookie_str = "; ".join(f"{k}={v}" for k, v in cookies.items())
    print(f"Cookies: {list(cookies.keys())}")

    # Connect to ws://localhost:8000/ws/chat/1/ (admin's first private chat)
    url = f"{WS_BASE}/ws/chat/1/"
    headers = {"Cookie": cookie_str}

    try:
        async with websockets.connect(url, additional_headers=headers) as ws:
            print("WebSocket connected!")

            # Send a test message
            await ws.send(json.dumps({"type": "message", "content": "Test from WebSocket!"}))
            print("Message sent.")

            # Wait for the broadcast
            try:
                response = await asyncio.wait_for(ws.recv(), timeout=3.0)
                data = json.loads(response)
                print(f"Response received: {data}")
                if data.get("type") == "message":
                    msg = data["message"]
                    print(f"  -> From: {msg['sender_username']}")
                    print(f"  -> Content: {msg['content']}")
                    print(f"  -> Timestamp: {msg['timestamp']}")
                    print("✓ WebSocket real-time messaging works!")
            except asyncio.TimeoutError:
                print("✗ No response received within 3 seconds")

    except Exception as e:
        print(f"WebSocket error: {e}")


def main():
    print("=== WebSocket Real-time Test ===")
    session = get_session_and_csrf()
    asyncio.run(test_websocket(session))


if __name__ == "__main__":
    main()
