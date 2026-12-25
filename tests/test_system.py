"""Starts the PLC and the plant as two real programs that talk over Modbus TCP."""

import os
import socket
import subprocess
import sys
import time

import pytest

import panel


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return str(s.getsockname()[1])


def wait_for(text, seconds):
    end = time.monotonic() + seconds
    status = ""
    while time.monotonic() < end:
        try:
            status = panel.send("status")
        except OSError:
            pass
        if text in status:
            return
        time.sleep(0.1)
    pytest.fail(f"waited for {text!r}, last status was {status!r}")


@pytest.fixture
def system(monkeypatch):
    monkeypatch.setenv("PLANT_PORT", free_port())
    monkeypatch.setenv("PANEL_PORT", free_port())
    processes = {name: subprocess.Popen([sys.executable, "-m", f"{name}.main"], env=os.environ)
                 for name in ("plant", "plc")}
    wait_for("level", 10)
    yield processes
    for process in processes.values():
        process.kill()
        process.wait()


def press_until(word, text):
    """The PLC may still be connecting, so press again until it reacts."""
    for _ in range(10):
        panel.send(word)
        time.sleep(0.6)
        if text in panel.send("status"):
            return
    pytest.fail(f"{word} had no effect")


def test_start_fill_and_emergency_stop(system):
    press_until("start", "valve on")
    wait_for("pump on", 15)    # drains from 50 to 30 percent first
    panel.send("estop")
    wait_for("pump off valve off alarm on", 2)


def test_everything_switches_off_when_the_plc_dies(system):
    press_until("start", "valve on")
    system["plc"].kill()
    wait_for("valve off", 4)
