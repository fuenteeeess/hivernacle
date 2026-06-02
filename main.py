# pyright: reportMissingImports=false
# Referencia camara: https://www.instructables.com/How-to-Use-ESP32-CAM-With-MicroPython/
# Driver camara: https://github.com/lemariva/micropython-camera-driver
import gc
from machine import Pin, ADC, PWM, I2C, SoftI2C
from dht import DHT11
from time import sleep, ticks_ms
try:
    import ujson as json  # type: ignore
except ImportError:
    import json
try:
    import camera  # type: ignore
except ImportError:
    camera = None
import network
import socket

# Mapa de pines para Freenove ESP32-S3-WROOM CAM. La camara OV2640 reserva
# GPIO 4,5,6,7,8,9,10,11,12,13,15,16,17,18, asi que el resto de perifericos
# se mueven a GPIO libres (1-3, 14, 19-21, 38-42, 47-48).
DHT11_PIN = 14
LIGHT_SENSOR_PIN = 1        # ADC1_CH0
SOIL_MOISTURE_PIN = 2       # ADC1_CH1
PROXIMITY_SENSOR_PIN = 19
SPEAKER_PIN = 42            # Buzzer/zumbador
PROXIMITY_LED_PIN = 41
RGB_LED_RED_PIN = 38
RGB_LED_GREEN_PIN = 39
RGB_LED_BLUE_PIN = 40
I2C_SDA_PIN = 47
I2C_SCL_PIN = 21
I2C_LCD_ADDRESS = 0x27  # Common I2C address for 16x2 LCD

# Pines de la camara OV2640 en la Freenove ESP32-S3-WROOM CAM (datasheet oficial).
CAMERA_PIN_PWDN = -1
CAMERA_PIN_RESET = -1
CAMERA_PIN_XCLK = 15
CAMERA_PIN_SIOD = 4   # SDA del bus SCCB
CAMERA_PIN_SIOC = 5   # SCL del bus SCCB
CAMERA_PIN_VSYNC = 6
CAMERA_PIN_HREF = 7
CAMERA_PIN_PCLK = 13
CAMERA_PIN_D0 = 11
CAMERA_PIN_D1 = 9
CAMERA_PIN_D2 = 8
CAMERA_PIN_D3 = 10
CAMERA_PIN_D4 = 12
CAMERA_PIN_D5 = 18
CAMERA_PIN_D6 = 17
CAMERA_PIN_D7 = 16
CAMERA_XCLK_FREQ = 20000000


def setup_adc(pin_number):
    if pin_number is None:
        return None

    try:
        adc = ADC(Pin(pin_number))
        # Amplia el rango util del ADC para sensores alimentados a 3.3 V.
        if hasattr(adc, "atten") and hasattr(ADC, "ATTN_11DB"):
            adc.atten(ADC.ATTN_11DB)
        return adc
    except:
        return None

def setup_output_pin(pin_number):
    if pin_number is None:
        return None

    output_pin = Pin(pin_number, Pin.OUT)
    output_pin.off()
    return output_pin


def setup_rgb_led(red_pin, green_pin, blue_pin):
    """Initialize RGB LED with PWM control"""
    if red_pin is None or green_pin is None or blue_pin is None:
        return None
    
    led_red = Pin(red_pin, Pin.OUT)
    led_green = Pin(green_pin, Pin.OUT)
    led_blue = Pin(blue_pin, Pin.OUT)
    
    pwm_red = PWM(led_red)
    pwm_red.freq(500)
    
    pwm_green = PWM(led_green)
    pwm_green.freq(500)
    
    pwm_blue = PWM(led_blue)
    pwm_blue.freq(500)
    
    return {
        "pwm_r": pwm_red,
        "pwm_g": pwm_green,
        "pwm_b": pwm_blue,
    }


def set_rgb_color(rgb_pwm, r, g, b):
    """Set RGB LED color (0-255 for each channel)"""
    if rgb_pwm is None:
        return
    
    # PWM duty cycle is 0-1023, so multiply by 4 to convert from 0-255
    rgb_pwm["pwm_r"].duty(r * 4)
    rgb_pwm["pwm_g"].duty(g * 4)
    rgb_pwm["pwm_b"].duty(b * 4)


