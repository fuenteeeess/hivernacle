# 🌱 Hivernacle - Sistema Inteligente de Monitoreo de Invernadero

> **Invernadero + Inteligencia = Hivernacle**
> 
> Sistema completo de monitoreo y control para invernaderos basado en ESP32-CAM con sensores integrados, alertas visuales/sonoras, display LCD y interfaz web.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Language: MicroPython](https://img.shields.io/badge/Language-MicroPython-blue.svg)](https://micropython.org)
[![Hardware: ESP32-CAM](https://img.shields.io/badge/Hardware-ESP32--CAM-green.svg)](https://www.espressif.com)
[![Status: Stable](https://img.shields.io/badge/Status-Stable-brightgreen.svg)](#)

---

## 📖 Tabla de Contenidos

- [Características](#características)
- [Requisitos](#requisitos)
- [Instalación](#instalación)
- [Configuración](#configuración)
- [Uso](#uso)
- [Arquitectura](#arquitectura)
- [API Web](#api-web)
- [Troubleshooting](#troubleshooting)
- [Contribuciones](#contribuciones)
- [Licencia](#licencia)

---

## ✨ Características

### 🎯 Monitoreo Completo

- **5 Sensores Integrados**
  - DHT11: Temperatura y humedad del aire
  - Fotoresistor: Nivel de luz
  - Sensor analógico: Humedad del suelo
  - PIR: Detección de proximidad/movimiento
  - Cámara ESP32-CAM: Video en directo

- **3 Actuadores Controlables**
  - LED RGB: Feedback visual de alertas
  - Buzzer: Notificaciones sonoras
  - LED de proximidad: Control manual

### 🚨 Sistema de Alertas Inteligente

- **Alertas Visuales en Tiempo Real**
  - 🟢 Verde: Condiciones normales
  - 🟡 Amarillo: Alerta (revisar)
  - 🔴 Rojo: Crítico (acción requerida)

- **Alertas Sonoras Configurables**
  - Patrones: corto, largo, doble
  - Sistema de cooldown para evitar ruido
  - Integrado con LED RGB

### 📺 Visualización Local y Remota

- **Display LCD 16x2 I2C**
  - Datos en tiempo real sin internet
  - Actualización automática
  - 4 parámetros simultáneamente

- **Interfaz Web Responsive**
  - Acceso desde cualquier dispositivo
  - Control total de actuadores
  - API JSON para integración

### ⚙️ Configuración Dinámica

- Ajustar umbrales de temperatura/humedad
- Cambios en tiempo real sin reprogramación
- Página web intuitiva en `/config`

---

## 🛠 Requisitos

### Hardware

- **ESP32-CAM AI-Thinker** con cámara integrada
- **Sensores**
  - DHT11 (temperatura/humedad)
  - Fotoresistor 5k-10kΩ
  - Sensor humedad suelo capacitivo
  - Sensor PIR HC-SR501
  - Display LCD 16x2 I2C

- **Actuadores**
  - LED RGB 5mm (ánodo común)
  - Buzzer pasivo 5V
  - LED indicador 5mm

- **Componentes Pasivos**
  - Resistencias: 4.7kΩ (pull-ups I2C), 330Ω (LED RGB), 10kΩ (divisor ADC)
  - Fuente 5V 2A

### Software

- **MicroPython 1.19+** en ESP32
- **Librerías Incluidas**
  - `machine`: GPIO, ADC, PWM, I2C
  - `dht`: Sensor DHT11
  - `network`: WiFi AP
  - `socket`: Web server
  - `json`: API

### Conocimientos Requeridos

- Electrónica básica (circuitos simples)
- Python/MicroPython (opcional, código está bien comentado)
- Familiaridad con comandos de terminal

---

## 📦 Instalación

### 1. Clonar el Repositorio

```bash
git clone https://github.com/tu-usuario/hivernacle.git
cd hivernacle
```

### 2. Preparar el Hardware

Seguir el esquema de conexiones en [WIRING.md](./WIRING.md):

```
ESP32-CAM
├─ GPIO 13  → DHT11
├─ GPIO 33  → Fotoresistor (ADC)
├─ GPIO 35  → Sensor humedad suelo (ADC)
├─ GPIO 14  → Sensor PIR
├─ GPIO 21  → LCD I2C SDA
├─ GPIO 22  → LCD I2C SCL
├─ GPIO 27  → LED RGB Red
├─ GPIO 26  → LED RGB Green
├─ GPIO 25  → LED RGB Blue
├─ GPIO 12  → Buzzer
└─ GPIO 4   → LED Proximidad
```

Consultar [WIRING.md](./WIRING.md) para esquema completo y componentes específicos.

### 3. Instalar MicroPython

```bash
# Descargar firmware desde https://micropython.org/download/esp32/

# Usar esptool para flashear
esptool.py --chip esp32 --port /dev/ttyUSB0 erase_flash
esptool.py --chip esp32 --port /dev/ttyUSB0 write_flash -z 0x1000 esp32-20230223-v1.20.bin
```

### 4. Cargar el Código

**Opción A: Usar mpremote (Recomendado)**

```bash
# Instalar
pip install mpremote

# Cargar archivo
mpremote cp main.py :main.py

# Reiniciar
mpremote repl "import machine; machine.reset()"
```

**Opción B: Usar ampy**

```bash
pip install adafruit-ampy

ampy --port /dev/ttyUSB0 put main.py main.py

# Reiniciar
screen /dev/ttyUSB0 115200
# En consola: import machine; machine.reset()
```

### 5. Verificar Instalación

- Buscar red WiFi: `Hivernacle-ESP32`
- Contraseña: `12345678`
- Acceder a: `http://192.168.4.1`

---

## ⚙️ Configuración

### Cambiar Credenciales WiFi

Editar en `main.py`:

```python
WIFI_SSID = "Hivernacle-ESP32"
WIFI_PASSWORD = "12345678"  # Mínimo 8 caracteres
```

### Ajustar Umbrales de Alertas

**Opción 1: Web (Recomendado)**

1. Acceder a `http://192.168.4.1/config`
2. Modificar valores
3. Guardar

**Opción 2: Código (Permanente)**

Editar en `main.py`:

```python
ENVIRONMENT_THRESHOLDS = {
    "normal_temp_min": 20,      # °C
    "normal_temp_max": 24,      # °C
    "warn_temp_min": 24,        # °C
    "warn_temp_max": 27,        # °C
    "max_temp": 28,             # °C (crítico)
    "normal_hum_min": 45,       # %
    "normal_hum_max": 65,       # %
    "warn_hum_min": 40,         # %
    "warn_hum_max": 70,         # %
    "max_hum": 80,              # % (crítico)
}
```

### Dirección I2C del LCD

Si el LCD no funciona, revisar dirección I2C:

```python
from machine import I2C, Pin

i2c = I2C(1, scl=Pin(22), sda=Pin(21))
devices = i2c.scan()
print([hex(device) for device in devices])
```

Cambiar en `main.py` si es diferente de `0x27`:

```python
I2C_LCD_ADDRESS = 0x3F  # Si es diferente
```

---

## 🚀 Uso

### Acceso a la Interfaz Web

```
http://192.168.4.1/          Dashboard principal
http://192.168.4.1/config    Página de configuración
http://192.168.4.1/api       API JSON
```

### Controles Disponibles

**Luz de Proximidad:**
- 🟢 **Encender**: Enciende manualmente
- 🔴 **Apagar**: Apaga manualmente
- 🔄 **Automático**: Se enciende al detectar movimiento

**Visualización:**
- Temperatura actual
- Humedad del aire
- Nivel de luz
- Humedad del suelo
- Estado de proximidad
- Estado de cámara

### API JSON

**Obtener datos de sensores:**

```bash
curl http://192.168.4.1/api
```

**Respuesta:**

```json
{
  "temperature": 23.5,
  "humidity": 65,
  "light": 45.2,
  "soil_moisture": 78.3,
  "proximity": "Objecte detectat",
  "proximity_led_on": true,
  "light_mode": "auto",
  "light_mode_label": "Mode automatic",
  "camera_available": true,
  "camera_status": "Preparada",
  "camera_url": "/camera.jpg"
}
```

**Control de LED:**

```bash
# Encender
curl http://192.168.4.1/light/on

# Apagar
curl http://192.168.4.1/light/off

# Automático
curl http://192.168.4.1/light/auto
```

### Monitoreo Local (LCD)

El display LCD muestra automáticamente:

```
Línea 1: T:23.5C H:65%
Línea 2: L:45% S:78%
```

Actualización automática cada lectura de sensores.

---

## 🏗 Arquitectura

### Estructura del Código

```
main.py
├── Imports y Configuración (líneas 1-33)
│
├── Funciones de Configuración de Hardware (líneas 36-90)
│   ├── setup_adc()           - Inicializa entradas analógicas
│   ├── setup_output_pin()    - Inicializa salidas digitales
│   ├── setup_rgb_led()       - Setup del LED RGB con PWM
│   └── set_rgb_color()       - Control de color RGB
│
├── Clase LCD16x2I2C (líneas 92-165)
│   ├── __init__()            - Inicialización
│   ├── init_display()        - Configuración del LCD
│   ├── write_cmd()           - Envía comando
│   ├── clear()               - Limpia pantalla
│   ├── set_cursor()          - Posiciona cursor
│   └── print()               - Imprime texto
│
├── Inicialización de Sensores (líneas 169-185)
│   └── Configuración de todos los periféricos
│
├── Constantes de Configuración (líneas 187-226)
│   ├── WiFi (SSID, PASSWORD)
│   ├── Umbrales ambientales
│   ├── Colores RGB
│   └── Estado de alertas
│
├── Funciones de Lectura de Sensores (líneas 232-269)
│   ├── read_temperature_and_humidity()
│   ├── read_light()
│   ├── read_soil_moisture()
│   ├── is_proximity_detected()
│   └── read_proximity()
│
├── Funciones de Control (líneas 272-365)
│   ├── set_light_mode()
│   ├── update_light_output()
│   ├── buzz_alert()
│   ├── update_rgb_signaling()
│   └── update_lcd_display()
│
├── Funciones de Cámara (líneas 365-434)
│   ├── camera_supported()
│   ├── init_camera()
│   ├── capture_camera_image()
│   └── camera_status_message()
│
├── Funciones de Lectura Conjunta (líneas 483-516)
│   └── read_sensor_values()  - Lee todos los sensores
│
├── Funciones de Formateo (líneas 518-534)
│   ├── format_sensor_value()
│   ├── format_switch_state()
│   └── build_light_controls()
│
├── Funciones Web (líneas 552-1007)
│   ├── send_html()           - Página principal
│   ├── send_config_html()    - Página de configuración
│   ├── send_json()           - API JSON
│   ├── send_camera_jpg()     - Imagen cámara
│   └── process_config_post() - Procesa cambios
│
├── Funciones de Utilidad (líneas 1009-1050)
│   ├── get_request_path()
│   ├── setup_access_point()
│   ├── setup_server()
│   └── print_sensor_values()
│
└── Función Principal (líneas 1053-1070)
    └── main()                - Loop principal del servidor
```

### Flujo de Ejecución

```
Inicio
  ├─ Inicializar GPIO y sensores
  ├─ Configurar WiFi AP
  ├─ Iniciar servidor HTTP
  │
  └─ Loop Principal
      ├─ Aceptar conexión cliente
      ├─ Procesar ruta HTTP
      ├─ Leer sensores
      ├─ Actualizar RGB LED
      ├─ Actualizar LCD
      ├─ Enviar respuesta (HTML/JSON)
      └─ Cerrar conexión
```

### Mapeo de Pines

| GPIO | Función | Tipo | Descripción |
|------|---------|------|------------|
| 4 | LED Proximidad | OUT | Digital, ~5mA |
| 12 | Buzzer | OUT | Digital, necesita transistor si >40mA |
| 13 | DHT11 | IN/OUT | One-Wire, temperatura/humedad |
| 14 | PIR | IN | Digital, detección movimiento |
| 21 | I2C SDA | OUT | Pull-up 4.7kΩ |
| 22 | I2C SCL | OUT | Pull-up 4.7kΩ |
| 25 | RGB Blue | OUT | PWM |
| 26 | RGB Green | OUT | PWM |
| 27 | RGB Red | OUT | PWM |
| 33 | Luz (ADC1) | IN | Analógica, fotoresistor |
| 35 | Humedad Suelo (ADC1) | IN | Analógica, sensor |

---

## 🌐 API Web

### Endpoints

#### Dashboard
```
GET /
```
Página HTML principal con datos en tiempo real.

**Respuesta:** HTML interactivo

#### API de Datos
```
GET /api
```
Retorna datos JSON de todos los sensores.

**Respuesta:**
```json
{
  "temperature": 23.5,
  "humidity": 65,
  "light": 45.2,
  "soil_moisture": 78.3,
  "proximity": "Objecte detectat",
  "proximity_led_on": true,
  "light_mode": "auto",
  "light_mode_label": "Mode automatic",
  "camera_available": true,
  "camera_status": "Preparada",
  "camera_url": "/camera.jpg"
}
```

#### Página de Configuración
```
GET /config
```
Formulario para ajustar umbrales.

**Respuesta:** Formulario HTML

#### Guardar Configuración
```
POST /config/save
Content-Type: application/x-www-form-urlencoded

normal_temp_min=20&normal_temp_max=24&max_temp=28&...
```

**Respuesta:** Redirecciona a `/`

#### Control de Luz
```
GET /light/on
GET /light/off
GET /light/auto
```

Controla LED de proximidad.

**Respuesta:** 204 No Content

#### Imagen de Cámara
```
GET /camera.jpg
```

Retorna frame JPEG de la cámara.

**Respuesta:** JPEG image/jpeg

---

## 🐛 Troubleshooting

### LCD No Aparece

**Síntomas:**
- Display no se ilumina
- Caracteres no visibles
- Error en logs

**Soluciones:**

1. Verificar conexión I2C:
```python
from machine import I2C, Pin
i2c = I2C(1, scl=Pin(22), sda=Pin(21))
print(i2c.scan())  # Debe mostrar [39] o similar
```

2. Revisar pull-ups (4.7kΩ en SDA y SCL)

3. Verificar dirección I2C:
```python
# Si no es 0x27, cambiar en main.py
I2C_LCD_ADDRESS = 0x3F  # Común en algunos modelos
```

4. Revisar voltaje (5V en VCC)

### RGB LED No Funciona

**Síntomas:**
- LED no cambia de color
- Solo está rojo o no se enciende

**Soluciones:**

1. Verificar si es ánodo común (VCC a positivo)

2. Comprobar resistencias (330Ω en cada pin R/G/B)

3. Verificar pines GPIO:
```python
set_rgb_color(rgb_led, 255, 0, 0)  # Debe dar rojo
```

4. Revisar si los pines soportan PWM (todos deberían en ESP32)

### DHT11 Lee 0 o Valores Raros

**Síntomas:**
- Lecturas 0°C
- Valores fluctuantes
- "Objecte no detectat"

**Soluciones:**

1. Esperar 2 segundos entre lecturas (DHT11 es lento)

2. Revisar pull-up en pin de datos (4.7kΩ)

3. Verificar voltaje (3.3V o 5V según modelo)

4. Revisar GPIO 13 correctamente conectado

5. Revisar librería DHT:
```python
from dht import DHT11
from machine import Pin
sensor = DHT11(Pin(13))
sensor.measure()
print(sensor.temperature())
```

### Buzzer No Suena

**Síntomas:**
- Sin sonido
- Solo suena débil

**Soluciones:**

1. Verificar polaridad (+ a GPIO 12, - a GND)

2. Comprobar GPIO 12:
```python
speaker = Pin(12, Pin.OUT)
speaker.on()   # Debe sonar
sleep(0.5)
speaker.off()
```

3. Si necesita más corriente, usar transistor

4. Revisar si está en período de cooldown

### WiFi Lento o Inestable

**Síntomas:**
- Página web carga lentamente
- Desconexiones frecuentes
- Errores de conexión

**Soluciones:**

1. Acercarse más a la antena

2. Evitar interferencias (otros WiFi, microondas)

3. Cambiar canal WiFi (editar authmode en `setup_access_point()`)

4. Revisar consumo de potencia (podría ser insuficiente)

### Cámara No Funciona

**Síntomas:**
- "No disponible" en página
- Error al capturar frame

**Soluciones:**

1. Verificar GPIO de cámara (0-3, 5, 6-11, 16-17)

2. Revisar firmware ESP32-CAM con soporte de cámara

3. Comprobar conectores de cámara (planos)

4. Revisar librerías de cámara cargadas

### Configuración Web No se Guarda

**Esperado:** Los cambios se pierden al reiniciar

**Solución:** Para persistencia, implementar EEPROM:
```python
import json
from machine import EEPROM

# Guardar
eeprom = EEPROM()
eeprom[0:100] = json.dumps(ENVIRONMENT_THRESHOLDS).encode()

# Cargar
data = json.loads(eeprom[0:100].decode())
```

---

## 📚 Documentación Adicional

- **[CAMBIOS.md](./CAMBIOS.md)** - Detalles técnicos de cada módulo
- **[WIRING.md](./WIRING.md)** - Esquema completo de conexiones
- **[QUICK_START.md](./QUICK_START.md)** - Guía rápida de inicio

---

## 🤝 Contribuciones

Las contribuciones son bienvenidas. Por favor:

1. Fork el proyecto
2. Crea una rama: `git checkout -b feature/mi-feature`
3. Commit: `git commit -m 'feat: descripción'`
4. Push: `git push origin feature/mi-feature`
5. Abre un Pull Request

---

## 🐞 Reportar Bugs

Si encuentras un bug, abre un issue con:

- Descripción clara del problema
- Pasos para reproducir
- Comportamiento esperado vs. real
- Logs/errores
- Hardware utilizado

---

## 📈 Roadmap Futuro

- [ ] Guardar configuración en EEPROM (persistencia)
- [ ] Sistema de histórico con gráficos
- [ ] Alertas por MQTT
- [ ] Notificaciones por Telegram
- [ ] Integración Home Assistant
- [ ] Scheduler para riego automático
- [ ] Soporte para múltiples invernaderos
- [ ] App móvil nativa

---

## 📋 Requisitos de Sistema

| Aspecto | Requisito |
|--------|-----------|
| Microcontrolador | ESP32-CAM (2GB PSRAM recomendado) |
| Memoria Flash | 4MB mínimo |
| RAM | 320KB disponibles |
| Voltaje | 5V entrada (regulador 3.3V integrado) |
| Corriente | 200mA típico, 2A pico |
| Temperatura | 0-40°C operacional |
| WiFi | 802.11 b/g/n 2.4GHz |

---

## 📊 Performance

| Métrica | Valor |
|--------|-------|
| Lectura de sensores | ~200ms |
| Actualización LCD | ~50ms |
| Ciclo de web | ~5s (configurable) |
| Consumo promedio | 200mA |
| Consumo máximo | 500mA |
| FPS de cámara | 10-15 fps |
| Resolución cámara | 1024x768 |

---

## 📝 Licencia

Este proyecto está bajo licencia **MIT**. Ver [LICENSE](./LICENSE) para detalles.

```
MIT License

Copyright (c) 2026 Hivernacle Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.
```

---

## 👨‍💻 Autores

- **Equipo de Desarrollo** - Implementación, integración y documentación
- **Contribuidores** - Reportes de bugs, sugerencias y mejoras

---

## 📞 Contacto y Soporte

- **Issues**: GitHub Issues para bugs y features
- **Discussions**: GitHub Discussions para preguntas
- **Email**: soporte@hivernacle.dev (si aplica)

---

## 🎓 Recursos

- [MicroPython Official](https://micropython.org)
- [ESP32 Documentation](https://docs.espressif.com/projects/esp-idf/en/latest/esp32/)
- [DHT Sensor Guide](https://learn.adafruit.com/dht)
- [I2C LCD Tutorial](https://randomnerdtutorials.com/esp32-lcd-i2c/)

---

## ⭐ Agradecimientos

- Comunidad MicroPython
- Documentación ESP32
- Contribuidores al proyecto

---

**Última actualización:** Mayo 2026  
**Versión:** 2.0 - Stable  
**Status:** ✅ En Producción

---

<div align="center">

### 🌱 ¡Haz crecer tu invernadero inteligente con Hivernacle! 🌱

**[Ir arriba ⬆️](#-hivernacle---sistema-inteligente-de-monitoreo-de-invernadero)**

</div>
