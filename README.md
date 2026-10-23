# TunaCar

Somethign something

## OBD-II Connection Setup

Ensure at least the electrical systems of the car are on 

Through `bluetoothctl`:
`scan`
`pair`
`trust`

(optional?)
bind to rfcomm channel 1
	`sudo rfcomm bind 0 [MAC] 1`

Then try the test script `bluetoothOBD.py`
