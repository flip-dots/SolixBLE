"""C200 DC power station model.

.. moduleauthor:: Eric Schoeller

"""

import logging
from datetime import datetime, timedelta

from SolixBLE.constructs import ParameterDict, Parameters

from ..const import (
    DEFAULT_METADATA_BOOL,
    DEFAULT_METADATA_FLOAT,
    DEFAULT_METADATA_INT,
    DEFAULT_METADATA_STRING,
    TELEMETRY_PATTERN_A,
)
from ..device import SolixBLEDevice
from ..states import (
    ChargingStatus,
    DeviceTimeout,
    DisplayBrightness,
    DisplayTimeout,
    PortOverload,
    PortStatus,
    TemperatureUnit,
)

CMD_GET_STATUS = "4040"
CMD_RESPONSE_GET_STATUS = "c840"
CMD_DISPLAY_ON_OFF = "4052"
CMD_DISPLAY_TIMEOUT = "4046"
CMD_DISPLAY_MODE = "404c"
CMD_DEVICE_TIMEOUT = "4045"
CMD_TEMPERATURE_UNIT = "4050"

PARAMETERS_GET_STATUS = {
    "a1": {
        "value": "21",
    },
}

PARAMETERS_ON = {
    "a1": {
        "value": "21",
    }, "a2": {
        "type": 1,
        "value": 1,
    },
}

PARAMETERS_OFF = {
    "a1": {
        "value": "21",
    }, "a2": {
        "type": 1,
        "value": 0,
    },
}

PARAMETERS_DISPLAY_MODE = {
    "a1": {
        "value": "21",
    }, "a2": {
        "type": 1,
        "value": lambda mode: mode.value,
    },
}

PARAMETERS_TEMPERATURE_UNIT = {
    "a1": {
        "value": "21",
    }, "a2": {
        "type": 1,
        "value": lambda unit: unit.value,
    },
}

PARAMETERS_TIMEOUT_TIME = {
    "a1": {
        "value": "21",
    }, "a2": {
        "type": 2,
        "value": lambda time: time.value.to_bytes(
            length=2,
            byteorder="little",
            signed=False,
        ),
    },
}

_LOGGER = logging.getLogger(__name__)