class LCD16x2I2C:
    """LCD 16x2 con expansor PCF8574 (backpack I2C tipico).

    Mapeo PCF8574 -> HD44780:
        P0=RS, P1=RW, P2=E, P3=Backlight, P4..P7=D4..D7
    """

    RS = 0x01
    EN = 0x04
    BACKLIGHT = 0x08

    def __init__(self, i2c1, address=0x27):
        self.i2c = i2c1
        self.addr = address
        self.backlight = self.BACKLIGHT
        self.enabled = False
        try:
            self.init_display()
            self.enabled = True
        except Exception as e:
            print("LCD I2C init failed:", e)

    def _write(self, value):
        self.i2c.writeto(self.addr, bytes([value & 0xFF]))

    def _pulse_enable(self, value):
        # Pulso E: 0 -> 1 -> 0 con el resto de bits estables.
        self._write(value & ~self.EN)
        sleep(0.0001)
        self._write(value | self.EN)
        sleep(0.0001)
        self._write(value & ~self.EN)
        sleep(0.0001)

    def _send_nibble(self, nibble, mode):
        data = (nibble & 0xF0) | mode | self.backlight
        self._write(data)
        self._pulse_enable(data)

    def _send(self, value, mode):
        self._send_nibble(value & 0xF0, mode)
        self._send_nibble((value << 4) & 0xF0, mode)

    def write_cmd(self, cmd):
        self._send(cmd, 0)
        # Clear y Home necesitan mas tiempo.
        if cmd in (0x01, 0x02):
            sleep(0.002)

    def write_char(self, char):
        self._send(ord(char), self.RS)

    def init_display(self):
        # Secuencia oficial HD44780 para entrar en modo 4 bits.
        sleep(0.05)
        self._write(self.backlight)
        sleep(0.001)

        self._send_nibble(0x30, 0)
        sleep(0.005)
        self._send_nibble(0x30, 0)
        sleep(0.005)
        self._send_nibble(0x30, 0)
        sleep(0.001)
        self._send_nibble(0x20, 0)  # cambia a 4 bits
        sleep(0.001)

        self.write_cmd(0x28)  # 4 bits, 2 lineas, 5x8
        self.write_cmd(0x08)  # display off
        self.write_cmd(0x01)  # clear
        self.write_cmd(0x06)  # entrada: incrementa cursor
        self.write_cmd(0x0C)  # display on, cursor off, blink off

    def set_backlight(self, on):
        self.backlight = self.BACKLIGHT if on else 0
        try:
            self._write(self.backlight)
        except Exception:
            pass

    def clear(self):
        if not self.enabled:
            return
        try:
            self.write_cmd(0x01)
        except Exception:
            pass

    def set_cursor(self, row, col):
        if not self.enabled:
            return
        try:
            addr = (0x80 if row == 0 else 0xC0) + col
            self.write_cmd(addr)
        except Exception:
            pass

    def print(self, text, row=0, col=0):
        if not self.enabled:
            return
        try:
            self.set_cursor(row, col)
            for char in text[:16]:
                self.write_char(char)
        except Exception:
            pass


temperature_humidity_sensor = DHT11(Pin(DHT11_PIN))
light_sensor = setup_adc(LIGHT_SENSOR_PIN)
soil_moisture_simulator = setup_adc(SOIL_MOISTURE_PIN)
proximity_sensor = Pin(PROXIMITY_SENSOR_PIN, Pin.IN)
speaker = setup_output_pin(SPEAKER_PIN)
proximity_led = setup_output_pin(PROXIMITY_LED_PIN)
rgb_led = setup_rgb_led(RGB_LED_RED_PIN, RGB_LED_GREEN_PIN, RGB_LED_BLUE_PIN)

# Initialize I2C for LCD display
i2c = None
lcd = None
try:
    # SoftI2C funciona en cualquier GPIO del S3 sin depender de buses HW concretos.
    i2c = SoftI2C(scl=Pin(I2C_SCL_PIN), sda=Pin(I2C_SDA_PIN), freq=100000)
    detected = []
    try:
        detected = i2c.scan()
        print("I2C dispositius detectats:", [hex(a) for a in detected])
    except Exception as scan_error:
        print("I2C scan failed:", scan_error)

    lcd_address = I2C_LCD_ADDRESS
    if detected:
        if lcd_address not in detected:
            for candidate in (0x27, 0x3F, 0x20, 0x38):
                if candidate in detected:
                    lcd_address = candidate
                    break
        print("Usant adreca LCD:", hex(lcd_address))
    else:
        print("No s'ha detectat cap dispositiu I2C; revisa cablejat i alimentacio (LCD a 5V).")

    lcd = LCD16x2I2C(i2c, lcd_address)
    if lcd.enabled:
        lcd.clear()
        lcd.print("Hivernacle", row=0, col=0)
        lcd.print("Iniciant...", row=1, col=0)
except Exception as e:
    print("I2C LCD initialization failed:", e)

WIFI_SSID = "Hivernacle" # Cambia el nombre de la red WiFi a tu preferencia
WIFI_PASSWORD = "12345678" # Cambia la contraseña de la red WiFi a tu preferencia (mínimo 8 caracteres)
SERVER_ACCEPT_TIMEOUT_SECONDS = 0.2
CLIENT_READ_TIMEOUT_SECONDS = 1
CAMERA_IMAGE_PATH = "/camera.jpg"
UI_POLL_MS = 5000

