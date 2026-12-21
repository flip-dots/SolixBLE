"""Tests for the settings of the MagGo 3-in-1 wireless charger.

The payloads are real ones: the settings reply (``4a00``) of a charger set up
with the Anker app, and the pushes it sent as settings were changed.

"""

from unittest import mock

import pytest

from SolixBLE import (
    ChargingModeMagGo,
    ClockFormat,
    DisplayLanguageMagGo,
    DisplayTimeout,
    MagGo3in1,
    PortStatus,
)
from SolixBLE.constructs import Parameters
from tests.const import MOCK_BLE_DEVICE

SETTINGS_REPLY = 0xA00
TELEMETRY = 0x300

#: Clock on in 24 hour format, everything else as from the factory.
SETTINGS = (
    "00a10131a203022505a303020000a4020100a5020100a60304ffffaa020164ab020100"
    "ad020100ae0d0401000100000001000000077faf020100b0160400010a13101303ff00"
    "0000000000ff000000000000b4080400000000000000b5080400000000000000b60804"
    "00f40100000000b7020100b80504fffffffffe050300000000"
)
TELEMETRY_PAYLOAD = (
    "a10131a20804013a0232001d01a3080400000000000000a4080400f40100000000a503"
    "04ffffa6050400000000fe050300000000"
)


async def receive(device: MagGo3in1, msgtype: int, payload: str) -> None:
    """Hand the device a decrypted session message."""
    await device._process_session(  # noqa: SLF001
        msgtype, bytes.fromhex(payload), encrypted=True,
    )


def test_settings_unknown_before_report() -> None:
    """Nothing is known about the settings until the charger reports them."""
    device = MagGo3in1(MOCK_BLE_DEVICE)

    assert device.display_brightness == -1
    assert device.display_timeout is DisplayTimeout.UNKNOWN
    assert device.display_language is DisplayLanguageMagGo.UNKNOWN
    assert device.clock_display_enabled is None
    assert device.clock_format is ClockFormat.UNKNOWN
    assert device.charging_mode is ChargingModeMagGo.UNKNOWN


@pytest.mark.asyncio
async def test_settings_reply() -> None:
    """The reply to the subscribe command carries every setting."""
    device = MagGo3in1(MOCK_BLE_DEVICE)
    callback = mock.Mock()
    device.add_callback(callback)

    await receive(device, SETTINGS_REPLY, SETTINGS)

    assert device.display_brightness == 100  # noqa: PLR2004
    assert device.display_timeout is DisplayTimeout.S30
    assert device.display_language is DisplayLanguageMagGo.ENGLISH
    assert device.clock_display_enabled is True
    assert device.clock_format is ClockFormat.HOUR_24
    assert device.charging_mode is ChargingModeMagGo.DAILY
    callback.assert_called_once()

    # An unchanged report is not a state change
    await receive(device, SETTINGS_REPLY, SETTINGS)
    callback.assert_called_once()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("msgtype", "payload", "attribute", "expected"),
    [
        pytest.param(
            0x302, "a10131a202013cfe050300000000", "display_brightness", 60,
            id="brightness",
        ),
        pytest.param(
            0x303, "a10131a2020101fe050300000000",
            "charging_mode", ChargingModeMagGo.ICE,
            id="charging_mode",
        ),
        pytest.param(
            0x304, "a10131a2020101fe050300000000",
            "display_timeout", DisplayTimeout.S60,
            id="timeout",
        ),
        pytest.param(
            0x305, "a10131a20d0400000100000001000000077ffe050300000000",
            "clock_display_enabled", False,
            id="clock_off",
        ),
        pytest.param(
            0x305, "a10131a20d0401000100000000000000077ffe050300000000",
            "clock_format", ClockFormat.HOUR_12,
            id="clock_format",
        ),
        pytest.param(
            0x30B, "a10131a2020101fe050300000000",
            "display_language", DisplayLanguageMagGo.GERMAN,
            id="language",
        ),
    ],
)
async def test_setting_push(
    msgtype: int, payload: str, attribute: str, expected: object,
) -> None:
    """A push updates the setting it is about and leaves the others alone."""
    device = MagGo3in1(MOCK_BLE_DEVICE)
    await receive(device, SETTINGS_REPLY, SETTINGS)
    before = dict(device._settings)  # noqa: SLF001
    callback = mock.Mock()
    device.add_callback(callback)

    await receive(device, msgtype, payload)

    assert getattr(device, attribute) == expected
    callback.assert_called_once()
    changed = {k for k, v in device._settings.items() if before[k] != v}  # noqa: SLF001
    assert len(changed) == 1


@pytest.mark.asyncio
async def test_settings_apart_from_telemetry() -> None:
    """Settings and telemetry do not overwrite each other."""
    device = MagGo3in1(MOCK_BLE_DEVICE)

    await receive(device, TELEMETRY, TELEMETRY_PAYLOAD)
    await receive(device, SETTINGS_REPLY, SETTINGS)

    assert device._data == Parameters.parse(bytes.fromhex(TELEMETRY_PAYLOAD))  # noqa: SLF001
    assert device.pad_1 is PortStatus.OUTPUT
    assert device.pad_1_power == 2.85  # noqa: PLR2004

    await receive(device, TELEMETRY, TELEMETRY_PAYLOAD)
    assert device.display_brightness == 100  # noqa: PLR2004
