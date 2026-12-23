"""Enums for SolixBLE module.

.. moduleauthor:: Harvey Lelliott (flip-dots) <harveylelliott@duck.com>

"""

from __future__ import annotations

import logging
from enum import Enum

_LOGGER = logging.getLogger(__name__)


class PortStatus(Enum):
    """The status of a port on the device."""

    #: The status of the port is unknown.
    UNKNOWN = -1

    #: The port is not connected / off.
    NOT_CONNECTED = 0

    #: The port is an output / on.
    OUTPUT = 1

    #: The port is an input / on.
    INPUT = 2

    @classmethod
    def from_input_only(cls, value: int) -> PortStatus:
        """PortStatus factory for input only port."""

        # If it would be an output (i.e 1) set it to input (i.e 2).
        if value == PortStatus.OUTPUT.value:
            value = PortStatus.INPUT.value

        return cls(value)

    @classmethod
    def _missing_(cls, value: object) -> PortStatus:
        """Return the unknown value if the value is not recognized."""
        _LOGGER.warning(
            f"Unexpected port status '{value}'. Returning PortStatus.UNKNOWN",
        )
        return cls.UNKNOWN


class ChargingStatus(Enum):
    """The status of charging/discharging on a device."""

    #: The status is unknown.
    UNKNOWN = -1

    #: The device is idle (Battery not charging or discharging).
    IDLE = 0

    #: The device is discharging.
    DISCHARGING = 1

    #: The device is charging.
    CHARGING = 2

    @classmethod
    def _missing_(cls, value: object) -> ChargingStatus:
        """Return the unknown value if the value is not recognized."""
        _LOGGER.warning(
            f"Unexpected charging status '{value}'. Returning ChargingStatus.UNKNOWN",
        )
        return cls.UNKNOWN


class ChargingStatusF3800(Enum):
    """The charging type of an F3800."""

    #: The status is unknown.
    UNKNOWN = -1

    #: The device is idle.
    INACTIVE = 0

    #: The device is charging via solar.
    SOLAR = 1

    #: The device is charging via AC.
    AC = 2

    #: The device is charging via solar and AC.
    BOTH = 3

    @classmethod
    def _missing_(cls, value: object) -> ChargingStatusF3800:
        """Return the unknown value if the value is not recognized."""
        _LOGGER.warning(
            f"Unexpected charging status '{value}'. Returning ChargingStatusF3800.UNKNOWN",  # noqa: E501
        )
        return cls.UNKNOWN


class LightStatus(Enum):
    """The status of the light on the device."""

    #: The status of the light is unknown.
    UNKNOWN = -1

    #: The light is off.
    OFF = 0

    #: The light is on low.
    LOW = 1

    #: The light is on medium.
    MEDIUM = 2

    #: The light is on high.
    HIGH = 3

    #: SOS mode. Not supported by all devices.
    SOS = 4

    @classmethod
    def _missing_(cls, value: object) -> LightStatus:
        """Return the unknown value if the value is not recognized."""
        _LOGGER.warning(
            f"Unexpected light status '{value}'. Returning LightStatus.UNKNOWN",
        )
        return cls.UNKNOWN


class LightMode(Enum):
    """The light mode of the device."""

    #: The light mode is unknown.
    UNKNOWN = -1

    #: Normal light mode.
    NORMAL = 0

    #: Mood light mode.
    MOOD = 1

    @classmethod
    def _missing_(cls, value: object) -> LightMode:
        """Return the unknown value if the value is not recognized."""
        _LOGGER.warning(
            f"Unexpected light mode '{value}'. Returning LightMode.UNKNOWN",
        )
        return cls.UNKNOWN


class DisplayTimeout(Enum):
    """Display timeout on device in seconds. Only specific values are allowed."""

    #: The status of the display timeout is unknown.
    UNKNOWN = -1

    #: 20 seconds.
    S20 = 20

    #: 30 seconds.
    S30 = 30

    #: 60 seconds.
    S60 = 60

    #: 300 seconds (5m).
    S300 = 300

    #: 1800 seconds (30m).
    S1800 = 1800

    @classmethod
    def _missing_(cls, value: object) -> DisplayTimeout:
        """Return the unknown value if the value is not recognized."""
        _LOGGER.warning(
            f"Unexpected display timeout '{value}'. Returning DisplayTimeout.UNKNOWN",
        )
        return cls.UNKNOWN


class DeviceTimeout(Enum):
    """Device auto power off timeout in minutes. Only specific values are allowed.

    Distinct from :class:`DisplayTimeout`, which only blanks the screen. This
    powers the unit down. Reported by the F3800 Plus in minutes rather than
    seconds.
    """

    #: The status of the device timeout is unknown.
    UNKNOWN = -1

    #: 30 minutes.
    M30 = 30

    #: 1 hour.
    M60 = 60

    #: 2 hours.
    M120 = 120

    #: 4 hours.
    M240 = 240

    #: 6 hours.
    M360 = 360

    #: 12 hours.
    M720 = 720

    #: 24 hours.
    M1440 = 1440

    #: Never power off. Reported as 0 by the F3800 Plus (firmware 3.8.4).
    #: Declared last so existing member order is unchanged.
    NEVER = 0

    @classmethod
    def _missing_(cls, value: object) -> DeviceTimeout:
        """Return the unknown value if the value is not recognized."""
        _LOGGER.warning(
            f"Unexpected device timeout '{value}'. Returning DeviceTimeout.UNKNOWN",
        )
        return cls.UNKNOWN