camera_state = {
    "ready": False,
    "error": "",
    "api": "",
    "device": None,
}

light_control_state = {
    "mode": "auto",
    "enabled": False,
}

# Environmental thresholds for RGB LED signaling
ENVIRONMENT_THRESHOLDS = {
    "normal_temp_min": 20,
    "normal_temp_max": 24,
    "warn_temp_min": 24,
    "warn_temp_max": 27,
    "max_temp": 28,
    "normal_hum_min": 45,
    "normal_hum_max": 65,
    "warn_hum_min": 40,
    "warn_hum_max": 70,
    "max_hum": 80,
}

# RGB LED color definitions (R, G, B) - values 0-255
RGB_COLORS = {
    "green": (0, 255, 0),      # Normal conditions
    "yellow": (255, 255, 0),   # Warning conditions
    "red": (255, 0, 0),        # Critical conditions
    "off": (0, 0, 0),          # LED off
}

# Alert state tracking to prevent constant buzzing
alert_state = {
    "last_critical_alert": 0,  # Timestamp of last critical alert
    "critical_alert_cooldown": 10000,  # ms between alerts (10 seconds)
}

# Función para leer el sensor de temperatura y humedad DHT11 y devolver los valores de temperatura y humedad
def read_temperature_and_humidity():
    temperature_humidity_sensor.measure()

    temp = temperature_humidity_sensor.temperature()
    hum = temperature_humidity_sensor.humidity()

    print("TEMPERATURA", temp, hum)

    return clamp(temp, 0, 50), clamp(hum, 0, 100)

# Función para leer el sensor de luz y devolver un valor normalizado
def read_analog_sensor(sensor):
    if sensor is None:
        return None

    return normalize_value(sensor.read(), 0, 100)


def read_light():
    return read_analog_sensor(light_sensor)

# Función para leer el sensor de humedad del suelo y devolver un valor normalizado
def read_soil_moisture():
    return read_analog_sensor(soil_moisture_simulator)

# Función para leer el sensor de proximidad y devolver un mensaje adecuado
def is_proximity_detected():
    return proximity_sensor.value() == 1


def read_proximity():
    return "Objecte detectat" if is_proximity_detected() else "No s'ha detectat cap objecte"


def current_light_mode_label():
    labels = {
        "auto": "Automatica",
        "on": "Encesa manual",
        "off": "Apagada manual",
    }
    return labels.get(light_control_state["mode"], light_control_state["mode"])


def set_light_mode(mode):
    if mode not in ("auto", "on", "off"):
        return False

    light_control_state["mode"] = mode
    return True


def update_light_output(detected=None):
    if detected is None:
        detected = is_proximity_detected()

    # En automatico la luz sigue la proximidad; en manual se fuerza el estado.
    if light_control_state["mode"] == "on":
        enabled = True
    elif light_control_state["mode"] == "off":
        enabled = False
    else:
        enabled = detected

    if proximity_led is not None:
        proximity_led.value(1 if enabled else 0)

    light_control_state["enabled"] = enabled
    return detected, enabled


def in_range(value, min_val, max_val):
    """Check if value is within range (min < value < max)"""
    return min_val < value < max_val


def buzz_alert(pattern="short"):
    """Activate buzzer with specified pattern"""
    if speaker is None:
        return
    
    if pattern == "short":
        speaker.on()
        sleep(0.1)
        speaker.off()
    elif pattern == "long":
        speaker.on()
        sleep(0.5)
        speaker.off()
    elif pattern == "double":
        speaker.on()
        sleep(0.1)
        speaker.off()
        sleep(0.1)
        speaker.on()
        sleep(0.1)
        speaker.off()


def update_rgb_signaling(temp, humidity):
    """Update RGB LED based on temperature and humidity thresholds"""
    if rgb_led is None:
        return
    
    # No valid readings
    if temp is None or humidity is None:
        set_rgb_color(rgb_led, 0, 0, 0)
        return
    
    thresholds = ENVIRONMENT_THRESHOLDS
    current_time = ticks_ms()
    
    # Critical conditions: red
    if temp > thresholds["max_temp"] or humidity > thresholds["max_hum"]:
        set_rgb_color(rgb_led, *RGB_COLORS["red"])
        # Activate buzzer with cooldown to avoid constant noise
        if current_time - alert_state["last_critical_alert"] > alert_state["critical_alert_cooldown"]:
            buzz_alert("short")
            alert_state["last_critical_alert"] = current_time
        return
    
    # Warning conditions: yellow
    if (in_range(temp, thresholds["warn_temp_min"], thresholds["warn_temp_max"]) or
        in_range(humidity, thresholds["warn_hum_min"], thresholds["warn_hum_max"])):
        set_rgb_color(rgb_led, *RGB_COLORS["yellow"])
        return
    
    # Normal conditions: green
    if (in_range(temp, thresholds["normal_temp_min"], thresholds["normal_temp_max"]) and
        in_range(humidity, thresholds["normal_hum_min"], thresholds["normal_hum_max"])):
        set_rgb_color(rgb_led, *RGB_COLORS["green"])
        return
    
    # Default: off
    set_rgb_color(rgb_led, *RGB_COLORS["off"])


