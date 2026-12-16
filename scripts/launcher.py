"""Local Windows lifecycle for the release. Invoked by Setup/Run/Stop.ps1."""
import argparse
from contextlib import contextmanager
import json
import msvcrt
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import time
from urllib.request import urlopen
from urllib.parse import urlsplit
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from windows_process import identity, signal_owned, start

STATE = ROOT / ".launcher"
URL = "http://127.0.0.1:8000"
BOLT = "bolt://127.0.0.1:17687"
OLLAMA = "http://127.0.0.1:11434"
MODEL = "qwen3:4b-instruct"


@contextmanager
def exclusive():
    STATE.mkdir(exist_ok=True)
    with (STATE / "lock").open("a+b") as f:
        f.seek(0)
        try:
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            raise RuntimeError("Another launcher operation is in progress.") from exc
        try:
            yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def listening(port):
    with socket.socket() as sock:
        sock.settimeout(1)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def get(url):
    with urlopen(url, timeout=5) as r:
        return json.load(r)


def wait_until(probe, description, seconds=60, record=None):
    end = time.monotonic() + seconds
    error = ""
    while time.monotonic() < end:
        if record and not owned(record):
            break
        try:
            if probe():
                return
        except Exception as exc:
            error = type(exc).__name__
        time.sleep(0.4)
    raise RuntimeError(f"{description} did not become ready ({error}). Inspect {STATE}.")


def owned(record):
    return identity(record["pid"]) == {k: record[k] for k in ("pid", "created", "exe")}


def save(state):
    tmp = STATE / "services.tmp"
    tmp.write_text(json.dumps(state), encoding="utf-8")
    tmp.replace(STATE / "services.json")


def launch(name, args, env, state, started):
    record = start(args, env, STATE / (name + ".log"), ROOT)
    state[name] = record
    if name == "web":
        record["instance"] = env["VNBIZGRAPH_INSTANCE"]
    started.append(name)
    save(state)
    print(f"Started {name} (PID {record['pid']}).", flush=True)
    return record


def stop(state, names):
    for name in names:
        record = state.get(name)
        if record and owned(record):
            signal_owned(record)
            wait_until(lambda: not owned(record), f"Shutdown of {name}", seconds=40)
            print(f"Stopped {name}.")
        state.pop(name, None)
        save(state)


def neo_command(env):
    local = ROOT / ".runtime"
    homes = ([Path(os.environ["NEO4J_HOME"])] if os.getenv("NEO4J_HOME") else [])
    homes.extend(sorted(local.glob("neo4j-community-5.26*")))
    neo = shutil.which("neo4j")
    if neo:
        homes.append(Path(neo).resolve().parents[1])
    home = next((p.resolve() for p in homes if list((p / "lib").glob("neo4j-kernel-5.26.*.jar"))), None)
    if home is None:
        raise RuntimeError("Extract Neo4j Community 5.26.33 under .runtime or set NEO4J_HOME. See README.")
    java_sources = ([Path(os.environ["JAVA_HOME"])] if os.getenv("JAVA_HOME") else []) + sorted(local.glob("jdk*"))
    candidates = [p / "bin/java.exe" for p in java_sources]
    if shutil.which("java"):
        candidates.append(Path(shutil.which("java")))
    import re
    java = next((p for p in candidates if p.is_file() and re.search(r'version "21[."]',
                 subprocess.run([p, "-version"], env=env, capture_output=True, text=True, timeout=8).stderr)), None)
    if java is None:
        raise RuntimeError("Install/extract Java 21 x64 and set JAVA_HOME or use .runtime/jdk-*. See README.")
    conf = STATE / "neo4j-conf"
    conf.mkdir(exist_ok=True)
    # External installations supply jars only. Keep their configuration and databases intact.
    # Local database paths must be absolute and normalized.
    # External database paths remain relative to the launcher home.
    data = (home / "data").resolve() if home.is_relative_to(local) else Path("neo4j-data")
    (conf / "neo4j.conf").write_text("\n".join([
        "server.default_listen_address=127.0.0.1", "server.bolt.enabled=true",
        "server.bolt.listen_address=127.0.0.1:17687", "server.bolt.advertised_address=127.0.0.1:17687",
        "server.http.enabled=true", "server.http.listen_address=127.0.0.1:17474",
        "server.http.advertised_address=127.0.0.1:17474", "server.https.enabled=false",
        "dbms.security.auth_enabled=false", "dbms.usage_report.enabled=false",
        "server.memory.pagecache.size=256m", f"server.directories.data={data.as_posix()}",
        "server.directories.logs=neo4j-logs",
        "server.directories.run=neo4j-run",
    ]) + "\n", encoding="utf-8")
    # The process starts in ROOT. Relative arguments keep Windows Java from
    # converting Unicode characters in the application directory to '?'.
    java_home_arg = home.relative_to(ROOT) if home.is_relative_to(ROOT) else home
    config_arg = conf.relative_to(ROOT)
    return [java, "-Xms256m", "-Xmx768m", "--add-opens=java.base/java.nio=ALL-UNNAMED",
            "--add-opens=java.base/java.io=ALL-UNNAMED", "--add-opens=java.base/sun.nio.ch=ALL-UNNAMED",
            "-cp", str(java_home_arg / "lib/*"), "org.neo4j.server.CommunityEntryPoint",
            f"--home-dir={STATE.relative_to(ROOT)}", f"--config-dir={config_arg}"]


