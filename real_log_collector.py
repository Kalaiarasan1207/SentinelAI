"""
real_log_collector.py
-----------------------
Replaces the old synthetic log generator with REAL, live data pulled from
the computer this is actually running on - real network connections and
real running processes, collected via `psutil` (cross-platform, no admin
rights required for basic visibility; running as Administrator on Windows
reveals more connections belonging to other users' processes).

This is intentionally a single-host endpoint monitor (your own computer),
not a simulated multi-server enterprise network. Every log entry produced
here reflects something genuinely happening on this machine at the moment
you click "Scan This Computer" - nothing is pre-written or fabricated.

Output schema matches what anomaly_detector.py expects, so the rest of the
pipeline (ML scoring, agents, digital twin) works unchanged.
"""

import ipaddress
import socket
import uuid
from datetime import datetime

import psutil

HOSTNAME = socket.gethostname()
_ELEVATED_USERNAMES = {"system", "root", "network service", "local service"}


def asset_criticality(host: str) -> str:
    """Single real host being monitored - always treated as important."""
    return "high"


def _is_private_ip(ip: str) -> bool:
    try:
        return ipaddress.ip_address(ip).is_private
    except ValueError:
        return True  # malformed/non-IP (e.g. IPv6 scope) - treat as non-alarming


def _is_loopback_ip(ip: str) -> bool:
    try:
        return ipaddress.ip_address(ip).is_loopback
    except ValueError:
        return False


def _process_info(pid):
    try:
        p = psutil.Process(pid)
        name = p.name()
        user = p.username()
        if not name or not user:
            return None
        return name, user
    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
        return None


def _collect_connections(max_entries=250):
    entries = []
    try:
        conns = psutil.net_connections(kind="inet")
    except (psutil.AccessDenied, PermissionError):
        conns = []

    for c in conns:
        if not c.raddr or not c.laddr:
            continue  # only interested in connections with a real remote peer
        raddr_ip = c.raddr.ip
        if _is_loopback_ip(raddr_ip):
            continue  # connections to yourself aren't meaningful "remote" activity
        if len(entries) >= max_entries:
            break
        if not c.pid:
            continue
        info = _process_info(c.pid)
        if info is None:
            continue  # skip anything we can't actually identify - "unknown" isn't useful
        pname, puser = info
        entries.append({
            "log_id": str(uuid.uuid4())[:8],
            "timestamp": datetime.now().isoformat(),
            "event_type": "network_connection",
            "src_ip": c.laddr.ip,
            "dst_ip": raddr_ip,
            "remote_port": c.raddr.port,
            "user": puser,
            "host": HOSTNAME,
            "process": pname,
            "conn_status": c.status,
            "is_private_remote": _is_private_ip(raddr_ip),
            "is_elevated_user": puser.lower() in _ELEVATED_USERNAMES,
            "failed_logins": 0,
            "bytes_transferred": 0,
            "country": "Local Network" if _is_private_ip(raddr_ip) else "External",
            "is_ground_truth_attack": False,
            "attack_pattern": None,
        })
    return entries


def _collect_processes(max_entries=150, exclude_pids=None):
    exclude_pids = exclude_pids or set()
    entries = []
    for p in psutil.process_iter(["pid", "name", "username", "create_time"]):
        if len(entries) >= max_entries:
            break
        try:
            info = p.info
            if info["pid"] in exclude_pids:
                continue
            pname = info.get("name")
            puser = info.get("username")
            if not pname or not puser:
                continue  # skip anything we can't actually identify
            entries.append({
                "log_id": str(uuid.uuid4())[:8],
                "timestamp": datetime.now().isoformat(),
                "event_type": "process_activity",
                "src_ip": "127.0.0.1",
                "dst_ip": "127.0.0.1",
                "remote_port": 0,
                "user": puser,
                "host": HOSTNAME,
                "process": pname,
                "conn_status": "NONE",
                "is_private_remote": True,
                "is_elevated_user": puser.lower() in _ELEVATED_USERNAMES,
                "failed_logins": 0,
                "bytes_transferred": 0,
                "country": "Local Network",
                "is_ground_truth_attack": False,
                "attack_pattern": None,
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
    return entries


def _add_fanout_feature(entries):
    """
    Counts, per process name, how many DISTINCT remote IPs it talked to.
    A process quietly contacting one server is normal; a process fanning
    out to dozens of distinct remote addresses is a genuinely useful
    real signal (common with scanners, but also just busy browsers/apps -
    the point is it's a real, honest signal, not a fabricated label).
    """
    fanout = {}
    for e in entries:
        if e["event_type"] == "network_connection":
            fanout.setdefault(e["process"], set()).add(e["dst_ip"])
    for e in entries:
        e["distinct_remote_ips"] = len(fanout.get(e["process"], set()))
    return entries


def collect_real_logs(max_total=300):
    """
    Returns a list[dict] of REAL log entries collected right now from this
    machine: active network connections (with a real remote peer) plus a
    sample of currently running processes for broader context.
    """
    conn_entries = _collect_connections(max_entries=min(max_total, 250))
    used_pids = set()  # process entries are independent; no pid exclusion needed here
    remaining = max(max_total - len(conn_entries), 20)
    proc_entries = _collect_processes(max_entries=remaining, exclude_pids=used_pids)

    entries = conn_entries + proc_entries
    entries = _add_fanout_feature(entries)
    entries.sort(key=lambda e: e["timestamp"])
    return entries


if __name__ == "__main__":
    logs = collect_real_logs(max_total=50)
    print(f"Collected {len(logs)} real log entries from {HOSTNAME}")
    for entry in logs[:5]:
        print(entry)
