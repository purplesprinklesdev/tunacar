import obd
from obd import OBDCommand
from obd.protocols import ECU


def tire_pressure_decoder(messages):
    d = messages[0].data
    # strip 0x62 + 2-byte DID
    payload = d[3:]

    raw = payload[0]
    psi = (raw / 4) * obd.Unit.psi
    return psi.to('bar')

def odometer_decoder(messages):
    d = messages[0].data
    # strip 0x41 (mode+0x40) and 0xA6 (PID)
    payload = d[2:6]

    if len(payload) < 4:
        return None

    raw = int.from_bytes(payload, "big")
    return (raw / 10.0) * obd.Unit.km

# Tire Parameters
# https://pelican.clutch.engineering/cars/nissan/altima/parameters#g-tires
TIRE_FL = OBDCommand(
    "TIRE_PRESSURE_FL",
    "Front left tire pressure",
    b"220201",
    4,
    tire_pressure_decoder,
    ECU.ALL,
    False,
    header=b"758",     # can also try 743
)

TIRE_FR = OBDCommand(
    "TIRE_PRESSURE_FR",
    "Front right tire pressure",
    b"220202",
    4,
    tire_pressure_decoder,
    ECU.ALL,
    False,
    header=b"758",     # can also try 743
)

TIRE_RR = OBDCommand(
    "TIRE_PRESSURE_RR",
    "Rear right tire pressure",
    b"220203",
    4,
    tire_pressure_decoder,
    ECU.ALL,
    False,
    header=b"758",     # can also try 743
)

TIRE_RL = OBDCommand(
    "TIRE_PRESSURE_RL",
    "Rear left tire pressure",
    b"220204",
    4,
    tire_pressure_decoder,
    ECU.ALL,
    False,
    header=b"758",     # can also try 743
)

# Odometer
# https://pelican.clutch.engineering/cars/nissan/altima/parameters#odometer-odosae-j1979supported
ODOMETER = OBDCommand(
    "ODOMETER",
    "Odometer",
    b"01A6",
    6,
    odometer_decoder,
    ECU.ALL,
    False,
    header=b"7E0",
)