def check_database(driver, setup):
    from vnbizgraph.storage import read_jsonl, digest
    from vnbizgraph.database import import_snapshot
    from vnbizgraph.chatbot.schema import SchemaManager
    from vnbizgraph.chatbot.database import GraphConnection
    from vnbizgraph.chatbot.config import Settings
    summary = json.loads((ROOT / "results/network_analysis.json").read_text(encoding="utf-8-sig"))
    expected = summary["snapshot"]
    if setup:
        rows = [read_jsonl(ROOT / f"data/processed/{n}.jsonl") for n in ("nodes", "edges", "evidence")]
        metrics = json.loads((ROOT / "results/node_metrics.json").read_text(encoding="utf-8-sig"))
        if (digest(json.dumps(rows, sort_keys=True, ensure_ascii=False)) != expected
                or metrics["snapshot"] != expected or len(rows[0]) != summary["nodes"]
                or len(rows[1]) != summary["edges"] or {r["id"] for r in rows[0]} != {r["id"] for r in metrics["nodes"]}):
            raise RuntimeError("Processed snapshot and analytics differ. Restore the complete release.")
    with driver.session(database="neo4j") as s:
        versions = s.run("CALL dbms.components() YIELD versions RETURN versions[0] AS version").single()
        if not versions or not versions["version"].startswith("5.26."):
            raise RuntimeError("Expected Neo4j 5.26.x on port 17687.")
        if setup and not s.run("MATCH (n) RETURN n LIMIT 1").peek():
            print("Initializing empty Neo4j database from the corrected snapshot.", flush=True)
            import_snapshot(driver, *rows)
        for query, total in [
            ("MATCH (n:VNBusinessEntity) RETURN n.snapshot AS revision,count(*) AS n", summary["nodes"]),
            ("MATCH (:VNBusinessEntity)-[r]->(:VNBusinessEntity) WHERE r.dataset='vnbizgraph' "
             "RETURN r.snapshot AS revision,count(*) AS n", summary["edges"]),
        ]:
            if s.run(query).data() != [{"revision": expected, "n": total}]:
                raise RuntimeError("Database does not match release. Use Setup.ps1 with an empty, dedicated database.")
    if setup:
        with GraphConnection(Settings.load()) as graph:
            if SchemaManager.load().verify_live(graph):
                raise RuntimeError("Exported schema does not match the database.")


