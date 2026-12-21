"""MagGo 3-in-1 wireless charger device tests.

.. moduleauthor:: kb1ibt

"""

import pytest

from SolixBLE.devices.maggo_3in1 import MagGo3in1
from SolixBLE.states import (
    ChargingModeMagGo,
    ClockFormat,
    DisplayLanguageMagGo,
    DisplayTimeout,
)

########################
# Test device commands #
########################

# These tests are for sending commands to the device and making sure the
# correct calls are made to the command sending functions and errors are
# raised where appropriate. See test_send_command() in test_commands.py.

MAGGO_3IN1_TEST_COMMANDS = [
    pytest.param(
        MagGo3in1,
        "_post_connect",
        [],
        [("4200", "a10121")],
        id="maggo_3in1_subscribe",
    ),
    pytest.param(
        MagGo3in1,
        "set_display_brightness",
        [60],
        [("4204", "a10121a202013c")],
        id="maggo_3in1_brightness_60",
    ),
    pytest.param(
        MagGo3in1,
        "set_display_brightness",
        [20],
        [("4204", "a10121a2020114")],
        id="maggo_3in1_brightness_20",
    ),
    pytest.param(
        MagGo3in1,
        "set_display_brightness",
        [100],
        [("4204", "a10121a2020164")],
        id="maggo_3in1_brightness_100",
    ),
    pytest.param(
        MagGo3in1,
        "set_display_brightness",
        [19],
        ValueError,
        id="maggo_3in1_brightness_below_min",
    ),
    pytest.param(
        MagGo3in1,
        "set_display_brightness",
        [101],
        ValueError,
        id="maggo_3in1_brightness_above_max",
    ),
    pytest.param(
        MagGo3in1,
        "set_display_timeout",
        [DisplayTimeout.S30],
        [("4203", "a10121a2020100")],
        id="maggo_3in1_timeout_30s",
    ),
    pytest.param(
        MagGo3in1,
        "set_display_timeout",
        [DisplayTimeout.S60],
        [("4203", "a10121a2020101")],
        id="maggo_3in1_timeout_1m",
    ),
    pytest.param(
        MagGo3in1,
        "set_display_timeout",
        [DisplayTimeout.S300],
        [("4203", "a10121a2020103")],
        id="maggo_3in1_timeout_5m",
    ),
    pytest.param(
        MagGo3in1,
        "set_display_timeout",
        [DisplayTimeout.S1800],
        [("4203", "a10121a2020104")],
        id="maggo_3in1_timeout_30m",
    ),
    pytest.param(
        MagGo3in1,
        "set_display_timeout",
        [DisplayTimeout.S20],
        ValueError,
        id="maggo_3in1_timeout_unsupported",
    ),
    pytest.param(
        MagGo3in1,
        "set_display_timeout",
        [DisplayTimeout.UNKNOWN],
        ValueError,
        id="maggo_3in1_timeout_unknown",
    ),
    pytest.param(
        MagGo3in1,
        "set_display_language",
        [DisplayLanguageMagGo.ENGLISH],
        [("4202", "a10121a2020100")],
        id="maggo_3in1_language_english",
    ),
    pytest.param(
        MagGo3in1,
        "set_display_language",
        [DisplayLanguageMagGo.GERMAN],
        [("4202", "a10121a2020101")],
        id="maggo_3in1_language_german",
    ),
    pytest.param(
        MagGo3in1,
        "set_display_language",
        [DisplayLanguageMagGo.JAPANESE],
        [("4202", "a10121a2020103")],
        id="maggo_3in1_language_japanese",
    ),
    pytest.param(
        MagGo3in1,
        "set_display_language",
        [DisplayLanguageMagGo.UNKNOWN],
        ValueError,
        id="maggo_3in1_language_unknown",
    ),
    pytest.param(
        MagGo3in1,
        "turn_clock_display_on",
        [],
        [("4207", "a10121a2020101a3020100a4050401000000")],
        id="maggo_3in1_clock_on",
    ),
    pytest.param(
        MagGo3in1,
        "turn_clock_display_off",
        [],
        [("4207", "a10121a2020100")],
        id="maggo_3in1_clock_off",
    ),
    pytest.param(
        MagGo3in1,
        "set_clock_format",
        [ClockFormat.HOUR_12],
        [("4207", "a10121a5020100")],
        id="maggo_3in1_clock_12h",
    ),
    pytest.param(
        MagGo3in1,
        "set_clock_format",
        [ClockFormat.HOUR_24],
        [("4207", "a10121a5020101")],
        id="maggo_3in1_clock_24h",
    ),
    pytest.param(
        MagGo3in1,
        "set_clock_format",
        [ClockFormat.UNKNOWN],
        ValueError,
        id="maggo_3in1_clock_format_unknown",
    ),
    pytest.param(
        MagGo3in1,
        "set_charging_mode",
        [ChargingModeMagGo.DAILY],
        [("4206", "a10121a2020100")],
        id="maggo_3in1_mode_daily",
    ),
    pytest.param(
        MagGo3in1,
        "set_charging_mode",
        [ChargingModeMagGo.ICE],
        [("4206", "a10121a2020101")],
        id="maggo_3in1_mode_ice",
    ),
    pytest.param(
        MagGo3in1,
        "set_charging_mode",
        [ChargingModeMagGo.SLEEP],
        [("4206", "a10121a2020102")],
        id="maggo_3in1_mode_sleep",
    ),
    pytest.param(
        MagGo3in1,
        "set_charging_mode",
        [ChargingModeMagGo.UNKNOWN],
        ValueError,
        id="maggo_3in1_mode_unknown",
    ),
]
