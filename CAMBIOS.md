# Hivernacle - Cambios Implementados

## Resumen

Se ha completado la implementación de las funcionalidades básicas del sistema de monitoreo de invernadero ESP32-CAM. El sistema ahora incluye:

1. ✅ Sensor de humedad del suelo activado
2. ✅ LED RGB con lógica de alertas por temperatura/humedad
3. ✅ Buzzer/zumbador con sistema de alertas inteligente
4. ✅ Display LCD I2C 16x2 para visualización local
5. ✅ Página web de configuración de umbrales

---

## Configuración de Pines

```
GPIO 4    → LED de proximidad (salida digital)
GPIO 12   → Buzzer/Zumbador (salida digital)
GPIO 13   → Sensor DHT11 (temperatura/humedad)
GPIO 14   → Sensor PIR (proximidad)
GPIO 21   → I2C SDA (LCD 16x2)
GPIO 22   → I2C SCL (LCD 16x2)
GPIO 25   → LED RGB - Azul (PWM)
GPIO 26   → LED RGB - Verde (PWM)
GPIO 27   → LED RGB - Rojo (PWM)
GPIO 33   → Fotorresistor (luz)
GPIO 35   → Sensor humedad del suelo (analógico)
```

---

## Nuevas Funcionalidades

### 1. RGB LED Signaling

El LED RGB proporciona feedback visual basado en las condiciones ambientales:

- **Verde**: Condiciones normales
  - Temperatura: 20-24°C
  - Humedad: 45-65%

- **Amarillo**: Alerta (condiciones anormales)
  - Temperatura: 24-27°C
  - Humedad: 40-70%

- **Rojo + Buzzer**: Crítico (condiciones extremas)
  - Temperatura: >28°C
  - Humedad: >80%

**Archivo**: `main.py` - Función `update_rgb_signaling()`

### 2. Buzzer Alert System

Sistema inteligente de alertas sonoras:
- Patrón "short": 0.1 segundos
- Patrón "long": 0.5 segundos
- Patrón "double": dos pulsos de 0.1 segundos
- Cooldown de 10 segundos entre alertas críticas (evita ruido constante)

**Archivo**: `main.py` - Función `buzz_alert()`

### 3. LCD I2C Display

Display de 16x2 caracteres que muestra:
- **Línea 1**: Temperatura (°C) y Humedad (%)
- **Línea 2**: Luz (%) y Humedad del suelo (%)

Ejemplo de display:
```
T:22.5C H:55%
L:78% S:45%
```

**Archivo**: `main.py` - Clase `LCD16x2I2C`

**Configuración I2C:**
- Bus: I2C(1)
- SDA: GPIO 21
- SCL: GPIO 22
- Dirección: 0x27 (por defecto)

### 4. Web Configuration Interface

Nueva página de configuración accesible en `/config` que permite ajustar:

- **Temperatura Normal**: rango mínimo y máximo
- **Temperatura Máxima Crítica**
- **Humedad Normal**: rango mínimo y máximo
- **Humedad Máxima Crítica**

Los cambios se guardan en tiempo real en la memoria de la ESP32 (no persistente entre reinicios).

**Rutas:**
- `GET /config` - Formulario de configuración
- `POST /config/save` - Guardar cambios
- Redirige a `/` después de guardar

---

## Estructuras de Datos

### ENVIRONMENT_THRESHOLDS

```python
ENVIRONMENT_THRESHOLDS = {
    "normal_temp_min": 20,      # °C
    "normal_temp_max": 24,      # °C
    "warn_temp_min": 24,        # °C
    "warn_temp_max": 27,        # °C
    "max_temp": 28,             # °C - crítico
    "normal_hum_min": 45,       # %
    "normal_hum_max": 65,       # %
    "warn_hum_min": 40,         # %
    "warn_hum_max": 70,         # %
    "max_hum": 80,              # % - crítico
}
```

### RGB_COLORS

```python
RGB_COLORS = {
    "green": (0, 255, 0),       # Normal
    "yellow": (255, 255, 0),    # Alerta
    "red": (255, 0, 0),         # Crítico
    "off": (0, 0, 0),           # Apagado
}
```

### alert_state

```python
alert_state = {
    "last_critical_alert": 0,              # Timestamp ms
    "critical_alert_cooldown": 10000,      # ms
}
```

---

## Funciones Nuevas

### `setup_rgb_led(red_pin, green_pin, blue_pin)`
Inicializa el LED RGB con PWM en los pines especificados.

### `set_rgb_color(rgb_pwm, r, g, b)`
Establece el color del LED RGB (0-255 para cada canal).

### `buzz_alert(pattern="short")`
Activa el buzzer con el patrón especificado.

