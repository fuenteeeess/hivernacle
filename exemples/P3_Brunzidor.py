from machine import Pin
from time import sleep

buzz = Pin(12, Pin.OUT)
buzz.off()

# Entrada para activar la alarma
button = Pin(17, Pin.IN, Pin.PULL_UP)

def ring(timeOn, timeOff):
    buzz.on()
    sleep(timeOn)
    
    buzz.off()
    sleep(timeOff)

try:
    while True:
        if button.value() == 0:
                ring(0.1, 0.25)
finally:
    buzz.off()
