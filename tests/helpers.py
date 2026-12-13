"""Helpers for the test.

.. moduleauthor:: Harvey Lelliott (flip-dots) <harveylelliott@duck.com>

"""

import asyncio
import io
import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Self, Union
from unittest import mock

from bleak import BleakClient
from bleak.exc import BleakError
from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData
from cryptography.hazmat.primitives.asymmetric.ec import (
    SECP256R1,
    EllipticCurvePrivateKey,
    derive_private_key,
)

from construct import (  # type: ignore[import-untyped]  # construct ships no type stubs
    Container,
)

from SolixBLE.cli import Console
from SolixBLE.const import FALLBACK_TZ, UUID_IDENTIFIER
from SolixBLE.constructs import Composer, Packet, PacketCommand, PacketPattern
from SolixBLE.device import SolixBLEDevice
from SolixBLE.protocols import EcdhPath, Keys, NegotiatedSession
from SolixBLE.utilities import _to_bytes
from tests.const import (
    MOCK_BLE_DEVICE,
    NEGOTIATION_RESPONSES_SOLIX,
    SOLIX_TEST_PRIVATE_KEY,
)

_LOGGER = logging.getLogger(__name__)


@dataclass
class RequestResponse:
    """
    Internal data class used by MockDevice to keep track of which
    requests have been executed and what the correct response to
    the request is.
    """

    name: str
    """
    Name of request to produce more useful error messages.
    """

    expected: Union[bytes, None]
    """
    The bytes expected by this request. Use none to accept any bytes.
    """

    response: list[bytes]
    """
    The bytes (if any) that should be sent in response to a matching request.
    """

    called: bool = field(default=False)
    """
    Has this request been fulfilled.
    """

    refuse: bool = field(default=False)
    """
    Drop the connection instead of responding, as a device does when it
    refuses a request.
    """

    refuse_during_write: bool = field(default=False)
    """
    Drop the connection before the refused write returns, so the write
    raises as bleak's does.
    """


