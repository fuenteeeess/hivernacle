# pyright: reportMissingImports=false
# Referencia camara: https://www.instructables.com/How-to-Use-ESP32-CAM-With-MicroPython/
# Driver camara: https://github.com/lemariva/micropython-camera-driver
import gc
from machine import Pin, ADC, PWM
from dht import DHT11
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

# Mapa de pines pensado para ESP32-CAM AI Thinker con camara y WiFi activos.
# Con este perfil solo GPIO33 queda libre como ADC1 util, por eso el segundo analogico
# queda deshabilitado si la camara convive con la red.
DHT11_PIN = 13
LIGHT_SENSOR_PIN = 33
SOIL_MOISTURE_PIN = None
PROXIMITY_SENSOR_PIN = 14
SPEAKER_PIN = None
PROXIMITY_LED_PIN = 4


def setup_adc(pin_number):
    if pin_number is None:
        return None

    adc = ADC(Pin(pin_number))
    # Amplia el rango util del ADC para sensores alimentados a 3.3 V.
    if hasattr(adc, "atten") and hasattr(ADC, "ATTN_11DB"):
        adc.atten(ADC.ATTN_11DB)
    return adc


def setup_output_pin(pin_number):
    if pin_number is None:
        return None

    output_pin = Pin(pin_number, Pin.OUT)
    output_pin.off()
    return output_pin


temperature_humidity_sensor = DHT11(Pin(DHT11_PIN))
light_sensor = setup_adc(LIGHT_SENSOR_PIN)
soil_moisture_simulator = setup_adc(SOIL_MOISTURE_PIN)
proximity_sensor = Pin(PROXIMITY_SENSOR_PIN, Pin.IN)
speaker = setup_output_pin(SPEAKER_PIN)
proximity_led = setup_output_pin(PROXIMITY_LED_PIN)

WIFI_SSID = "Hivernacle-ESP32" # Cambia el nombre de la red WiFi a tu preferencia
WIFI_PASSWORD = "12345678" # Cambia la contraseña de la red WiFi a tu preferencia (mínimo 8 caracteres)
SERVER_ACCEPT_TIMEOUT_SECONDS = 0.2
CLIENT_READ_TIMEOUT_SECONDS = 1
CAMERA_IMAGE_PATH = "/camera.jpg"
UI_POLL_MS = 5000

camera_state = {
    "ready": False,
    "error": "",
}

light_control_state = {
    "mode": "auto",
    "enabled": False,
}

# Función para leer el sensor de temperatura y humedad DHT11 y devolver los valores de temperatura y humedad
def read_temperature_and_humidity():
    temperature_humidity_sensor.measure()

    temp = temperature_humidity_sensor.temperature()
    hum = temperature_humidity_sensor.humidity()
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


def camera_supported():
    return camera is not None


def remember_camera_error(message):
    if camera_state["error"] == message:
        return
    camera_state["error"] = message
    if message:
        print("Camera no disponible:", message)


def init_camera():
    if not camera_supported():
        return False

    if camera_state["ready"]:
        return True

    try:
        try:
            # Algunos firmwares aceptan init() sin argumentos y otros exigen JPEG/PSRAM.
            camera.init()
        except TypeError:
            camera.init(0, format=camera.JPEG, fb_location=camera.PSRAM)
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
        camera.deinit()
    except Exception:
        pass

    camera_state["ready"] = False


def capture_camera_image():
    if not init_camera():
        return None

    gc.collect()

    try:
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

    # Se construye una unica instantanea para HTML y /api.
    proximity_detected, light_enabled = update_light_output()

    return {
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

# Función principal del programa que configura el punto de acceso, el servidor web y maneja las conexiones entrantes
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