def services(mode, state, started):
    from neo4j import GraphDatabase
    from vnbizgraph.chatbot.config import Settings, local_environment
    settings = Settings.load()
    if (settings.neo4j_uri, settings.neo4j_database) != (BOLT, "neo4j"):
        raise RuntimeError("Launcher requires the local Neo4j configuration.")
    if not settings.remote and (settings.ollama_base_url.rstrip("/") != OLLAMA
                                or settings.model_provider.casefold() != "ollama"):
        raise RuntimeError("Launcher requires local Ollama or a verified remote profile.")
    env = {**local_environment(), "PYTHONPATH": str(ROOT / "src"), "PYTHONUTF8": "1"}
    if not (ROOT / "frontend/dist/index.html").is_file():
        raise RuntimeError("Missing production frontend. Run Setup.ps1.")
    web_port = urlsplit(URL).port
    if mode == "run" and listening(web_port):
        if "web" not in state or not owned(state["web"]) or get(URL + "/_launcher").get("instance") != state["web"]["instance"]:
            raise RuntimeError(f"Port {web_port} is in use by another process. See README.")
    password = settings.neo4j_password.get_secret_value()
    auth = (settings.neo4j_user, password) if password else None
    with GraphDatabase.driver(BOLT, auth=auth, connection_timeout=3, connection_acquisition_timeout=5) as driver:
        if not listening(17687):
            if listening(17474):
                raise RuntimeError("Neo4j HTTP port 17474 is already occupied.")
            record = launch("neo4j", neo_command(env), env, state, started)
            wait_until(lambda: driver.verify_connectivity() is None, "Neo4j", 90, record)
        driver.verify_connectivity()
        check_database(driver, mode == "setup")
    if settings.remote:
        if mode == "setup":
            from vnbizgraph.api import model_available
            if not model_available(settings)["parameter_policy_passed"]:
                raise RuntimeError("Remote model is not ready.")
    else:
        if not listening(11434):
            exe = shutil.which("ollama")
            if not exe:
                raise RuntimeError("Install Ollama for Windows and reopen PowerShell. See README.")
            record = launch("ollama", [exe, "serve"], {**env, "OLLAMA_HOST": "127.0.0.1:11434",
                            "OLLAMA_CONTEXT_LENGTH": str(settings.model_context_length)}, state, started)
            wait_until(lambda: get(OLLAMA + "/api/version").get("version"), "Ollama", 40, record)
        if not get(OLLAMA + "/api/version").get("version"):
            raise RuntimeError("Port 11434 did not identify as Ollama.")
        if settings.model_name not in {m.get("name") for m in get(OLLAMA + "/api/tags")["models"]}:
            raise RuntimeError("Missing configured local model.")
    if mode == "run":
        if not listening(web_port):
            if settings.remote:
                from vnbizgraph.chatbot.config import API_KEYS
                env.update({k: os.environ[k] for k in os.environ if k.upper() in API_KEYS})
            env["VNBIZGRAPH_INSTANCE"] = secrets.token_hex(16)
            launch("web", [sys.executable, "-m", "uvicorn", "vnbizgraph.web:app", "--host",
                           "127.0.0.1", "--port", str(web_port)], env, state, started)
        record = state["web"]
        def ready():
            if get(URL + "/_launcher").get("instance") != record["instance"]:
                return False
            health = get(URL + "/api/health")
            return (health.get("status") == "ready" and health.get("model") == settings.model_name
                    and health.get("provider") == settings.model_provider
                    and health.get("effective_context_length") == settings.model_context_length
                    and health.get("enforce_parameter_limit") == settings.enforce_parameter_limit)
        wait_until(ready, "Web application", 60, record)
        print(URL + "/chat")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["run", "setup", "stop"])
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    with exclusive():
        path = STATE / "services.json"
        state = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        if args.mode == "stop":
            stop(state, ("web", "ollama", "neo4j"))
            return
        started = []
        try:
            services(args.mode, state, started)
        except BaseException:
            stop(state, reversed(started))
            raise
        if args.mode == "run" and not args.no_browser:
            webbrowser.open(URL + "/chat")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        sys.exit(f"VN BizGraph: {error}")