### `in_range(value, min_val, max_val)`
Verifica si un valor está dentro de un rango (min < value < max).

### `update_rgb_signaling(temp, humidity)`
Actualiza el LED RGB y buzzer basado en condiciones ambientales.

### `update_lcd_display(sensor_values)`
Actualiza el display LCD con los valores de sensores.

### `send_config_html(client)`
Envía la página HTML de configuración.

### `process_config_post(request_text)`
Procesa los datos POST del formulario de configuración.

---

## Integración con Código Existente

### Cambios en `read_sensor_values()`
Ahora llama a `update_rgb_signaling()` y `update_lcd_display()` automáticamente.

### Cambios en `main()` - Manejador de rutas
```python
if request_path == "/config":
    send_config_html(client)
    continue

if request_path == "/config/save" and "POST" in request_text:
    process_config_post(request_text)
    # Redireccionar a /
    continue
```

### Página Principal
Se añadió un botón de configuración (⚙) en la página principal.

---

## Instrucciones de Instalación en ESP32-CAM

### 1. Requisitos de Hardware

- ESP32-CAM AI-Thinker (con cámara)
- Sensor DHT11 (temperatura/humedad)
- LED RGB (ánodo común)
- Buzzer/zumbador
- Fotoresistor (sensor de luz)
- Sensor PIR (proximidad)
- Sensor humedad del suelo (analógico)
- Display LCD 16x2 I2C
- Resistencias pull-up para I2C (4.7kΩ recomendado)

### 2. Cableado

Ver **Configuración de Pines** arriba.

### 3. Upload del Código

```bash
# Usando mpremote
mpremote cp main.py :main.py

# O usando ampy
ampy --port /COM3 put main.py main.py
```

### 4. Test

1. Conectar a la red WiFi: `Hivernacle-ESP32` (contraseña: `12345678`)
2. Acceder a `http://192.168.4.1` en el navegador
3. Verificar que los sensores se actualizan
4. Probar el botón "Configuración" (⚙)

---

## Verificación de Funcionamiento

### LED RGB
- [ ] Verde cuando temp 20-24°C y hum 45-65%
- [ ] Amarillo cuando temp 24-27°C o hum 40-70%
- [ ] Rojo cuando temp >28°C o hum >80%

### Buzzer
- [ ] Suena corto (0.1s) cuando condición crítica
- [ ] No suena más de una vez cada 10 segundos (cooldown)

### LCD I2C
- [ ] Muestra temperatura y humedad en línea 1
- [ ] Muestra luz y humedad del suelo en línea 2
- [ ] Se actualiza cada lectura de sensores

### Página Web
- [ ] Datos de sensores se actualizan en tiempo real
- [ ] Botón de configuración visible
- [ ] `/config` carga formulario HTML
- [ ] POST en `/config/save` actualiza umbrales

---

## Notas Importantes

1. **I2C LCD Address**: Si el display no funciona, probar otras direcciones comunes: 0x27, 0x3F, 0x20
2. **PWM Pins**: Los pines RGB (25, 26, 27) soportan PWM en ESP32
3. **Sensor DHT11**: Requiere librería `dht` (suele incluirse en MicroPython)
4. **Cooldown de Alertas**: El buzzer no sonará más de una vez cada 10 segundos cuando hay condición crítica
5. **Thresholds en RAM**: Los cambios en configuración web se pierden al reiniciar. Para hacerlos persistentes, implementar EEPROM o SPIFFS.

---

## Posibles Mejoras Futuras

1. Guardar configuración en EEPROM/SPIFFS
2. Agregar histórico de lecturas
3. Alertas por MQTT
4. Notificaciones por correo o Telegram
5. Datos en gráficos (web)
6. Modo scheduler para regadío automático
7. Integración con Home Assistant

---

## Troubleshooting

### LCD no aparece
- Verificar dirección I2C (0x27 por defecto)
- Verificar pines SDA (GPIO 21) y SCL (GPIO 22)
- Revisar resistencias pull-up de I2C (4.7kΩ)
- Comprobar conexión de alimentación (5V)

### RGB LED no funciona
- Verificar si es ánodo común o ánodo individual
- Probar con valores RGB directos (255, 0, 0) para rojo
- Revisar resistencias de protección (330Ω recomendado)

### Buzzer no suena
- Verificar polaridad (+/-)
- Comprobar GPIO 12 en dispositivo físico
- Revisar que no esté en período de cooldown

### DHT11 Lee 0 o valores anómalos
- Esperar 2 segundos entre lecturas
- Revisar conexión del pin de datos (GPIO 13)
- Verificar alimentación (3.3V)

---

## Autor
Implementación completada en May 2026

