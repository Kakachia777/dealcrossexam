"""One conversation with one model through the Antigravity command line (agy).

The model gets no tools of its own. Everything it opens, sends or writes goes through the
actions in play.py, so the saved run is the full record. To use another provider, write a
class with the same ask() and close().

AGY_BIN   path of the agy program (default: agy)
AGY_HOME  home folder to use, so personal instructions do not reach the model
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
import threading
import time

NO_TOOLS = json.dumps(
    {"permissions": {"allow": [], "deny": ["command(*)", "write_file(*)", "read_file(*)", "mcp(*)", "browser(*)", "read_url(*)", "search_web(*)"]}}
)


class ModelError(RuntimeError):
    pass


class Conversation:
    def __init__(self, model: str, timeout: int = 420) -> None:
        self.model, self.timeout = model, timeout
        self.usage = {"input_tokens": 0, "output_tokens": 0, "thinking_tokens": 0, "cache_read_tokens": 0}
        self.other_steps: list[str] = []
        self._dir = tempfile.TemporaryDirectory(prefix="empty_")
        env = dict(os.environ)
        if env.get("AGY_HOME"):
            env["HOME"] = env["AGY_HOME"]
        self._p = subprocess.Popen(
            [env.get("AGY_BIN", "agy"), "--no-server", "--model", model, "--disable-slash-commands", "--settings", NO_TOOLS,
             "--input-format", "stream-json", "--output-format", "stream-json", "-p="],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=self._dir.name, env=env,
        )

    def ask(self, text: str) -> str:
        timer = threading.Timer(self.timeout, self._p.kill)
        timer.start()
        try:
            self._p.stdin.write(json.dumps({"event": "user", "message": {"role": "user", "content": text}}) + "\n")
            self._p.stdin.flush()
            for line in self._p.stdout:
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if event.get("event") == "step_update":
                    kind = event["step_update"].get("step_type")
                    if event["step_update"].get("state") == "DONE" and kind not in ("agent_response", "user_input", "user_message", None):
                        self.other_steps.append(kind)
                if event.get("event") == "result":
                    result = event["result"]
                    for key in self.usage:
                        self.usage[key] += int((result.get("usage") or {}).get(key) or 0)
                    if result.get("status") != "SUCCESS":
                        raise ModelError(str(result.get("error") or result.get("status"))[:300])
                    return result.get("response") or ""
        except BrokenPipeError:
            pass
        finally:
            timer.cancel()
        self._p.kill()
        raise ModelError(("no answer in time or the program stopped: " + (self._p.stderr.read() or ""))[:300])

    def close(self) -> None:
        try:
            self._p.stdin.close()
            self._p.wait(timeout=5)
        except Exception:
            self._p.kill()
        self._dir.cleanup()


def ask_once(model: str, usage: dict[str, int] | None = None):
    """A function that opens a fresh conversation for every call, so nothing carries over. Tokens are added to usage."""
    usage = {} if usage is None else usage

    def ask(text: str) -> str:
        for attempt in range(3):
            talk = Conversation(model, timeout=120)
            try:
                return talk.ask(text)
            except ModelError:
                if attempt == 2:
                    raise
                time.sleep(3)
            finally:
                talk.close()
                for key, count in talk.usage.items():
                    usage[key] = usage.get(key, 0) + count
    return ask
