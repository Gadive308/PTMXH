"""Read-only tokenization on an existing, verified local Ollama llama.cpp runner."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
from urllib.parse import urlsplit

import requests

from .config import local_environment


# Compatibility profile for the verified no-tools generation and chat envelopes.
TEMPLATE_SHA = "40c21f34cf67d8c760ef72f8ad3ae5afad514299d4b06e91dd9a8d705af7b541"
MODEL_DIGEST = "0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0"
MAX_TEXT_BYTES = 65536


class TokenizerUnavailable(ValueError):
    pass


def _render(system, user):
    return f"<|im_start|>system\n{system}<|im_end|>\n<|im_start|>user\n{user}<|im_end|>\n<|im_start|>assistant\n"


def render_prompt(prompt):
    return f"<|im_start|>user\n{prompt}<|im_end|>\n<|im_start|>assistant\n"


class RunnerTokens:
    def __init__(self, settings):
        self.settings = settings
        self.runner = None
        self.blob = None

    @staticmethod
    def _request(url, payload=None):
        # Local diagnostics must never follow a redirect or use an external proxy.
        with requests.Session() as session:
            session.trust_env = False
            r = session.request("GET" if payload is None else "POST", url, json=payload,
                                timeout=(1, 3), allow_redirects=False)
            if r.status_code != 200:
                raise TokenizerUnavailable("tokenizer endpoint unavailable")
            return r.json()

    def _discover(self, blob):
        ollama = shutil.which("ollama")
        if os.name != "nt" or not ollama:
            raise TokenizerUnavailable("local executable unavailable")
        executable = Path(ollama).parent / "lib" / "ollama" / "llama-server.exe"
        # CIM emits only path and port. No command-line credentials leave the process.
        command = ("Get-CimInstance Win32_Process -Filter \"Name='llama-server.exe'\" | ForEach-Object { "
                   f"if ($_.CommandLine -match '{blob}' -and $_.CommandLine -match '--port[= ]+(\\d+)') "
                   "{ Write-Output ($_.ExecutablePath + '|' + $Matches[1]) } }")
        proc = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
                              capture_output=True, text=True, timeout=5, check=True,
                              env=local_environment(), creationflags=subprocess.CREATE_NO_WINDOW)
        for line in proc.stdout.splitlines():
            path, _, port = line.rpartition("|")
            if Path(path) == executable and port.isdecimal() and 0 < int(port) <= 65535:
                return "http://127.0.0.1:" + port
        raise TokenizerUnavailable("no matching runner")

    def verify(self):
        base = self.settings.ollama_base_url.rstrip("/")
        if urlsplit(base).hostname not in ("localhost", "127.0.0.1", "::1"):
            raise TokenizerUnavailable("requires loopback")
        ps = self._request(base + "/api/ps")
        if not any(m["name"] == self.settings.model_name and m["digest"] == MODEL_DIGEST and
                   m["context_length"] == self.settings.model_context_length for m in ps["models"]):
            raise TokenizerUnavailable("configured model is not loaded at configured window")
        show = self._request(base + "/api/show", {"model": self.settings.model_name})
        match = re.search(r"^FROM .*?(sha256-[0-9a-f]{64})\s*$", show["modelfile"], re.M)
        if not match or hashlib.sha256(show["template"].encode()).hexdigest() != TEMPLATE_SHA:
            raise TokenizerUnavailable("unverified model template")
        blob = match[1]
        if self.blob != blob or self.runner is None:
            self.runner = self._discover(blob)
            self.blob = blob
        props = self._request(self.runner + "/props")
        if Path(props["model_path"]).name != blob or props["chat_template"] != show["template"]:
            raise TokenizerUnavailable("runner binding changed")
        messages = [{"role": "system", "content": "a"}, {"role": "user", "content": " b\nc"}]
        template = self._request(self.runner + "/apply-template", {"messages": messages})
        if template["prompt"] != _render("a", " b\nc"):
            raise TokenizerUnavailable("unexpected message framing")
        return self.runner, blob

    def count(self, system, user):
        return self._count_rendered(_render(system, user))

    def count_prompt(self, prompt):
        return self._count_rendered(render_prompt(prompt))

    def _count_rendered(self, rendered):
        if len(rendered.encode("utf-8")) > MAX_TEXT_BYTES:
            raise TokenizerUnavailable("tokenizer input cap")
        tokens = self._request(self.runner + "/tokenize", {"content": rendered, "add_special": True,
                                                          "parse_special": True})["tokens"]
        if not isinstance(tokens, list) or not tokens or any(type(t) is not int or t < 0 for t in tokens):
            raise TokenizerUnavailable("invalid token sequence")
        return len(tokens)


TOKENIZER_ERRORS = (TokenizerUnavailable, requests.RequestException, OSError, subprocess.SubprocessError,
                    KeyError, TypeError, ValueError)
