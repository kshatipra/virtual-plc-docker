"""Where each signal sits in the Modbus tables. The PLC and the plant both use this list."""

# Discrete inputs: the PLC can only read these.
START_BUTTON = 0
STOP_BUTTON = 1
EMERGENCY_STOP_OK = 2  # True means NOT pressed, so a broken wire also stops the pump
INPUT_COUNT = 3

# Input register: the level sensor, in tenths of a percent (0 to 1000).
LEVEL = 0

# Coils: the PLC writes these.
PUMP = 0
VALVE = 1
ALARM = 2
OUTPUT_COUNT = 3
