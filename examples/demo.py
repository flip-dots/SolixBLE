# Copyright (c) 2026 Harvey Lelliott  # noqa: INP001
# SPDX-License-Identifier: MIT
"""
Demonstration program for SolixBLE.

.. moduleauthor:: Harvey Lelliott (flip-dots) <harveylelliott@duck.com>

"""

import asyncio
import logging
from enum import Enum
from typing import TypeAlias, TypeVar

# Enables use of the console
from rich.console import Console
from rich.logging import RichHandler
from rich.panel import Panel
from rich.progress import Progress
from rich.prompt import Confirm, FloatPrompt, IntPrompt, Prompt
from rich.table import Table

from SolixBLE import (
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
    PrimeCharger160w,
    PrimeCharger250w,
    PrimePowerBank20k,
    Solarbank2,
    Solarbank3,
    SolixBLEDevice,
    discover_devices,
)
from SolixBLE.states import PortStatus

MODELS = {
    "C300": C300,
    "C300DC": C300DC,
    "C800": C800,
    "C1000": C1000,
    "C1000 G2": C1000G2,
    "F2000 (767 PowerHouse)": F2000,
    "F2600": F2600,
    "F3800": F3800,
    "F3800 Plus": F3800Plus,
    "Solarbank 2": Solarbank2,
    "Solarbank 3": Solarbank3,
    "PrimeCharger160w": PrimeCharger160w,
    "PrimeCharger250w": PrimeCharger250w,
    "Prime Power Bank 20k/220w": PrimePowerBank20k,
    "MagGo 3-in-1 Wireless Charger": MagGo3in1,
    "Unknown": Generic,
}

# Types
Number: TypeAlias = int | float
T = TypeVar("T")


class Actions(Enum):
    """Actions the user may take."""

    VIEW = "View device information"
    VIEW_DETAILS = "View detailed device information"
    POLL = "Poll device information"
    AC_ON = "Turn AC Output On"
    AC_OFF = "Turn AC Output Off"
    DC_ON = "Turn DC Output On"
    DC_OFF = "Turn DC Output Off"
    EXIT = "Exit"


# Global variable for the console
console = Console()

# Global variable for the device
device: SolixBLEDevice = None  # type: ignore[assignment]


async def print_str(message: object) -> None:
    """Print a string to the console asynchronously."""
    await asyncio.to_thread(
        console.print,
        message,
    )


async def async_prompt_str(message: str) -> str:
    """Prompt user for input while not blocking async runtime."""
    return await asyncio.to_thread(Prompt.ask, message, console=console)


async def async_prompt_bool(
    message: str,
    default: bool = False,  # noqa: FBT001, FBT002
) -> bool:
    """Prompt user for confirmation of an action."""
    return await asyncio.to_thread(
        Confirm.ask,
        message,
        console=console,
        default=default,
    )


async def range_check(value: Number, minimum: Number, maximum: Number) -> bool:
    """Return True if the value is in the range, else log the issue and return false."""
    if value < minimum:
        await print_str(f"Value must be above {minimum}!")
        return False
    if value > maximum:
        await print_str(f"Value must be below {maximum}!")
        return False
    return True


async def async_prompt_int(message: str, minimum: int, maximum: int) -> int:
    """Prompt user for an integer."""
    while True:
        response = await asyncio.to_thread(
            IntPrompt.ask,
            message,
            console=console,
        )
        if await range_check(response, minimum, maximum):
            return response


async def async_prompt_float(message: str, minimum: float, maximum: float) -> float:
    """Prompt user for a float."""
    while True:
        response = await asyncio.to_thread(
            FloatPrompt.ask,
            message,
            console=console,
        )
        if await range_check(response, minimum, maximum):
            return response


async def async_prompt_dict(
    message: str,
    options: dict[str, T],
    default: str | None = None,
) -> T:
    """Prompt the user to select an item from a dictionary."""

    keys = list(options.keys())
    default_idx = str(keys.index(default) + 1) if default in keys else None

    for idx, label in enumerate(keys, 1):
        tag = " [dim](default)[/dim]" if str(idx) == default_idx else ""
        console.print(f"  [bold cyan]{idx}.[/bold cyan] {label}{tag}")

    selected = await asyncio.to_thread(
        Prompt.ask,
        message,
        choices=[str(i) for i in range(1, len(keys) + 1)],
        default=default_idx,
        show_choices=False,
        console=console,
    )
    try:
        return options[keys[int(selected) - 1]]  # type: ignore[arg-type]
    except TypeError:
        await print_str("Invalid selection, try again!")
        return await async_prompt_dict(message, options, default)


async def background_progress(message: str, time: float) -> None:
    """Show a progress indicator."""
    with Progress(console=console, transient=True) as progress:
        task = progress.add_task(message, total=time)
        while not progress.finished:
            await asyncio.sleep(0.1)
            progress.update(task, advance=0.1)



