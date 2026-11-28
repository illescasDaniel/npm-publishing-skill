#!/usr/bin/env python3
"""Stream npm's browser approval link from a PTY without launching a browser.

npm polls for approval independently of its optional Enter prompt. Keep stdin
idle while the user approves the link in their own browser.

Usage:
    publish-with-2fa.py [--cwd DIR] [--log FILE] -- npm publish --auth-type=web --no-browser
"""

import argparse
import os
import pty
import select
import subprocess
import sys


def run(command, cwd, log_path):
    log = open(log_path, "wb", buffering=0) if log_path else None
    master, slave = pty.openpty()
    try:
        process = subprocess.Popen(
            command,
            stdin=slave,
            stdout=slave,
            stderr=slave,
            cwd=cwd,
            close_fds=True,
        )
        os.close(slave)
        slave = None

        while True:
            readable, _, _ = select.select([master], [], [], 1)
            if readable:
                try:
                    data = os.read(master, 4096)
                except OSError:
                    break
                if not data:
                    break
                sys.stdout.buffer.write(data)
                sys.stdout.buffer.flush()
                if log:
                    log.write(data)

            if process.poll() is not None:
                while True:
                    readable, _, _ = select.select([master], [], [], 0.2)
                    if not readable:
                        break
                    try:
                        data = os.read(master, 4096)
                    except OSError:
                        data = b""
                    if not data:
                        break
                    sys.stdout.buffer.write(data)
                    sys.stdout.buffer.flush()
                    if log:
                        log.write(data)
                break

        return process.wait()
    finally:
        if slave is not None:
            os.close(slave)
        os.close(master)
        if log:
            log.close()


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Run npm in a PTY while the user approves the browser link."
    )
    parser.add_argument("--cwd", default=os.getcwd(), help="working directory")
    parser.add_argument("--log", help="also write the session output to this file")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="command after --")
    args = parser.parse_args(argv)

    command = args.command
    if command and command[0] == "--":
        command = command[1:]
    if not command:
        parser.error("provide a command after --")

    return run(command, args.cwd, args.log)


if __name__ == "__main__":
    sys.exit(main())