class C200DC(SolixBLEDevice):
    """
    C200 DC Power Station.

    Use this class to connect and monitor a C200 DC power station.
    This model is also known as the A1727.

    The C200 DC has no LED flashlight, no switchable DC output (the XT-60
    port is input-only for solar/car), and no DC 12V auto-on setting.
    Those features are present on the C300 DC but absent here.

    Once connected the device sends a telemetry packet about every four
    seconds by itself, which keeps the properties up to date; it does not
    need to be polled. A status update can also be requested at any time
    with ``get_status_update``.

    """

    @property
    def hours_remaining(self) -> float:
        """Time remaining to full/empty.

        Note that any hours over 24 are overflowed to the
        days remaining. Use time_remaining if you want
        days to be included.

        :returns: Hours remaining or default float value.
        """
        if self._data is None:
            return DEFAULT_METADATA_FLOAT

        return round(divmod(self.time_remaining, 24)[1], 1)

    @property
    def days_remaining(self) -> int:
        """Time remaining to full/empty.

        Note that any partial days are overflowed into
        the hours remaining. Use time_remaining if you want
        hours to be included.

        :returns: Days remaining or default int value.
        """
        if self._data is None:
            return DEFAULT_METADATA_INT

        return round(divmod(self.time_remaining, 24)[0])

    @property
    def time_remaining(self) -> float:
        """Time remaining to full/empty in hours.

        :returns: Hours remaining or default float value.
        """
        return (
            self._parse_int("a3", begin=1) / 10.0
            if self._data is not None
            else DEFAULT_METADATA_FLOAT
        )

    @property
    def timestamp_remaining(self) -> datetime | None:
        """Timestamp of when device will be full/empty.

        :returns: Timestamp of when will be full/empty or None.
        """
        if self._data is None:
            return None
        return datetime.now() + timedelta(hours=self.time_remaining)

    @property
    def usb_c1_power(self) -> int:
        """USB C1 Power.

        :returns: USB port C1 power or default int value.
        """
        return self._parse_int("a4", begin=1)

    @property
    def usb_c2_power(self) -> int:
        """USB C2 Power.

        :returns: USB port C2 power or default int value.
        """
        return self._parse_int("a5", begin=1)

    @property
    def usb_c3_power(self) -> int:
        """USB C3 Power.

        :returns: USB port C3 power or default int value.
        """
        return self._parse_int("a6", begin=1)

    @property
    def usb_a1_power(self) -> int:
        """USB A1 Power.

        :returns: USB port A1 power or default int value.
        """
        return self._parse_int("a8", begin=1)

    @property
    def usb_a2_power(self) -> int:
        """USB A2 Power.

        :returns: USB port A2 power or default int value.
        """
        return self._parse_int("a9", begin=1)

    @property
    def solar_power_in(self) -> int:
        """Solar Power In.

        :returns: Total solar power in or default int value.
        """
        return self._parse_int("ab", begin=1)

    @property
    def power_in(self) -> int:
        """Total Power In.

        :returns: Total power in or default int value.
        """
        return self._parse_int("ac", begin=1)

    @property
    def power_out(self) -> int:
        """Total Power Out.

        :returns: Total power out or default int value.
        """
        return self._parse_int("ad", begin=1)

    @property
    def battery_capacity(self) -> int:
        """Current battery capacity in mAh.

        :returns: Current battery capacity or default int value.
        """
        return self._parse_int("af", begin=1)

    @property
    def software_version(self) -> str:
        """Main software version.

        :returns: Firmware version or default str value.
        """
        if self._data is None:
            return DEFAULT_METADATA_STRING

        return ".".join([digit for digit in str(self._parse_int("b0", begin=1))])

    @property
    def temperature(self) -> int:
        """Temperature of the unit (C).

        :returns: Temperature of the unit in degrees C.
        """
        return self._parse_int("b5", begin=1, signed=True)

    @property
    def charging_status(self) -> ChargingStatus:
        """Charging status of the device.

        :returns: Status of charging.
        """
        return ChargingStatus(self._parse_int("b6", begin=1))

    @property
    def battery_percentage(self) -> int:
        """Battery Percentage.

        :returns: Percentage charge of battery or default int value.
        """
        return self._parse_int("b7", begin=1)

    @property
    def battery_health(self) -> int:
        """Battery health.

        :returns: Percentage battery health or default int value.
        """
        return self._parse_int("b8", begin=1)

    @property
    def usb_port_c1(self) -> PortStatus:
        """USB C1 Port Status.

        :returns: Status of the USB C1 port.
        """
        return PortStatus(self._parse_int("b9", begin=1))

    @property
    def usb_port_c2(self) -> PortStatus:
        """USB C2 Port Status.

        :returns: Status of the USB C2 port.
        """
        return PortStatus(self._parse_int("ba", begin=1))

    @property
    def usb_port_c3(self) -> PortStatus:
        """USB C3 Port Status.

        :returns: Status of the USB C3 port.
        """
        return PortStatus(self._parse_int("bb", begin=1))

    @property
    def usb_port_a1(self) -> PortStatus:
        """USB A1 Port Status.

        :returns: Status of the USB A1 port.
        """
        return PortStatus(self._parse_int("bd", begin=1))

    @property
    def usb_port_a2(self) -> PortStatus:
        """USB A2 Port Status.

        :returns: Status of the USB A2 port.
        """
        return PortStatus(self._parse_int("be", begin=1))

    @property
    def solar_port(self) -> PortStatus:
        """Solar Port Status.

        :returns: Status of the solar port.
        """
        return PortStatus.from_input_only(self._parse_int("cd", begin=1))

    @property
    def device_overload(self) -> PortOverload:
        """Device overload status.

        :returns: Device overload status or default int value.
        """
        return PortOverload(self._parse_int("c1", begin=1))

    @property
    def serial_number(self) -> str:
        """Serial number.

        :returns: The serial number of the device.
        """
        return self._parse_string("c3", begin=1)

    @property
    def device_timeout(self) -> int:
        """Configured device timeout in minutes.

        :returns: Configured device timeout or default int value.
        """
        return self._parse_int("c4", begin=1)

    @property
    def display_timeout(self) -> int:
        """Configured display timeout in seconds.

        :returns: Configured display timeout or default int value.
        """
        return self._parse_int("c5", begin=1)

    @property
    def display_mode(self) -> DisplayBrightness:
        """Configured display backlight brightness.

        :returns: Configured display brightness (LOW, MEDIUM or HIGH).
        """
        return DisplayBrightness(self._parse_int("c7", begin=1))

    @property
    def temperature_unit(self) -> TemperatureUnit:
        """Configured temperature unit (returned temperature is always in degrees C).

        :returns: Configured temperature unit or default int value.
        """
        return TemperatureUnit(self._parse_int("c9", begin=1))

    @property
    def is_display_on(self) -> bool:
        """Display on status.

        :returns: Status of the display.
        """
        return (
            bool(self._parse_int("ca", begin=1))
            if self._data is not None
            else DEFAULT_METADATA_BOOL
        )

    async def get_status_update(self) -> ParameterDict:
        """Request and retrieve a status update from the device.

        :raises ConnectionError: If not connected to device.
        :raises TimeoutError: If no response from device.
        :raises BleakError: If command transmission fails.
        :returns: Dictionary containing telemetry parameters.
        """
        await self._send_command(cmd=CMD_GET_STATUS, parameters=PARAMETERS_GET_STATUS)
        payload = await self._listen_for_packet(
            bytes.fromhex(TELEMETRY_PATTERN_A), bytes.fromhex(CMD_RESPONSE_GET_STATUS),
        )
        if not payload:
            raise TimeoutError("Timed out waiting for payload!")

        parameters = Parameters.parse(payload)
        _LOGGER.debug(f"Parameters: {parameters}")
        return parameters

    async def turn_display_on(self) -> None:
        """Turn the display on.

        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        await self._send_command(cmd=CMD_DISPLAY_ON_OFF, parameters=PARAMETERS_ON)

    async def turn_display_off(self) -> None:
        """Turn the display off.

        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        await self._send_command(cmd=CMD_DISPLAY_ON_OFF, parameters=PARAMETERS_OFF)

    async def set_display_timeout(self, timeout: DisplayTimeout) -> None:
        """Set the display timeout.

        :param timeout: Timeout to set display to (20s, 30s, 60s, 5m, 30m).
        :raises ValueError: If requested timeout is invalid.
        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        if timeout is DisplayTimeout.UNKNOWN:
            raise ValueError("You cannot set the display timeout to unknown")
        await self._send_command(
            cmd=CMD_DISPLAY_TIMEOUT,
            parameters=PARAMETERS_TIMEOUT_TIME,
            time=timeout,
        )

    async def set_display_mode(self, mode: DisplayBrightness) -> None:
        """Set the display backlight brightness.

        :param mode: Brightness to set display to (LOW/MEDIUM/HIGH). These
            are the three levels the Anker app offers for this model.
        :raises ValueError: If requested mode is not LOW, MEDIUM or HIGH.
        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        if not isinstance(mode, DisplayBrightness) or mode is DisplayBrightness.UNKNOWN:
            raise ValueError(
                "The display brightness can only be set to LOW, MEDIUM or HIGH"
            )
        await self._send_command(
            cmd=CMD_DISPLAY_MODE,
            parameters=PARAMETERS_DISPLAY_MODE,
            mode=mode,
        )

    async def set_device_timeout(self, timeout: DeviceTimeout) -> None:
        """Set how long the idle device waits before switching itself off.

        :param timeout: Timeout to set (30m, 1h, 2h, 4h, 6h, 12h, 24h or never).
        :raises ValueError: If requested timeout is invalid.
        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        if not isinstance(timeout, DeviceTimeout) or timeout is DeviceTimeout.UNKNOWN:
            raise ValueError("You cannot set the device timeout to unknown")
        await self._send_command(
            cmd=CMD_DEVICE_TIMEOUT,
            parameters=PARAMETERS_TIMEOUT_TIME,
            time=timeout,
        )

    async def set_temperature_unit(self, unit: TemperatureUnit) -> None:
        """Set the unit the device and app display temperature in.

        The temperature property is in degrees C whichever unit is set.

        :param unit: Unit to display (CELSIUS or FAHRENHEIT).
        :raises ValueError: If requested unit is invalid.
        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        if not isinstance(unit, TemperatureUnit) or unit is TemperatureUnit.UNKNOWN:
            raise ValueError("You cannot set the temperature unit to unknown")
        await self._send_command(
            cmd=CMD_TEMPERATURE_UNIT,
            parameters=PARAMETERS_TEMPERATURE_UNIT,
            unit=unit,
        )
