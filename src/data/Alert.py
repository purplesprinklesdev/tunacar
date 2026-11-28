from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from pint import Quantity

from .DataTypes import Alertable


# For when values are too low vs too high
class AlertType(Enum):
    LOW = 'low'
    HIGH = 'high'

class AlertCriticality(Enum):
    CRITICAL = 'critical'
    NONCRITICAL = 'noncritical'

@dataclass
class Alert:
    data_type: type[Alertable]
    alert_type: AlertType
    criticality: AlertCriticality
    value: Quantity
    safe_range: tuple[Quantity, Quantity]
    timestamp: datetime