def camera_supported():
    return camera is not None


def remember_camera_error(message):
    if camera_state["error"] == message:
        return
    camera_state["error"] = message
    if message:
        print("Camera no disponible:", message)


def _build_camera_kwargs():
    # Pines y formato JPEG para la OV2640 de la Freenove ESP32-S3 CAM.
    kwargs = {
        "data_pins": [
            CAMERA_PIN_D0, CAMERA_PIN_D1, CAMERA_PIN_D2, CAMERA_PIN_D3,
            CAMERA_PIN_D4, CAMERA_PIN_D5, CAMERA_PIN_D6, CAMERA_PIN_D7,
        ],
        "vsync_pin": CAMERA_PIN_VSYNC,
        "href_pin": CAMERA_PIN_HREF,
        "sda_pin": CAMERA_PIN_SIOD,
        "scl_pin": CAMERA_PIN_SIOC,
        "pclk_pin": CAMERA_PIN_PCLK,
        "xclk_pin": CAMERA_PIN_XCLK,
        "xclk_freq": CAMERA_XCLK_FREQ,
        "powerdown_pin": CAMERA_PIN_PWDN,
        "reset_pin": CAMERA_PIN_RESET,
        "fb_count": 1,
    }

    pixel_format = getattr(camera, "PixelFormat", None)
    if pixel_format is not None and hasattr(pixel_format, "JPEG"):
        kwargs["pixel_format"] = pixel_format.JPEG

    frame_size = getattr(camera, "FrameSize", None)
    if frame_size is not None and hasattr(frame_size, "QVGA"):
        kwargs["frame_size"] = frame_size.QVGA

    grab_mode = getattr(camera, "GrabMode", None)
    if grab_mode is not None and hasattr(grab_mode, "WHEN_EMPTY"):
        kwargs["grab_mode"] = grab_mode.WHEN_EMPTY

    return kwargs


def init_camera():
    if not camera_supported():
        return False

    if camera_state["ready"]:
        return True

    try:
        if hasattr(camera, "Camera"):
            # Driver micropython-camera-API (cnadler86) para ESP32-S3.
            try:
                device = camera.Camera(**_build_camera_kwargs())
            except TypeError:
                # Fallback minimo si la build no acepta todos los kwargs.
                device = camera.Camera()

            if hasattr(device, "init"):
                try:
                    device.init()
                except Exception:
                    pass

            camera_state["api"] = "object"
            camera_state["device"] = device
        elif hasattr(camera, "init"):
            # Driver clasico tipo lemariva (no soportado en S3, queda como fallback).
            try:
                camera.init()
            except TypeError:
                init_kwargs = {}
                if hasattr(camera, "JPEG"):
                    init_kwargs["format"] = camera.JPEG
                if hasattr(camera, "PSRAM"):
                    init_kwargs["fb_location"] = camera.PSRAM
                try:
                    camera.init(0, **init_kwargs)
                except TypeError:
                    camera.init(0)
            camera_state["api"] = "module"
            camera_state["device"] = None
        elif hasattr(camera, "capture"):
            camera_state["api"] = "capture_only"
            camera_state["device"] = None
        else:
            raise AttributeError("Driver de camara no soportado: falta init/capture/Camera")

        camera_state["ready"] = True
        remember_camera_error("")
        return True
    except Exception as error:
        remember_camera_error(str(error))
        return False


def close_camera():
    if not camera_supported() or not camera_state["ready"]:
        return

    try:
        if camera_state["api"] == "object":
            device = camera_state["device"]
            if device is not None:
                if hasattr(device, "deinit"):
                    device.deinit()
                elif hasattr(device, "close"):
                    device.close()
        elif hasattr(camera, "deinit"):
            camera.deinit()
    except Exception:
        pass

    camera_state["ready"] = False
    camera_state["api"] = ""
    camera_state["device"] = None


def capture_camera_image():
    if not init_camera():
        return None

    gc.collect()

    try:
        if camera_state["api"] == "object":
            device = camera_state["device"]
            if device is None or not hasattr(device, "capture"):
                raise RuntimeError("La instancia de camara no soporta capture()")
            frame = device.capture()
        else:
            if not hasattr(camera, "capture"):
                raise RuntimeError("El modulo camera no soporta capture()")
            frame = camera.capture()

        if not frame:
            return None
        remember_camera_error("")
        return frame if isinstance(frame, bytes) else bytes(frame)
    except Exception as error:
        remember_camera_error(str(error))
        return None


