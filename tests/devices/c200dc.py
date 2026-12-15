"""C200 DC power station device tests.

.. moduleauthor:: Eric Schoeller

"""
import pytest
from construct import Container

from SolixBLE.devices.c200dc import C200DC
from SolixBLE.states import (
    DeviceTimeout,
    DisplayBrightness,
    DisplayTimeout,
    LightStatus,
    TemperatureUnit,
)
from tests.const import NEGOTIATION_RESPONSES_SOLIX

########################
# Test device commands #
########################

C200DC_TEST_COMMANDS = [
    pytest.param(
        C200DC,
        "turn_display_on",
        [],
        [("4052", "a10121a2020101")],
        id="c200dc_display_on",
    ),
    pytest.param(
        C200DC,
        "turn_display_off",
        [],
        [("4052", "a10121a2020100")],
        id="c200dc_display_off",
    ),
    pytest.param(
        C200DC,
        "set_display_timeout",
        [DisplayTimeout.S20],
        [("4046", "a10121a203021400")],
        id="c200dc_display_timeout_20s",
    ),
    pytest.param(
        C200DC,
        "set_display_timeout",
        [DisplayTimeout.S1800],
        [("4046", "a10121a203020807")],
        id="c200dc_display_timeout_30m",
    ),
    pytest.param(
        C200DC,
        "set_device_timeout",
        [DeviceTimeout.M30],
        [("4045", "a10121a203021e00")],
        id="c200dc_device_timeout_30m",
    ),
    pytest.param(
        C200DC,
        "set_device_timeout",
        [DeviceTimeout.M60],
        [("4045", "a10121a203023c00")],
        id="c200dc_device_timeout_1h",
    ),
    pytest.param(
        C200DC,
        "set_device_timeout",
        [DeviceTimeout.M1440],
        [("4045", "a10121a20302a005")],
        id="c200dc_device_timeout_24h",
    ),
    pytest.param(
        C200DC,
        "set_device_timeout",
        [DeviceTimeout.NEVER],
        [("4045", "a10121a203020000")],
        id="c200dc_device_timeout_never",
    ),
    pytest.param(
        C200DC,
        "set_device_timeout",
        [DeviceTimeout.UNKNOWN],
        ValueError,
        id="c200dc_device_timeout_unknown",
    ),
    pytest.param(
        C200DC,
        "set_device_timeout",
        [DisplayTimeout.S30],
        ValueError,
        id="c200dc_device_timeout_rejects_a_display_timeout",
    ),
    pytest.param(
        C200DC,
        "set_temperature_unit",
        [TemperatureUnit.CELSIUS],
        [("4050", "a10121a2020100")],
        id="c200dc_temperature_celsius",
    ),
    pytest.param(
        C200DC,
        "set_temperature_unit",
        [TemperatureUnit.FAHRENHEIT],
        [("4050", "a10121a2020101")],
        id="c200dc_temperature_fahrenheit",
    ),
    pytest.param(
        C200DC,
        "set_temperature_unit",
        [TemperatureUnit.UNKNOWN],
        ValueError,
        id="c200dc_temperature_unknown",
    ),
    pytest.param(
        C200DC,
        "set_display_mode",
        [DisplayBrightness.LOW],
        [("404c", "a10121a2020101")],
        id="c200dc_display_low",
    ),
    pytest.param(
        C200DC,
        "set_display_mode",
        [DisplayBrightness.MEDIUM],
        [("404c", "a10121a2020102")],
        id="c200dc_display_med",
    ),
    pytest.param(
        C200DC,
        "set_display_mode",
        [DisplayBrightness.HIGH],
        [("404c", "a10121a2020103")],
        id="c200dc_display_high",
    ),
    pytest.param(
        C200DC,
        "set_display_mode",
        [LightStatus.SOS],
        ValueError,
        id="c200dc_display_rejects_a_light_status",
    ),
    pytest.param(
        C200DC,
        "set_display_mode",
        [DisplayBrightness.UNKNOWN],
        ValueError,
        id="c200dc_display_unknown",
    ),
]


####################################
# Test device commands & responses #
####################################

# The reply below is a status update as the A1727 sends it: the recorded
# telemetry packet from test_devices.py behind the leading zero byte that
# replies carry, with the serial number replaced.

