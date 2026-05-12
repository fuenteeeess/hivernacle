# Esquema de Conexiones - Hivernacle ESP32-CAM

## Diagrama General

```
┌─────────────────────────────────────────────────────────────────┐
│                      ESP32-CAM AI-Thinker                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  POWER PINS:                                                    │
│  ├─ 5V (Entrada) ─────────────────────────────────────────────┤
│  └─ GND (referencia común)                                      │
│                                                                 │
│  GPIO 13: DHT11 sensor (one-wire protocol)                      │
│  ├─ GND ────────────────────→ DHT11 GND                         │
│  ├─ VCC ────────────────────→ DHT11 VCC (5V o 3.3V)            │
│  └─ GPIO13 ────────────────→ DHT11 Data (con pull-up 4.7k)     │
│                                                                 │
│  GPIO 33: Fotoresistor (Light sensor) - ADC1                    │
│  ├─ GND ────────────────────→ GND                               │
│  └─ GPIO33 ────────────────→ Fotorresistor (con divisor)       │
│                                                                 │
│  GPIO 35: Sensor Humedad del Suelo - ADC1                       │
│  ├─ GND ────────────────────→ GND                               │
│  └─ GPIO35 ────────────────→ Sensor Analógico                  │
│                                                                 │
│  GPIO 14: Sensor PIR (Proximidad) - Entrada Digital            │
│  ├─ GND ────────────────────→ GND                               │
│  ├─ VCC ────────────────────→ VCC (5V)                          │
│  └─ GPIO14 ────────────────→ Output PIR                        │
│                                                                 │
│  GPIO 4: LED Proximidad (Salida Digital) 5mA max                │
│  ├─ VCC ────────────────────→ VCC (a través de 330Ω)           │
│  └─ Cátodo ─────────────────→ GND                               │
│                                                                 │
│  GPIO 12: Buzzer/Zumbador (Salida Digital)                      │
│  ├─ GPIO12 ──────────────────→ Buzzer (+)                      │
│  └─ GND ─────────────────────→ Buzzer (-)                      │
│                                                                 │
│  GPIO 27, 26, 25: LED RGB (PWM) - Ánodo Común                   │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ LED RGB (Ánodo Común)                                 │    │
│  │ ├─ VCC ─────────────────→ VCC (5V)                    │    │
│  │ ├─ Red (R)  ────────────→ GPIO27 + 330Ω resistor     │    │
│  │ ├─ Green(G) ────────────→ GPIO26 + 330Ω resistor     │    │
│  │ └─ Blue (B) ────────────→ GPIO25 + 330Ω resistor     │    │
│  └────────────────────────────────────────────────────────┘    │
│                                                                 │
│  GPIO 21 (SDA), 22 (SCL): I2C Bus (LCD 16x2 Display)            │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ LCD 16x2 I2C Module (I2C @ 0x27)                      │    │
│  │ ├─ SDA ──────────────────→ GPIO21 + 4.7k pull-up      │    │
│  │ ├─ SCL ──────────────────→ GPIO22 + 4.7k pull-up      │    │
│  │ ├─ VCC ──────────────────→ 5V                          │    │
│  │ └─ GND ──────────────────→ GND                          │    │
│  └────────────────────────────────────────────────────────┘    │
│                                                                 │
│  GPIO 0-3, 6-11: Reservado para cámara ESP32-CAM               │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

## Tabla de Pines

| PIN | FUNCIÓN | TIPO | PERIFÉRICO | NOTAS |
|-----|---------|------|-----------|-------|
| 4 | LED Proximidad | OUT | Digital | ~5mA máximo |
| 12 | Buzzer | OUT | Digital | Necesita transistor si >40mA |
| 13 | DHT11 | IN/OUT | One-Wire | Temperatura/Humedad |
| 14 | Sensor PIR | IN | Digital | Detección movimiento |
| 21 | I2C SDA | OUT | I2C | Pull-up 4.7kΩ |
| 22 | I2C SCL | OUT | I2C | Pull-up 4.7kΩ |
| 25 | RGB Blue | OUT | PWM | LED RGB ánodo común |
| 26 | RGB Green | OUT | PWM | LED RGB ánodo común |
| 27 | RGB Red | OUT | PWM | LED RGB ánodo común |
| 33 | Luz | IN | ADC1 | Fotoresistor |
| 35 | Humedad Suelo | IN | ADC1 | Sensor analógico |

## Componentes Recomendados

### Sensores
- DHT11 o DHT22: Temperatura/Humedad
- Fotoresistor (LDR) 5k-10kΩ
- Sensor humedad suelo capacitivo o resistivo
- Sensor PIR HC-SR501
- LED RGB 5mm (ánodo común)
- Buzzer pasivo o activo 5V

### Resistencias
- 4.7kΩ: Pull-ups I2C (2x)
- 330Ω: Protección LED RGB (3x)
- 10kΩ: Pull-down para fotoresistor (divisor voltaje)

### Otros
- Display LCD 16x2 I2C (dirección 0x27)
- Módulo fuente alimentación 5V 2A
- Cable USB para programación

## Divisor de Voltaje para ADC

Para la entrada analógica (fotoresistor, humedad suelo):

```
        +5V
         │
        ┌┴┐
        │R│ 10kΩ
        └┬┘
         │
      ┌──┴──┐
      │     │──→ GPIO33/35 (ADC)
      │Sensor
      └──┬──┘
         │
        ┌┴┐
        │R│ 10kΩ
        └┬┘
         │
        GND
```

Valor ADC = (Sensor / (Sensor + R_fijo)) * 4095

## Alimentación

- **5V entrada**: USB o adaptador 5V 2A
- **3.3V ESP32**: Generado internamente (hasta 1A)
- **Distribución**:
  - DHT11: 5V (o 3.3V)
  - LED RGB: 5V (ánodo común)
  - LCD I2C: 5V
  - Sensores analógicos: 5V (entrada ADC tolera 3.3V)
  - PIR: 5V
  - Buzzer: 5V (si es activo)

## I2C Addressing

Default LCD address: `0x27`

Para encontrar dispositivos I2C conectados (desde terminal MicroPython):
```python
from machine import I2C, Pin
i2c = I2C(1, scl=Pin(22), sda=Pin(21))
devices = i2c.scan()
print([hex(device) for device in devices])
```

Direcciones comunes:
- 0x27: LCD 16x2 (mayoría)
- 0x3F: LCD 16x2 (algunas marcas)
- 0x20: LCD genérico

