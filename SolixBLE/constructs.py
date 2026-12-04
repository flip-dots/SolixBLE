"""Data structures of packets.

This module contains the byte structures used for encoding and
decoding the packet format used by Anker devices.

.. moduleauthor:: Harvey Lelliott (flip-dots) <harveylelliott@duck.com>

"""

import json
import operator
from enum import IntEnum
from functools import reduce
from typing import Any, Self

from construct import (  # type: ignore[import-untyped]  # construct ships no type stubs
    Adapter,
    BitsInteger,
    BitStruct,
    Bytes,
    Checksum,
    Const,
    Construct,
    Container,
    ExprAdapter,
    ExprValidator,
    Flag,
    GreedyBytes,
    GreedyRange,
    Hex,
    HexDump,
    If,
    Int8ub,
    Int8ul,
    Int16ul,
    Nibble,
    Optional,
    RawCopy,
    Rebuild,
    Struct,
    this,
)

from SolixBLE.utilities import _to_bytes


def _get_val(obj: Any, key: str, default: Any=None) -> Any:
    """
    Return value from dictionary, container, objects, or None.

    :param obj: Object to extract value from.
    :param key: The key or property to extract from the object.
    :param default: Default to return if not found.
    :returns: Found value or default.
    """
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)

class Channel(IntEnum):
    """Dispatch channel of a packet, the last byte of its pattern."""

    #: Negotiation requests, replies and the grant.
    NEGOTIATION = 0x01

    #: Session commands, replies and pushes.
    SESSION = 0x0F

    #: App session pushes and relayed replies.
    APP = 0x11


class Composer(IntEnum):
    """Module composer that built a packet, the middle byte of its pattern."""

    #: A reply, which echoes the request's pattern (requests carry ``00`` too).
    REPLY = 0x00

    #: A frame the device sends on its own (pushes, relayed replies, grants).
    SEND = 0x01


class Negotiation(IntEnum):
    """Negotiation message types on the negotiation channel, named after the app's."""

    #: ``ConnectCmd``, the opening request.
    CONNECT = 0x001

    #: Capability negotiation: the device's capability bits, MTU and auth method.
    NEGOTIATE_CAPABILITY = 0x003

    #: ``SetCapabilityCmd``: the method the client chose.
    SET_CAPABILITY = 0x005

    #: ``getPublicKey``: the ECDH key exchange.
    GET_PUBLIC_KEY = 0x021

    #: ``GetAesKeyCmd``: the clock, and the session key on the legacy AES path.
    GET_AES_KEY = 0x022

    #: Bind user: the client's account and the device serial.
    BIND_USER = 0x023

    #: ``getAuthentication``: registration of the client token.
    GET_AUTHENTICATION = 0x027

    #: ``getDeviceInfo``: the device's serial and MAC.
    GET_DEVICE_INFO = 0x029


def _to_enum(enum: type[IntEnum], value: int) -> int:
    """Return the enum member for a value, or the value itself if it has none."""
    try:
        return enum(value)
    except ValueError:
        return value


class IntEnumAdapter(Adapter):  # type: ignore[misc]  # construct ships no type stubs
    """Decode an integer as an :class:`~enum.IntEnum` member, unknown values as is.

    A plain construct ``Enum`` decodes to a string, which no longer compares
    equal to the integer; an ``IntEnum`` member does.
    """

    def __init__(self, subcon: Construct, enum: type[IntEnum]) -> None:
        """Adapt ``subcon``'s integer to members of ``enum``."""
        super().__init__(subcon)
        self.enum = enum

    def _decode(self, obj: int, _context: Container, _path: str) -> int:
        return _to_enum(self.enum, obj)

    def _encode(self, obj: int, _context: Container, _path: str) -> int:
        return int(obj)


PacketPattern = Struct(
    "family" / Const(0x03, Int8ub),
    "composer" / IntEnumAdapter(Int8ub, Composer),
    "channel" / IntEnumAdapter(Int8ub, Channel),
)
"""
Pattern of an Anker packet: ``03 <composer> <channel>``.

The channel is the module's dispatch key; the composer tells a frame the
device sends on its own from a reply. Both decode to their enum where one
exists (:class:`Channel`, :class:`Composer`), else to the integer.

Usage:
    .. code-block:: python
       :linenos:

        pattern = PacketPattern.parse(bytes.fromhex("03010f"))
        print(f"composer: {pattern.composer!r}, channel: {pattern.channel!r}")

"""

