"""Anker Prime Charging Base (150w) model.

.. moduleauthor:: Harvey Lelliott (flip-dots) <harveylelliott@duck.com>

"""

from ..const import DEFAULT_METADATA_FLOAT
from ..prime_device import PrimeDevice
from ..states import PortStatus

#: Command sent after connecting to start the telemetry stream. This must
#: be sent every ~10 seconds or no telemetry will be sent by the device.
CMD_SUB_AND_KEEP_ALIVE = "420b"
PARAMETERS_KEEP_ALIVE = {
    "a1": {
        "value": "21",
    },
}
KEEP_ALIVE_INTERNAL = 10


class PrimeChargeBase150w(PrimeDevice):
    """
    Anker Prime Charge Base (150w) model.

    Use this class to connect and monitor the 150w charge base.
    This model is also known as the A1903.
    """

    _TELEMETRY_COMMANDS = ("4303",)

    async def _keep_alive(self) -> int | None:
        await self._send_command(
            cmd=CMD_SUB_AND_KEEP_ALIVE,
            parameters=PARAMETERS_KEEP_ALIVE,
        )
        return KEEP_ALIVE_INTERNAL

    @property
    def usb_port_c1(self) -> PortStatus:
        """USB C1 Port Status.

        :returns: Status of the USB C1 port.
        """
        return PortStatus(self._parse_int("a2", begin=1, end=2))

    @property
    def usb_c1_voltage(self) -> float:
        """USB C1 Port voltage (V).

        :returns: Voltage of the USB C1 port or default float value.
        """
        if self._data is None:
            return DEFAULT_METADATA_FLOAT

        return self._parse_int("a2", begin=2, end=4) / 10.0

    @property
    def usb_c1_current(self) -> float:
        """USB C1 Port current (A).

        :returns: Current of the USB C1 port or default float value.
        """
        if self._data is None:
            return DEFAULT_METADATA_FLOAT

        return self._parse_int("a2", begin=4, end=6) / 10.0

    @property
    def usb_c1_power(self) -> float:
        """USB C1 Port power (W).

        :returns: Power of the USB C1 port or default float value.
        """
        if self._data is None:
            return DEFAULT_METADATA_FLOAT

        return self._parse_int("a2", begin=6, end=8) / 10.0

    @property
    def usb_port_c2(self) -> PortStatus:
        """USB C2 Port Status.

        :returns: Status of the USB C2 port.
        """
        return PortStatus(self._parse_int("a3", begin=1, end=2))

    @property
    def usb_c2_voltage(self) -> float:
        """USB C2 Port voltage (V).

        :returns: Voltage of the USB C2 port or default float value.
        """
        if self._data is None:
            return DEFAULT_METADATA_FLOAT

        return self._parse_int("a3", begin=2, end=4) / 10.0

    @property
    def usb_c2_current(self) -> float:
        """USB C2 Port current (A).

        :returns: Current of the USB C2 port or default float value.
        """
        if self._data is None:
            return DEFAULT_METADATA_FLOAT

        return self._parse_int("a3", begin=4, end=6) / 10.0

    @property
    def usb_c2_power(self) -> float:
        """USB C2 Port power (W).

        :returns: Power of the USB C2 port or default float value.
        """
        if self._data is None:
            return DEFAULT_METADATA_FLOAT

        return self._parse_int("a3", begin=6, end=8) / 10.0

    @property
    def usb_port_a1(self) -> PortStatus:
        """USB A1 Port Status.

        :returns: Status of the USB A1 port.
        """
        return PortStatus(self._parse_int("a4", begin=1, end=2))

    @property
    def usb_a1_voltage(self) -> float:
        """USB A1 Port voltage (V).

        :returns: Voltage of the USB A1 port or default float value.
        """
        if self._data is None:
            return DEFAULT_METADATA_FLOAT

        return self._parse_int("a4", begin=2, end=4) / 10.0

    @property
    def usb_a1_current(self) -> float:
        """USB A1 Port current (A).

        :returns: Current of the USB A1 port or default float value.
        """
        if self._data is None:
            return DEFAULT_METADATA_FLOAT

        return self._parse_int("a4", begin=4, end=6) / 10.0

    @property
    def usb_a1_power(self) -> float:
        """USB A1 Port power (W).

        :returns: Power of the USB A1 port or default float value.
        """
        if self._data is None:
            return DEFAULT_METADATA_FLOAT

        return self._parse_int("a4", begin=6, end=8) / 10.0

    @property
    def dock_status(self) -> PortStatus:
        """Power Bank Dock Port Status.

        :returns: Status of the power bank charging port.
        """
        return PortStatus(self._parse_int("a5", begin=1, end=2))

    @property
    def dock_voltage(self) -> float:
        """Power Bank Dock Port voltage (V).

        :returns: Voltage of the power bank charging port or default float value.
        """
        if self._data is None:
            return DEFAULT_METADATA_FLOAT

        return self._parse_int("a5", begin=2, end=4) / 10.0

    @property
    def dock_current(self) -> float:
        """Power Bank Dock Port Current (A).

        :returns: Current of the power bank charging port or default float value.
        """
        if self._data is None:
            return DEFAULT_METADATA_FLOAT

        return self._parse_int("a5", begin=4, end=6) / 10.0

    @property
    def dock_power(self) -> float:
        """Power Bank Dock Port Power (W).

        :returns: Power of the power bank charging port or default float value.
        """
        if self._data is None:
            return DEFAULT_METADATA_FLOAT

        return self._parse_int("a5", begin=6, end=8) / 10.0

    @property
    def power_out(self) -> float:
        """Total Power Out.

        :returns: Total power out or default float value.
        """
        return self._parse_int("a6", begin=1, end=3) / 10.0
