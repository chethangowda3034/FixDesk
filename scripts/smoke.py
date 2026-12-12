"""Exercise a running demo app and optionally verify persistence after restart."""
import json
import sys
from urllib.request import Request, urlopen

def api(path, method="GET", data=None):
    req = Request("http://127.0.0.1:8000" + path, method=method,
                  data=json.dumps(data).encode() if data else None,
                  headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=5) as response:
        return json.load(response)

assert api("/health") == {"status": "ok"}
assert api("/ready") == {"status": "ready"}
if len(sys.argv) > 1:
    ticket_id = int(sys.argv[1])
    assert any(item["id"] == ticket_id and item["status"] == "resolved"
               for item in api("/api/tickets"))
    print(f"Ticket {ticket_id} survived restart.")
else:
    ticket = api("/api/tickets", "POST", {
        "title": "Demo: Wi-Fi issue", "description": "Synthetic ticket for a smoke test."
    })
    ticket_id = ticket["id"]
    assert ticket["status"] == "open"
    for status in ("in_progress", "resolved"):
        assert api(f"/api/tickets/{ticket_id}/status", "PATCH", {"status": status})["status"] == status
    print(ticket_id)