class MockDevice:
    """
    Class designed to emulate the behavior of an Anker device.

    This is designed to be used as a context manager and allows for the
    easy defining of expected requests and the appropriate responses as
    well as built in assertions for checking that all the requests were
    made.

    This implementation is a tad cursed to allow us to test some strange
    edge cases that seem to keep popping up.
    """

    def __init__(self) -> None:
        """Initialise mock device."""

        # Tuple used to keep track of all the bleak clients that have been
        # created. Each tuple contains the client, the clients disconnect
        # callbacks, and the clients notification callbacks
        self._mock_bleak_clients: list[
            tuple[BleakClient, list[Callable], list[Callable]]
        ] = []

        # This is the result of the mock.patch and used to return our
        # modified bleak client when establish connection is called
        self._establish = None

        # This is the function we are patching so instead of an actual
        # bleak client its getting our mocked one
        self._patcher = mock.patch("SolixBLE.device.establish_connection")

        # List of assertions (requests and responses) we expect to be made
        self._assertions: list[RequestResponse] = []

        # The most freshly created mock bleak client
        self._current_mock_bleak_client = None

        # The position of the next request we expect to get in the list
        # of assertions
        self._position = 0

        # The value that all our mocked bleak clients will return for
        # client.is_connected. This can be changed dynamically
        self._is_connected = True

        # The GATT UUIDs the module under test subscribed to and wrote to
        self.notify_uuids: list[str | bytes] = []
        self.write_uuids: list[str | bytes] = []

        # Every packet the module under test wrote, in order
        self.writes: list[bytes] = []

        # Set by a refusal so the next connection succeeds again
        self._connect_next = False

    def new_connection_mock(self):
        """
        Executing this causes all new bleak clients created using
        establish_connection to be our mocked versions.
        """

        def custom_init(*args, **kwargs):
            """
            This function is used to create new mock bleak clients whenever
            establish_connection is called.
            """
            _LOGGER.debug(f"New mock bleak client created with '{args}', '{kwargs}'!")

            # A device that refused the last connection accepts the next one
            if self._connect_next:
                self._is_connected = True
                self._connect_next = False

            # We give it a name so we can tell the difference between them in logs
            mock_bleak_client = mock.AsyncMock(
                name=f"bleak_client_{len(self._mock_bleak_clients)}"
            )

            # Set functions/properties
            mock_bleak_client.write_gatt_char.side_effect = self.write_gatt_char
            mock_bleak_client.start_notify.side_effect = self.start_notify
            type(mock_bleak_client).is_connected = mock.PropertyMock(
                side_effect=lambda: self._is_connected
            )

            # Add it to the list of all bleak clients
            self._mock_bleak_clients.append(
                (mock_bleak_client, [kwargs["disconnected_callback"]], [])
            )

            # Set this as the most current bleak client and return it
            self._current_mock_bleak_client = mock_bleak_client
            return mock_bleak_client

        # Use custom_init to manufacture all new bleak clients
        self._establish.side_effect = custom_init

    async def __aenter__(self):
        """Enter the context. Patches establish_connection so all new clients are mocks."""
        self._establish = self._patcher.start()
        self.new_connection_mock()
        return self

    def new_connection_error(self, side_effect: Any):
        """
        Executing this causes all new bleak clients created using
        establish_connection to trigger this side effect.

        :param side_effect: Side effect to trigger (e.g exception).
        """
        if self._establish is None:
            raise ValueError("Context manager not active!")
        self._establish.side_effect = side_effect

    def allow_connect(self):
        """
        Set is_connected of all mocked bleak clients to True.
        """
        self._is_connected = True

    def disconnect(self) -> None:
        """
        Set is_connected of all mocked bleak clients to False and
        trigger call on_disconnect callbacks.
        """
        self._is_connected = False
        for bleak_client, dc_callbacks, _ in self._mock_bleak_clients:
            for callback in dc_callbacks:
                callback(bleak_client)

    def expect_ordered(
        self, value: Union[bytes, None] = None, response: list[bytes] = []
    ):
        """
        Expect an ordered request to be made to the mock device with
        the specified value and optionally respond with bytes.

        If an unexpected or out of order request is made an error will be
        raised.

        :param value: Expected bytes value or None to accept any.
        :param response: List of bytes to respond with.
        """
        self._assertions.append(
            RequestResponse(
                name=f"num {len(self._assertions)}", expected=value, response=response
            )
        )

    def refuse_after(
        self,
        value: bytes | None = None,
        *,
        during_write: bool = False,
    ) -> None:
        """
        Expect an ordered request and drop the connection when it is made.

        Nothing is answered, as a device does when it refuses a request. The
        next connection made to the mock device succeeds.

        :param value: Expected bytes value or None to accept any.
        :param during_write: Drop before the write returns, so it raises.
        """
        self._assertions.append(
            RequestResponse(
                name=f"num {len(self._assertions)} (refused)",
                expected=value,
                response=[],
                refuse=True,
                refuse_during_write=during_write,
            ),
        )

    def expect_ordered_all(self, requests: list[RequestResponse]):
        """
        Expect an list of requests.

        If an unexpected or out of order request is made an error will be
        raised.

        :param request_response: Expected request and/or response.
        """
        self._assertions.extend(requests)

    async def start_notify(self, uuid: bytes, callback: Callable):
        """
        Patched version of the bleak clients start_notify function
        which will add the callback to the currently active bleak
        client only.

        :param uuid: The UUID the module under test wants notifications of.
        :param callback: The callback the module under test wants executed.
        """
        self.notify_uuids.append(uuid)
        for client, _, n_callbacks in self._mock_bleak_clients:
            if client is self._current_mock_bleak_client:
                n_callbacks.append(callback)

    async def send_data(self, data: list[bytes]) -> None:
        """
        Write the specified data as a notification to all clients
        registered callbacks.

        :param data: Data to send.
        """

        for client, _, n_callbacks in self._mock_bleak_clients:
            for callback in n_callbacks:
                for packet in data:
                    _LOGGER.debug(
                        f"Mock device sending '{packet.hex()}' to client '{client}' for callback '{callback}'..."
                    )
                    # Handle is not used
                    await callback(None, packet)

                # Wait between sending
                await asyncio.sleep(0.1)

    async def write_gatt_char(
        self, char_specifier: str, data: bytes, response: bool = False
    ):
        """
        Patched version of the bleak clients write_gatt_char function
        which will raise an error if the data is not expected and
        will respond with the value to all bleak clients with callbacks
        set if a response is set.

        :param char_specifier: Not used, would be the UUID the module wants to write to.
        :param data: The data the module wants to write.
        :param response: Not used. Bool of if the module wants a response to its write.
        """
        _LOGGER.debug(f"Mock device has received data: '{data.hex()}'")
        self.write_uuids.append(char_specifier)

        # Find the request/response for this write
        request_response = None
        try:
            request_response = self._assertions[self._position]
        except IndexError:
            print(self._assertions)
            assert (
                False
            ), f"Received an unexpected request '{data.hex()}'. Number: {self._position+1}, Num expected: {len(self._assertions)}"

        if request_response.expected is not None:
            # Assert it matches
            assert (
                request_response.expected == data
            ), f"Expected bytes {request_response.expected.hex()}' for request '{request_response.name}' ({self._position+1}) but got '{data.hex()}'!"

        # Increment position
        self._position = self._position + 1
        request_response.called = True
        self.writes.append(bytes(data))

        # A refused request drops the connection and answers nothing
        if request_response.refuse:
            self.disconnect()
            self._connect_next = True
            if request_response.refuse_during_write:
                msg = "disconnected"
                raise BleakError(msg)
            return

        # Wait a little
        await asyncio.sleep(0.1)

        # If no response return
        if request_response.response is None:
            return

        # Respond with data to all clients on all callbacks
        await self.send_data(request_response.response)

    def check_assertions(self):
        """
        Check that all specified requests have been made by the module.
        """
        for i, item in enumerate(self._assertions):
            assert (
                item.called
            ), f"Request '{item.name}' ({i}) with expected bytes '{item.expected.hex()}' was not called!"

    async def __aexit__(self, *exc):
        """
        Exit context. Stops patching establish_connection.
        """
        self._patcher.stop()
        return False


