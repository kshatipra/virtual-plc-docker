"""The control program. It knows nothing about Modbus or Docker, so it is easy to test.

A real PLC repeats the same three steps forever: read inputs, run the program, write outputs.
One round is called a scan. scan() below is the middle step.
"""

from dataclasses import dataclass

LOW_LEVEL = 30.0    # below this the pump switches on
HIGH_LEVEL = 80.0   # above this the pump switches off
ALARM_LEVEL = 95.0  # must never happen in normal operation
MIN_RISE = 1.0         # with the pump on, the level has to rise by this much (percent) ...
MAX_TIME_NO_RISE = 5.0  # ... within this time (seconds), otherwise the pump is probably broken


@dataclass(frozen=True)
class Inputs:
    start_button: bool
    stop_button: bool
    emergency_stop_ok: bool
    level: float  # percent


@dataclass(frozen=True)
class Outputs:
    pump: bool = False
    valve: bool = False
    alarm: bool = False


class TankProgram:
    def __init__(self):
        self.running = False
        self.filling = False
        self.alarm = False
        self._fill_time = 0.0
        self._fill_start_level = 0.0

    def scan(self, inputs: Inputs, seconds: float) -> Outputs:
        """Runs the program once. seconds is the time since the last scan."""
        self._check_alarms(inputs, seconds)

        if self.alarm or inputs.stop_button:
            self.running = False
        elif inputs.start_button:
            self.running = True

        if not self.running:
            self.filling = False
        elif inputs.level < LOW_LEVEL and not self.filling:
            self.filling = True
            self._fill_time = 0.0
            self._fill_start_level = inputs.level
        elif inputs.level > HIGH_LEVEL:
            self.filling = False
        # Between LOW and HIGH nothing changes. Without this gap the pump would switch on
        # and off all the time around a single limit.

        return Outputs(pump=self.filling, valve=self.running, alarm=self.alarm)

    def _check_alarms(self, inputs: Inputs, seconds: float) -> None:
        # The alarm stays on until someone presses stop, and only if the cause is gone.
        if self.alarm and inputs.stop_button:
            self.alarm = False

        if self.filling:
            self._fill_time += seconds
            if inputs.level - self._fill_start_level >= MIN_RISE:
                self._fill_time = 0.0
                self._fill_start_level = inputs.level

        if (not inputs.emergency_stop_ok
                or inputs.level > ALARM_LEVEL
                or (self.filling and self._fill_time > MAX_TIME_NO_RISE)):
            self.alarm = True
