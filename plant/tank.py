"""The simulated water tank."""

PUMP_FLOW = 8.0   # percent of the tank per second
DRAIN_FLOW = 3.0


class Tank:
    def __init__(self, level: float = 50.0):
        self.level = level
        self.pump_broken = False

    def step(self, pump: bool, valve: bool, seconds: float) -> None:
        if pump and not self.pump_broken:
            self.level += PUMP_FLOW * seconds
        if valve:
            self.level -= DRAIN_FLOW * seconds
        self.level = min(100.0, max(0.0, self.level))