#: Bit of the 12-bit message type that marks a response.
RESPONSE_BIT = 0x800


def _encode_command(obj: Container, _: Container) -> dict[str, object]:
    """Return the command's bit fields from its message and response bit, or msgtype."""
    msgtype = _get_val(obj, "msgtype")
    if msgtype is None:
        response = RESPONSE_BIT if _get_val(obj, "response") else 0
        msgtype = _get_val(obj, "message") | response
    return {
        "fragmented": bool(_get_val(obj, "fragmented")),
        "encrypted": bool(_get_val(obj, "encrypted")),
        "reserved": 0,
        "response": bool(msgtype & RESPONSE_BIT),
        "message": msgtype & ~RESPONSE_BIT,
    }


PacketCommand = ExprAdapter(
    BitStruct(
        "fragmented" / Flag,
        "encrypted" / Flag,
        "reserved" / BitsInteger(2),
        "response" / Flag,
        "message" / BitsInteger(11),
    ),
    decoder=lambda obj, _: Container(
        fragmented=obj.fragmented,
        encrypted=obj.encrypted,
        response=obj.response,
        message=obj.message,
        msgtype=obj.message | (RESPONSE_BIT if obj.response else 0),
    ),
    encoder=_encode_command,
)
"""
Command of an Anker packet: link flags, the response bit and the message.

``fragmented`` (``0x80``) marks a fragment, whose payload opens with
index << 4 | total; ``encrypted`` (``0x40``) an encrypted/authorized link. A
response is the request's message with ``response`` set. ``msgtype`` is the
12-bit message type, response bit included (``c900`` is ``0x900``), and is
what replies and telemetry are matched on. It builds from either ``message``
and ``response`` or ``msgtype``.

Usage:
    .. code-block:: python
       :linenos:

        command = PacketCommand.parse(bytes.fromhex("c900"))
        print(f"message: {command.message:03x}, response: {command.response}")

        cmd_bytes = PacketCommand.build({"encrypted": True, "message": 0x005})

"""


def _decode_packet(p: Container, _: Container) -> Container:
    """Return the packet's fields; a negotiation message as a :class:`Negotiation`."""
    content = p.content.value
    channel = content.pattern.channel
    message = content.command.message
    if channel == Channel.NEGOTIATION:
        message = _to_enum(Negotiation, message)
    return Container(
        composer=content.pattern.composer,
        channel=channel,
        fragmented=content.command.fragmented,
        encrypted=content.command.encrypted,
        response=content.command.response,
        message=message,
        msgtype=content.command.msgtype,
        payload_bytes=content.payload_bytes,
    )


def _encode_packet(p: Container, _: Container) -> dict[str, object]:
    """Return the packet's structure from its fields."""
    return {
        "content": {
            "value": {
                "header": _to_bytes(_get_val(p, "header", "ff09")),
                "pattern": {
                    "composer": _get_val(p, "composer", Composer.REPLY),
                    "channel": _get_val(p, "channel"),
                },
                "command": p,
                "payload_bytes": _to_bytes(_get_val(p, "payload_bytes", b"")),
            },
        },
    }


