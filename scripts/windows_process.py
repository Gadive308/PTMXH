"""Identify the exact process created by the launcher and stop its private console."""
import ctypes
from ctypes import wintypes
import subprocess
import sys
from pathlib import Path


def identity(pid):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.restype = wintypes.HANDLE
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        if ctypes.get_last_error() == 87:  # no such PID
            return None
        raise ctypes.WinError(ctypes.get_last_error())
    handle = wintypes.HANDLE(handle)
    try:
        times = [wintypes.FILETIME() for _ in range(4)]
        if not kernel.GetProcessTimes(handle, *(ctypes.byref(t) for t in times)):
            raise ctypes.WinError(ctypes.get_last_error())
        size = wintypes.DWORD(32768)
        name = ctypes.create_unicode_buffer(size.value)
        if not kernel.QueryFullProcessImageNameW(handle, 0, name, ctypes.byref(size)):
            raise ctypes.WinError(ctypes.get_last_error())
        return {"pid": pid, "created": times[0].dwHighDateTime << 32 | times[0].dwLowDateTime,
                "exe": name.value}
    finally:
        kernel.CloseHandle(handle)


def start(args, env, log, cwd):
    info = subprocess.STARTUPINFO()
    info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    info.wShowWindow = 0
    with log.open("ab") as stream:
        proc = subprocess.Popen(args, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                stdout=stream, stderr=subprocess.STDOUT, startupinfo=info,
                                creationflags=subprocess.CREATE_NEW_CONSOLE)
    record = identity(proc.pid)
    if record is None:
        raise RuntimeError(f"Process exited during startup. See {log}")
    return record


def signal_owned(record):
    # Attach a disposable process to the dedicated console. The operator's
    # PowerShell and any pre-existing services never receive this Ctrl+C.
    subprocess.run([sys.executable, str(Path(__file__)), str(record["pid"]),
                    str(record["created"]), record["exe"]], check=True,
                   creationflags=subprocess.CREATE_NO_WINDOW, timeout=10)


if __name__ == "__main__":
    pid = int(sys.argv[1])
    expected = {"pid": pid, "created": int(sys.argv[2]), "exe": sys.argv[3]}
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.FreeConsole()
    if identity(pid) == expected:
        if not kernel.AttachConsole(pid):
            raise ctypes.WinError(ctypes.get_last_error())
        if identity(pid) == expected:
            kernel.SetConsoleCtrlHandler(None, True)
            if not kernel.GenerateConsoleCtrlEvent(0, 0):
                raise ctypes.WinError(ctypes.get_last_error())
