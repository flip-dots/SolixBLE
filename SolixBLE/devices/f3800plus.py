"""F3800 Plus power station model.

.. moduleauthor:: jmt

"""

import logging
from datetime import datetime, timedelta

from construct import (  # type: ignore[import-untyped]  # construct ships no type stubs
    Container,
    GreedyBytes,
    Int8ul,
    Int16ul,
    Struct,
)

from SolixBLE.constructs import Channel, ParameterDict, Parameters

from ..const import (
    DEFAULT_METADATA_FLOAT,
    DEFAULT_METADATA_INT,
    DEFAULT_METADATA_STRING,
)
from ..device import SolixBLEDevice
from ..states import (
    ChargingStatusF3800,
    DeviceTimeout,
    DisplayTimeout,
    GeneratorInputStatus,
    LightStatus,
    PortStatus,
)

#: Toggles the AC output. Shared with the F3800, F2600, C300, C800 and C1000.
CMD_AC_OUTPUT = 0x04A

#: Toggles the DC output. Shared with the F3800, F2600, C300, C800 and C1000.
CMD_DC_OUTPUT = 0x04B

#: Requests a full status update, including configuration parameters that are
#: not present in the streamed telemetry.
CMD_STATUS_REQUEST = 0x040

#: Message type the device replies to a status request with, response bit
#: included.
CMD_STATUS_RESPONSE = 0x840

#: Sets the AC output auto-off timer. Shared with the F2600.
CMD_AC_TIMER = 0x042

#: Sets the car charger auto-off timer. Shared with the F2600.
CMD_DC_TIMER = 0x043

#: Sets the AC recharging power limit. Shared with the F2600.
CMD_AC_CHARGING_POWER = 0x044

#: Sets the device auto power off timeout. Not seen on other models.
CMD_DEVICE_TIMEOUT = 0x045

#: Sets the display blanking timeout. Shared with the C300, C800, C1000 and
#: F2600.
CMD_DISPLAY_TIMEOUT = 0x046

#: Sets both battery charge limits in a single write. Not seen on other models.
CMD_BATTERY_LIMITS = 0x048

#: Sets the display brightness. Shared with the C300, C800, C1000 and F2600.
CMD_DISPLAY_MODE = 0x04C

#: Toggles the light. Shared with the C300, C800, C1000 and F2600, where it
#: also selects a brightness. The F3800 Plus light has no levels.
CMD_LIGHT_MODE = 0x04F

#: Turns the display on or off. Shared with the C300, C800, C1000 and F2600.
CMD_DISPLAY_ON_OFF = 0x052

#: Toggles car charger output power saving mode. Not seen on other models.
#: Distinct from the F2600's CMD_POWER_SAVING_MODE (0x04e).
CMD_CAR_CHARGER_POWER_SAVING = 0x076

#: Toggles smart AC output mode. Not seen on other models.
CMD_SMART_AC_OUTPUT = 0x077

#: Rewrites the whole generator wattage record. Deliberately not implemented:
#: only the first field of its 23 byte argument has been identified, and a
#: wrong write lands on the live 240V charging circuit.
CMD_GENERATOR_WATTAGES = 0x078

#: Toggles the output port memory switch. Not seen on other models.
CMD_OUTPUT_PORT_MEMORY = 0x079

#: Toggles generator charging. Not seen on other models.
CMD_GENERATOR_CHARGING = 0x07A

