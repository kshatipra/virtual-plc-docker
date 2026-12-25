# Virtual PLC in Docker

A PLC (programmable logic controller) is the small computer that runs a machine in a factory. This project runs a software version of one in a Docker container. It controls a simulated water tank in a second container, and the two talk over Modbus TCP, a protocol that real PLCs use too.

```
  plc container                          plant container
  read inputs  <---- Modbus TCP ------   level sensor, buttons
  run program
  write outputs ---- Modbus TCP ----->   pump, valve, alarm lamp
  (every 0.1 s)
```

## Run it

You need Docker, and Python 3 for the control panel.

```
docker compose up --build
```

In a second terminal:

```
python3 panel.py start     # press the start button
python3 panel.py watch     # show the level every second, Ctrl+C to leave
python3 panel.py estop     # press the emergency stop
```

After an alarm, remove the cause first (`release` for the emergency stop), then `stop` to reset, then `start`. `break` makes the pump fail without telling the PLC. The PLC notices after five seconds, because the level doesn't rise.

## What the program does

The pump switches on below 30 % and off above 80 %. The gap is on purpose. With a single limit the pump would switch on and off all the time.

`plc/program.py` is the control program and has no network code, so most tests are quick and need no Docker. `plc/main.py` is the loop around it. `io_map.py` lists which signal has which Modbus address.

## When something fails

- The emergency stop signal is True when the button is *not* pressed. A cut wire then looks like a pressed button.
- If the plant hears nothing from the PLC for two seconds, it switches the pump and valve off. Try it with `docker compose stop plc`.
- After a lost connection the PLC goes back to "stopped". Someone has to press start again.

## Tests

```
pip install -r requirements-dev.txt
pytest
```

## Limits

This is Python on a normal operating system, so the 0.1 s cycle is not guaranteed. A real PLC guarantees it. The program is also not written in a PLC language such as Structured Text, and Modbus has no password or encryption. It is for learning how a PLC works, not for a real machine.
