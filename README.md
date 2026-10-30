# TunaCar

Somethign something

## OBD-II Connection Setup

Ensure at least the electrical systems of the car are on 

Through `bluetoothctl`:
`scan`
`pair`
`trust`

Outside of `bluetoothctl`:
bind to rfcomm channel
	`sudo rfcomm bind 0 [MAC] 1`

Then try the test script `test/bluetoothOBD.py`