C200DC_TEST_COMMANDS_RESPONSES = [
    pytest.param(
        C200DC,
        "get_status_update",
        [],
        [("4040", "a10121")],
        [("03010f", "c840", "00a10131a2050300000000a303027909a403020000a503020000a603020000a703020000a803020000a903020000aa03020000ab03020000ac03020000ad03020000ae03020000af0302d638b003027900b103026500b20302e200b303027900b403027900b5020117b6020100b7020164b8020164b9020100ba020100bb020100bc020100bd020100be020100bf020100c0020100c1020100c2020100c3110041313732373030303030303030305858c403021e00c503020807c603020000c7020102c8020100c9020101ca020101cb03020000cc020100cd020100f815040000000000000000000000000000000000000000")],  # noqa: E501
        {'a1': Container(key=b'\xa1', length=1, type=None, value=b'1'), 'a2': Container(key=b'\xa2', length=5, type=3, value=b'\x00\x00\x00\x00'), 'a3': Container(key=b'\xa3', length=3, type=2, value=b'y\t'), 'a4': Container(key=b'\xa4', length=3, type=2, value=b'\x00\x00'), 'a5': Container(key=b'\xa5', length=3, type=2, value=b'\x00\x00'), 'a6': Container(key=b'\xa6', length=3, type=2, value=b'\x00\x00'), 'a7': Container(key=b'\xa7', length=3, type=2, value=b'\x00\x00'), 'a8': Container(key=b'\xa8', length=3, type=2, value=b'\x00\x00'), 'a9': Container(key=b'\xa9', length=3, type=2, value=b'\x00\x00'), 'aa': Container(key=b'\xaa', length=3, type=2, value=b'\x00\x00'), 'ab': Container(key=b'\xab', length=3, type=2, value=b'\x00\x00'), 'ac': Container(key=b'\xac', length=3, type=2, value=b'\x00\x00'), 'ad': Container(key=b'\xad', length=3, type=2, value=b'\x00\x00'), 'ae': Container(key=b'\xae', length=3, type=2, value=b'\x00\x00'), 'af': Container(key=b'\xaf', length=3, type=2, value=b'\xd68'), 'b0': Container(key=b'\xb0', length=3, type=2, value=b'y\x00'), 'b1': Container(key=b'\xb1', length=3, type=2, value=b'e\x00'), 'b2': Container(key=b'\xb2', length=3, type=2, value=b'\xe2\x00'), 'b3': Container(key=b'\xb3', length=3, type=2, value=b'y\x00'), 'b4': Container(key=b'\xb4', length=3, type=2, value=b'y\x00'), 'b5': Container(key=b'\xb5', length=2, type=1, value=b'\x17'), 'b6': Container(key=b'\xb6', length=2, type=1, value=b'\x00'), 'b7': Container(key=b'\xb7', length=2, type=1, value=b'd'), 'b8': Container(key=b'\xb8', length=2, type=1, value=b'd'), 'b9': Container(key=b'\xb9', length=2, type=1, value=b'\x00'), 'ba': Container(key=b'\xba', length=2, type=1, value=b'\x00'), 'bb': Container(key=b'\xbb', length=2, type=1, value=b'\x00'), 'bc': Container(key=b'\xbc', length=2, type=1, value=b'\x00'), 'bd': Container(key=b'\xbd', length=2, type=1, value=b'\x00'), 'be': Container(key=b'\xbe', length=2, type=1, value=b'\x00'), 'bf': Container(key=b'\xbf', length=2, type=1, value=b'\x00'), 'c0': Container(key=b'\xc0', length=2, type=1, value=b'\x00'), 'c1': Container(key=b'\xc1', length=2, type=1, value=b'\x00'), 'c2': Container(key=b'\xc2', length=2, type=1, value=b'\x00'), 'c3': Container(key=b'\xc3', length=17, type=0, value=b'A1727000000000XX'), 'c4': Container(key=b'\xc4', length=3, type=2, value=b'\x1e\x00'), 'c5': Container(key=b'\xc5', length=3, type=2, value=b'\x08\x07'), 'c6': Container(key=b'\xc6', length=3, type=2, value=b'\x00\x00'), 'c7': Container(key=b'\xc7', length=2, type=1, value=b'\x02'), 'c8': Container(key=b'\xc8', length=2, type=1, value=b'\x00'), 'c9': Container(key=b'\xc9', length=2, type=1, value=b'\x01'), 'ca': Container(key=b'\xca', length=2, type=1, value=b'\x01'), 'cb': Container(key=b'\xcb', length=3, type=2, value=b'\x00\x00'), 'cc': Container(key=b'\xcc', length=2, type=1, value=b'\x00'), 'cd': Container(key=b'\xcd', length=2, type=1, value=b'\x00'), 'f8': Container(key=b'\xf8', length=21, type=4, value=b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00')},  # noqa: E501
        id="c200dc_status_update",
    ),
    pytest.param(
        C200DC,
        "get_status_update",
        [],
        [("4040", "a10121")],
        [("03010f", "c840", None)],
        TimeoutError,
        id="c200dc_status_update_error",
    ),
]


############################
# Test device commands E2E #
############################

C200DC_TEST_COMMANDS_E2E = [
    pytest.param(
        C200DC,
        NEGOTIATION_RESPONSES_SOLIX,
        "turn_display_on",
        [],
        "ff091a0003000f4052cf1b676bb8c648a6f066b90d0c20250293",
        id="c200dc_display_on",
    ),
    pytest.param(
        C200DC,
        NEGOTIATION_RESPONSES_SOLIX,
        "turn_display_off",
        [],
        "ff091a0003000f4052a665f0bcc4f9a3a154d50bb71d7c300e20",
        id="c200dc_display_off",
    ),
    pytest.param(
        C200DC,
        NEGOTIATION_RESPONSES_SOLIX,
        "set_display_timeout",
        [DisplayTimeout.S20],
        "ff091a0003000f4046def18b6e3fa7434937ef01fecb95dfd3cb",
        id="c200dc_display_timeout_20s",
    ),
    pytest.param(
        C200DC,
        NEGOTIATION_RESPONSES_SOLIX,
        "set_display_timeout",
        [DisplayTimeout.S1800],
        "ff091a0003000f404665b9a755e0b46d3947a6937b5f7be4d2d3",
        id="c200dc_display_timeout_30m",
    ),
    pytest.param(
        C200DC,
        NEGOTIATION_RESPONSES_SOLIX,
        "set_display_mode",
        [DisplayBrightness.LOW],
        "ff091a0003000f404ccf1b676bb8c648a6f066b90d0c2025028d",
        id="c200dc_display_low",
    ),
    pytest.param(
        C200DC,
        NEGOTIATION_RESPONSES_SOLIX,
        "set_display_mode",
        [DisplayBrightness.MEDIUM],
        "ff091a0003000f404c78e6e204ae7a3858b1aac611fd4bdec145",
        id="c200dc_display_med",
    ),
    pytest.param(
        C200DC,
        NEGOTIATION_RESPONSES_SOLIX,
        "set_display_mode",
        [DisplayBrightness.HIGH],
        "ff091a0003000f404c3fa145b4757507f18b3503e0cc3bcae3f6",
        id="c200dc_display_high",
    ),
]
