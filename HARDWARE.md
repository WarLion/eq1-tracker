# EQ1 Tracker — componentes y conexiones

Seguimiento sideral DIY para el Celestron PowerSeeker 127EQ (montura CG-2 / EQ1).

- **MCU**: ESP32 DevKit V1 30-pin (ESP32-WROOM-32) — firmware en `firmware/`
- **Driver**: TMC2209 V985 (stepstick) por UART half-duplex
- **Motor**: NEMA 17 42BYGH23-A-21DH (1.0 A/fase, 4.6 Ω, 13 N·cm)
- **Encoder**: EC11 (A/B + pulsador) — el pulsador alterna MANUAL/AUTO
- **Transmisión**: GT2 60T/20T (3:1), banda 2GT-200, centros 58.6 mm
- **Corona del gusano**: 136 dientes → 2,611,200 pasos/rev RA → 30.3050 pps sideral (1/32)
- **Alimentación**: 12 V (XL4015/step-down) para el TMC2209; 5 V/3.3 V desde la placa

## Componentes

| Ref | Valor | Notas |
|-----|-------|-------|
| U1 | ESP32 DevKit V1 | Módulo WROOM-32 |
| U2 | LM2596S-5 | Buck 12 V → 5 V (3 A) |
| U3 | AMS1117-3.3 | LDO 5 V → 3.3 V (1 A) |
| U4 | TMC2209 V985 | Stepstick 2×8, sense R110 = 0.11 Ω |
| J1 | 12 V IN | Bornera 2P (MX126-5.0) |
| J3 | Encoder | JST-XH 5P (A / B / SW / 3V3 / GND) |
| J4 | Motor | JST-XH 4P (A+ / A− / B+ / B−) |
| C1 | 100 µF | Entrada 12 V |
| C2 | 220 µF | Salida 5 V |
| C3 | 10 µF | 3V3 |
| C4 | 100 nF | 5 V |
| C5 | 100 µF / 35 V | **Junto al pin VM del TMC2209** |
| C6 | 100 nF | VIO (3V3) |
| R1 | 1 kΩ | Serie UART TX |
| R2 | 1 kΩ | Serie UART RX |
| R3 | 10 kΩ | Pull-up EN |
| R4 | 1 kΩ | LED serie |
| LED1 | LED 5 mm | Estado |
| SW1 | Botón BOOT | Pulsación a GND |

## Conexiones con el ESP32 DevKit V1 (firmware `config.h`)

| Función | GPIO | Notas |
|---------|------|-------|
| STEP | 26 | → TMC2209 pin 5 |
| DIR | 25 | → TMC2209 pin 7 |
| EN | 27 | → TMC2209 pin 1 (LOW = activo) |
| UART TX | 17 (TX2) | vía 1 kΩ → PDN_UART (pin 4) |
| UART RX | 16 (RX2) | vía 1 kΩ → PDN_UART (pin 4) |
| Encoder A | 18 | J3.1 |
| Encoder B | 19 | J3.2 |
| Encoder SW / botón | 23 | J3.3, a GND |
| (extra) LED | — | no asignado en este firmware |

MS1 y MS2 del TMC2209 a GND (dirección UART 0). UART half-duplex: **D17 y D16 cada uno con 1 kΩ al mismo pin**.

## Alimentación

- **12 V** (J1): VIN del buck, VM del TMC2209 (pin 8, con C5 100 µF/35 V) y GND.
- **5 V**: salida del LM2596 (el 5 V va al VIO del TMC solo si no se usa el 3V3).
- **3V3**: AMS1117 → ESP32 y VIO del TMC2209 (pin 10, con C6 100 nF). **Nunca VIN en VIO**.
- **GND común** entre J1, J3, J4, electrónica y driver.

## TMC2209 (socket 2×8)

| Pin | Señal | Red |
|-----|-------|-----|
| 1 | EN | GPIO27 |
| 2 | MS1 | GND |
| 3 | MS2 | GND |
| 4 | PDN_UART | R1+R2 → TX2(17) / RX2(16) |
| 5 | STEP | GPIO26 |
| 6 | GND | GND |
| 7 | DIR | GPIO25 |
| 8 | VM | 12 V (+ C5 100 µF) |
| 9 | GND | GND |
| 10 | VIO | 3V3 (+ C6 100 nF) |
| 11–14 | M2B/M2A/M1A/M1B | J4 (motor) |
| 15/16 | NC | — |

## Motor (J4)

| J4 | Red | TMC2209 |
|----|-----|---------|
| 1 | MOT_A+ | pin 13 (M1A) |
| 2 | MOT_A− | pin 14 (M1B) |
| 3 | MOT_B+ | pin 12 (M2A) |
| 4 | MOT_B− | pin 11 (M2B) |

## Encoder (J3)

| J3 | Red | ESP32 |
|----|-----|-------|
| 1 | ENC_A | GPIO18 |
| 2 | ENC_B | GPIO19 |
| 3 | ENC_SW | GPIO23 (a GND) |
| 4 | 3V3 | 3V3 |
| 5 | GND | GND |

## Nota sobre la PCB

`pcb/eq1-tracker.kicad_sch` y `pcb/BOM_Y_CONEXIONES.md` describen la placa v1 con
**ESP32-S3-WROOM-1** (STEP=IO6, DIR=IO7, EN=IO5, UART=IO17/IO18, ENC=IO9/IO10/IO11).
El firmware actual (`firmware/src/config.h`) usa el **ESP32 DevKit V1** (26/25/27/17/16/18/19/23).
Si se fabrica la PCB con S3, hay que actualizar `config.h` a esos GPIOs.