def camera_status_message():
    if not camera_supported():
        return "No disponible"
    if camera_state["error"]:
        return "Error: {}".format(camera_state["error"])
    if camera_state["ready"]:
        return "Preparada"
    return "Disponible"


def update_lcd_display(sensor_values):
    """Update LCD 16x2 display with sensor readings"""
    if lcd is None or not lcd.enabled:
        return
    
    try:
        temp = sensor_values.get("temperature")
        hum = sensor_values.get("humidity")
        light = sensor_values.get("light")
        soil = sensor_values.get("soil_moisture")
        
        # Line 1: Temperature and Humidity
        if temp is not None and hum is not None:
            line1 = "T:{:.1f}C H:{:.0f}%".format(temp, hum)
        else:
            line1 = "T:-- H:--"
        
        # Line 2: Light and Soil moisture
        if light is not None and soil is not None:
            line2 = "L:{:.0f}% S:{:.0f}%".format(light, soil)
        elif light is not None:
            line2 = "L:{:.0f}%".format(light)
        else:
            line2 = "Sensors --"
        
        lcd.clear()
        lcd.print((line1 + " " * 16)[:16], row=0, col=0)
        lcd.print((line2 + " " * 16)[:16], row=1, col=0)
    except Exception as e:
        print("LCD update error:", e)


def clamp(value, low, high):
    if value < low:
        return low
    if value > high:
        return high
    return value

# Función para normalizar los valores de los sensores analógicos a un rango específico
def normalize_value(value, minimum, maximum):
    ratio = value / 4095.0
    value = minimum + ((maximum - minimum) * ratio)
    return clamp(value, minimum, maximum)

# Función para leer todos los sensores y devolver un diccionario con los valores
def read_sensor_values():
    try:
        temp, hum = read_temperature_and_humidity()
    except Exception:
        temp = None
        hum = None

    # Se construye una unica instantanea para HTML y /api.
    proximity_detected, light_enabled = update_light_output()
    
    # Update RGB LED based on environmental conditions
    update_rgb_signaling(temp, hum)

    sensor_values = {
        "temperature": temp,
        "humidity": hum,
        "light": round_or_none(read_light()),
        "soil_moisture": round_or_none(read_soil_moisture()),
        "proximity": "Objecte detectat" if proximity_detected else "No s'ha detectat cap objecte",
        "proximity_led_on": light_enabled,
        "light_mode": light_control_state["mode"],
        "light_mode_label": current_light_mode_label(),
        "camera_available": camera_supported(),
        "camera_status": camera_status_message(),
        "camera_url": CAMERA_IMAGE_PATH if camera_supported() else "",
    }
    
    # Update LCD display with current sensor values
    update_lcd_display(sensor_values)
    
    return sensor_values

# Función para formatear los valores de los sensores para su visualización
def round_or_none(value, digits=1):
    if value is None:
        return None
    return round(value, digits)


def format_sensor_value(value, unit=""):
    if value is None:
        return "No disponible"

    if isinstance(value, float):
        value = round(value, 1)

    return "{}{}".format(value, unit)


def format_switch_state(enabled):
    return "Encès" if enabled else "Apagat"


def build_light_controls(sensor_values):
    controls = []
    # La opcion activa se marca al renderizar para no esperar al primer refresh del navegador.
    for mode, label in (("on", "Encendre"), ("off", "Apagar"), ("auto", "Mode automatic")):
        class_name = "control-link is-active" if sensor_values["light_mode"] == mode else "control-link"
        controls.append(
            '<button class="{class_name}" type="button" data-light-mode="{mode}" data-light-path="/light/{mode}">{label}</button>'.format(
                class_name=class_name,
                mode=mode,
                label=label,
            )
        )
    return "".join(controls)


