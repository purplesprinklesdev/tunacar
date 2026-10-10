from enum import Enum

class UnitSystem(Enum):
    OBD = 0         # Units that the car uses
    METRIC = 1
    US_CUSTOMARY = 2
    ABSTRACT = 3    # Things like PERCENT
