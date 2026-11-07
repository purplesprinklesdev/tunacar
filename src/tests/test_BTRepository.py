# Tests the BTRepository through the API
import re
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import pytest
from elm import Elm

import api
import defaults
from src.data import DataTypes
from src.data.UnitSystem import metric

Q_ = metric.Quantity

ECU_RESPONSE_HEADER = "7E8"  # response address for the engine ECU (request 7E0)
_DTC_RE = re.compile(r"^[PCBU][0-3][0-9A-F]{3}$")

def dtc_to_hex(code: str) -> str:
    """'P0143' -> '0143', 'C0123' -> '4123', 'U0100' -> 'C100'."""
    code = code.upper()
    if not _DTC_RE.match(code):
        raise ValueError(f"not a valid DTC: {code}")
    system = "PCBU".index(code[0])
    return f"{(system << 2) | int(code[1]):X}{code[2:]}"


def build_dtc_answer(codes, mode: int = 0x03) -> str:
    """Emulator answer for modes 03 / 07 / 0A, CAN style: <mode+0x40> <count> <DTC pairs>."""
    if len(codes) > 255:
        raise ValueError("count byte holds at most 255 codes")
    payload = [mode + 0x40, len(codes)]
    for code in codes:
        payload += bytes.fromhex(dtc_to_hex(code))
    return "<answer>" + " ".join(f"{b:02X}" for b in payload) + "</answer>"


def extract_codes(result):
    return [code.upper() for code, _desc in result]

def build_answer(
    mode: int,
    pid: int,
    data: Sequence[int],
    header: str = ECU_RESPONSE_HEADER,
) -> str:
    """Build an emulator XML answer for a single-frame OBD response.

    mode: request mode, e.g. 0x01 (the response mode byte is mode + 0x40)
    pid:  one-byte PID, e.g. 0x0D
    data: raw data bytes, e.g. [60]
    """
    payload = bytes([mode + 0x40, pid]) + bytes(data)
    # The README says <data> isn't auto-converted to multiframe if longer than
    # 7 bytes, so this only builds single frames.
    if len(payload) > 7:
        raise ValueError(f"payload is {len(payload)} bytes; single frame max is 7")
    hex_payload = " ".join(f"{b:02X}" for b in payload)
    return (
        f"<header>{header}</header>"
        f"<size>{len(payload):02X}</size>"
        f"<data>{hex_payload}</data>"
    )

@pytest.fixture(scope="session", autouse=True)
def emulator():
    """Start an ELM327 emulator in the 'car' scenario and yield it."""
    emu = Elm(batch_mode=True, net_port=defaults.DEBUG_PORT)
    emu.set_sorted_obd_msg("car")
    with emu:
        time.sleep(0.2) # gives the emulator time to initialize
        api.bt_open(debug=True)
        yield emu
        api.bt_close()


@dataclass(frozen=True)
class PidSpec:
    key: str                          # name in emulator.answer / ObdMessage
    mode: int
    pid: int
    encode: Callable[[float], bytes]  # physical value -> raw data bytes


def _u8(x: float) -> bytes:
    n = round(x)
    if not 0 <= n <= 255:
        raise ValueError(f"{n} doesn't fit in one byte")
    return bytes([n])


def _u16(x: float) -> bytes:
    n = round(x)
    if not 0 <= n <= 0xFFFF:
        raise ValueError(f"{n} doesn't fit in two bytes")
    return n.to_bytes(2, "big")

PIDS = {
    "SPEED":        PidSpec("SPEED",        0x01, 0x0D, lambda kph: _u8(kph)),             # A km/h
    "RPM":          PidSpec("RPM",          0x01, 0x0C, lambda rpm: _u16(rpm * 4)),        # (256A+B)/4
    "COOLANT_TEMP": PidSpec("COOLANT_TEMP", 0x01, 0x05, lambda c: _u8(c + 40)),            # A-40
    "THROTTLE_POS": PidSpec("THROTTLE_POS", 0x01, 0x11, lambda pct: _u8(pct * 255 / 100)), # A*100/255
    "ENGINE_LOAD":  PidSpec("ENGINE_LOAD",  0x01, 0x04, lambda pct: _u8(pct * 255 / 100)), # A*100/255
}

def set_pid(emulator, name: str, value: float) -> None:
    """Force the emulator to answer PID `name` with the encoding of `value`."""
    spec = PIDS[name]
    emulator.answer[spec.key] = build_answer(spec.mode, spec.pid, spec.encode(value))

@pytest.mark.parametrize("codes", [
    ["P0143"],
    ["P0143", "P0196", "P0234"],            # fits in a single CAN frame
    ["P0143", "P0196", "P0234", "P0420"],   # needs a multi-frame response
    ["C0123", "B0001", "U0100"],            # other code systems
])

def test_read_dtcs(emulator, codes):
    emulator.answer["GET_DTC"] = build_dtc_answer(codes)
    result = api.get_dtc()
    print(result)

    assert extract_codes(result) == codes


def test_read_dtcs_none(emulator):
    emulator.answer["GET_DTC"] = build_dtc_answer([])
    result = api.get_dtc()
    assert extract_codes(result) == []


def test_clear_dtcs(emulator):
    api.clear_dtc()
    result = api.get_dtc()
    assert extract_codes(result) == []

@pytest.mark.parametrize("target_speed", [0, 30, 60])
def test_read_instant_vehicle_speed(emulator, target_speed):
    assert emulator is not None

    set_pid(emulator, "SPEED", target_speed)

    result = api.request_instant(DataTypes.Speed())

    assert result is not None

    assert result.to('kph').magnitude == target_speed