# Función para enviar una respuesta HTML al cliente con los valores de los sensores
def send_html(client, sensor_values):
    light_controls = build_light_controls(sensor_values)

    if sensor_values["camera_available"]:
        camera_section = """
            <section class="camera-section">
                <h2>Camera</h2>
                <p>Estat: <span id="camera-status-value">{camera_status}</span></p>
                <img id="camera-frame" class="camera-frame" src="{camera_url}" alt="Vista de la camera de l'hivernacle">
            </section>
        """.format(
            camera_status=sensor_values["camera_status"],
            camera_url=sensor_values["camera_url"],
        )
    else:
        camera_section = """
            <section class="camera-section">
                <h2>Camera</h2>
                <p>Estat: <span id="camera-status-value">{camera_status}</span></p>
            </section>
        """.format(camera_status=sensor_values["camera_status"])

    html = """<!doctype html>
<html lang="ca">
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>Hivernacle</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                margin: 24px;
                background: #f4f7f1;
                color: #1f2a1f;
            }}

            main {{
                max-width: 480px;
                margin: 0 auto;
                padding: 20px;
                background: #ffffff;
                border-radius: 12px;
                box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
            }}

            h1 {{
                margin-top: 0;
            }}

            h2 {{
                margin-bottom: 12px;
            }}

            ul {{
                padding-left: 20px;
            }}

            li {{
                margin-bottom: 10px;
            }}

            .camera-section {{
                margin-top: 24px;
            }}

            .control-section {{
                margin-top: 24px;
            }}

            .controls {{
                display: flex;
                flex-wrap: wrap;
                gap: 10px;
            }}

            .control-link {{
                display: inline-block;
                padding: 10px 14px;
                border-radius: 999px;
                border: none;
                background: #dfe9d8;
                color: #1f2a1f;
                font-weight: bold;
                cursor: pointer;
            }}

            .control-link.is-active {{
                background: #3c7a3f;
                color: #ffffff;
            }}

            .camera-frame {{
                display: block;
                width: 100%;
                border-radius: 12px;
                background: #dbe3d3;
                min-height: 180px;
                object-fit: cover;
            }}
        </style>
    </head>
    <body>
        <main>
            <h1>Dades de l'hivernacle</h1>
            <ul>
                <li>Temperatura: <span id="temperature-value">{temperature}</span></li>
                <li>Humitat: <span id="humidity-value">{humidity}</span></li>
                <li>Llum: <span id="light-value">{light}</span></li>
                <li>Humitat del sòl: <span id="soil-moisture-value">{soil_moisture}</span></li>
                <li>Proximitat: <span id="proximity-value">{proximity}</span></li>
                <li>Llum auxiliar: <span id="proximity-led-value">{proximity_led}</span></li>
                <li>Mode de la llum: <span id="light-mode-value">{light_mode_label}</span></li>
            </ul>
            <section class="control-section">
                <h2>Control de la llum</h2>
                <div class="controls">{light_controls}</div>
            </section>
            <section class="control-section">
                <p><a href="/config" style="display: inline-block; padding: 10px 14px; background: #dfe9d8; color: #1f2a1f; text-decoration: none; border-radius: 999px; font-weight: bold;">⚙ Configuració</a></p>
            </section>
            {camera_section}
        </main>
        <script>
            const uiPollMs = {ui_poll_ms};

            function formatValue(value, unit) {{
                if (value === null || value === undefined) {{
                    return "No disponible";
                }}
                return String(value) + unit;
            }}

            function formatSwitchState(enabled) {{
                return enabled ? "Encès" : "Apagat";
            }}

            function updateText(id, value) {{
                const element = document.getElementById(id);
                if (element) {{
                    element.textContent = value;
                }}
            }}

            function updateLightButtons(activeMode) {{
                document.querySelectorAll("[data-light-mode]").forEach((button) => {{
                    button.classList.toggle("is-active", button.dataset.lightMode === activeMode);
                }});
            }}

            function updateCameraFrame(cameraUrl) {{
                const frame = document.getElementById("camera-frame");
                if (!frame) {{
                    return;
                }}

                if (!cameraUrl) {{
                    frame.removeAttribute("src");
                    return;
                }}

                frame.src = cameraUrl + "?ts=" + Date.now();
            }}

            async function refreshState(refreshCamera) {{
                // La UI se actualiza desde /api para evitar una recarga completa de la pagina.
                const response = await fetch("/api", {{ cache: "no-store" }});
                if (!response.ok) {{
                    return;
                }}

                const state = await response.json();
                updateText("temperature-value", formatValue(state.temperature, " C"));
                updateText("humidity-value", formatValue(state.humidity, " %"));
                updateText("light-value", formatValue(state.light, " %"));
                updateText("soil-moisture-value", formatValue(state.soil_moisture, " %"));
                updateText("proximity-value", state.proximity || "No disponible");
                updateText("proximity-led-value", formatSwitchState(!!state.proximity_led_on));
                updateText("light-mode-value", state.light_mode_label || "No disponible");
                updateText("camera-status-value", state.camera_status || "No disponible");
                updateLightButtons(state.light_mode);

                if (refreshCamera) {{
                    updateCameraFrame(state.camera_url || "");
                }}
            }}

            async function handleLightAction(path) {{
                // Las acciones de luz reutilizan las mismas rutas del servidor.
                const response = await fetch(path, {{ cache: "no-store" }});
                if (!response.ok) {{
                    throw new Error("No s'ha pogut actualitzar la llum");
                }}
                await refreshState(false);
            }}

            document.querySelectorAll("[data-light-path]").forEach((button) => {{
                button.addEventListener("click", async () => {{
                    const controls = document.querySelectorAll("[data-light-path]");
                    controls.forEach((item) => {{
                        item.disabled = true;
                    }});

                    try {{
                        await handleLightAction(button.dataset.lightPath);
                    }} catch (error) {{
                        console.log(error);
                    }} finally {{
                        controls.forEach((item) => {{
                            item.disabled = false;
                        }});
                    }}
                }});
            }});

            window.setInterval(() => {{
                refreshState(true).catch((error) => {{
                    console.log(error);
                }});
            }}, uiPollMs);
        </script>
    </body>
</html>
""".format(
        temperature=format_sensor_value(sensor_values["temperature"], " C"),
        humidity=format_sensor_value(sensor_values["humidity"], " %"),
        light=format_sensor_value(sensor_values["light"], " %"),
        soil_moisture=format_sensor_value(sensor_values["soil_moisture"], " %"),
        proximity=sensor_values["proximity"],
        proximity_led=format_switch_state(sensor_values["proximity_led_on"]),
        light_mode_label=sensor_values["light_mode_label"],
        light_controls=light_controls,
        camera_section=camera_section,
        ui_poll_ms=UI_POLL_MS,
    )

    client.send(b"HTTP/1.1 200 OK\r\n")
    client.send(b"Content-Type: text/html; charset=utf-8\r\n")
    client.send(b"Connection: close\r\n\r\n")
    client.sendall(html.encode("utf-8"))

