"""Tests of the control program alone. Time is just a number here, so they take no time."""

from plc.program import MAX_TIME_NO_RISE, Inputs, Outputs, TankProgram


def inputs(level=50.0, start=False, stop=False, emergency_stop_ok=True):
    return Inputs(start, stop, emergency_stop_ok, level)


def started(level=50.0):
    program = TankProgram()
    program.scan(inputs(level, start=True), 0.1)
    return program


def test_nothing_runs_before_start():
    assert TankProgram().scan(inputs(level=10), 0.1) == Outputs()


def test_keeps_running_after_the_start_button_is_released():
    assert started().scan(inputs(), 0.1).valve


def test_pump_has_a_gap_between_on_and_off():
    program = started()
    assert not program.scan(inputs(level=50), 0.1).pump
    assert program.scan(inputs(level=29), 0.1).pump
    assert program.scan(inputs(level=50), 0.1).pump      # still filling
    assert not program.scan(inputs(level=81), 0.1).pump
    assert not program.scan(inputs(level=50), 0.1).pump  # still draining


def test_stop_wins_when_both_buttons_are_pressed():
    assert not started().scan(inputs(start=True, stop=True), 0.1).valve


def test_emergency_stop_needs_a_reset_and_a_new_start():
    program = started(level=20)
    assert program.scan(inputs(level=20, emergency_stop_ok=False), 0.1) == Outputs(alarm=True)
    # Releasing the button is not enough, and neither is start.
    assert program.scan(inputs(level=20), 0.1) == Outputs(alarm=True)
    assert program.scan(inputs(level=20, start=True), 0.1) == Outputs(alarm=True)
    assert program.scan(inputs(level=20, stop=True), 0.1) == Outputs()
    assert program.scan(inputs(level=20, start=True), 0.1).pump


def test_alarm_cannot_be_reset_while_the_cause_is_there():
    program = started()
    program.scan(inputs(level=96), 0.1)
    assert program.scan(inputs(level=96, stop=True), 0.1).alarm


def test_alarm_when_the_level_does_not_rise():
    program = started(level=20)
    assert program.scan(inputs(level=20), MAX_TIME_NO_RISE - 1).pump
    assert program.scan(inputs(level=20), 2) == Outputs(alarm=True)


def test_no_alarm_while_the_level_rises_slowly():
    program = started(level=20)
    for level in range(20, 80):
        assert not program.scan(inputs(level=level), 2).alarm
