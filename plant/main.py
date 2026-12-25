"""The plant: a simulated tank behind a Modbus TCP server, plus a small control panel.

The panel is a second, very simple network port that takes one word per line:
start, stop, estop, release, break, repair, status
"""

import asyncio
import os
import time

from pymodbus.server import ModbusTcpServer
from pymodbus.simulator import DataType, SimData, SimDevice

import io_map
from plant.tank import Tank

STEP = 0.05            # seconds between two simulation steps
BUTTON_TIME = 0.5      # how long a button stays pressed
WATCHDOG_TIME = 2.0    # without a message from the PLC for this long, everything switches off


class Plant:
    def __init__(self):
        self.tank = Tank()
        self.coils = [False] * io_map.OUTPUT_COUNT
        self.emergency_stop_ok = True
        self.pressed_until = {io_map.START_BUTTON: 0.0, io_map.STOP_BUTTON: 0.0}
        self.last_write = 0.0

    def inputs(self) -> list[bool]:
        now = time.monotonic()
        values = [False] * io_map.INPUT_COUNT
        for button, until in self.pressed_until.items():
            values[button] = now < until
        values[io_map.EMERGENCY_STOP_OK] = self.emergency_stop_ok
        return values

    def write_coils(self, address: int, values: list[bool]) -> None:
        self.coils[address:address + len(values)] = values
        self.last_write = time.monotonic()

    def step(self, seconds: float) -> None:
        if time.monotonic() - self.last_write > WATCHDOG_TIME:
            self.coils = [False] * io_map.OUTPUT_COUNT
        # The emergency stop cuts the pump directly. It must not depend on the PLC.
        pump = self.coils[io_map.PUMP] and self.emergency_stop_ok
        self.tank.step(pump, self.coils[io_map.VALVE], seconds)

    def command(self, word: str) -> str:
        now = time.monotonic()
        if word == "start":
            self.pressed_until[io_map.START_BUTTON] = now + BUTTON_TIME
        elif word == "stop":
            self.pressed_until[io_map.STOP_BUTTON] = now + BUTTON_TIME
        elif word == "estop":
            self.emergency_stop_ok = False
        elif word == "release":
            self.emergency_stop_ok = True
        elif word == "break":
            self.tank.pump_broken = True
        elif word == "repair":
            self.tank.pump_broken = False
        elif word != "status":
            return "unknown command"
        states = {name: "on" if self.coils[number] else "off" for name, number in
                  [("pump", io_map.PUMP), ("valve", io_map.VALVE), ("alarm", io_map.ALARM)]}
        return f"level {self.tank.level:.1f} " + " ".join(f"{k} {v}" for k, v in states.items())

    async def on_modbus(self, function_code, start_address, address, count, registers, values):
        """pymodbus calls this for every request, before it answers."""
        if function_code == 2:  # read discrete inputs, packed into one 16 bit number
            registers[0] = sum(1 << number for number, on in enumerate(self.inputs()) if on)
        elif function_code == 4:  # read input registers
            registers[io_map.LEVEL] = round(self.tank.level * 10)
        elif function_code in (5, 15) and values:  # write coils; values is None when it reads back
            self.write_coils(address, values)


async def simulate(plant: Plant) -> None:
    last = time.monotonic()
    while True:
        await asyncio.sleep(STEP)
        now = time.monotonic()
        plant.step(now - last)
        last = now


async def start_panel(plant: Plant, port: int) -> asyncio.Server:
    async def talk(reader, writer):
        while line := await reader.readline():
            writer.write((plant.command(line.decode(errors="replace").strip()) + "\n").encode())
            await writer.drain()
        writer.close()

    return await asyncio.start_server(talk, "0.0.0.0", port)


async def main() -> None:
    plant = Plant()

    def bits():
        return [SimData(0, values=[False] * 16, datatype=DataType.BITS)]

    def registers():
        return [SimData(0, values=0, datatype=DataType.REGISTERS)]

    device = SimDevice(1, simdata=(bits(), bits(), registers(), registers()),
                       action=plant.on_modbus)
    server = ModbusTcpServer(device, address=("0.0.0.0", int(os.environ.get("PLANT_PORT", "5020"))))
    await start_panel(plant, int(os.environ.get("PANEL_PORT", "5021")))
    print("plant is running", flush=True)
    await asyncio.gather(server.serve_forever(), simulate(plant))


if __name__ == "__main__":
    asyncio.run(main())