PARAMETERS_STATUS_REQUEST = {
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

PARAMETERS_LIGHT_MODE = {
    "a1": {
        "value": "21",
    }, "a2": {
        "type": 1,
        "value": lambda mode: mode.value,
    },
}

#: Takes a two byte little endian enum value (display/device timeout).
PARAMETERS_TIMEOUT_TIME = {
    "a1": {
        "value": "21",
    }, "a2": {
        "type": 2,
        "value": lambda timeout: timeout.value.to_bytes(
            length=2,
            byteorder="little",
            signed=False,
        ),
    },
}

#: Takes a two byte little endian watt value (AC recharging power limit).
PARAMETERS_AC_CHARGING_POWER = {
    "a1": {
        "value": "21",
    }, "a2": {
        "type": 2,
        "value": lambda watts: watts.to_bytes(
            length=2,
            byteorder="little",
            signed=False,
        ),
    },
}

#: Takes the charging and discharging limits as two raw percentage bytes.
PARAMETERS_BATTERY_LIMITS = {
    "a1": {
        "value": "21",
    }, "a2": {
        "type": 2,
        "value": lambda charging, discharging: bytes([charging, discharging]),
    },
}

#: Takes a four byte little endian second count (AC/DC auto-off timers).
PARAMETERS_TIMER = {
    "a1": {
        "value": "21",
    }, "a2": {
        "type": 2,
        "value": lambda seconds: seconds.to_bytes(
            length=4,
            byteorder="little",
            signed=False,
        ),
    },
}

#: The battery charging and discharging limits packed into parameter d1, by
#: the construct.Struct pattern SolixBLE.protocols.base.CAPABILITY_FIELDS uses
#: for a negotiation reply's packed tags.
D1_FIELDS = Struct(
    "_type" / Int8ul,
    "charging_limit" / Int8ul,
    "discharging_limit" / Int8ul,
)

#: Fields packed into parameter e4, same pattern as D1_FIELDS.
E4_FIELDS = Struct(
    "_type" / Int8ul,
    "generator_input_status" / Int8ul,
    "generator_input_power" / Int16ul,
    "generator_input_voltage" / Int16ul,
    "generator_120v_running_wattage" / Int16ul,
    "generator_120v_max_recharging_wattage" / Int16ul,
    "generator_240v_running_wattage" / Int16ul,
    "generator_240v_max_recharging_wattage" / Int16ul,
)

#: Mode flags packed into parameter f8, same pattern as E4_FIELDS. These use
#: 1 for off and 2 for on rather than the usual 0 and 1; the rest of the
#: record is unidentified.
F8_FIELDS = Struct(
    "_type" / Int8ul,
    "car_charger_power_saving" / Int8ul,
    "smart_ac_output" / Int8ul,
    "_unknown" / GreedyBytes,
)

_LOGGER = logging.getLogger(__name__)


class F3800Plus(SolixBLEDevice):
    """
    F3800 Plus Power Station.

    Use this class to connect and monitor a F3800 Plus power station.
    This model is also known as the A1790P.

    The F3800 Plus sends telemetry in two fragments totaling 416 bytes,
    compared to the F3800's single 253-byte payload.

    """

    _EXPECTED_TELEMETRY_LENGTH: int = 416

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
            self._parse_int("a4", begin=1) / 10.0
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
    def ac_power_in(self) -> int:
        """AC Power In.

        :returns: Total AC power in or default int value.
        """
        return self._parse_int("a5", begin=1)

    @property
    def ac_power_out(self) -> int:
        """AC Power Out.

        :returns: Total AC power out or default int value.
        """
        return self._parse_int("a6", begin=1)

    @property
    def usb_c1_power(self) -> int:
        """USB C1 Power.

        :returns: USB port C1 power or default int value.
        """
        return self._parse_int("a7", begin=1)

    @property
    def usb_c2_power(self) -> int:
        """USB C2 Power.

        :returns: USB port C2 power or default int value.
        """
        return self._parse_int("a8", begin=1)

    @property
    def usb_c3_power(self) -> int:
        """USB C3 Power.

        :returns: USB port C3 power or default int value.
        """
        return self._parse_int("a9", begin=1)

    @property
    def usb_a1_power(self) -> int:
        """USB A1 Power.

        :returns: USB port A1 power or default int value.
        """
        return self._parse_int("aa", begin=1)

    @property
    def usb_a2_power(self) -> int:
        """USB A2 Power.

        :returns: USB port A2 power or default int value.
        """
        return self._parse_int("ab", begin=1)

    @property
    def dc_output(self) -> PortStatus:
        """DC Port Status.

        The DC port is the car charger socket.

        PortStatus.NOT_CONNECTED signifies off.
        PortStatus.OUTPUT signifies on.

        :returns: Status of the DC port.
        """
        return PortStatus(self._parse_int("c7", begin=1))

    @property
    def battery_percentage(self) -> int:
        """Battery Percentage.

        :returns: Percentage charge of battery or default int value.
        """
        return self._parse_int("ad", begin=1)

    @property
    def solar_power_in(self) -> int:
        """Total Solar Power In.

        :returns: Total solar power in or default int value.
        """
        return self._parse_int("ae", begin=1)

    @property
    def solar_pv_1_power_in(self) -> int:
        """Solar Power In for port 1.

        :returns: Solar power in or default int value.
        """
        return self._parse_int("af", begin=1)

    @property
    def solar_pv_2_power_in(self) -> int:
        """Solar Power In for port 2.

        :returns: Solar power in or default int value.
        """
        return self._parse_int("b0", begin=1)

    @property
    def battery_charge_power(self) -> int:
        """Battery charging power (AC+DC).

        :returns: Total battery power in or default int value.
        """
        return self._parse_int("b1", begin=1)

    @property
    def power_out(self) -> int:
        """Total Power Out.

        :returns: Total power out or default int value.
        """
        return self._parse_int("b2", begin=1)

    @property
    def battery_discharge_power(self) -> int:
        """Battery discharging power (AC+DC).

        :returns: Total battery power out or default int value.
        """
        return self._parse_int("b4", begin=1)

    @property
    def software_version(self) -> str:
        """Main software version.

        :returns: Firmware version or default str value.
        """
        if self._data is None:
            return DEFAULT_METADATA_STRING

        return ".".join([digit for digit in str(self._parse_int("b5", begin=1))])

    @property
    def software_version_expansion(self) -> str:
        """Software version of any expansion batteries.

        If there is no expansion battery then it will be "0".

        :returns: Firmware version or default str value.
        """
        if self._data is None:
            return DEFAULT_METADATA_STRING

        return ".".join([digit for digit in str(self._parse_int("ba", begin=1))])

    @property
    def ac_output(self) -> PortStatus:
        """AC Port Status.

        PortStatus.NOT_CONNECTED signifies off.
        PortStatus.OUTPUT signifies on.

        :returns: Status of the AC port.
        """
        return PortStatus(self._parse_int("bc", begin=1))

    @property
    def charging_status(self) -> ChargingStatusF3800:
        """Charging status of the device.

        :returns: Status of charging.
        """
        return ChargingStatusF3800(self._parse_int("bd", begin=1))

    @property
    def temperature(self) -> int:
        """Temperature of the unit (C).

        :returns: Temperature of the unit in degrees C.
        """
        return self._parse_int("be", begin=1, signed=True)

    @property
    def battery_percentage_aggregate(self) -> int:
        """Battery Percentage average across all batteries.

        :returns: Percentage charge of battery or default int value.
        """
        return self._parse_int("c0", begin=1)

    @property
    def max_battery_percentage(self) -> int:
        """Maximum charge percentage.

        :returns: Battery charge percentage upper limit or default int value.
        """
        return self._parse_int("c1", begin=1)

    @property
    def usb_port_c1(self) -> PortStatus:
        """USB C1 Port Status.

        :returns: Status of the USB C1 port.
        """
        return PortStatus(self._parse_int("c2", begin=1))

    @property
    def usb_port_c2(self) -> PortStatus:
        """USB C2 Port Status.

        :returns: Status of the USB C2 port.
        """
        return PortStatus(self._parse_int("c3", begin=1))

    @property
    def usb_port_c3(self) -> PortStatus:
        """USB C3 Port Status.

        :returns: Status of the USB C3 port.
        """
        return PortStatus(self._parse_int("c4", begin=1))

    @property
    def usb_port_a1(self) -> PortStatus:
        """USB A1 Port Status.

        :returns: Status of the USB A1 port.
        """
        return PortStatus(self._parse_int("c5", begin=1))

    @property
    def usb_port_a2(self) -> PortStatus:
        """USB A2 Port Status.

        :returns: Status of the USB A2 port.
        """
        return PortStatus(self._parse_int("c6", begin=1))

    @property
    def serial_number(self) -> str:
        """Device serial number.

        :returns: Device serial number or default str value.
        """
        return self._parse_string("cc", begin=1)

    @property
    def display_timeout(self) -> DisplayTimeout:
        """Display blanking timeout.

        Previously read from parameter e6, which does not hold a timeout of
        any kind. See :attr:`permitted_input_power`.

        :returns: Timeout after which the display blanks.
        """
        try:
            return DisplayTimeout(self._parse_optional_int("cf", begin=1))
        except ValueError:
            return DisplayTimeout.UNKNOWN

    @property
    def device_timeout(self) -> DeviceTimeout:
        """Device auto power off timeout.

        Reported in minutes, unlike the display timeout which is in seconds.

        :returns: Timeout after which the unit powers itself off.
        """
        try:
            return DeviceTimeout(self._parse_optional_int("ce", begin=1))
        except ValueError:
            return DeviceTimeout.UNKNOWN

    @property
    def permitted_input_power(self) -> int:
        """Charge input power the unit is currently willing to accept (W).

        Reads 1800 at rest, which is the top of the AC recharging range, and
        rises while a higher capacity source is connected - 3300 was observed
        during a 5kW generator charge. It does not respond to solar input.

        This parameter was previously exposed as ``display_timeout``, which it
        is not.

        :returns: Permitted input power in watts or default int value.
        """
        return self._parse_optional_int("e6", begin=1)

    @property
    def ac_charging_power(self) -> int:
        """AC recharging power limit (W).

        :returns: AC recharging power limit in watts or default int value.
        """
        return self._parse_optional_int("cd", begin=1)

    @property
    def charging_limit(self) -> int:
        """Battery charge percentage the unit stops charging at.

        Shares parameter d1 with :attr:`discharging_limit`.

        :returns: Charging limit percentage or default int value.
        """
        fields = self._parse_packed("d1", D1_FIELDS)
        return fields.charging_limit if fields is not None else DEFAULT_METADATA_INT

    @property
    def discharging_limit(self) -> int:
        """Battery charge percentage the unit stops discharging at.

        Shares parameter d1 with :attr:`charging_limit`.

        :returns: Discharging limit percentage or default int value.
        """
        fields = self._parse_packed("d1", D1_FIELDS)
        return fields.discharging_limit if fields is not None else DEFAULT_METADATA_INT

    @property
    def light(self) -> PortStatus:
        """Light status.

        The F3800 Plus light is a plain on/off toggle with no brightness
        levels, unlike the light on the C300, C800, C1000 and F2600.

        :returns: Status of the light.
        """
        return PortStatus(self._parse_optional_int("d7", begin=1))

    @property
    def display_on(self) -> PortStatus:
        """Whether the display is currently lit.

        This is live state rather than a setting. It follows the display
        blanking on its timeout and any command that wakes the unit will turn
        it back on.

        :returns: Status of the display.
        """
        return PortStatus(self._parse_optional_int("d9", begin=1))

    @property
    def display_brightness(self) -> LightStatus:
        """Display brightness.

        Only LOW, MEDIUM and HIGH are valid. The device rejects a write of
        OFF; use :meth:`turn_display_off` instead.

        :returns: Brightness of the display.
        """
        try:
            return LightStatus(self._parse_optional_int("d5", begin=1))
        except ValueError:
            return LightStatus.UNKNOWN

    @property
    def output_port_memory(self) -> PortStatus:
        """Whether output ports are restored to their previous state on boot.

        :returns: Status of the output port memory switch.
        """
        return PortStatus(self._parse_optional_int("f7", begin=1, end=2))

    @property
    def car_charger_power_saving(self) -> PortStatus:
        """Car charger output power saving mode.

        Packed into the f8 mode record, which uses 1 for off and 2 for on.

        :returns: Status of car charger power saving mode.
        """
        return self._parse_f8_flag("car_charger_power_saving")

    @property
    def smart_ac_output(self) -> PortStatus:
        """Smart AC output mode.

        Packed into the f8 mode record, which uses 1 for off and 2 for on.

        :returns: Status of smart AC output mode.
        """
        return self._parse_f8_flag("smart_ac_output")

    def _parse_optional_int(
        self, key: str, begin: int = None, end: int = None, signed: bool = False
    ) -> int:
        """Parse an integer, tolerating a payload that omits the key.

        Configuration parameters are carried by the full status response but
        not by every streamed telemetry payload, so a property backed by one
        must report a default rather than raising when the device has not sent
        that key yet.

        :param key: Key of parameter the int is in (e.g a1, a2, a3, ...).
        :param begin: Slice bytes from this index.
        :param end: Slice bytes to this index.
        :param signed: If the integer is signed.
        :returns: Integer or default int value if the key is absent.
        """
        if not self._data or key not in self._data:
            return DEFAULT_METADATA_INT
        return self._parse_int(key, begin=begin, end=end, signed=signed)

    def _parse_packed(self, key: str, struct: Struct) -> Container | None:
        """Parse a parameter packed with multiple fields, tolerating its absence.

        :param key: Key of the parameter the struct's bytes are in.
        :param struct: Struct describing the parameter's packed fields, in the
            tag -> Struct form SolixBLE.protocols.base.CAPABILITY_FIELDS uses.
        :returns: The parsed fields, or None if the key is absent.
        """
        if not self._data or key not in self._data:
            return None
        return struct.parse(self._data[key].value_legacy)

    def _parse_f8_flag(self, flag: str) -> PortStatus:
        """Read one of the mode flags packed into parameter f8.

        The record encodes off as 1 and on as 2, rather than the 0 and 1 used
        by every other toggle on this device.

        :param flag: Name of the flag field in F8_FIELDS.
        :returns: Status of the flag.
        """
        fields = self._parse_packed("f8", F8_FIELDS)
        value = getattr(fields, flag) if fields is not None else None
        if value == 1:
            return PortStatus.NOT_CONNECTED
        if value == 2:
            return PortStatus.OUTPUT
        return PortStatus.UNKNOWN

    @property
    def ac_timer_remaining(self) -> int:
        """Seconds remaining on the AC output auto-off timer.

        Zero means no timer is running. Turning the AC output off clears it.

        :returns: Seconds remaining or default int value.
        """
        return self._parse_optional_int("a2", begin=1)

    @property
    def dc_timer_remaining(self) -> int:
        """Seconds remaining on the car charger auto-off timer.

        Zero means no timer is running. Turning the car charger off clears it.

        :returns: Seconds remaining or default int value.
        """
        return self._parse_optional_int("a3", begin=1)

    @property
    def generator_input_status(self) -> GeneratorInputStatus:
        """Whether power is present at the generator input, and accepted.

        This distinguishes an upstream supply that is not delivering from a
        supply that is present but being refused, which the charging switch
        itself does not report.

        :returns: Status of the generator input.
        """
        fields = self._parse_packed("e4", E4_FIELDS)
        try:
            return GeneratorInputStatus(
                fields.generator_input_status
                if fields is not None
                else DEFAULT_METADATA_INT
            )
        except ValueError:
            return GeneratorInputStatus.UNKNOWN

    @property
    def generator_charging(self) -> PortStatus:
        """Whether generator charging is switched on, where that is knowable.

        The switch itself is not reported back, so this is derived from
        :attr:`generator_input_status`. With power present the two states are
        distinguishable: accepted means on, refused means off. With no power at
        the input the switch position cannot be observed at all and this
        returns UNKNOWN rather than guessing.

        :returns: Status of generator charging, or UNKNOWN if unobservable.
        """
        status = self.generator_input_status
        if status is GeneratorInputStatus.CHARGING:
            return PortStatus.OUTPUT
        if status is GeneratorInputStatus.STANDBY:
            return PortStatus.NOT_CONNECTED
        return PortStatus.UNKNOWN

    @property
    def generator_input_power(self) -> int:
        """Power currently being drawn from the generator input (W).

        :returns: Generator input power in watts or default int value.
        """
        fields = self._parse_packed("e4", E4_FIELDS)
        return (
            fields.generator_input_power if fields is not None else DEFAULT_METADATA_INT
        )

    @property
    def generator_input_voltage(self) -> int:
        """Voltage measured at the generator input (V).

        :returns: Generator input voltage or default int value.
        """
        fields = self._parse_packed("e4", E4_FIELDS)
        return (
            fields.generator_input_voltage
            if fields is not None
            else DEFAULT_METADATA_INT
        )

    @property
    def generator_120v_running_wattage(self) -> int:
        """Configured 120V generator running wattage (W).

        Read only. See :data:`CMD_GENERATOR_WATTAGES`.

        :returns: Configured wattage or default int value.
        """
        fields = self._parse_packed("e4", E4_FIELDS)
        return (
            fields.generator_120v_running_wattage
            if fields is not None
            else DEFAULT_METADATA_INT
        )

    @property
    def generator_120v_max_recharging_wattage(self) -> int:
        """Configured 120V generator maximum recharging wattage (W).

        Read only. See :data:`CMD_GENERATOR_WATTAGES`.

        :returns: Configured wattage or default int value.
        """
        fields = self._parse_packed("e4", E4_FIELDS)
        return (
            fields.generator_120v_max_recharging_wattage
            if fields is not None
            else DEFAULT_METADATA_INT
        )

    @property
    def generator_240v_running_wattage(self) -> int:
        """Configured 240V generator running wattage (W).

        Read only. See :data:`CMD_GENERATOR_WATTAGES`.

        :returns: Configured wattage or default int value.
        """
        fields = self._parse_packed("e4", E4_FIELDS)
        return (
            fields.generator_240v_running_wattage
            if fields is not None
            else DEFAULT_METADATA_INT
        )

    @property
    def generator_240v_max_recharging_wattage(self) -> int:
        """Configured 240V generator maximum recharging wattage (W).

        Read only. See :data:`CMD_GENERATOR_WATTAGES`.

        :returns: Configured wattage or default int value.
        """
        fields = self._parse_packed("e4", E4_FIELDS)
        return (
            fields.generator_240v_max_recharging_wattage
            if fields is not None
            else DEFAULT_METADATA_INT
        )

    @property
    def model_id(self) -> str:
        """Device model identifier.

        :returns: Model identifier string (e.g. "A1790P_15Ah").
        """
        return self._parse_string("fd", begin=1)

    @property
    def region_code(self) -> str:
        """Device region code.

        :returns: Region code string (e.g. "US").
        """
        return self._parse_string("f6", begin=1)

    @property
    def unknown_b7(self) -> int:
        """Unknown parameter b7.

        Always populated but not constant (observed: 223 and 224), which
        suggests a live measurement rather than a setting. Purpose unknown.
        Possibly an internal temperature or voltage reading.

        :returns: Value of parameter b7 or default int value.
        """
        return self._parse_int("b7", begin=1)

    @property
    def unknown_b8(self) -> int:
        """Unknown parameter b8.

        Consistently reports a value (observed: 113). Purpose unknown.
        Possibly an internal temperature or voltage reading.

        :returns: Value of parameter b8 or default int value.
        """
        return self._parse_int("b8", begin=1)

    async def turn_ac_on(self) -> None:
        """Turn the AC output on.

        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        await self._send_command(message=CMD_AC_OUTPUT, parameters=PARAMETERS_ON)

    async def turn_ac_off(self) -> None:
        """Turn the AC output off.

        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        await self._send_command(message=CMD_AC_OUTPUT, parameters=PARAMETERS_OFF)

    async def turn_dc_on(self) -> None:
        """Turn the DC output on.

        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        await self._send_command(message=CMD_DC_OUTPUT, parameters=PARAMETERS_ON)

    async def turn_dc_off(self) -> None:
        """Turn the DC output off.

        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        await self._send_command(message=CMD_DC_OUTPUT, parameters=PARAMETERS_OFF)

    async def turn_light_on(self) -> None:
        """Turn the light on.

        The F3800 Plus light has no brightness levels.

        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        await self._send_command(message=CMD_LIGHT_MODE, parameters=PARAMETERS_ON)

    async def turn_light_off(self) -> None:
        """Turn the light off.

        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        await self._send_command(message=CMD_LIGHT_MODE, parameters=PARAMETERS_OFF)

    async def turn_display_on(self) -> None:
        """Turn the display on.

        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        await self._send_command(message=CMD_DISPLAY_ON_OFF, parameters=PARAMETERS_ON)

    async def turn_display_off(self) -> None:
        """Turn the display off.

        Any subsequent command wakes the display again.

        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        await self._send_command(message=CMD_DISPLAY_ON_OFF, parameters=PARAMETERS_OFF)

    async def set_display_mode(self, mode: LightStatus) -> None:
        """Set the brightness of the display.

        :param mode: Brightness to set the display to (low/medium/high).
        :raises ValueError: If requested mode is invalid.
        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        if mode is LightStatus.UNKNOWN:
            raise ValueError("You cannot set the display brightness to unknown")
        if mode is LightStatus.SOS:
            raise ValueError("You cannot set the display brightness to SOS")
        if mode is LightStatus.OFF:
            raise ValueError(
                "The device rejects a brightness of off. Use turn_display_off()"
            )
        await self._send_command(
            message=CMD_DISPLAY_MODE,
            parameters=PARAMETERS_LIGHT_MODE,
            mode=mode,
        )

    async def set_display_timeout(self, timeout: DisplayTimeout) -> None:
        """Set the display blanking timeout.

        :param timeout: Timeout to blank the display after.
        :raises ValueError: If requested timeout is invalid.
        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        if timeout is DisplayTimeout.UNKNOWN:
            raise ValueError("You cannot set the display timeout to unknown")
        await self._send_command(
            message=CMD_DISPLAY_TIMEOUT,
            parameters=PARAMETERS_TIMEOUT_TIME,
            timeout=timeout,
        )

    async def set_device_timeout(self, timeout: DeviceTimeout) -> None:
        """Set the timeout after which the unit powers itself off.

        :param timeout: Timeout to power the unit off after.
        :raises ValueError: If requested timeout is invalid.
        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        if timeout is DeviceTimeout.UNKNOWN:
            raise ValueError("You cannot set the device timeout to unknown")
        await self._send_command(
            message=CMD_DEVICE_TIMEOUT,
            parameters=PARAMETERS_TIMEOUT_TIME,
            timeout=timeout,
        )

    async def set_ac_charging_power(self, watts: int) -> None:
        """Set the AC recharging power limit.

        The app offers 200W to 1800W in 100W steps. The device also accepts
        and reports back values below 200W, down to 0W, but whether charging
        actually respects them has not been tested.

        :param watts: Power limit in watts.
        :raises ValueError: If the value is out of range.
        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        if not 0 <= watts <= 1800:
            raise ValueError("AC charging power must be between 0W and 1800W")
        await self._send_command(
            message=CMD_AC_CHARGING_POWER,
            parameters=PARAMETERS_AC_CHARGING_POWER,
            watts=watts,
        )

    async def set_battery_limits(self, charging: int, discharging: int) -> None:
        """Set both battery charge limits.

        The device stores these as a pair and one command carries both, so
        changing one means passing the current value of the other. Read them
        from :attr:`charging_limit` and :attr:`discharging_limit`.

        :param charging: Percentage to stop charging at.
        :param discharging: Percentage to stop discharging at.
        :raises ValueError: If either value is out of range.
        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        if not 0 < charging <= 100:
            raise ValueError("Charging limit must be between 1% and 100%")
        if not 0 < discharging <= 100:
            raise ValueError("Discharging limit must be between 1% and 100%")
        if discharging >= charging:
            raise ValueError("Discharging limit must be below the charging limit")
        await self._send_command(
            message=CMD_BATTERY_LIMITS,
            parameters=PARAMETERS_BATTERY_LIMITS,
            charging=charging,
            discharging=discharging,
        )

    async def set_ac_timer(self, seconds: int) -> None:
        """Set the AC output auto-off timer.

        :param seconds: Seconds until the AC output shuts off. Pass 0 to cancel.
        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        await self._send_command(
            message=CMD_AC_TIMER,
            parameters=PARAMETERS_TIMER,
            seconds=seconds,
        )

    async def set_dc_timer(self, seconds: int) -> None:
        """Set the car charger auto-off timer.

        :param seconds: Seconds until the car charger shuts off. Pass 0 to cancel.
        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        await self._send_command(
            message=CMD_DC_TIMER,
            parameters=PARAMETERS_TIMER,
            seconds=seconds,
        )

    async def turn_generator_charging_on(self) -> None:
        """Accept power from the generator input.

        The device does not report this switch back. Its effect is visible in
        :attr:`generator_input_status`, which reads CHARGING once power is
        being accepted, STANDBY if power is present but refused, and NO_POWER
        if the upstream supply is not delivering at all.

        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        await self._send_command(
            message=CMD_GENERATOR_CHARGING, parameters=PARAMETERS_ON,
        )

    async def turn_generator_charging_off(self) -> None:
        """Stop accepting power from the generator input.

        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        await self._send_command(
            message=CMD_GENERATOR_CHARGING, parameters=PARAMETERS_OFF,
        )

    async def turn_output_port_memory_on(self) -> None:
        """Restore output ports to their previous state on boot.

        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        await self._send_command(
            message=CMD_OUTPUT_PORT_MEMORY, parameters=PARAMETERS_ON,
        )

    async def turn_output_port_memory_off(self) -> None:
        """Leave output ports off on boot.

        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        await self._send_command(
            message=CMD_OUTPUT_PORT_MEMORY, parameters=PARAMETERS_OFF,
        )

    async def turn_car_charger_power_saving_on(self) -> None:
        """Turn car charger output power saving mode on.

        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        await self._send_command(
            message=CMD_CAR_CHARGER_POWER_SAVING, parameters=PARAMETERS_ON,
        )

    async def turn_car_charger_power_saving_off(self) -> None:
        """Turn car charger output power saving mode off.

        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        await self._send_command(
            message=CMD_CAR_CHARGER_POWER_SAVING, parameters=PARAMETERS_OFF,
        )

    async def turn_smart_ac_output_on(self) -> None:
        """Turn smart AC output mode on.

        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        await self._send_command(message=CMD_SMART_AC_OUTPUT, parameters=PARAMETERS_ON)

    async def turn_smart_ac_output_off(self) -> None:
        """Turn smart AC output mode off.

        :raises ConnectionError: If not connected to device.
        :raises BleakError: If command transmission fails.
        """
        await self._send_command(message=CMD_SMART_AC_OUTPUT, parameters=PARAMETERS_OFF)

    async def _process_telemetry(self, parameters: ParameterDict) -> None:
        """Merge telemetry into the retained parameters instead of replacing.

        This device sends two different parameter sets. Streamed telemetry
        carries the live measurements; the status response carries those plus
        every configuration parameter. The base implementation stores whichever
        arrived last, so a streamed frame landing after a status request drops
        the configuration keys again and every setting reads as unavailable
        until the next request.

        Merging keeps the union of what the device has told us. Keys in the new
        payload win, and keys only ever seen in a status response survive.

        :param parameters: Parameters from the packet being processed.
        """
        if self._data:
            merged = ParameterDict(self._data, prefix=parameters.prefix)
            merged.update(parameters)
            parameters = merged

        await super()._process_telemetry(parameters)

    async def get_status_update(self) -> ParameterDict:
        """Request and retrieve a full status update from the device.

        The device answers with a 416 byte payload split across two
        fragments. Reassembly of those fragments, and decryption of the
        result, both happen in the base class before this call ever sees
        the payload.

        :raises ConnectionError: If not connected to device.
        :raises TimeoutError: If no response from device.
        :raises BleakError: If command transmission fails.
        :returns: Dictionary containing telemetry parameters.
        """
        await self._send_command(
            message=CMD_STATUS_REQUEST, parameters=PARAMETERS_STATUS_REQUEST,
        )
        payload = await self._listen_for_packet(Channel.SESSION, CMD_STATUS_RESPONSE)
        if not payload:
            raise TimeoutError("Timed out waiting for payload!")

        parameters = Parameters.parse(payload)
        _LOGGER.debug(f"Parameters: {parameters}")
        await self._process_telemetry(
            parameters,
        )  # update the internal parameters as well
        return parameters