class GeneratorInputStatus(Enum):
    """State of the generator/AC charging input on the F3800 Plus.

    The unit reports whether power is present at the input separately from
    whether it is being accepted, which makes it possible to tell an upstream
    supply failure apart from the charging switch being off.
    """

    #: The status of the generator input is unknown.
    UNKNOWN = -1

    #: No power present at the generator input.
    NO_POWER = 1

    #: Power present and being accepted. The unit is charging.
    CHARGING = 2

    #: Power present but not accepted. The charging switch is off.
    STANDBY = 3

    #: No generator input adapter is plugged into the unit.
    #: Declared last so existing member order is unchanged.
    DISCONNECTED = 0

    @classmethod
    def _missing_(cls, value: object) -> GeneratorInputStatus:
        """Return the unknown value if the value is not recognized."""
        _LOGGER.warning(
            f"Unexpected generator input status '{value}'. "
            "Returning GeneratorInputStatus.UNKNOWN",
        )
        return cls.UNKNOWN


class TemperatureUnit(Enum):
    """The status of the temperature unit of the device."""

    #: The display unit is unknown.
    UNKNOWN = -1

    #: Display unit Celsius.
    CELSIUS = 0

    #: Display unit is Fahrenheit.
    FAHRENHEIT = 1

    @classmethod
    def _missing_(cls, value: object) -> TemperatureUnit:
        """Return the unknown value if the value is not recognized."""
        _LOGGER.warning(
            f"Unexpected temperature unit '{value}'. Returning TemperatureUnit.UNKNOWN",
        )
        return cls.UNKNOWN


class GridStatus(Enum):
    """The grid connection status."""

    #: The grid status is unknown.
    UNKNOWN = -1

    #: Grid is connected and OK.
    OK = 1

    #: Undocumented in API, but device operates as expected and
    #: outputs power to grid. Maybe a pure "dispense" state because
    #: SB2 can't draw power from the grid
    OK_AS_WELL_I_GUESS = 2

    #: Grid is connecting.
    CONNECTING = 3

    #: No grid connection.
    NO_GRID = 6

    @classmethod
    def _missing_(cls, value: object) -> GridStatus:
        """Return the unknown value if the value is not recognized."""
        _LOGGER.warning(
            f"Unexpected grid status '{value}'. Returning GridStatus.UNKNOWN",
        )
        return cls.UNKNOWN


class SBUsageMode(Enum):
    """Usage mode of a Solarbank device."""

    #: The usage mode is unknown.
    UNKNOWN = -1

    #: Manual (schedule) mode.
    MANUAL = 1

    #: Smart meter mode.
    SMARTMETER = 2

    #: Smart plugs mode.
    SMARTPLUGS = 3

    #: Backup mode.
    BACKUP = 4

    #: Use time mode.
    USE_TIME = 5

    #: Smart mode.
    SMART = 7

    #: Time slot mode.
    TIME_SLOT = 8

    @classmethod
    def _missing_(cls, value: object) -> SBUsageMode:
        """Return the unknown value if the value is not recognized."""
        _LOGGER.warning(
            f"Unexpected SB usage mode '{value}'. Returning SBUsageMode.UNKNOWN",
        )
        return cls.UNKNOWN


class SBPowerCutoff(Enum):
    """Power cutoff threshold of a Solarbank device in %."""

    #: The cutoff threshold is unknown.
    UNKNOWN = -1

    #: 5 %.
    P5 = 5

    #: 10 %.
    P10 = 10

    @classmethod
    def _missing_(cls, value: object) -> SBPowerCutoff:
        """Return the unknown value if the value is not recognized."""
        _LOGGER.warning(
            f"Unexpected SB cutoff '{value}'. Returning SBPowerCutoff.UNKNOWN",
        )
        return cls.UNKNOWN


class PortOverload(Enum):
    """The overload status of a port."""

    #: Overload status is unknown.
    UNKNOWN = -1

    #: No overload event.
    NONE = 0

    #: USB C1 overload detected.
    USB_C1 = 8

    #: USB C2 overload detected.
    USB_C2 = 9

    #: USB C3 overload detected.
    USB_C3 = 10

    @classmethod
    def _missing_(cls, value: object) -> PortOverload:
        """Return the unknown value if the value is not recognized."""
        _LOGGER.warning(
            f"Unexpected port overload '{value}'. Returning PortOverload.UNKNOWN",
        )
        return cls.UNKNOWN