Packet = ExprAdapter(

    # Structure of the packet
    Struct(

        # Bytes of packet excluding checksum
        "content" / RawCopy(
            Struct(

                # Header of the packet
                "header" / Hex(Const(bytes.fromhex("ff09"))),

                # Length of the entire packet
                "length" / Rebuild(Int16ul, lambda this: 10 + len(this.payload_bytes)),

                # Pattern of the packet: family, composer and channel
                "pattern" / PacketPattern,

                # Command of the packet: link flags, response bit and message
                "command" / PacketCommand,

                # Payload bytes of the packet (may be encrypted or fragmented)
                "payload_bytes" / HexDump(Bytes(lambda this: this.length - 10)),
            ),
        ),

        # XOR checksum of the packet
        "checksum" / Hex(Checksum(
            Int8ul,
            lambda data: reduce(operator.xor, data, 0),
            this.content.data,
        )),
    ),

    # Encoders and decoders which allow for direct access to the fields
    # (e.g packet.channel rather than packet.content.pattern.channel)
    decoder=_decode_packet,
    encoder=_encode_packet,
)
"""
Anker device packet.

This class represents a packet of an Anker device. Packets are made up of a
header, size, pattern, command, payload, and a checksum.

Structure: <Header 2B> <Size 2B> <Pattern 3B> <Command 2B> <Payload nB> <Checksum 1B>.

A parsed packet gives the pattern's ``composer`` and ``channel``
(:data:`PacketPattern`), the command's ``fragmented``, ``encrypted``,
``response``, ``message`` and ``msgtype`` (:data:`PacketCommand`), and the
``payload_bytes``. On the negotiation channel ``message`` is a
:class:`Negotiation` member. A packet builds from the same fields; the
composer defaults to :attr:`Composer.REPLY`, the flags to unset.

Usage:
    .. code-block:: python
       :linenos:

        packet = Packet.parse(packet_bytes)
        print(f"channel: {packet.channel!r}, msgtype: {packet.msgtype:03x}")

        packet_bytes = Packet.build({
            "channel": Channel.NEGOTIATION,
            "message": Negotiation.CONNECT,
            "payload_bytes": "a101a20200a303010000",
        })

"""

FragmentedPayload = Struct(

    # Fragment information
    "frag" / BitStruct(
        "index" / Nibble,
        "total" / Nibble,
    ),

    # The content of the payload
    "data" / GreedyBytes,
)
"""
Payload section of an Anker packet that is fragmented.

The "frag" section represents the fragmentation information of the payload.
This information is not always present in non-fragmented packets.

The "data" section represents the content of the fragment and may be encrypted.
The fragments must be re-assembled before decryption can begin.

This structure is used for re-assembling fragmented payloads only.

Structure: <Index 4b> <Total 4b> <Data nB>.

Usage:

    .. code-block:: python
       :linenos:

        frag_payload = FragmentedPayload.parse(payload_bytes)
        print(f"{frag_p.frag.index}/{frag_p.frag.total}: {frag_p.data}")

"""


class ParameterContainer(Container):
    """Subclass to allow for direct action on the parameter type."""

    @property
    def value_legacy(self) -> bytes:
        """Return the type byte prepended to the value bytes for non-typed values."""
        type_byte = self.type.to_bytes(1) if self.get("type") is not None else b""
        val_bytes = self.get("value") or b""
        return type_byte + val_bytes

    def to_dict(self, types: bool | None = None) -> dict[str, str]:  # noqa: FBT001
        """Return possible representations of the parameter in dict form.

        :param: Parameter to be interpreted.
        :types: Display parameter with type information (T=y, F=n, N=both).
        :returns: Dictionary of encodings to decoded values.
        """
        representation: dict[str, str] = {}

        # Representation where no type info is encoded
        p_bytes = self.value_legacy

        # Representation where first byte encodes type information
        p_bytes_t = bytes(self.value)

        if types is not True:
            representation.update({
                "bytes": str(p_bytes),
                "hex": p_bytes.hex(),
                "int": int.from_bytes(p_bytes, byteorder="little", signed=True),
                "uint": int.from_bytes(p_bytes, byteorder="little", signed=False),
                "length": len(p_bytes),
            })

        if types is not False:
            representation.update({
                "type (t)": self.type,
                "bytes (t)": str(p_bytes_t),
                "hex (t)": p_bytes_t.hex(),
                "int (t)": int.from_bytes(p_bytes_t, byteorder="little", signed=True),
                "uint (t)": int.from_bytes(p_bytes_t, byteorder="little", signed=False),
                "length (t)": len(p_bytes_t),
             })

        return representation


