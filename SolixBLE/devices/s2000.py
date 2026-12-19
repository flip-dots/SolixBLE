"""SOLIX S2000 (AS220) power station model.

.. moduleauthor:: sunfirester

"""

from ..const import DEFAULT_METADATA_FLOAT
from ..device import SolixBLEDevice
from ..states import ChargingStatus, PortStatus


class S2000(SolixBLEDevice):
    """SOLIX S2000 (AS220) Power Station.

    Use this class to connect and monitor a SOLIX S2000 power station
    (part number AS220, advertised ``product_type`` ``b11f``).

    The S2000 uses the dynamic ECDH encrypted negotiation and streams
    fragmented telemetry on command ``c421`` (253 + 70 bytes) immediately
    after connecting, without requiring a subscribe command. Read-only
    telemetry properties below have been verified on real AS220 hardware
    except where noted.
    """

    _EXPECTED_TELEMETRY_LENGTH: int = 253

    #: The S2000 pushes telemetry on ``c421``.
    _TELEMETRY_COMMANDS: tuple[str, ...] = ("c421",)

    @property
    def serial_number(self) -> str:
        """Device serial number.

        :returns: Device serial number or default str value.
        """
        return self._parse_string("a2", begin=3, end=20)

    @property
    def part_number(self) -> str:
        """Device part number.

        :returns: Device part number or default str value.
        """
        return self._parse_string("a2", begin=22, end=27)

    @property
    def charging_status(self) -> ChargingStatus:
        """Charging status of the device.

        Confirmed on hardware: ``a5[2]`` reports ``0`` when idle or in AC
        bypass, ``1`` when discharging, and ``2`` when charging.

        :returns: Status of charging.
        """
        return ChargingStatus(self._parse_int("a5", begin=2, end=3))

    @property
    def time_remaining(self) -> float:
        """Time remaining to full/empty in hours.

        Confirmed on hardware: ``a6[7:9]`` stores tenths of an hour
        (little-endian unsigned 16-bit integer).

        :returns: Hours remaining or default float value.
        """
        return (
            self._parse_int("a6", begin=7, end=9) / 10.0
            if self._data is not None
            else DEFAULT_METADATA_FLOAT
        )

    @property
    def temperature(self) -> int:
        """Temperature of the unit (C).

        .. note::
           Offset matches C1000G2 (``a5[1:2]``); observed constant at 21 C
           during testing.

        :returns: Temperature of the unit in degrees C.
        """
        return self._parse_int("a5", begin=1, end=2, signed=True)

    @property
    def battery_percentage(self) -> int:
        """Battery percentage.

        :returns: Percentage charge of battery or default int value.
        """
        return self._parse_int("a5", begin=3, end=4)

    @property
    def battery_health(self) -> int:
        """Battery health.

        .. note::
           Offset matches C1000G2 (``a5[4:5]``); observed constant at 100
           during testing.

        :returns: Percentage battery health or default int value.
        """
        return self._parse_int("a5", begin=4, end=5)

    @property
    def power_out(self) -> int:
        """Total power out (watts).

        :returns: Total power out or default int value.
        """
        return self._parse_int("a6", begin=1, end=3)

    @property
    def power_in(self) -> int:
        """Total power in (watts).

        :returns: Total power in or default int value.
        """
        return self._parse_int("a6", begin=3, end=5)

    @property
    def ac_output(self) -> PortStatus:
        """AC output port status.

        Confirmed on hardware: ``a7[1]`` is ``01`` (OUTPUT) when AC output
        is switched on and ``00`` (NOT_CONNECTED) when off.

        :returns: Status of the AC output port.
        """
        return PortStatus(self._parse_int("a7", begin=1, end=2))

    @property
    def ac_power_out(self) -> int:
        """AC power out (watts).

        :returns: Total AC power out or default int value.
        """
        return self._parse_int("a7", begin=2, end=4)

    @property
    def ac_power_in(self) -> int:
        """AC power in (watts).

        Confirmed on hardware: ``a7[5:7]`` reports AC input watts (matching
        ``a6[12:14]`` and ``a6[3:5]`` when no solar input is connected).

        :returns: Total AC power in or default int value.
        """
        return self._parse_int("a7", begin=5, end=7)

    @property
    def solar_port(self) -> PortStatus:
        """Solar port status.

        .. note::
           Offset inferred from C1000G2, not yet confirmed on hardware (no
           solar capture taken).

        :returns: Status of the solar port.
        """
        return PortStatus.from_input_only(self._parse_int("a8", begin=1, end=2))

    @property
    def solar_power_in(self) -> int:
        """Solar/DC power in (watts).

        .. note::
           Offset inferred from C1000G2, not yet confirmed on hardware (no
           solar capture taken).

        :returns: Solar/DC power in or default int value.
        """
        return self._parse_int("a8", begin=2)

    @property
    def usb_output(self) -> PortStatus:
        """Aggregate USB output status.

        Confirmed on hardware: the S2000 reports one combined status across all
        USB ports (USB-A and USB-C) in the ``aa`` parameter rather than
        per-port entries.

        :returns: Combined status of the USB output ports.
        """
        return PortStatus(self._parse_int("aa", begin=1, end=2))

    @property
    def usb_power(self) -> int:
        """Aggregate USB output power (watts).

        Confirmed on hardware: the S2000 reports combined wattage across all
        USB ports (USB-A and USB-C) in ``aa[2:4]``.

        :returns: Combined USB output power or default int value.
        """
        return self._parse_int("aa", begin=2, end=4)

    @property
    def max_battery_percentage(self) -> int:
        """Maximum charge percentage.

        Confirmed on hardware: matched the 90% charge limit configured on
        the unit.

        :returns: Battery charge percentage upper limit or default int value.
        """
        return self._parse_int("d9", begin=4, end=5)

    @property
    def min_battery_percentage(self) -> int:
        """Minimum charge percentage.

        :returns: Battery charge percentage lower limit or default int value.
        """
        return self._parse_int("d9", begin=5, end=6)
