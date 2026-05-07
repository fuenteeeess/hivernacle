# pyright: reportMissingImports=false
# Referencia camara: https://www.instructables.com/How-to-Use-ESP32-CAM-With-MicroPython/
# Driver camara: https://github.com/lemariva/micropython-camera-driver
from machine import Pin, ADC, PWM
from dht import DHT11
try:
    import ujson as json  # type: ignore
except ImportError:
    import json
import network
import socket

temperature_humidity_sensor = DHT11(Pin(5)) # DHT11 conectado al pin 5
light_sensor = ADC(Pin(34)) # El pin 34 es de solo lectura, ideal para sensores analógicos
soil_moisture_simulator = ADC(Pin(35)) # Simulamos la humedad del suelo con un potenciómetro conectado al pin 35 (también de solo lectura)
proximity_sensor = Pin(14, Pin.IN) # Sensor de proximidad conectado al pin 14
speaker = Pin(12, Pin.OUT) # El pin 12 se usará para activar un buzzer o altavoz
proximity_led = Pin(2, Pin.OUT) # GPIO2 suele ser el LED integrado o una salida digital segura en ESP32

WIFI_SSID = "Hivernacle-ESP32" # Cambia el nombre de la red WiFi a tu preferencia
WIFI_PASSWORD = "12345678" # Cambia la contraseña de la red WiFi a tu preferencia (mínimo 8 caracteres)
SERVER_ACCEPT_TIMEOUT_SECONDS = 0.2
CLIENT_READ_TIMEOUT_SECONDS = 1

# Función para leer el sensor de temperatura y humedad DHT11 y devolver los valores de temperatura y humedad
def read_temperature_and_humidity():
    temperature_humidity_sensor.measure()

    temp = temperature_humidity_sensor.temperature()
    hum = temperature_humidity_sensor.humidity()
    return clamp(temp, 0, 50), clamp(hum, 0, 100)

# Función para leer el sensor de luz y devolver un valor normalizado
def read_light():
    return normalize_value(light_sensor.read(), 0, 100)

# Función para leer el sensor de humedad del suelo y devolver un valor normalizado
def read_soil_moisture():
    return normalize_value(soil_moisture_simulator.read(), 0, 100)

# Función para leer el sensor de proximidad y devolver un mensaje adecuado
def is_proximity_detected():
    return proximity_sensor.value() == 1


def read_proximity():
    return "Objecte detectat" if is_proximity_detected() else "No s'ha detectat cap objecte"


def update_proximity_led():
    detected = is_proximity_detected()
    proximity_led.value(1 if detected else 0)
    return detected

# Función para limitar un valor a un rango específico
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

    proximity_detected = update_proximity_led()

    return {
        "temperature": temp,
        "humidity": hum,
        "light": round(read_light(), 1),
        "soil_moisture": round(read_soil_moisture(), 1),
        "proximity": "Objecte detectat" if proximity_detected else "No s'ha detectat cap objecte",
        "proximity_led_on": proximity_detected,
    }

# Función para formatear los valores de los sensores para su visualización
def format_sensor_value(value, unit=""):
    if value is None:
        return "No disponible"

    if isinstance(value, float):
        value = round(value, 1)

    return "{}{}".format(value, unit)


def format_switch_state(enabled):
    return "Encès" if enabled else "Apagat"


# Función para enviar una respuesta HTML al cliente con los valores de los sensores
def send_html(client, sensor_values):
    html = """<!doctype html>
<html lang="ca">
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <meta http-equiv="refresh" content="5">
        <title>Hivernacle</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                margin: 24px;
                background: #f4f7f1;
                color: #1f2a1f;
            }

            main {
                max-width: 480px;
                margin: 0 auto;
                padding: 20px;
                background: #ffffff;
                border-radius: 12px;
                box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
            }

            h1 {
                margin-top: 0;
            }

            ul {
                padding-left: 20px;
            }

            li {
                margin-bottom: 10px;
            }
        </style>
    </head>
    <body>
        <main>
            <h1>Dades de l'hivernacle</h1>
            <ul>
                <li>Temperatura: {temperature}</li>
                <li>Humitat: {humidity}</li>
                <li>Llum: {light}</li>
                <li>Humitat del sòl: {soil_moisture}</li>
                <li>Proximitat: {proximity}</li>
                <li>LED de proximitat: {proximity_led}</li>
            </ul>
        </main>
    </body>
</html>
""".format(
        temperature=format_sensor_value(sensor_values["temperature"], " C"),
        humidity=format_sensor_value(sensor_values["humidity"], " %"),
        light=format_sensor_value(sensor_values["light"], " %"),
        soil_moisture=format_sensor_value(sensor_values["soil_moisture"], " %"),
        proximity=sensor_values["proximity"],
        proximity_led=format_switch_state(sensor_values["proximity_led_on"]),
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

# Función para extraer la ruta de la solicitud HTTP
def get_request_path(request_text):
    request_line = request_text.split("\r\n", 1)[0]
    parts = request_line.split(" ")

    if len(parts) >= 2:
        return parts[1]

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
    print("LED de proximitat:", format_switch_state(sensor_values["proximity_led_on"]))

# Función principal del programa que configura el punto de acceso, el servidor web y maneja las conexiones entrantes
def main():
    setup_access_point()
    server = setup_server()
    proximity_led.off()

    try:
        while True:
            update_proximity_led()

            try:
                client, addr = server.accept()
            except OSError:
                continue

            try:
                client.settimeout(CLIENT_READ_TIMEOUT_SECONDS)
                print("Connexio des de:", addr)
                request_text = client.recv(1024).decode()
                request_path = get_request_path(request_text)
                sensor_values = read_sensor_values()
                print_sensor_values(sensor_values)
                print("Ruta:", request_path)

                if request_path == "/api":
                    send_json(client, sensor_values)
                else:
                    send_html(client, sensor_values)
            except Exception as error:
                print("Error en la connexio:", error)
            finally:
                client.close()
    finally:
        server.close()

try:
    main()
finally:
    print("Programa finalitzat")