def make_advertisement(
    manufacturer_data: dict[int, bytes] | None = None,
    service_uuids: list[str] | None = None,
    local_name: str | None = None,
    service_data: dict[str, bytes] | None = None,
) -> AdvertisementData:
    """
    Build a bleak scan result with the given fields.

    :param manufacturer_data: Manufacturer data by company identifier.
    :param service_uuids: Advertised service UUIDs.
    :param local_name: Advertised local name.
    :param service_data: Service data by service UUID.
    """
    return AdvertisementData(
        local_name=local_name,
        manufacturer_data=manufacturer_data or {},
        service_data=service_data or {},
        service_uuids=service_uuids or [],
        tx_power=None,
        rssi=-60,
        platform_data=(),
    )


def scanner_reporting(results: list[tuple[BLEDevice, AdvertisementData]]) -> type:
    """
    Return a stand-in for BleakScanner that reports the given scan results.

    The results are passed to the detection callback as soon as the scanner
    is entered, as a real scanner would while it runs.

    :param results: Pairs of device and scan result to report.
    """

    class _Scanner:

        def __init__(
            self, callback: Callable[[BLEDevice, AdvertisementData], None],
        ) -> None:
            self._callback = callback

        async def __aenter__(self) -> Self:
            for device, advertisement in results:
                self._callback(device, advertisement)
            return self

        async def __aexit__(self, *exc: object) -> bool:
            return False

    return _Scanner


def install_session_keys(device: SolixBLEDevice, secret: bytes) -> None:
    """
    Give a device the session keys an ECDH negotiation derives from a secret.

    The device keeps its current session (or starts one on its class's outer
    protocol) and its path holds ``secret[:16]`` as the key and
    ``secret[16:32]`` as the IV, as after a real key exchange. An empty
    secret leaves the keys as they are.

    :param device: Device under test.
    :param secret: The 32-byte ECDH shared secret, or empty.
    """
    if device._session is None:
        device._session = NegotiatedSession(device._outer_class(), device)
    if device._session.path is None:
        device._session.path = EcdhPath()
    if secret:
        device._session.path.keys = Keys.parse(secret)


#: Client UUID and token reported by RecordingLink.
RECORDING_CLIENT_ID = "b2dc0b17-b75d-4abf-ba6e-ec7c997c23e7"


class RecordingLink:
    """
    Stand-in for the device a negotiation runs on.

    Every packet the negotiation sends is recorded as a tuple of pattern,
    cmd and parameters, with each parameter value resolved to bytes the way
    the device resolves it. The clock, time zone, client id and private key
    are fixed so the recorded bytes are reproducible.
    """

    _UUID_STRING = RECORDING_CLIENT_ID
    _client_token = RECORDING_CLIENT_ID

    def __init__(self) -> None:
        """Initialise with nothing sent."""

        # Every packet sent, in order, as (pattern, cmd, parameters)
        self.sent: list[tuple[str, str, dict[str, bytes]]] = []

    async def _send_packet(
        self, channel: int, command: Container, parameters: dict[str, Any],
        **kwargs: Any,  # noqa: ANN401
    ) -> None:
        """
        Record a packet instead of sending it.

        :param channel: Channel of the packet.
        :param command: The command's fields.
        :param parameters: Parameters by tag, values may be lambdas taking self.
        """
        pattern = PacketPattern.build({"composer": Composer.REPLY, "channel": channel})
        self.sent.append((pattern.hex(), PacketCommand.build(command).hex(), {
            tag: _to_bytes(data=item["value"], **kwargs | { "self": self })
            for tag, item in parameters.items()
        }))

    def _timestamp(self) -> bytes:
        """Return a fixed timestamp."""
        return bytes.fromhex("42ad8c69")

    def _timezone_offset(self) -> bytes:
        """Return a fixed UTC offset of zero seconds west."""
        return bytes(4)

    def _posix_timezone(self) -> str:
        """Return the fallback POSIX time zone."""
        return FALLBACK_TZ

    def _generate_private_key(self) -> EllipticCurvePrivateKey:
        """Return the key derived from the fixed private value."""
        return derive_private_key(
            int.from_bytes(bytes.fromhex(SOLIX_TEST_PRIVATE_KEY), byteorder="big"),
            SECP256R1(),
        )


