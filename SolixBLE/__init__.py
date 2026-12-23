"""SolixBLE module.

.. moduleauthor:: Harvey Lelliott (flip-dots) <harveylelliott@duck.com>

"""

from .advertisement import capability_from_advertisement, is_anker
from .device import SolixBLEDevice
from .devices import (
    C300,
    C300DC,
    C800,
    C1000,
    C1000G2,
    F2000,
    F2600,
    F3800,
    F3800Plus,
    Generic,
    MagGo3in1,
    PrimeChargeBase150w,
    PrimeCharger160w,
    PrimeCharger250w,
    PrimePowerBank20k,
    Solarbank2,
    Solarbank3,
)
from .factory import device_class_from_advertisement
from .prime_device import PrimeDevice
from .protocols import UnsupportedNegotiation
from .states import (
    ChargingStatus,
    ChargingStatusF3800,
    DeviceTimeout,
    DisplayTimeout,
    GeneratorInputStatus,
    LightStatus,
    PortOverload,
    PortStatus,
    TemperatureUnit,
)
from .utilities import discover_devices, set_region, set_timezone

__all__ = [
    "C300",
    "C300DC",
    "C800",
    "C1000",
    "C1000G2",
    "F2000",
    "F2600",
    "F3800",
    "F3800Plus",
    "ChargingStatus",
    "ChargingStatusF3800",
    "DeviceTimeout",
    "DisplayTimeout",
    "Generic",
    "GeneratorInputStatus",
    "LightStatus",
    "MagGo3in1",
    "PortOverload",
    "PortStatus",
    "PrimeChargeBase150w",
    "PrimeCharger160w",
    "PrimeCharger250w",
    "PrimeDevice",
    "PrimePowerBank20k",
    "Solarbank2",
    "Solarbank3",
    "SolixBLEDevice",
    "TemperatureUnit",
    "capability_from_advertisement",
    "device_class_from_advertisement",
    "discover_devices",
    "is_anker",
    "set_region",
    "set_timezone",
    "UnsupportedNegotiation",
]
