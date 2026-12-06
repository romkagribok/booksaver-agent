from __future__ import annotations

import shlex
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _directives(filename: str) -> list[list[str]]:
    """Inspect active directives, excluding comments and joining continuation lines."""
    text = (ROOT / filename).read_text().replace("\\\n", " ")
    return [tokens for line in text.splitlines() if (tokens := shlex.split(line, comments=True))]


def test_image_contains_transient_remote_browser_dependencies() -> None:
    instructions = _directives("Dockerfile")
    dockerfile = "\n".join(" ".join(tokens) for tokens in instructions)
    assert [tokens for tokens in instructions if tokens[0] == "USER"][-1] == ["USER", "booksaver"]
    assert "CI=1" not in dockerfile
    for package in ("novnc", "websockify", "x11vnc", "xvfb"):
        assert package in dockerfile
    for module in ("rfb.js", "keyboard.js", "keysym.js", "keysymdef.js"):
        assert f"test -f /usr/share/novnc/core/{module}" in dockerfile or (
            f"test -f /usr/share/novnc/core/input/{module}" in dockerfile
        )


def test_image_reowns_browser_use_process_directories_after_root_import() -> None:
    instructions = _directives("Dockerfile")
    dockerfile = "\n".join(" ".join(tokens) for tokens in instructions)
    root_import = dockerfile.index("from browser_use import ActionResult")
    remove_build_state = dockerfile.index("rm -rf $BROWSER_USE_CONFIG_DIR $XDG_CACHE_HOME")
    unprivileged_runtime = dockerfile.index("USER booksaver")

    assert root_import < remove_build_state < unprivileged_runtime
    assert "install -d -o booksaver -g booksaver -m 0700" in dockerfile


def test_caddy_routes_websocket_without_access_log_configuration() -> None:
    directives = _directives("Caddyfile")
    assert directives[0] == ["{$BOOKSAVER_AUTH_DOMAIN}", "{"]
    assert ["@websockify", "path", "/websockify"] in directives
    assert {tuple(tokens[1:]) for tokens in directives if tokens[0] == "reverse_proxy"} == {
        ("booksaver:6080",),
        ("booksaver:8080",),
    }
    assert not any(tokens[0] == "log" for tokens in directives)


def test_home_server_caddy_site_routes_like_the_vps_without_access_log() -> None:
    directives = _directives("deploy/home-server/booksaver.caddy")
    assert ["@websockify", "path", "/websockify"] in directives
    assert {tuple(tokens[1:]) for tokens in directives if tokens[0] == "reverse_proxy"} == {
        ("booksaver:6080",),
        ("booksaver:8080",),
    }
    assert not any(tokens[0] == "log" for tokens in directives)


def test_home_server_compose_publishes_no_port() -> None:
    # Caddy on the `edge` network is the only way to the container; a `ports:` key here
    # would bypass it.
    compose = (ROOT / "deploy/home-server/compose.yml").read_text()
    active = [line.split("#")[0].strip() for line in compose.splitlines()]
    assert "ports:" not in active
    assert "external: true" in active


def test_home_server_compose_runs_booksaver_like_the_root_compose() -> None:
    # The home file is a second copy of the service; a variable or limit changed in only one
    # of them would start BookSaver at home without its model key or with other limits.
    shared = (
        "- BOOKSAVER_",
        "mem_limit:",
        "memswap_limit:",
        "shm_size:",
        "stop_grace_period:",
        "test:",
    )

    def service_settings(filename: str) -> set[str]:
        # Only the `booksaver` service: the home file's isolated login service (ADR-067) and
        # the root file's Caddy are not part of the comparison.
        text = (ROOT / filename).read_text()
        lines = text.split("\n  caddy:")[0].split("\n  booksaver-login:")[0].splitlines()
        return {line.strip() for line in lines if line.strip().startswith(shared)}

    assert service_settings("deploy/home-server/compose.yml") == service_settings(
        "docker-compose.yml"
    )


def test_home_server_data_export_carries_database_and_sessions_but_not_process_files(tmp_path):
    import io
    import runpy
    import sqlite3
    import tarfile

    data = tmp_path / "data"
    (data / "booking_sessions").mkdir(parents=True)
    (data / "booking_sessions" / "user-1-booking-com.session").write_bytes(b"encrypted")
    for name in ("booksaver.pid", "heartbeat", "config.toml"):
        (data / name).write_text("x")
    with sqlite3.connect(data / "booksaver.db") as db:
        db.execute("pragma journal_mode=wal")
        db.execute("create table t (v)")
        db.execute("insert into t values (42)")

    out = io.BytesIO()
    runpy.run_path(str(ROOT / "deploy/home-server/export_data.py"))["export"](str(data), out)

    out.seek(0)
    restored = tmp_path / "restored"
    with tarfile.open(fileobj=out) as tar:
        names = set(tar.getnames())
        tar.extractall(restored, filter="data")
    assert "booking_sessions/user-1-booking-com.session" in names
    assert not names & {"booksaver.pid", "heartbeat", "config.toml", "booksaver.db-wal"}
    with sqlite3.connect(restored / "booksaver.db") as db:
        assert db.execute("select v from t").fetchone() == (42,)


LOGIN_COMPOSE_FILES = ("deploy/home-server/compose.yml", "docker-compose.yml")


def _login_service(filename: str) -> list[str]:
    compose = (ROOT / filename).read_text()
    section = compose.split("\n  booksaver-login:\n")[1]
    section = section.split("\nnetworks:")[0].split("\n  caddy:")[0]
    active = (line.split("#")[0].strip() for line in section.splitlines())
    return [line for line in active if line]


@pytest.mark.parametrize("filename", LOGIN_COMPOSE_FILES)
def test_login_container_holds_nothing_worth_stealing(filename: str) -> None:
    # US-283, US-305: no secret, no volume, no config, and a locked-down private container,
    # at home and in the install the README recommends.
    service = _login_service(filename)
    assert not any("BOOKSAVER_" in line for line in service)
    assert not any(line.startswith(("volumes:", "env_file:", "ports:")) for line in service)
    for setting in (
        'command: ["login-worker"]',
        "restart: always",
        "read_only: true",
        "cap_drop: [ALL]",
        'security_opt: ["no-new-privileges:true"]',
        "mem_limit: 1g",
        "pids_limit: 512",
        "networks: [booksaver-login]",
        "- /data:size=1m,mode=0700",
    ):
        assert setting in service
    assert any(line.startswith("cpus:") for line in service)


def test_root_login_service_matches_the_home_one() -> None:
    # US-305: the recommended install runs the same isolated login browser as production,
    # started only with the remote-auth profile that also starts Caddy.
    root = _login_service("docker-compose.yml")
    assert 'profiles: ["remote-auth"]' in root
    root.remove('profiles: ["remote-auth"]')
    assert root == _login_service("deploy/home-server/compose.yml")


def test_root_daemon_reaches_the_login_container_and_config_points_at_it() -> None:
    compose = (ROOT / "docker-compose.yml").read_text()
    active = [line.split("#")[0].strip() for line in compose.splitlines()]
    assert "networks: [default, booksaver-login]" in active
    assert "name: booksaver-login" in active
    config = tomllib.loads((ROOT / "config.toml.example").read_text())
    assert config["remote_auth"]["browser_worker_url"] == "http://booksaver-login:7000"


def test_home_daemon_reaches_the_login_container_on_a_private_network() -> None:
    compose = (ROOT / "deploy/home-server/compose.yml").read_text()
    active = [line.split("#")[0].strip() for line in compose.splitlines()]
    assert "networks: [edge, booksaver-login]" in active
    assert "name: booksaver-login" in active