async def feed_negotiation(
    session: NegotiatedSession, replies: list[tuple[str, str]],
) -> None:
    """
    Feed a negotiation session decrypted device replies in order.

    :param session: Session under test.
    :param replies: Pairs of command and plaintext payload, both as hex.
    """
    for cmd, plaintext in replies:
        await session.on_plaintext(frame_header(cmd), bytes.fromhex(plaintext))


def build_frame(pattern: str, cmd: str, payload: bytes = b"") -> bytes:
    """
    Build a frame from its header bytes as written on the wire.

    :param pattern: The 3-byte pattern as hex (e.g. ``03010f``).
    :param cmd: The 2-byte command as hex (e.g. ``c402``).
    :param payload: The payload bytes.
    :returns: The whole frame, checksum included.
    """
    header = PacketPattern.parse(bytes.fromhex(pattern))
    command = PacketCommand.parse(bytes.fromhex(cmd))
    return Packet.build({
        "composer": header.composer,
        "channel": header.channel,
        "fragmented": command.fragmented,
        "encrypted": command.encrypted,
        "msgtype": command.msgtype,
        "payload_bytes": payload,
    })


def frame_header(cmd: str, pattern: str = "030001") -> Container:
    """
    Return the parsed header of a frame, as the device hands it on.

    :param cmd: The 2-byte command as hex (e.g. ``4801``).
    :param pattern: The 3-byte pattern as hex.
    :returns: The parsed packet, with an empty payload.
    """
    return Packet.parse(build_frame(pattern, cmd))


def console_seeing_c300(token: str | None = None) -> Console:
    """
    Return a console whose scanner finds the mock device.

    It reports the device as a negotiating Anker device without a
    manufacturer record.

    :param token: Client token for the console.
    """
    advertisement = make_advertisement(service_uuids=[UUID_IDENTIFIER])
    return Console(
        scanner=scanner_reporting([(MOCK_BLE_DEVICE, advertisement)]),
        token=token,
        reply_wait=0,
    )


async def connect_console(console: Console, mock_bluetooth: MockDevice) -> list[str]:
    """
    Scan and connect the console to the mock device as a C300.

    The mock answers with the recorded negotiation.

    :param console: Console under test, from console_seeing_c300.
    :param mock_bluetooth: The active mock device.
    :returns: What the connect command printed.
    """
    for expected, responses in NEGOTIATION_RESPONSES_SOLIX.items():
        mock_bluetooth.expect_ordered(
            bytes.fromhex(expected),
            [bytes.fromhex(response) for response in responses],
        )
    await console.run_line("scan 0")
    return await console.run_line("connect 0 C300")


def negotiation_steps_through(
    responses: dict[str, list[str]], stop_after: int,
) -> list[tuple[bytes, list[bytes]]]:
    """
    Return a recorded negotiation's steps, up to and including one request.

    Use to script a :class:`MockDevice` through a prefix of a recorded
    negotiation (e.g. up to the clock/time zone exchange), before swapping in
    a substitute reply for whatever request comes next.

    :param responses: Maps a sent frame's bytes (as hex) to its replies
        (as hex), in order, e.g. NEGOTIATION_RESPONSES_PRIME.
    :param stop_after: The request's message (e.g. ``Negotiation.GET_AES_KEY``)
        to stop after, inclusive.
    """
    steps = []
    for sent, replies in responses.items():
        steps.append((bytes.fromhex(sent), [bytes.fromhex(reply) for reply in replies]))
        if Packet.parse(bytes.fromhex(sent)).message == stop_after:
            break
    return steps


class TerminalBuffer(io.StringIO):
    """
    Text written to a terminal, kept for a test to read.

    It reports itself as a terminal, so output meant for one (colour
    codes) is written to it.
    """

    def isatty(self) -> bool:
        """Report a terminal."""
        return True
