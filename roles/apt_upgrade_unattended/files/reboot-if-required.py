#!/usr/bin/python3
import errno
import fcntl
import os
import socket
import subprocess
import sys
from contextlib import ExitStack
from pathlib import Path


APT_DAILY_LOCK = Path("/var/lib/apt/daily_lock")
DPKG_LOCKS = (Path("/var/lib/dpkg/lock-frontend"), Path("/var/lib/dpkg/lock"))
REBOOT_REQUIRED = Path("/run/reboot-required")


def main(peer_host=None, *peer_ports):
    with ExitStack() as locks:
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
            return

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
                return

        for peer_port in peer_ports:
            try:
                with socket.create_connection((peer_host, int(peer_port)), timeout=5):
                    pass
            except OSError as error:
                print(f"Reboot peer {peer_host}:{peer_port} is unavailable; skipping this window: {error}")
                return

        health_check = os.environ.get("BESTIANCODE_REBOOT_CHECK")
        if health_check:
            try:
                subprocess.run([health_check], check=True, timeout=100)
            except (OSError, subprocess.SubprocessError) as error:
                print(f"Reboot check failed; skipping this window: {error}")
                return

        print("Reboot required; requesting reboot.", flush=True)
        subprocess.run(["/usr/bin/systemctl", "--no-block", "reboot"], check=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