# Función para enviar una respuesta JSON al cliente con los valores de los sensores
def send_json(client, sensor_values):
    response = json.dumps(sensor_values)
    client.send(b"HTTP/1.1 200 OK\r\n")
    client.send(b"Content-Type: application/json\r\n")
    client.send(b"Connection: close\r\n\r\n")
    client.sendall(response.encode("utf-8"))


def send_no_content(client):
    client.send(b"HTTP/1.1 204 No Content\r\n")
    client.send(b"Cache-Control: no-store, max-age=0\r\n")
    client.send(b"Connection: close\r\n\r\n")


def send_camera_jpg(client):
    image = capture_camera_image()
    if not image:
        send_no_content(client)
        return

    client.send(b"HTTP/1.1 200 OK\r\n")
    client.send(b"Content-Type: image/jpeg\r\n")
    client.send(b"Cache-Control: no-store, max-age=0\r\n")
    client.send(b"Connection: close\r\n\r\n")
    client.sendall(image)

# Función para extraer la ruta de la solicitud HTTP
def get_request_path(request_text):
    request_line = request_text.split("\r\n", 1)[0]
    parts = request_line.split(" ")

    if len(parts) >= 2:
        return parts[1].split("?", 1)[0]

    return "/"

# Función para activar el punto de acceso WiFi con el SSID y contraseña definidos, y mostrar la configuración IP
def setup_access_point():
    access_point = network.WLAN(network.AP_IF)
    access_point.active(True)
    access_point.config(essid=WIFI_SSID, password=WIFI_PASSWORD, authmode=3)
    print("WiFi AP active:", access_point.ifconfig())
    return access_point

# Función para configurar el servidor web y escuchar en el puerto 80
def setup_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("", 80))
    server.listen(1)
    server.settimeout(SERVER_ACCEPT_TIMEOUT_SECONDS)
    print("HTTP server active on port 80")
    return server

# Función para imprimir los valores de los sensores en la consola de forma legible
def print_sensor_values(sensor_values):
    print("Temperatura:", format_sensor_value(sensor_values["temperature"], " C"), "|", "Humitat:", format_sensor_value(sensor_values["humidity"], " %"))
    print("Llum:", format_sensor_value(sensor_values["light"], " %"))
    print("Humitat del sòl:", format_sensor_value(sensor_values["soil_moisture"], " %"))
    print("Proximitat:", sensor_values["proximity"])
    print("Llum auxiliar:", format_switch_state(sensor_values["proximity_led_on"]), "| Mode:", sensor_values["light_mode_label"])


