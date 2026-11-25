from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from pint import Quantity

from .DataTypes import Alertable


# For when values are too low vs too high
# Not sure if we need this, could remove or replace with how critical alert is
class AlertType(Enum):
    LOW = "low"
    HIGH = "high"


@dataclass
class Alert:
    data_type: type[Alertable]
    alert_type: AlertType
    value: Quantity
    safe_range: tuple[Quantity, Quantity]
    timestamp: datetime