Parameter = ExprAdapter(
    Struct(

        # The key of the parameter (e.g a1, a2, ...)
        "key" / Hex(Bytes(1)),

        # The length of the parameter excluding the key
        "length" / Rebuild(
            Int8ul,
            lambda p: (1 if p.get("type") is not None else 0) + len(p.get("value") or b""),
        ),

        # Optional type of the parameter
        "type" / If(
            lambda p: p.get("type") is not None if p._building else p.length > 1,
            Int8ul,
        ),

        # Optional content of the parameter
        "value" / If(
            lambda p: (p.length - (1 if p.type is not None else 0)) > 0,
            HexDump(Bytes(lambda p: p.length - (1 if p.type is not None else 0))),
        ),
    ),
    decoder=lambda obj, _: ParameterContainer(obj),
    encoder=lambda obj, _: obj,
)
"""
Individual parameter of a payload of an Anker packet.

Paramaters contain a key (e.g a1, a2, ...), the length, optional
type information, and an optional content.

Structure: <Key 1B> <Length 1B> <Type 1B> <Content nB>.

The length value is the length of the entire parameter excluding the key.

This structure is only used as a part of the Parameters type for creating,
modifying, encoding, and decoding payloads.
"""


class ParameterDict(dict):
    """Subclass to allow for direct action on the paramaters type."""

    def __init__(self, *args, prefix: bytes | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.prefix = prefix

    @property
    def status(self) -> int | None:
        """Status byte of a reply, or None for a push."""
        return self.prefix[0] if self.prefix else None

    def diff(self, old: Self, types: bool | None = None) -> str:  # noqa: FBT001
        """
        Return changes from previous parameters to this in string representation.

        :param old: Previous entry to compare against.
        :param types: Display parameter with type information (T=y, F=n, N=both).
        """
        differences: dict[str, str] = {}

        changed = {k for k in old.keys() & self.keys() if old[k] != self[k]}
        added = self.keys() - old.keys()
        removed = old.keys() - self.keys()

        for k in sorted(changed | added | removed):

            # Parameter modified
            if k in changed:
                old_p = old[k].to_dict(types=types)
                new_p = self[k].to_dict(types=types)

                differences[k] = {
                    "state": "~",
                    **{f: f"{old_p[f]} -> {new_p[f]}" for f in old_p},
                }

            # Parameter added
            elif k in added:
                differences[k] = {
                    "state": "+",
                    **self[k].to_dict(types=types),
                }

            # Parameter removed
            elif k in removed:
                differences[k] = {
                    "state": "-",
                    **old[k].to_dict(types=types),
                }

        return json.dumps(differences, indent=4)

    def to_str(self, verbose: bool = False, types: bool | None = None) -> str:
        """
        Return string representation of potential parameter encodings.

        :param verbose: Return possible representations instead of plain bytes.
        :param types: Display parameter with type information (T=y, F=n, N=both).
        :returns: String representation of parameters.
        """
        # Parameters built to be sent are plain dicts, shown as they are
        if verbose:
            return json.dumps({
                k: p.to_dict(types) if isinstance(p, ParameterContainer) else str(p)
                for k, p in self.items()
            }, indent=4)
        return str({
            k: v.value_legacy.hex() if isinstance(v, ParameterContainer) else v
            for k, v in self.items()
        })

    def __str__(self) -> str:
        """Return string representation of potential parameter encodings."""
        return self.to_str()

STATUS_LIMIT = 0xA1
"""TLV tags start at ``0xa1``; a lower first byte is a reply's status."""

Parameters = ExprAdapter(
    Struct(

        # Optional status byte (replies only)
        "prefix" / If(
            lambda this: this._parsing or this.prefix is not None,
            Optional(ExprValidator(Bytes(1), lambda obj, _: obj[0] < STATUS_LIMIT)),
        ),

        # List of parameters
        "parameters" / GreedyRange(Parameter),
    ),
    decoder=lambda obj, _: ParameterDict(
        {p.key.hex(): p for p in obj.parameters},
        prefix=obj.prefix,
    ),
    encoder=lambda ps, _: {
        "prefix": getattr(ps, "prefix", None),
        "parameters": list(ps.values()) if isinstance(ps, dict) else ps,
    },
)
"""
Decoded parameters of the payload of an Anker packet.

The payload of Anker packets is made up of a list of
parameters. The payload of a reply starts with a status byte;
pushes have none.

Structure: <Prefix 1B> <Parameter 1 nB> ... <Parameter n nB>.

This structure is used to encode, decode, modify, and generate payloads.

Usage:

    .. code-block:: python
       :linenos:

        parameters = Parameters.parse(reassembled_payload)
        parameters["a1"] = Parameter({
            "key": "a1",
            "type": 12,
            "value": "00ff",
        })

        plaintext_payload = Parameters.build(parameters)

"""
