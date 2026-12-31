# EQ1 Tracker v1 — Lista de componentes (BOM) y conexiones

Generado del netlist (`netlist.net`) del esquemático `eq1-tracker.kicad_sch`.

## Componentes

| Ref | Valor | Footprint (KiCad) | Notas |
|-----|-------|-------------------|-------|
| U1 | ESP32-S3-WROOM-1 | RF_Module:ESP32-S3-WROOM-1 | MCU, módulo con antena |
| U2 | LM2596S-5 | Package_TO_SOT_SMD:TO-263-5_TabPin3 | Buck 12V→5V (3A) |
| U3 | AMS1117-3.3 | Package_TO_SOT_SMD:SOT-223-3_TabPin2 | LDO 5V→3.3V (1A) |
| U4 | TMC2209 socket | PinHeader_2x08_P2.54mm_Vertical | Socket stepstick 2×8 |
| J1 | 12V IN | TerminalBlock_MaiXu_MX126-5.0-02P_P5.00mm | Bornera 2P |
| J3 | ENCODER | JST_XH_B5B-XH-A_1x05_P2.50mm | 5 pines (A/B/SW/3V3/GND) |
| J4 | MOTOR | JST_XH_B4B-XH-A_1x04_P2.50mm | 4 pines (A+/A−/B+/B−) |
| C1 | 100 µF | CP_Radial_D6.3mm_P2.50mm | Entrada 12V |
| C2 | 220 µF | CP_Radial_D8.0mm_P3.50mm | Salida 5V |
| C3 | 10 µF | C_Disc_D5.0mm_W2.5mm_P2.50mm | 3V3 |
| C4 | 100 nF | C_Disc_D5.0mm_W2.5mm_P2.50mm | 5V |
| C5 | 100 µF/35V | CP_Radial_D6.3mm_P2.50mm | **Junto al VM del TMC2209** |
| C6 | 100 nF | C_Disc_D5.0mm_W2.5mm_P2.50mm | VIO (3V3) |
| R1 | 1 kΩ | R_Axial_DIN0207_P7.62mm | Serie UART TX |
| R2 | 1 kΩ | R_Axial_DIN0207_P7.62mm | Serie UART RX |
| R3 | 10 kΩ | R_Axial_DIN0207_P7.62mm | Pull-up EN |
| R4 | 1 kΩ | R_Axial_DIN0207_P7.62mm | LED serie |
| LED1 | LED 5 mm | LED_THT:LED_D5.0mm | Estado |
| SW1 | BOOT | Button_Switch_THT:SW_PUSH_6mm | Botón BOOT/EN |

## Conexiones (redes)

### Alimentación
- **/12V**: J1.1 (IN 12V), U2.1 (VIN), U2.5 (ON/OFF, siempre activo), U4.8 (VM del TMC2209), C1.1
- **/5V**: U2.2 (OUT), U2.4 (FB), C2.1, C4.1, U3.3 (VI)
- **/3V3**: U3.2 (VO), C3.1, C6.1, U1.2, J3.4, U4.10 (VIO)
- **/GND**: J1.2, J3.5, J4.4, C1/C2/C3/C4/C5/C6, U2.3, U3.1, U1.1+40+41, U4.2 (MS1), U4.3 (MS2), U4.6, U4.9, R3.2, SW1.2, LED1.1 (K)

### TMC2209 (U4, socket stepstick 2×8)
| Pin | Señal | Red |
|-----|-------|-----|
| 1 | EN | /TMC_EN → U1.5 (IO5) |
| 2 | MS1 | GND (dirección UART 0) |
| 3 | MS2 | GND |
| 4 | PDN_UART | /TMC_UART → R1.1, R2.1 |
| 5 | STEP | /TMC_STEP → U1.6 (IO6) |
| 6 | GND | GND |
| 7 | DIR | /TMC_DIR → U1.7 (IO7) |
| 8 | VM | /12V (+ C5 100µF/35V) |
| 9 | GND | GND |
| 10 | VIO | /3V3 (+ C6 100nF) |
| 11 | M2B | /MOT_B− → J4.4 |
| 12 | M2A | /MOT_B+ → J4.3 |
| 13 | M1A | /MOT_A+ → J4.1 |
| 14 | M1B | /MOT_A− → J4.2 |
| 15/16 | NC | — |

### UART (one-wire del TMC2209)
- R1: 1k entre U1.10 (IO17, TX2) y /TMC_UART (PDN_UART)
- R2: 1k entre U1.11 (IO18, RX2) y /TMC_UART (PDN_UART)

### Encoder (J3, JST-XH 5P)
| J3 pin | Red | ESP32-S3 |
|--------|-----|----------|
| 1 | /ENC_A | U1.17 (IO9) |
| 2 | /ENC_B | U1.18 (IO10) |
| 3 | /ENC_SW | U1.19 (IO11) |
| 4 | /3V3 | 3V3 |
| 5 | /GND | GND |

SW1 (BOOT) comparte /ENC_SW (pulsación de boot) y /GND.

### Motor (J4, JST-XH 4P)
| J4 | Red | TMC2209 |
|----|-----|---------|
| 1 | /MOT_A+ | pin 13 (M1A) |
| 2 | /MOT_A− | pin 14 (M1B) |
| 3 | /MOT_B+ | pin 12 (M2A) |
| 4 | /MOT_B− | pin 11 (M2B) |

### LED de estado y BOOT
- /LED_DRV: U1.20 (IO12) → R4.1
- /LED: R4.2 → LED1.2 (A); LED1.1 (K) → GND
- /BOOT_EN: U1.3 (EN) → R3.1 (pull-up 10k a 3V3), SW1.1 (pulsar a GND)

## Mapeo ESP32-S3 (pin ↔ GPIO)
| GPIO | Función |
|------|---------|
| IO3 | EN (pull-up + SW1) |
| IO5 | TMC EN |
| IO6 | TMC STEP |
| IO7 | TMC DIR |
| IO9 | ENC A |
| IO10 | ENC B |
| IO11 | ENC SW |
| IO12 | LED |
| IO17 | UART TX2 → R1 → PDN_UART |
| IO18 | UART RX2 → R2 → PDN_UART |

> Ojo: este mapeo es de **ESP32-S3**. El firmware actual (`config.h`) apunta al
> ESP32-WROOM-32 (STEP=26, DIR=25, EN=27, TX=17, RX=16, ENC A=18, B=19, SW=23).
> Si la PCB va con S3, actualiza `config.h` a estos GPIOs.
