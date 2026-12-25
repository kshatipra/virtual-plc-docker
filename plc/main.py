"""The virtual PLC: reads the inputs over Modbus TCP, runs the program, writes the outputs."""

import os
import time

from pymodbus.client import ModbusTcpClient
from pymodbus.exceptions import ModbusException

import io_map
from plc.program import Inputs, Outputs, TankProgram

SCAN_TIME = 0.1  # seconds


def read_inputs(client: ModbusTcpClient) -> Inputs:
    bits = client.read_discrete_inputs(0, count=io_map.INPUT_COUNT)
    level = client.read_input_registers(io_map.LEVEL, count=1)
    if bits.isError() or level.isError():
        raise ModbusException("the plant refused a read")
    return Inputs(
        start_button=bits.bits[io_map.START_BUTTON],
        stop_button=bits.bits[io_map.STOP_BUTTON],
        emergency_stop_ok=bits.bits[io_map.EMERGENCY_STOP_OK],
        level=level.registers[0] / 10,
    )


def write_outputs(client: ModbusTcpClient, outputs: Outputs) -> None:
    coils = [False] * io_map.OUTPUT_COUNT
    coils[io_map.PUMP] = outputs.pump
    coils[io_map.VALVE] = outputs.valve
    coils[io_map.ALARM] = outputs.alarm
    if client.write_coils(0, coils).isError():
        raise ModbusException("the plant refused a write")


def main() -> None:
    client = ModbusTcpClient(os.environ.get("PLANT_HOST", "localhost"),
                             port=int(os.environ.get("PLANT_PORT", "5020")), timeout=1)
    program = TankProgram()
    last_outputs = None
    connected = False
    last_scan = time.monotonic()

    while True:
        started = time.monotonic()
        try:
            if not client.connected and not client.connect():
                raise ModbusException("no connection to the plant")
            inputs = read_inputs(client)
            outputs = program.scan(inputs, started - last_scan)
            write_outputs(client, outputs)
            if not connected:
                print("connected to the plant", flush=True)
                connected = True
            if outputs != last_outputs:
                print(f"level {inputs.level:5.1f} %  {outputs}", flush=True)
                last_outputs = outputs
        except ModbusException as error:
            # Start again from "stopped", so the pump never restarts by itself after a fault.
            if connected or last_outputs is None:
                print(f"fault: {error}", flush=True)
            program = TankProgram()
            connected, last_outputs = False, Outputs()
            client.close()
            time.sleep(1)
        last_scan = started
        time.sleep(max(0.0, SCAN_TIME - (time.monotonic() - started)))


if __name__ == "__main__":
    main()
