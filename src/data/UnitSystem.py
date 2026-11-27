
import pint

metric = pint.UnitRegistry(system='mks')
us = pint.UnitRegistry(system='US')

def to_metric(q, units=None):
    if units is not None:
        return metric.Quantity(q.to(units).magnitude, units)
    return metric.Quantity(q.magnitude, str(q.units))

def to_us(q, units=None):
    if units is not None:
        return us.Quantity(q.to(units).magnitude, units)
    return us.Quantity(q.magnitude, str(q.units))
