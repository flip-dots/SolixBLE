"""F3800 Plus power station device tests.

.. moduleauthor:: jmt

"""
import pytest

from SolixBLE.devices.f3800plus import F3800Plus
from SolixBLE.states import DeviceTimeout, DisplayTimeout, LightStatus

########################
# Test device commands #
########################

# These tests are for sending commands to the device and making sure the
# correct calls are made to the command sending functions and errors are
# raised where appropriate. See test_send_command() in test_commands.py.

F3800_PLUS_TEST_COMMANDS = [
    pytest.param(
        F3800Plus,
        "turn_ac_on",
        [],
        [("404a", "a10121a2020101")],
        id="f3800plus_ac_on",
    ),
    pytest.param(
        F3800Plus,
        "turn_ac_off",
        [],
        [("404a", "a10121a2020100")],
        id="f3800plus_ac_off",
    ),
    pytest.param(
        F3800Plus,
        "turn_dc_on",
        [],
        [("404b", "a10121a2020101")],
        id="f3800plus_dc_on",
    ),
    pytest.param(
        F3800Plus,
        "turn_dc_off",
        [],
        [("404b", "a10121a2020100")],
        id="f3800plus_dc_off",
    ),
    pytest.param(
        F3800Plus,
        "turn_light_on",
        [],
        [("404f", "a10121a2020101")],
        id="f3800plus_light_on",
    ),
    pytest.param(
        F3800Plus,
        "turn_light_off",
        [],
        [("404f", "a10121a2020100")],
        id="f3800plus_light_off",
    ),
    pytest.param(
        F3800Plus,
        "turn_display_on",
        [],
        [("4052", "a10121a2020101")],
        id="f3800plus_display_on",
    ),
    pytest.param(
        F3800Plus,
        "turn_display_off",
        [],
        [("4052", "a10121a2020100")],
        id="f3800plus_display_off",
    ),
    pytest.param(
        F3800Plus,
        "set_display_mode",
        [LightStatus.LOW],
        [("404c", "a10121a2020101")],
        id="f3800plus_display_mode_low",
    ),
    pytest.param(
        F3800Plus,
        "set_display_mode",
        [LightStatus.MEDIUM],
        [("404c", "a10121a2020102")],
        id="f3800plus_display_mode_medium",
    ),
    pytest.param(
        F3800Plus,
        "set_display_mode",
        [LightStatus.HIGH],
        [("404c", "a10121a2020103")],
        id="f3800plus_display_mode_high",
    ),
    pytest.param(
        F3800Plus,
        "set_display_mode",
        [LightStatus.UNKNOWN],
        ValueError,
        id="f3800plus_display_mode_unknown",
    ),
    pytest.param(
        F3800Plus,
        "set_display_mode",
        [LightStatus.SOS],
        ValueError,
        id="f3800plus_display_mode_sos",
    ),
    pytest.param(
        F3800Plus,
        "set_display_mode",
        [LightStatus.OFF],
        ValueError,
        id="f3800plus_display_mode_off",
    ),
    pytest.param(
        F3800Plus,
        "set_display_timeout",
        [DisplayTimeout.S300],
        [("4046", "a10121a203022c01")],
        id="f3800plus_display_timeout_5m",
    ),
    pytest.param(
        F3800Plus,
        "set_display_timeout",
        [DisplayTimeout.UNKNOWN],
        ValueError,
        id="f3800plus_display_timeout_unknown",
    ),
    pytest.param(
        F3800Plus,
        "set_device_timeout",
        [DeviceTimeout.NEVER],
        [("4045", "a10121a203020000")],
        id="f3800plus_device_timeout_never",
    ),
    pytest.param(
        F3800Plus,
        "set_device_timeout",
        [DeviceTimeout.M240],
        [("4045", "a10121a20302f000")],
        id="f3800plus_device_timeout_4h",
    ),
    pytest.param(
        F3800Plus,
        "set_device_timeout",
        [DeviceTimeout.UNKNOWN],
        ValueError,
        id="f3800plus_device_timeout_unknown",
    ),
    pytest.param(
        F3800Plus,
        "set_ac_charging_power",
        [800],
        [("4044", "a10121a203022003")],
        id="f3800plus_ac_charging_power_800w",
    ),
    pytest.param(
        F3800Plus,
        "set_ac_charging_power",
        [0],
        [("4044", "a10121a203020000")],
        id="f3800plus_ac_charging_power_0w",
    ),
    pytest.param(
        F3800Plus,
        "set_ac_charging_power",
        [-1],
        ValueError,
        id="f3800plus_ac_charging_power_below_min",
    ),
    pytest.param(
        F3800Plus,
        "set_ac_charging_power",
        [1801],
        ValueError,
        id="f3800plus_ac_charging_power_above_max",
    ),
    pytest.param(
        F3800Plus,
        "set_battery_limits",
        [100, 1],
        [("4048", "a10121a203026401")],
        id="f3800plus_battery_limits_100_1",
    ),
    pytest.param(
        F3800Plus,
        "set_battery_limits",
        [0, 1],
        ValueError,
        id="f3800plus_battery_limits_charging_below_min",
    ),
    pytest.param(
        F3800Plus,
        "set_battery_limits",
        [100, 0],
        ValueError,
        id="f3800plus_battery_limits_discharging_below_min",
    ),
    pytest.param(
        F3800Plus,
        "set_battery_limits",
        [50, 50],
        ValueError,
        id="f3800plus_battery_limits_discharging_not_below_charging",
    ),
    pytest.param(
        F3800Plus,
        "set_ac_timer",
        [3600],
        [("4042", "a10121a20502100e0000")],
        id="f3800plus_ac_timer_1h",
    ),
    pytest.param(
        F3800Plus,
        "set_dc_timer",
        [1800],
        [("4043", "a10121a2050208070000")],
        id="f3800plus_dc_timer_30m",
    ),
    pytest.param(
        F3800Plus,
        "turn_generator_charging_on",
        [],
        [("407a", "a10121a2020101")],
        id="f3800plus_generator_charging_on",
    ),
    pytest.param(
        F3800Plus,
        "turn_generator_charging_off",
        [],
        [("407a", "a10121a2020100")],
        id="f3800plus_generator_charging_off",
    ),
    pytest.param(
        F3800Plus,
        "turn_output_port_memory_on",
        [],
        [("4079", "a10121a2020101")],
        id="f3800plus_output_port_memory_on",
    ),
    pytest.param(
        F3800Plus,
        "turn_output_port_memory_off",
        [],
        [("4079", "a10121a2020100")],
        id="f3800plus_output_port_memory_off",
    ),
    pytest.param(
        F3800Plus,
        "turn_car_charger_power_saving_on",
        [],
        [("4076", "a10121a2020101")],
        id="f3800plus_car_charger_power_saving_on",
    ),
    pytest.param(
        F3800Plus,
        "turn_car_charger_power_saving_off",
        [],
        [("4076", "a10121a2020100")],
        id="f3800plus_car_charger_power_saving_off",
    ),
    pytest.param(
        F3800Plus,
        "turn_smart_ac_output_on",
        [],
        [("4077", "a10121a2020101")],
        id="f3800plus_smart_ac_output_on",
    ),
    pytest.param(
        F3800Plus,
        "turn_smart_ac_output_off",
        [],
        [("4077", "a10121a2020100")],
        id="f3800plus_smart_ac_output_off",
    ),
]
