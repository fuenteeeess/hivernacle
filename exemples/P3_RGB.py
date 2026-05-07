from machine import Pin,PWM
from time import sleep

# Leds
led_r = Pin(1, Pin.OUT)
led_g = Pin(2, Pin.OUT)
led_b = Pin(42,Pin.OUT)

pwm_r = PWM(led_r)
pwm_r.freq(500)

pwm_g = PWM(led_g)
pwm_g.freq(500)

pwm_b = PWM(led_b)
pwm_b.freq(500)

# Blanco
value_r = 255 * 4 # 0-255
value_g = 255 * 4 # 0-255
value_b = 255 * 4 # 0-255

try:
    while True:
        # Ciclo de trabajo 0-1023
        pwm_r.duty(value_r)
        pwm_g.duty(value_g)
        pwm_b.duty(value_b) 
        sleep(0.1)
except error:
    print(error)

finally:
    pwm_r.deinit()# deshabilita el pwm
    led_r.init(mode=Pin.OUT) # reinicializa el modo del pin
    led_r.off # apaga el led
    
    pwm_g.deinit()
    led_g.init(mode=Pin.OUT)
    led_g.off
    
    pwm_b.deinit()
    led_b.init(mode=Pin.OUT)
    led_b.off()