def render_device_state(device: SolixBLEDevice) -> Table:  # noqa: C901, PLR0912
    """Return a table containing the devices state."""

    grid = Table.grid(padding=(0, 2))
    grid.add_column(style="bold cyan")

    rows: list[(str, str)] = []

    if (val := getattr(device, "power_in", None)) is not None:
        rows.append((
            "Total Power In:", f"{val} W" ,
        ))
    if (val := getattr(device, "power_out", None)) is not None:
        rows.append((
            "Total Power Out:", f"{val} W" ,
        ))
    if (val := getattr(device, "ac_output", None)) is not None:
        rows.append((
            "AC Output:",
            "[green]ON[/green]" if val is PortStatus.OUTPUT else "[red]OFF[/red]",
        ))
    if (val := getattr(device, "ac_power_in", None)) is not None:
        rows.append((
            "AC Input Power:", f"{val} W" ,
        ))
    if (val := getattr(device, "ac_power_out", None)) is not None:
        rows.append((
            "AC Output Power:", f"{val} W" ,
        ))
    if (val := getattr(device, "dc_output", None)) is not None:
        rows.append((
            "DC Output:",
            "[green]ON[/green]" if val is PortStatus.OUTPUT else "[red]OFF[/red]",
        ))
    if (val := getattr(device, "solar_power_in", None)) is not None:
        rows.append((
            "DC Input Power:", f"{val} W" ,
        ))
    if (val := getattr(device, "dc_power_out", None)) is not None:
        rows.append((
            "DC Output Power:", f"{val} W" ,
        ))
    for port_number in ["c1", "c2", "c3", "c4", "a1", "a2"]:
        if (val := getattr(device, f"usb_port_{port_number}", None)) is not None:
            rows.append((
                f"USB {port_number.upper()} Status:", f"{val.name}",
            ))
        if (val := getattr(device, f"usb_{port_number}_power", None)) is not None:
            rows.append((
                f"USB {port_number.upper()} Power:", f"{val} W",
            ))
        if (val := getattr(device, f"usb_{port_number}_voltage", None)) is not None:
            rows.append((
                f"USB {port_number.upper()} Voltage:", f"{val} V",
            ))
        if (val := getattr(device, f"usb_{port_number}_current", None)) is not None:
            rows.append((
                f"USB {port_number.upper()} Current:", f"{val} A",
            ))
    if (val := getattr(device, "battery_percentage", None)) is not None:
        rows.append((
            "Battery Percentage:", f"{device.battery_percentage}%",
        ))
    if (val := getattr(device, "temperature", None)) is not None:
        rows.append((
            "Temperature:", f"{val} C" ,
        ))

    for label, val in rows:
        grid.add_row(label, val)

    return grid


def device_state_callback() -> None:
    """State change callback executed on state change of the device."""

    async def print_state_change() -> None:

        global device  # noqa: PLW0602

        await print_str(
            Panel(
                render_device_state(device),
                title="[yellow]Remote State Change[/yellow]",
                border_style="yellow",
                expand=False,
            ),
        )

    asyncio.run_coroutine_threadsafe(print_state_change(), asyncio.get_running_loop())


async def main() -> None:  # noqa: C901, PLR0912
    """
    Demonstration program.

    This program prompts the user to connect to a device and then
    provides an interactive interface for sending commands and
    polling information from the device.
    """

    global device  # noqa: PLW0603

    log_level = (
        logging.DEBUG
        if await async_prompt_bool("Show debug info? [Y/N]?", default=True)
        else logging.INFO
    )
    logging.basicConfig(
        level=log_level,
        format="%(message)s",
        datefmt="[%X]",
        handlers=[RichHandler(console=console, rich_tracebacks=True)],
    )

    # Look for devices
    devices: list = []
    while not devices:
        wait_task = asyncio.create_task(
            background_progress("[cyan]Looking for devices...", 5),
        )
        devices = await discover_devices()
        await wait_task

    ble_device = await async_prompt_dict(
        "Select device to connect to!",
        {f"{d.name} ({d.address})": d for d in devices},
    )

    device_class = await async_prompt_dict(
        "Select device model!",
        MODELS,
    )

    device = device_class(ble_device)
    await print_str("[green]Connecting to device...")
    await device.connect()

    # Subscribe to state changes
    device.add_callback(device_state_callback)

    # Prompt user for action once connected
    while True:

        action = Actions(
            await async_prompt_dict(
                "What action would you like to perform?",
                {x.value: x.value for x in Actions},
            ),
        )
        match action:

            # View device state
            case Actions.VIEW:
                await print_str(
                    Panel(
                        render_device_state(device),
                        title="[green]Remote State Change[/green]",
                        border_style="green",
                        expand=False,
                    ),
                )

            # View detailed device state
            case Actions.VIEW_DETAILS:
                await print_str(device)

            # Poll device state
            case Actions.POLL:
                result = (str(await device.get_status_update())
                    if hasattr(device, "get_status_update")
                    else "Not supported on this device!"
                )
                await print_str(result)

            # Turn AC output on
            case Actions.AC_ON:
                if not hasattr(device, "turn_ac_on"):
                    await print_str("Not supported on this device!")
                else:
                    await device.turn_ac_on()

            # Turn AC output off
            case Actions.AC_OFF:
                if not hasattr(device, "turn_ac_off"):
                    await print_str("Not supported on this device!")
                else:
                    await device.turn_ac_off()

            # Turn DC output on
            case Actions.DC_ON:
                if not hasattr(device, "turn_dc_on"):
                    await print_str("Not supported on this device!")
                else:
                    await device.turn_dc_on()

            # Turn DC output off
            case Actions.DC_OFF:
                if not hasattr(device, "turn_dc_off"):
                    await print_str("Not supported on this device!")
                else:
                    await device.turn_dc_off()

            # Exit
            case Actions.EXIT:
                break


    await print_str("[green]Goodbye :)")


if __name__ == "__main__":
    asyncio.run(main())
