"""Anker MagGo 3-in-1 Wireless Charger model.

.. moduleauthor:: radzio <469111+radzio@users.noreply.github.com>

"""

import logging

from bleak.backends.device import BLEDevice

from ..const import DEFAULT_METADATA_FLOAT, DEFAULT_METADATA_INT
from ..constructs import ParameterDict, Parameters
from ..prime_device import PrimeDevice
from ..states import (
    ChargingModeMagGo,
    ClockFormat,
    DisplayLanguageMagGo,
    DisplayTimeout,
    PortStatus,
)

_LOGGER = logging.getLogger(__name__)

#: Command sent after connecting to start the telemetry stream. Like the
#: C1000G2, this charger streams nothing until it receives this subscribe
#: command.
CMD_SUBSCRIBE = "4200"

PARAMETERS_SUBSCRIBE = {
    "a1": {
        "value": "21",
    },
}

CMD_DISPLAY_LANGUAGE = "4202"
CMD_DISPLAY_TIMEOUT = "4203"
CMD_DISPLAY_BRIGHTNESS = "4204"
CMD_CHARGING_MODE = "4206"
CMD_CLOCK = "4207"

PARAMETERS_SETTING = {
    "a1": {
        "value": "21",
    }, "a2": {
        "type": 1,
        "value": lambda setting: setting,
    },
}

#: The app sends these two extra parameters when it turns the clock on.
PARAMETERS_CLOCK_ON = {
    "a1": {
        "value": "21",
    }, "a2": {
        "type": 1,
        "value": 1,
    }, "a3": {
        "type": 1,
        "value": 0,
    }, "a4": {
        "type": 4,
        "value": "01000000",
    },
}

PARAMETERS_CLOCK_OFF = {
    "a1": {
        "value": "21",
    }, "a2": {
        "type": 1,
        "value": 0,
    },
}

PARAMETERS_CLOCK_FORMAT = {
    "a1": {
        "value": "21",
    }, "a5": {
        "type": 1,
        "value": lambda clock_format: clock_format.value,
    },
}

#: Message type of the reply to the subscribe command (``4a00``), which carries
#: every setting of the charger.
MSGTYPE_SETTINGS = 0xA00

#: Message types the charger pushes when a setting changes (e.g. ``4302``), and
#: the parameter of the settings reply the pushed ``a2`` replaces.
MSGTYPE_SETTING_PUSHES = {
    0x302: "aa",
    0x303: "af",
    0x304: "ab",
    0x305: "ae",
    0x30B: "ad",
}

#: Display timeouts by the index the charger uses for them.
DISPLAY_TIMEOUTS = {
    0: DisplayTimeout.S30,
    1: DisplayTimeout.S60,
    3: DisplayTimeout.S300,
    4: DisplayTimeout.S1800,
}

#: The charger ignores anything dimmer than this, as does the slider of the app.
DISPLAY_BRIGHTNESS_MIN = 20
DISPLAY_BRIGHTNESS_MAX = 100


