# Guía Rápida - Hivernacle

## Conexión Rápida

1. **Alimentación ESP32**: 5V USB
2. **DHT11**: GPIO 13 + pull-up 4.7k
3. **LCD I2C**: GPIO 21 (SDA) + GPIO 22 (SCL) + pull-ups 4.7k
4. **RGB LED**: GPIO 27 (R), 26 (G), 25 (B) + resistencias 330Ω
5. **Buzzer**: GPIO 12
6. **PIR**: GPIO 14
7. **Sensores analógicos**: GPIO 33 (luz), GPIO 35 (humedad suelo)

## Upload del Código

```bash
# Opción 1: mpremote
mpremote cp main.py :main.py

# Opción 2: ampy
ampy --port /dev/ttyUSB0 put main.py main.py
```

## Acceso Web

1. Conectar a WiFi: `Hivernacle-ESP32`
   - Contraseña: `12345678`

2. Acceder a: `http://192.168.4.1`

3. Rutas disponibles:
   - `/` - Dashboard principal
   - `/api` - JSON con datos
   - `/config` - Página de configuración
   - `/light/on|off|auto` - Control LED

## Verificación del Hardware

### LED RGB
```python
# Test rojo
set_rgb_color(rgb_led, 255, 0, 0)    # Rojo
set_rgb_color(rgb_led, 0, 255, 0)    # Verde
set_rgb_color(rgb_led, 0, 0, 255)    # Azul
```

### Buzzer
```python
buzz_alert("short")   # 0.1s
buzz_alert("long")    # 0.5s
buzz_alert("double")  # 2x 0.1s
```

### LCD
```python
lcd.clear()
lcd.print("Temp: 23.5C", row=0, col=0)
lcd.print("Hum: 65%", row=1, col=0)
```

## Solución de Problemas

| Problema | Solución |
|----------|----------|
| LCD no aparece | Verificar I2C scan(), revisar pull-ups (4.7k) |
| RGB no funciona | Verificar si es ánodo común, revisar resistencias (330Ω) |
| DHT11 lee 0 | Esperar 2s entre lecturas, revisar GPIO 13 |
| Buzzer no suena | Verificar polaridad, comprobar GPIO 12, revisar cooldown |
| WiFi lento | Alejarse de WiFi 5GHz, revisar antena |

## Thresholds Predeterminados

- **Temp normal**: 20-24°C → Verde
- **Temp alerta**: 24-27°C → Amarillo
- **Temp crítica**: >28°C → Rojo + Buzzer
- **Hum normal**: 45-65% → Verde
- **Hum alerta**: 40-70% → Amarillo
- **Hum crítica**: >80% → Rojo + Buzzer

Cambiar en `/config`

## Pines Disponibles (Reservados)

- GPIO 0-3, 6-11: Cámara ESP32-CAM
- GPIO 32, 34, 36, 39: Posibles alternativas si necesitas más ADC

## I2C Scan

```python
from machine import I2C, Pin
i2c = I2C(1, scl=Pin(22), sda=Pin(21))
print(i2c.scan())  # Devuelve [39] para dirección 0x27
```

## Archivo de Configuración Recomendado

Guardar en `/sd/config.json` (requiere SPIFFS):

```json
{
  "normal_temp_min": 20,
  "normal_temp_max": 24,
  "max_temp": 28,
  "normal_hum_min": 45,
  "normal_hum_max": 65,
  "max_hum": 80
}
```

## Performance

- Lectura sensores: ~200ms
- Actualización LCD: ~50ms
- Ciclo web: ~5s (configurable en UI_POLL_MS)
- Memoria usada: ~70% flash

## Referencia de Funciones Clave

```python
# Sensores
read_temperature_and_humidity()      # Retorna (temp, hum)
read_light()                          # Retorna 0-100%
read_soil_moisture()                  # Retorna 0-100%
is_proximity_detected()               # Retorna True/False

# Actuadores
set_rgb_color(rgb_led, r, g, b)      # Establece color
buzz_alert(pattern)                   # Activa buzzer
set_light_mode(mode)                  # "on", "off", "auto"

# Web
send_html(client, sensor_values)      # Envía página
send_config_html(client)              # Envía formulario
process_config_post(request_text)     # Procesa POST

# LCD
lcd.print(text, row, col)             # Imprime en LCD
lcd.clear()                           # Limpia display
```

## Consumo de Energía Aproximado

| Componente | Consumo |
|-----------|---------|
| ESP32 | 80-150mA |
| DHT11 | 2mA |
| LED RGB | 60mA (máximo) |
| Buzzer | 30mA |
| LCD I2C | 10mA |
| Sensores | 5mA |
| **Total** | **~200mA típico** |

Recomendación: Fuente 5V 2A mínimo

## Estado de Desarrollo

✅ Prototipo funcional
✅ Hardware integrado
✅ Web server operativo
⏳ Testing en campo
⏳ Persistencia (EEPROM)
⏳ MQTT
⏳ Notificaciones

