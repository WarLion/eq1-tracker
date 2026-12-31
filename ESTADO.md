# EQ1 Tracker — estado del proyecto

Proyecto: seguimiento sideral DIY para Celestron PowerSeeker 127EQ (montura CG-2 / EQ1).
Hardware: ESP32 DevKit V1 + TMC2209 V985 (R110) + NEMA 17 42BYGH23-A-21DH + encoder EC11 + GT2 60:20.

## Constantes verificadas
- Corona del gusano: **136 dientes** (confirmado por conteo físico y por ser Celestron CG-2).
- Motor: 200 pasos/vuelta, 1.0 A/fase, 4.6 Ω, 13 N·cm.
- Transmisión GT2: 60T/20T = 3:1. Banda 2GT-200 → **centros 58.6 mm**.
- Micropasos 32 (por UART) → **2,611,200 pasos/rev RA** → **30.3050 pps** a sideral.
- Revolución sideral: 86,164.0905 s.
- TMC2209: sense R110 = **0.11 Ω**, 1.0 A RMS, StealthChop, `pdn_disable(true)` + `mstep_reg_select(true)` (sin esto usa MS1/MS2 = 1/8).
- UART: PDN_UART half-duplex, D17 y D16 cada uno con **1 kΩ** al mismo pin. MS1/MS2 a GND (dirección 0).

## Pinout (serigrafía de la placa)
D26=STEP, D25=DIR, D27=EN, D17=TX, D16=RX, D18=ENC A, D19=ENC B, D23=botón.
3V3→VIO (nunca VIN). VM→12V del XL4015 con 100 µF/35V. GND común.

## Firmware
`/srv/hermes-archivos/eq1-tracker/firmware/` (PlatformIO, esp32dev, TMCStepper 0.7.3).
Copia en la PC de Warlion: `~/Descargas/autotrack/{platformio.ini, src/{config.h, main.cpp}}`.
Compila y flashea; `test_connection = 0`, `microsteps = 32`.

Mecánica de control:
- Modo MANUAL al arrancar: velocidad por ventana de 100 ms (`cps × MANUAL_ENCODER_GAIN`), rampa con `MANUAL_ACCEL_PPS2`, tope `MANUAL_MAX_PPS`.
- Modo AUTO: `SOLAR_RATE_PPS × trackingMult`, sentido `SIDEREAL_DIR`; el encoder ajusta `trackingMult` en pasos de `TRACKING_STEP_MULT`, límites `TRACKING_MIN_MULT..MAX`.
- Pulsador alterna MANUAL/AUTO (antirrebote 50 ms).
- Pulso STEP por esp-timer one-shot con tiempo absoluto (`nextStepUs`), `stepMux` protege el estado compartido, `stepGen` invalida callbacks viejos.
- `pulseStep()` con `esp_rom_delay_us(2)`.

## Valores actuales de config
MANUAL_ENCODER_GAIN 12.0 (pps por click), MANUAL_MAX_PPS 1200, ENC_DEBOUNCE_MS 5,
TRACKING_STEP_MULT 0.02, TRACKING_MIN/MAX 0.50/2.00, SIDEREAL_DIR +1 (POR VERIFICAR).

## Pendientes
1. **Probar en la montura**: alinear al polo, AUTO 1.00×, mirar estrella; si se escapa al doble de velocidad que con motor apagado → `SIDEREAL_DIR = -1`.
2. Viabilidad de PCB (KiCad) — solo cuando el firmware esté cerrado.
3. Etapa futura: Wi-Fi + OTA + página web de control (sustituye app Android/BLE).
4. Descartado por ahora: LCD/OLED (el Serial del PC y el mult= ya bastan; añadirlo es fácil pero no aporta en pruebas).

## Trampas conocidas
- El ESP32 se desconecta del USB de forma intermitente (cable/puerto); al reconectar cambia de `/dev/ttyACM0` a `ACM1` y vuelve a ser de root → `sudo chmod a+rw /dev/ttyACM*`.
- Grupo `dialout` no aplica sin cerrar sesión.
- No conectar/desconectar el motor con 12V vivos.
- El XL4015 es ajustable: regular a 12.0 V medidos antes de conectar.