def send_config_html(client):
    """Send HTML configuration page for thresholds"""
    thresholds = ENVIRONMENT_THRESHOLDS
    
    html = """<!doctype html>
<html lang="ca">
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>Configuració - Hivernacle</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                margin: 24px;
                background: #f4f7f1;
                color: #1f2a1f;
            }}
            
            main {{
                max-width: 480px;
                margin: 0 auto;
                padding: 20px;
                background: #ffffff;
                border-radius: 12px;
                box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
            }}
            
            h1 {{
                margin-top: 0;
            }}
            
            .form-group {{
                margin-bottom: 16px;
            }}
            
            label {{
                display: block;
                margin-bottom: 4px;
                font-weight: bold;
            }}
            
            input {{
                width: 100%;
                padding: 8px;
                border: 1px solid #ddd;
                border-radius: 4px;
                box-sizing: border-box;
            }}
            
            button {{
                background: #3c7a3f;
                color: white;
                padding: 10px 20px;
                border: none;
                border-radius: 4px;
                cursor: pointer;
                font-weight: bold;
                width: 100%;
            }}
            
            button:hover {{
                background: #2a5a2d;
            }}
            
            .back-link {{
                display: inline-block;
                margin-top: 16px;
                color: #3c7a3f;
                text-decoration: none;
            }}
        </style>
    </head>
    <body>
        <main>
            <h1>Configuració de l'hivernacle</h1>
            <form method="POST" action="/config/save">
                <h2>Temperatura (°C)</h2>
                <div class="form-group">
                    <label>T Normal mín:</label>
                    <input type="number" step="0.1" name="normal_temp_min" value="{normal_temp_min}">
                </div>
                <div class="form-group">
                    <label>T Normal màx:</label>
                    <input type="number" step="0.1" name="normal_temp_max" value="{normal_temp_max}">
                </div>
                <div class="form-group">
                    <label>T Màxima crítica:</label>
                    <input type="number" step="0.1" name="max_temp" value="{max_temp}">
                </div>
                
                <h2>Humitat (%)</h2>
                <div class="form-group">
                    <label>H Normal mín:</label>
                    <input type="number" step="1" name="normal_hum_min" value="{normal_hum_min}">
                </div>
                <div class="form-group">
                    <label>H Normal màx:</label>
                    <input type="number" step="1" name="normal_hum_max" value="{normal_hum_max}">
                </div>
                <div class="form-group">
                    <label>H Màxima crítica:</label>
                    <input type="number" step="1" name="max_hum" value="{max_hum}">
                </div>
                
                <button type="submit">Guardar configuració</button>
            </form>
            <a href="/" class="back-link">← Tornar</a>
        </main>
    </body>
</html>""".format(
        normal_temp_min=thresholds["normal_temp_min"],
        normal_temp_max=thresholds["normal_temp_max"],
        max_temp=thresholds["max_temp"],
        normal_hum_min=thresholds["normal_hum_min"],
        normal_hum_max=thresholds["normal_hum_max"],
        max_hum=thresholds["max_hum"],
    )
    
    client.send(b"HTTP/1.1 200 OK\r\n")
    client.send(b"Content-Type: text/html; charset=utf-8\r\n")
    client.send(b"Connection: close\r\n\r\n")
    client.sendall(html.encode("utf-8"))


def process_config_post(request_text):
    """Parse POST request and update configuration"""
    try:
        # Extract POST body
        body_start = request_text.find("\r\n\r\n")
        if body_start == -1:
            return False
        
        body = request_text[body_start + 4:]
        
        # Parse URL-encoded form data
        pairs = body.split("&")
        for pair in pairs:
            if "=" not in pair:
                continue
            key, value = pair.split("=", 1)
            try:
                fvalue = float(value)
                if key in ENVIRONMENT_THRESHOLDS:
                    ENVIRONMENT_THRESHOLDS[key] = fvalue
            except ValueError:
                pass
        
        print("Configuració actualitzada:", ENVIRONMENT_THRESHOLDS)
        return True
    except Exception as e:
        print("Error processant POST:", e)
        return False


def main():
    setup_access_point()
    server = setup_server()
    if proximity_led is not None:
        proximity_led.off()

    try:
        while True:
            update_light_output()

            try:
                client, addr = server.accept()
            except OSError:
                continue

            try:
                client.settimeout(CLIENT_READ_TIMEOUT_SECONDS)
                print("Connexio des de:", addr)
                request_text = client.recv(1024).decode()
                request_path = get_request_path(request_text)
                print("Ruta:", request_path)

                if request_path in ("/light/on", "/light/off", "/light/auto"):
                    set_light_mode(request_path.rsplit("/", 1)[-1])

                if request_path == CAMERA_IMAGE_PATH:
                    send_camera_jpg(client)
                    continue
                
                # Configuration page routes
                if request_path == "/config":
                    send_config_html(client)
                    continue
                
                if request_path == "/config/save" and "POST" in request_text:
                    process_config_post(request_text)
                    # Redirect back to home
                    client.send(b"HTTP/1.1 303 See Other\r\n")
                    client.send(b"Location: /\r\n")
                    client.send(b"Connection: close\r\n\r\n")
                    continue

                sensor_values = read_sensor_values()
                print_sensor_values(sensor_values)

                if request_path == "/api":
                    send_json(client, sensor_values)
                else:
                    send_html(client, sensor_values)
            except Exception as error:
                print("Error en la connexio:", error)
            finally:
                client.close()
    finally:
        close_camera()
        server.close()

try:
    main()
finally:
    print("Programa finalitzat")
