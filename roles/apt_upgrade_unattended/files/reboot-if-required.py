#!/usr/bin/python3
import errno
import fcntl
import json
import os
import socket
import subprocess
import sys
import time
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen


APT_DAILY_LOCK = Path("/var/lib/apt/daily_lock")
DPKG_LOCKS = (Path("/var/lib/dpkg/lock-frontend"), Path("/var/lib/dpkg/lock"))
REBOOT_REQUIRED = Path("/run/reboot-required")
SLACK_WEBHOOK = Path("/etc/bestiancode-unattended-reboot.slack")


def reboot_allowed(locks, peer_host, peer_ports):
    try:
        # apt.systemd.daily uses flock, while APT and dpkg use POSIX locks.
        apt_daily = locks.enter_context(APT_DAILY_LOCK.open("a"))
        fcntl.flock(apt_daily, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for path in DPKG_LOCKS:
            dpkg = locks.enter_context(path.open("a"))
            fcntl.lockf(dpkg, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as error:
        if error.errno not in (errno.EACCES, errno.EAGAIN):
            raise
        print("APT or dpkg is busy; skipping this reboot window.")
        return False

    if not REBOOT_REQUIRED.is_file():
        # Debian does not always have a hook that creates the reboot marker.
        result = subprocess.run(
            ["/usr/sbin/needrestart", "-b", "-k"],
            stdout=subprocess.PIPE,
            text=True,
            check=True,
        )
        if not {"NEEDRESTART-KSTA: 2", "NEEDRESTART-KSTA: 3"}.intersection(result.stdout.splitlines()):
            print("No reboot required.")
            return False

    for peer_port in peer_ports:
        try:
            with socket.create_connection((peer_host, int(peer_port)), timeout=5):
                pass
        except OSError as error:
            print(f"Reboot peer {peer_host}:{peer_port} is unavailable; skipping this window: {error}")
            return False

    health_check = os.environ.get("BESTIANCODE_REBOOT_CHECK")
    if health_check:
        try:
            subprocess.run([health_check], check=True, timeout=100)
        except (OSError, subprocess.SubprocessError) as error:
            print(f"Reboot check failed; skipping this window: {error}")
            return False

    return True


def notify_slack(reboot_at):
    try:
        message = (
            f"Scheduled reboot for {socket.gethostname()} around {reboot_at:%Y-%m-%d %H:%M UTC} "
            "after unattended APT upgrades."
        )
        request = Request(
            SLACK_WEBHOOK.read_text().strip(),
            data=json.dumps({"text": message}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=5):
            pass
    except (OSError, ValueError):
        print("Unable to send the Slack reboot notification.", file=sys.stderr)


def main(peer_host=None, *peer_ports):
    with ExitStack() as locks:
        if not reboot_allowed(locks, peer_host, peer_ports):
            return

        delay_seconds = int(os.environ.get("BESTIANCODE_REBOOT_SLACK_DELAY_MINUTES", "0")) * 60
        if delay_seconds:
            # Release the APT locks during the warning, then repeat every check.
            locks.close()
            deadline = time.monotonic() + delay_seconds
            notify_slack(datetime.now(timezone.utc) + timedelta(seconds=delay_seconds))
            time.sleep(max(0, deadline - time.monotonic()))
            if not reboot_allowed(locks, peer_host, peer_ports):
                print("Reboot skipped after the Slack warning.")
                return

        print("Reboot required; requesting reboot.", flush=True)
        subprocess.run(["/usr/bin/systemctl", "--no-block", "reboot"], check=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
