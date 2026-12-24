"""Process-tree cleanup shared by external runtime adapters."""

import subprocess

import psutil


def terminate_invocation(process: subprocess.Popen[bytes]) -> None:
    # MCP children can own separate process groups. Keep Process identities before
    # terminating the parent so orphaned descendants can still be reaped/killed.
    try:
        parent = psutil.Process(process.pid)
        owned = parent.children(recursive=True) + [parent]
    except psutil.NoSuchProcess:
        owned = []
    for child in reversed(owned):
        try:
            child.terminate()
        except psutil.NoSuchProcess:
            pass
    _, alive = psutil.wait_procs(owned, timeout=5)
    for child in alive:
        try:
            child.kill()
        except psutil.NoSuchProcess:
            pass
    process.wait(timeout=5)

