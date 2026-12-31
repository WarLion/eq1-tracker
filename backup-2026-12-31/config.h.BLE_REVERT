// ============================================================
//  EQ1 TRACKER — configuración central
//  Celestron PowerSeeker 127EQ (montura CG-2 / EQ1) + ESP32
//  Driver: TMC2209 (UART) — Motor: 42BYGH23-A-21DH
// ============================================================
//  TODOS los parámetros mecánicos viven aquí. Si cambias la
//  transmisión o el gusano, toca SOLO este archivo.
// ============================================================
#pragma once

// ---------- Pines ESP32 (DevKit V1 30-pin, no-strapping) ----------
#define PIN_STEP        26
#define PIN_DIR         25
#define PIN_EN          27      // TMC2209: LOW = activo, HIGH = apagado
#define PIN_TMC_TX      17      // TX2 -> PDN_UART (via 1k)
#define PIN_TMC_RX      16      // RX2 <- PDN_UART (via 1k)

#define PIN_ENC_A       18
#define PIN_ENC_B       19
#define PIN_ENC_SW      23      // pulsador del encoder (a GND)

// ---------- Mecánica (VERIFICADA en la montura) ----------
#define MOTOR_FULLSTEPS       200.0f   // 1.8° por paso
#define MOTOR_MICROSTEPS      32       // configurado por UART (TMC2209)
#define BELT_RATIO            3.0f     // GT2 60T / 20T
#define WORM_TEETH            136.0f   // corona del gusano: Celestron CG-2 / PowerSeeker 127EQ

// pasos de STEP que debe generar el ESP32 por revolución del eje RA
#define STEPS_PER_RA_REV  (MOTOR_FULLSTEPS * MOTOR_MICROSTEPS * BELT_RATIO * WORM_TEETH)

// ---------- Velocidades ----------
// 1x sideral = STEPS_PER_RA_REV / 86164.0905 s. Se DERIVA, no se escribe a mano:
// con 1/32 son 2,611,200 pasos/rev -> 30.3050 pps; con 1/16 -> 15.1525 pps.
// Si cambias MOTOR_MICROSTEPS o WORM_TEETH, este valor se recalcula solo.
#define SIDEREAL_SECONDS      86164.0905f
#define SOLAR_RATE_PPS        (STEPS_PER_RA_REV / SIDEREAL_SECONDS)
#define SIDEREAL_DIR          (1)       // sentido sideral inicial (+1/-1); se invierte en caliente con pulsación larga
#define TRACKING_MIN_MULT     0.50f     // límite inferior de ajuste
#define TRACKING_MAX_MULT     2.00f     // límite superior de ajuste
#define TRACKING_STEP_MULT    0.005f    // incremento por clic en AUTO (fino: 0.5%)

#define MANUAL_MAX_PPS        3000.0f   // tope de velocidad manual (5x más rápido; vigilar pérdida de pasos)
#define MANUAL_ACCEL_PPS2     800.0f    // aceleración/deceleración progresiva
#define MANUAL_STEPS_PER_CLICK  40      // pasos por clic en manual (40 = ~1.3" de cielo por muesca)
#define MANUAL_STEP_RATE        600     // pps del movimiento manual (fijo, ~20x sideral)
#define MANUAL_REPEAT_MS        120     // si mantienes el giro, repite cada N ms
#define MANUAL_ENCODER_GAIN   60.0f     // (heredado; ya no se usa en modo pasos)

// ---------- BLE ----------
#define BLE_NAME              "EQ1-Tracker"
#define BLE_SERVICE_UUID      "6e1c0001-4c1a-4a4a-9b1a-7c5e2a1b0001"
#define BLE_CHAR_STATE_UUID   "6e1c0002-4c1a-4a4a-9b1a-7c5e2a1b0001"
#define BLE_CHAR_CMD_UUID     "6e1c0003-4c1a-4a4a-9b1a-7c5e2a1b0001"
#define BLE_STATE_PERIOD_MS   1000

// ---------- Encoder / botón ----------
#define ENC_DEBOUNCE_MS       8         // antirrebote por software en ISR
#define SW_DEBOUNCE_MS        50        // pulsador: 50 ms
#define PRESS_LONG_MS         800       // pulsación larga = invierte sentido (N/S)

// ---------- TMC2209 por UART ----------
#define TMC_RMS_CURRENT_MA    1000      // 1.0 A RMS (datasheet del motor)
#define TMC_HOLD_FACTOR       0.5f      // corriente de retención = 50% (menos calor en seguimiento)
#define TMC_SENSE_OHM         0.11f     // R110 confirmado en el módulo V985 (0.11 Ω)
#define TMC_VREF              0.325f
#define TMC_UART_ADDR         0b00      // MS1=GND, MS2=GND
#define TMC_UART_BAUD         115200

// ---------- Seguridad ----------
#define DRIVER_IDLE_DISABLE_MS  0      // 0 = no deshabilitar; >0 apaga el driver tras N ms sin actividad