class MagGo3in1(PrimeDevice):
    """
    Anker MagGo 3-in-1 Wireless Charger.

    Use this class to connect, monitor and control the 3-in-1 wireless charging station
    (phone MagSafe pad, Apple Watch puck and earbuds pad). This model is also
    known as the A25x7.

    .. note::
       :collapsible: closed

       Reverse-engineered from BLE captures. Like the C1000G2 it uses the same
       encryption and telemetry framing as the other Prime devices, but it
       streams nothing until it receives a subscribe command (``4200``);
       telemetry then arrives on command ``4300``.

       The three wireless pads live in TLV parameters ``a2``/``a3``/``a4``, each
       eight bytes with the ``04 <status> <2b> <2b> <power LE>`` per-port shape
       used by the Prime chargers. Per-pad power was confirmed on hardware (an
       Apple Watch charging at 2.85 W read ``a2[6:8]`` little-endian ``0x011d``
       = 285). The two intermediate fields per pad are present but their scaling
       was not confidently confirmed for the wireless pads, so only power and
       status are exposed. The report carries no dedicated total field (``a5``
       is a constant ``04ffff`` and ``a6``/``fe`` are zeros), so ``power_out``
       is computed as the sum of the three pads.

       The settings are kept apart from the telemetry. The charger sends all of
       them in its reply to the subscribe command (``4a00``) and pushes a single
       one whenever it changes (``4302`` to ``4305`` and ``430b``).
    """

    #: This charger only reports telemetry on command ``4300``.
    _TELEMETRY_COMMANDS: tuple[str, ...] = ("4300",)

    #: Settings of the charger by parameter, empty until it reported them.
    _settings: ParameterDict

    def __init__(self, ble_device: BLEDevice) -> None:
        """Initialise device object. Does not connect automatically."""
        super().__init__(ble_device)
        self._settings = ParameterDict()

    async def _process_session(
        self, msgtype: int, payload: bytes, *, encrypted: bool,
    ) -> None:
        """Store the settings, and leave everything else to the base class.

        :param msgtype: The packet's message type.
        :param payload: The plain-text payload.
        :param encrypted: Whether the packet arrived encrypted.
        """
        if msgtype == MSGTYPE_SETTINGS:
            parameters = Parameters.parse(payload)
        elif msgtype in MSGTYPE_SETTING_PUSHES:
            pushed = Parameters.parse(payload)
            parameters = ParameterDict(self._settings)
            if "a2" in pushed:
                parameters[MSGTYPE_SETTING_PUSHES[msgtype]] = pushed["a2"]
        else:
            await super()._process_session(msgtype, payload, encrypted=encrypted)
            return

        if parameters != self._settings:
            _LOGGER.debug(f"Settings changes: {parameters.diff(self._settings)}")
            self._settings = parameters
            self._run_state_changed_callbacks()

    def _parse_setting(self, key: str, index: int = 1) -> int:
        """Parse a single byte of a setting.

        :param key: Key of the parameter in the settings (e.g aa).
        :param index: Index of the byte, the type byte included.
        :returns: Value of the byte or default int value if not reported.
        """
        if key not in self._settings:
            return DEFAULT_METADATA_INT
        value = self._settings[key].value_legacy
        return value[index] if index < len(value) else DEFAULT_METADATA_INT

    async def _post_connect(self) -> None:
        """Subscribe to telemetry once connected.

        The charger streams no telemetry until it receives this command, so we
        send it after every (re)connection.
        """
        await self._send_command(
            cmd=CMD_SUBSCRIBE,
            parameters=PARAMETERS_SUBSCRIBE,
        )

    @property
    def pad_1(self) -> PortStatus:
        """Wireless pad 1 status.

        :returns: Status of pad 1.
        """
        return PortStatus(self._parse_int("a2", begin=1, end=2))

    @property
    def pad_1_power(self) -> float:
        """Wireless pad 1 power (W).

        :returns: Power delivered by pad 1 or default float value.
        """
        if self._data is None:
            return DEFAULT_METADATA_FLOAT
        return self._parse_int("a2", begin=6, end=8) / 100.0

    @property
    def pad_2(self) -> PortStatus:
        """Wireless pad 2 status.

        :returns: Status of pad 2.
        """
        return PortStatus(self._parse_int("a3", begin=1, end=2))

    @property
    def pad_2_power(self) -> float:
        """Wireless pad 2 power (W).

        :returns: Power delivered by pad 2 or default float value.
        """
        if self._data is None:
            return DEFAULT_METADATA_FLOAT
        return self._parse_int("a3", begin=6, end=8) / 100.0

    @property
    def pad_3(self) -> PortStatus:
        """Wireless pad 3 status.

        :returns: Status of pad 3.
        """
        return PortStatus(self._parse_int("a4", begin=1, end=2))

    @property
    def pad_3_power(self) -> float:
        """Wireless pad 3 power (W).

        :returns: Power delivered by pad 3 or default float value.
        """
        if self._data is None:
            return DEFAULT_METADATA_FLOAT
        return self._parse_int("a4", begin=6, end=8) / 100.0

    @property
    def power_out(self) -> float:
        """Total Power Out (watts).

        The telemetry report has no dedicated total field, so this is computed
        as the sum of the three per-pad power values.

        :returns: Total power out or default float value.
        """
        if self._data is None:
            return DEFAULT_METADATA_FLOAT
        return round(self.pad_1_power + self.pad_2_power + self.pad_3_power, 2)

    @property
    def display_brightness(self) -> int:
        """Brightness of the display (%).

        :returns: Brightness of the display or default int value.
        """
        return self._parse_setting("aa")

    @property
    def display_timeout(self) -> DisplayTimeout:
        """Time after which the display turns off.

        :returns: Timeout of the display.
        """
        return DISPLAY_TIMEOUTS.get(self._parse_setting("ab"), DisplayTimeout.UNKNOWN)

    @property
    def display_language(self) -> DisplayLanguageMagGo:
        """Language of the display.

        :returns: Language of the display.
        """
        return DisplayLanguageMagGo(self._parse_setting("ad"))

    @property
    def clock_display_enabled(self) -> bool | None:
        """Whether the clock is shown on the display.

        :returns: True/False if the clock is on, or None if unknown.
        """
        value = self._parse_setting("ae", index=1)
        return None if value == DEFAULT_METADATA_INT else value == 1

    @property
    def clock_format(self) -> ClockFormat:
        """Format of the clock on the display.

        :returns: Format of the clock.
        """
        return ClockFormat(self._parse_setting("ae", index=7))

    @property
    def charging_mode(self) -> ChargingModeMagGo:
        """Charging mode.

        :returns: Charging mode of the charger.
        """
        return ChargingModeMagGo(self._parse_setting("af"))

    async def set_display_brightness(self, brightness: int) -> None:
        """Set the brightness of the display.

        :param brightness: Brightness in percent, 20 to 100.
        :raises ValueError: If requested brightness is out of range.
        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        if not DISPLAY_BRIGHTNESS_MIN <= brightness <= DISPLAY_BRIGHTNESS_MAX:
            msg = (
                f"Brightness must be {DISPLAY_BRIGHTNESS_MIN} to "
                f"{DISPLAY_BRIGHTNESS_MAX}, got {brightness}"
            )
            raise ValueError(msg)
        await self._send_command(
            cmd=CMD_DISPLAY_BRIGHTNESS,
            parameters=PARAMETERS_SETTING,
            setting=brightness,
        )

    async def set_display_timeout(self, timeout: DisplayTimeout) -> None:  # noqa: ASYNC109
        """Set the time after which the display turns off.

        :param timeout: One of S30, S60, S300 and S1800.
        :raises ValueError: If requested timeout is not supported.
        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        indexes = {supported: index for index, supported in DISPLAY_TIMEOUTS.items()}
        if timeout not in indexes:
            msg = f"Unsupported display timeout '{timeout}'"
            raise ValueError(msg)
        await self._send_command(
            cmd=CMD_DISPLAY_TIMEOUT,
            parameters=PARAMETERS_SETTING,
            setting=indexes[timeout],
        )

    async def set_display_language(self, language: DisplayLanguageMagGo) -> None:
        """Set the language of the display.

        :param language: Language to set display to.
        :raises ValueError: If requested language is invalid.
        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        if language is DisplayLanguageMagGo.UNKNOWN:
            msg = "You cannot set the display language to unknown"
            raise ValueError(msg)
        await self._send_command(
            cmd=CMD_DISPLAY_LANGUAGE,
            parameters=PARAMETERS_SETTING,
            setting=language.value,
        )

    async def turn_clock_display_on(self) -> None:
        """Show the clock on the display.

        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        await self._send_command(cmd=CMD_CLOCK, parameters=PARAMETERS_CLOCK_ON)

    async def turn_clock_display_off(self) -> None:
        """Stop showing the clock on the display.

        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        await self._send_command(cmd=CMD_CLOCK, parameters=PARAMETERS_CLOCK_OFF)

    async def set_clock_format(self, clock_format: ClockFormat) -> None:
        """Set the format of the clock on the display.

        :param clock_format: Format to set the clock to.
        :raises ValueError: If requested format is invalid.
        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        if clock_format is ClockFormat.UNKNOWN:
            msg = "You cannot set the clock format to unknown"
            raise ValueError(msg)
        await self._send_command(
            cmd=CMD_CLOCK,
            parameters=PARAMETERS_CLOCK_FORMAT,
            clock_format=clock_format,
        )

    async def set_charging_mode(self, mode: ChargingModeMagGo) -> None:
        """Set the charging mode.

        :param mode: Mode to set the charger to.
        :raises ValueError: If requested mode is invalid.
        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        if mode is ChargingModeMagGo.UNKNOWN:
            msg = "You cannot set the charging mode to unknown"
            raise ValueError(msg)
        await self._send_command(
            cmd=CMD_CHARGING_MODE,
            parameters=PARAMETERS_SETTING,
            setting=mode.value,
        )
