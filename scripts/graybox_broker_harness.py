"""Reusable graybox harness for agent-broker tests (real HTTP server + localhost Fake Telegram API)."""
import json
import queue
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class FakeTelegramAPIServer:
    def __init__(self) -> None:
        self.sent_messages: list[dict] = []
        self.edited_messages: list[dict] = []
        self.answered_callbacks: list[dict] = []
        self._updates: queue.Queue = queue.Queue()
        self._next_msg_id = 700
        self._next_update_id = 1
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                pass

            def do_POST(self):
                length = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
                method = self.path.rsplit("/", 1)[-1]
                if method == "sendMessage":
                    outer._next_msg_id += 1
                    mid = outer._next_msg_id
                    outer.sent_messages.append({"message_id": mid, **body})
                    resp = {"ok": True, "result": {"message_id": mid}}
                elif method == "editMessageText":
                    outer.edited_messages.append(body)
                    resp = {"ok": True, "result": True}
                elif method == "answerCallbackQuery":
                    outer.answered_callbacks.append(body)
                    resp = {"ok": True, "result": True}
                elif method == "getUpdates":
                    items = []
                    try:
                        items.append(outer._updates.get(timeout=0.05))
                    except queue.Empty:
                        pass
                    resp = {"ok": True, "result": items}
                else:
                    resp = {"ok": True, "result": {}}
                raw = json.dumps(resp).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self._thread.start()

    def push_callback(self, user_id: int, data: str, cb_id: str = "cb1") -> None:
        uid = self._next_update_id
        self._next_update_id += 1
        self._updates.put({
            "update_id": uid,
            "callback_query": {"id": cb_id, "from": {"id": user_id}, "data": data},
        })

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()


def start_graybox_broker(broker_mod, cfg_overrides: dict):
    tg = FakeTelegramAPIServer()
    cfg = {
        "TG_BOT_TOKEN": "testtoken",
        "TG_ALLOWED_USER_ID": "777",
        "TG_API_BASE": tg.base_url,
        "TG_POLL_TIMEOUT": "1",
        "BROKER_SHARED_SECRET": "test-secret",
        **cfg_overrides,
    }
    state = broker_mod.BrokerState(cfg)
    poller = threading.Thread(target=state.poll_telegram, daemon=True)
    poller.start()
    srv = ThreadingHTTPServer(("127.0.0.1", 0), broker_mod.make_handler(state))
    srv_thread = threading.Thread(target=srv.serve_forever, daemon=True)
    srv_thread.start()
    url = f"http://127.0.0.1:{srv.server_address[1]}"

    def cleanup() -> None:
        state.stop_event.set()
        srv.shutdown()
        srv.server_close()
        tg.close()

    return url, tg, state, cleanup
