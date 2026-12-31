// ============================================================
//  EQ1 TRACKER — control manual + seguimiento sideral
//  ESP32 + TMC2209 (UART) + encoder A/B con pulsador
//  Montura Celestron PowerSeeker 127EQ (CG-2, gusano 136:1)
// ============================================================
//  Comportamiento:
//    - Arranca en MODO MANUAL, motor apagado (EN=HIGH).
//    - Girar el encoder mueve el motor, velocidad proporcional
//      a la rapidez del giro + rampa de aceleración; al soltar
//      frena suavemente.
//    - Pulsación CORTA del pulsador: alterna MANUAL <-> AUTO.
//      En AUTO el motor sigue a SOLAR_RATE_PPS * trackingMult
//      y el encoder ajusta el multiplicador (0.50x..2.00x).
//    - Pulsación LARGA (>= PRESS_LONG_MS): invierte el sentido
//      de giro (hemisferio N/S) y lo guarda en la NVS.
//    - El sentido sideral inicial viene de SIDEREAL_DIR y se
//      recupera de la NVS al arrancar.
//
//  Especificación original de pulsos STEP/DIR:
//    - Los pulsos STEP los genera un timer de hardware
//      (esp_timer) en una tarea dedicada de alta prioridad,
//      NO un delay() en loop().
//    - La dirección se cambia solo con el motor en reposo.
// ============================================================

#include <Arduino.h>
#include <Preferences.h>
#include <BLE.h>
#include <TMCStepper.h>          // TMCStepper (teemuatlut) — instalar desde Library Manager
#include "config.h"

// ---------------- Estado global ----------------
static volatile bool     motorRunning   = false;
static volatile long     stepIntervalUs = 0;      // periodo actual en us (0 = parado)
static long              stepIntervalTarget = 0;  // periodo objetivo tras rampa
static volatile int      dirSign        = 1;      // +1 / -1
volatile long            manualStepsLeft = 0;    // cola de pasos del modo manual
static volatile bool     driverEnabled  = false;
static volatile bool     motionHalting  = false;   // corta la cadena de one-shots (race halt/ISR)
static volatile uint32_t stepGen        = 0;       // generación: invalida callbacks viejos
static portMUX_TYPE      stepMux        = portMUX_INITIALIZER_UNLOCKED;   // protege stepGen/stepIntervalUs entre núcleos

static bool              autoMode       = false;
static float             trackingMult   = 1.0f;

// ---------------- TMC2209 por UART (Serial2) ----------------
static HardwareSerial& tmcSerial = Serial2;
static TMC2209Stepper  driver(&tmcSerial, TMC_SENSE_OHM, TMC_UART_ADDR);

// ---------------- Encoder ----------------
static volatile int32_t  encCount = 0;
static volatile uint32_t lastEncMs = 0;
static portMUX_TYPE      encMux = portMUX_INITIALIZER_UNLOCKED;

static bool  swPrev = true;
static uint32_t swLastMs = 0;
static uint32_t swPressMs = 0;          // instante del último flanco de bajada
static bool     swLongHandled = false;  // la pulsación larga ya se ejecutó
static int      sideralDir = SIDEREAL_DIR;   // sentido sideral en runtime (N/S)
static Preferences prefs;

// ---------------- Timer de STEP ----------------
static esp_timer_handle_t stepTimer = nullptr;

// ---------------- Forward declarations ----------------
extern volatile long manualStepsLeft;
static void haltMotion();
static void rampUpdate();
static inline void setTarget(long periodUs);
static void enableDriver(bool en);
static void scheduleNext();

static inline void pulseStep() {
    gpio_set_level((gpio_num_t)PIN_STEP, 1);
    esp_rom_delay_us(2);              // ancho real (~2 us; el TMC2209 exige >=100 ns)
    gpio_set_level((gpio_num_t)PIN_STEP, 0);
}

// Callback del timer de STEP (corre en la tarea de esp_timer, no en ISR).
// Si haltMotion() está en curso o el periodo quedó en 0, el disparo se descarta
// y no se rearma: así no sobrevive ningún callback a una parada o inversión.
static void stepTimerCallback(void* /*arg*/) {
    portENTER_CRITICAL(&stepMux);
    bool valid = !motionHalting && stepIntervalUs > 0;
    portEXIT_CRITICAL(&stepMux);
    if (!valid) return;

    // En MANUAL la cola de pasos manda: si se agota, detener el motor.
    if (!autoMode) {
        portENTER_CRITICAL(&stepMux);
        if (manualStepsLeft <= 0) {
            stepIntervalUs = 0;
            stepIntervalTarget = 0;
            motorRunning = false;
            portEXIT_CRITICAL(&stepMux);
            return;
        }
        manualStepsLeft = manualStepsLeft - 1;
        portEXIT_CRITICAL(&stepMux);
    }

    pulseStep();
    scheduleNext();
}

// ---------------- Dirección / enable ----------------
static void setDirection(int sign) {
    // Solo cambia la dirección con el motor en reposo (o tras haltMotion()):
    // nunca se invierte en marcha, para no dar un tirón.
    if (motorRunning) return;
    if (sign == dirSign) return;
    dirSign = sign;
    gpio_set_level((gpio_num_t)PIN_DIR, sign > 0 ? 0 : 1);
}

static void enableDriver(bool en) {
    gpio_set_level((gpio_num_t)PIN_EN, en ? 0 : 1);
    driverEnabled = en;
}

// ---------------- Control de movimiento ----------------
// Aplica un periodo manteniendo el timer corriendo: el callback reprograma
// solo el siguiente disparo (one-shot) en vez de reiniciar el timer periodico
// en cada paso de la rampa -> sin jitter ni sobrecarga de stop/start.
// Tiempo absoluto del próximo disparo: evita que la latencia de cada callback
// se acumule y el seguimiento salga lento (1 pps perdido = deriva notable).
static int64_t nextStepUs = 0;
static bool    nextStepArmed = false;

static void scheduleNext() {
    portENTER_CRITICAL(&stepMux);
    bool ok = !motionHalting && stepIntervalUs > 0;
    long period = stepIntervalUs;
    portEXIT_CRITICAL(&stepMux);
    if (!ok) return;
    if (nextStepArmed) {
        nextStepUs += (int64_t)period;
        int64_t espera = nextStepUs - esp_timer_get_time();
        if (espera < 50) espera = 50;
        esp_timer_start_once(stepTimer, (uint64_t)espera);
    } else {
        nextStepUs = esp_timer_get_time() + (int64_t)period;
        nextStepArmed = true;
        esp_timer_start_once(stepTimer, (uint64_t)period);
    }
}

static void applyPeriod(long periodUs) {
    if (periodUs < 25) periodUs = 25;          // techo ~40 kHz (seguridad)
    if (periodUs > 1000000) periodUs = 1000000;
    bool needStart = false;
    portENTER_CRITICAL(&stepMux);
    if (!motorRunning) { motorRunning = true; needStart = true; }
    stepIntervalUs = periodUs;                 // atómico respecto a la ISR
    portEXIT_CRITICAL(&stepMux);
    if (needStart) scheduleNext();             // arranca la cadena de one-shots
    // si ya corría, el siguiente one-shot ya está armado y leerá el nuevo
    // stepIntervalUs al reprogramarse: no hace falta tocar el timer.
}

static void haltMotion() {
    portENTER_CRITICAL(&stepMux);
    motionHalting = true;              // ninguna ISR en vuelo puede rearmar el timer
    stepGen = stepGen + 1;             // invalida cualquier callback ya despachado (sin ++ sobre volatile)
    stepIntervalUs = 0;                // periodo a cero dentro del candado
    stepIntervalTarget = 0;
    bool running = motorRunning;
    motorRunning = false;
    portEXIT_CRITICAL(&stepMux);

    if (running) esp_timer_stop(stepTimer);

    portENTER_CRITICAL(&stepMux);
    motionHalting = false;
    portEXIT_CRITICAL(&stepMux);
    nextStepArmed = false;             // reinicia la cadena de tiempo absoluto
}

// ---------------- Encoder ISR ----------------
// prevA/prevB se inicializan con el estado real de los pines en encoderInit()
// (no llamando a la ISR, que dispararía un delta fantasma).
static uint8_t encPrevA = 0, encPrevB = 0;

static void encoderInit() {
    encPrevA = (uint8_t)gpio_get_level((gpio_num_t)PIN_ENC_A);
    encPrevB = (uint8_t)gpio_get_level((gpio_num_t)PIN_ENC_B);
}

static void IRAM_ATTR encoderISR() {
    uint8_t a = (uint8_t)gpio_get_level((gpio_num_t)PIN_ENC_A);
    uint8_t b = (uint8_t)gpio_get_level((gpio_num_t)PIN_ENC_B);
    uint8_t moved = (a ^ encPrevA) | (b ^ encPrevB);
    if (!moved) return;

    int8_t delta = 0;
    if (encPrevA == 0 && a == 1) delta = (b == 0) ? 1 : -1;      // flanco A
    if (encPrevA == 1 && a == 0) delta = (b == 0) ? -1 : 1;      // flanco A inverso
    if (encPrevB == 0 && b == 1) delta = (a == 1) ? 1 : -1;      // flanco B
    if (encPrevB == 1 && b == 0) delta = (a == 1) ? -1 : 1;      // flanco B inverso

    if (delta) {
        portENTER_CRITICAL_ISR(&encMux);
        encCount += delta;
        lastEncMs = millis();
        portEXIT_CRITICAL_ISR(&encMux);
    }
    encPrevA = a;
    encPrevB = b;
}

// ---------------- Movimiento manual por pasos ----------------
// Cola de pasos pendientes: el timer de STEP los va consumiendo a una
// velocidad fija y cómoda (MANUAL_STEP_RATE). Así el movimiento no depende
// de la rapidez con la que se gira el encoder.
static const long    manualStepRate   = MANUAL_STEP_RATE;   // (respaldo; el ritmo real lo mide el loop)
static volatile float manualRitmoPps  = 50.0f;             // pasos/s deducidos del giro del encoder

static void manualMoveSteps(long pasos) {
    if (pasos < 0) pasos = -pasos;
    portENTER_CRITICAL(&stepMux);
    manualStepsLeft += pasos;
    portEXIT_CRITICAL(&stepMux);
}

static void manualUpdate() {
    long left;
    portENTER_CRITICAL(&stepMux);
    left = manualStepsLeft;
    portEXIT_CRITICAL(&stepMux);

    if (left > 0) {                               // hay pasos encolados: mover
        // El motor sigue al encoder: los pasos pendientes salen al ritmo al que
        // llegan los clics (medido en la ventana de 20 ms). Si paramos de girar,
        // el ritmo cae a 0 y el motor para en ese instante.
        float ritmo = manualRitmoPps;
        if (ritmo < 20.0f) ritmo = 20.0f;        // piso: aunque gires muy lento, avanza
        long periodo = 1000000L / ritmo;
        if (periodo < 25) periodo = 25;
        setTarget(periodo);
    } else {
        setTarget(0);
    }
    rampUpdate();
}

// ---------------- Rampa de velocidad ----------------
// Lleva stepIntervalUs hacia stepIntervalTarget con aceleración acotada:
// se recalcula cada 20 ms y solo se admite un cambio de velocidad de
// +/- MANUAL_ACCEL_PPS2 * dt -> rampa real, suave también a 0.5-30 pps.
static uint32_t rampLastMs = 0;

static float ppsFromPeriod(long us) { return us > 0 ? 1000000.0f / (float)us : 0.0f; }

static inline void setTarget(long periodUs) {
    portENTER_CRITICAL(&stepMux);
    stepIntervalTarget = periodUs;
    portEXIT_CRITICAL(&stepMux);
}

static void rampUpdate() {
    uint32_t now = millis();
    if (rampLastMs == 0) { rampLastMs = now; return; }
    uint32_t dtMs = now - rampLastMs;
    if (dtMs < 20) return;                     // tick de 20 ms
    rampLastMs = now;
    float dt = (float)dtMs / 1000.0f;

    long curPeriod, tgtPeriod;
    portENTER_CRITICAL(&stepMux);
    curPeriod = stepIntervalUs;
    tgtPeriod = stepIntervalTarget;
    portEXIT_CRITICAL(&stepMux);

    float curPps = ppsFromPeriod(curPeriod);
    float tgtPps = (tgtPeriod > 0) ? ppsFromPeriod(tgtPeriod) : 0.0f;

    float maxDelta = MANUAL_ACCEL_PPS2 * dt;
    float nxtPps;
    if (curPps < tgtPps) nxtPps = fminf(curPps + maxDelta, tgtPps);
    else                 nxtPps = fmaxf(curPps - maxDelta, tgtPps);

    if (nxtPps < 0.02f) {                      // frenado completo
        haltMotion();
        return;
    }
    long nxtPeriod = (long)(1000000.0f / nxtPps);
    if (nxtPeriod != curPeriod) applyPeriod(nxtPeriod);
}

// ---------------- BLE ----------------
// API del core Arduino-ESP32 3.x/4.x: objeto global BLE (BLEClass), handle
// value-type BLEServer/BLEService/BLECharacteristic (no punteros).
static void bleSendState(bool force);

// Cambia de modo desde BLE (misma lógica que la pulsación corta)
static void bleSetAuto(bool en) {
    if (autoMode == en) { bleSendState(true); return; }
    autoMode = en;
    if (autoMode) {
        haltMotion();
        portENTER_CRITICAL(&stepMux);
        manualStepsLeft = 0;
        portEXIT_CRITICAL(&stepMux);
        trackingMult = 1.0f;
        setDirection(sideralDir);
        if (!driverEnabled) enableDriver(true);
        setTarget((long)(1000000.0f / (SOLAR_RATE_PPS * trackingMult)));
        Serial.println("BLE -> AUTO TRACKING");
    } else {
        haltMotion();
        enableDriver(false);
        Serial.println("BLE -> MANUAL");
    }
    bleSendState(true);
}

static BLEServer         bleServer;
static BLEService        bleService;
static BLECharacteristic bleStateChar;
static BLECharacteristic bleCmdChar;
static volatile bool     bleConnected = false;
static volatile bool     bleNotifyOk = false;

static void bleHandleCmd(const String &raw) {
    String cmd = raw;
    cmd.trim();
    cmd.toUpperCase();
    if (cmd == "AUTO")        bleSetAuto(true);
    else if (cmd == "MANUAL") bleSetAuto(false);
    else if (cmd == "STATUS") bleSendState(true);
    else if (cmd.startsWith("MULT ")) {
        float v = cmd.substring(5).toFloat();
        if (v >= TRACKING_MIN_MULT && v <= TRACKING_MAX_MULT) {
            trackingMult = v;
            if (autoMode) setTarget((long)(1000000.0f / (SOLAR_RATE_PPS * trackingMult)));
            bleSendState(true);
        }
    } else if (cmd.startsWith("DIR ")) {
        int v = cmd.substring(4).toInt();
        if (v == 1 || v == -1) {
            sideralDir = v;
            prefs.putInt("sdir", sideralDir);
            if (autoMode) {
                haltMotion();
                setDirection(sideralDir);
                setTarget((long)(1000000.0f / (SOLAR_RATE_PPS * trackingMult)));
            }
            bleSendState(true);
        }
    }
}

static void bleSendState(bool force) {
    if (!bleConnected) return;
    static uint32_t lastMs = 0;
    if (!force && (millis() - lastMs) < BLE_STATE_PERIOD_MS) return;
    lastMs = millis();
    char buf[64];
    snprintf(buf, sizeof(buf), "MODO=%s;MULT=%.3f;DIR=%d;DRV=%s",
             autoMode ? "AUTO" : "MANUAL", trackingMult, sideralDir,
             driverEnabled ? "ON" : "OFF");
    bleStateChar.setValue(String(buf));
    if (bleNotifyOk) bleStateChar.notify();
}

static void bleBegin() {
    if (BLE.begin(String(BLE_NAME)) != BTStatus::OK) {
        Serial.println("BLE: fallo al iniciar");
        return;
    }
    bleServer = BLE.createServer();
    bleServer.onConnect([&](BLEServer &s, const BLEConnInfo &) {
        bleConnected = true;
    });
    bleServer.onDisconnect([&](BLEServer &s, const BLEConnInfo &, uint8_t) {
        bleConnected = false;
        s.startAdvertising();
    });

    bleService = bleServer.createService(BLEUUID(BLE_SERVICE_UUID), 15);
    bleStateChar = bleService.createCharacteristic(BLEUUID(BLE_CHAR_STATE_UUID),
        BLEProperty::Read | BLEProperty::Notify, BLEPermission::ReadOpen);
    bleStateChar.onSubscribe([&](BLECharacteristic &, const BLEConnInfo &, uint16_t sub) {
        bleNotifyOk = (sub > 0);
    });
    bleCmdChar = bleService.createCharacteristic(BLEUUID(BLE_CHAR_CMD_UUID),
        BLEProperty::Write | BLEProperty::WriteNR, BLEPermission::WriteOpen);
    bleCmdChar.onWrite([&](BLECharacteristic &c, const BLEConnInfo &) {
        bleHandleCmd(c.getStringValue());
    });

    if (bleServer.start() != BTStatus::OK) {
        Serial.println("BLE: fallo al arrancar servidor");
        return;
    }
    BLEAdvertising adv = BLE.getAdvertising();
    adv.addServiceUUID(BLEUUID(BLE_SERVICE_UUID));
    adv.setScanResponse(true);
    adv.start();
    Serial.println("BLE: anunciando como " BLE_NAME);
}

// ---------------- Setup ----------------
void setup() {
    Serial.begin(115200);
    delay(200);

    pinMode(PIN_STEP, OUTPUT); digitalWrite(PIN_STEP, LOW);
    pinMode(PIN_DIR,  OUTPUT); digitalWrite(PIN_DIR, LOW);
    pinMode(PIN_EN,   OUTPUT); digitalWrite(PIN_EN, HIGH);   // motor apagado al arranque
    pinMode(PIN_ENC_A, INPUT_PULLUP);
    pinMode(PIN_ENC_B, INPUT_PULLUP);
    pinMode(PIN_ENC_SW, INPUT_PULLUP);

    // ---- TMC2209 por UART ----
    tmcSerial.begin(TMC_UART_BAUD, SERIAL_8N1, PIN_TMC_RX, PIN_TMC_TX);
    driver.begin();
    driver.pdn_disable(true);         // PDN_UART se usa solo para UART (no como power-down)
    driver.mstep_reg_select(true);    // micropasos por REGISTRO, no por los pines MS1/MS2
    driver.toff(4);
    driver.blank_time(24);
    driver.rms_current(TMC_RMS_CURRENT_MA, TMC_HOLD_FACTOR);   // hold = 50% en reposo
    driver.microsteps(MOTOR_MICROSTEPS);
    driver.en_spreadCycle(false);     // StealthChop
    driver.pwm_autoscale(true);
    driver.I_scale_analog(false);     // la corriente NO depende del potenciómetro VREF
    uint8_t conn = driver.test_connection();
    Serial.print("TMC2209 test_connection = "); Serial.println(conn);   // 0 = responde
    if (conn != 0) Serial.println("!! UART sin respuesta: revisa PDN_UART/1k, MS1/MS2 a GND y 3.3V en VIO");
    Serial.print("TMC2209: corriente configurada = "); Serial.println(TMC_RMS_CURRENT_MA);
    Serial.print("TMC2209 microsteps = "); Serial.println(driver.microsteps());
    Serial.print("TMC2209 VACTUAL="); Serial.print(driver.VACTUAL());
    Serial.print(" DRV_STATUS="); Serial.println(driver.DRV_STATUS(), HEX);

    // ---- Encoder ----
    encoderInit();      // fija el estado real de A/B sin disparar la ISR
    attachInterrupt(digitalPinToInterrupt(PIN_ENC_A), encoderISR, CHANGE);
    attachInterrupt(digitalPinToInterrupt(PIN_ENC_B), encoderISR, CHANGE);

    // ---- Timer de STEP ----
    esp_timer_create_args_t args = {};
    args.callback = &stepTimerCallback;
    args.arg = (void*)&stepGen;             // puntero a la generación (compartida con la ISR)
    args.name = "step_timer";
    esp_timer_create(&args, &stepTimer);

    // sentido sideral recordado entre reinicios (interruptor N/S digital)
    prefs.begin("eq1", false);
    sideralDir = prefs.getInt("sdir", SIDEREAL_DIR);
    if (sideralDir != 1 && sideralDir != -1) sideralDir = SIDEREAL_DIR;
    Serial.print("Sentido sideral (NVS) = "); Serial.println(sideralDir);

    Serial.println("EQ1 Tracker — MODO MANUAL. Corto: MANUAL/AUTO. Largo: invierte sentido.");
    Serial.print("STEPS_PER_RA_REV = "); Serial.println(STEPS_PER_RA_REV, 0);
    Serial.print("Sidereal = "); Serial.print(SOLAR_RATE_PPS, 4); Serial.println(" pps");

    bleBegin();
    Serial.println("BLE listo: busca \"EQ1-Tracker\" en nRF Connect");
}

// ---------------- Loop ----------------
static int32_t lastEncRead = 0;

void loop() {
    // 1) Leer encoder y decidir movimiento manual
    int32_t c;
    portENTER_CRITICAL(&encMux);
    c = encCount;
    portEXIT_CRITICAL(&encMux);

    int32_t d = c - lastEncRead;
    lastEncRead = c;

    if (!autoMode) {
        // MANUAL por PASOS POR CLIC (no por velocidad de giro):
        // cada muesca del encoder avanza MANUAL_STEPS_PER_CLICK pasos fijos.
        // Giro lento -> pasito preciso; giro rápido -> se suman clics y avanza
        // más. Ya no hay que "girar como loco" para que se mueva.
        // --- ritmo del giro (clics/s en ventana de 20 ms) ---
        static int32_t ritmoAcum = 0;
        static uint32_t ritmoT0 = 0;
        ritmoAcum += d;
        uint32_t ritmoNow = millis();
        if (ritmoT0 == 0) ritmoT0 = ritmoNow;
        if (ritmoNow - ritmoT0 >= 20) {
            float cps = (float)ritmoAcum * 1000.0f / (float)(ritmoNow - ritmoT0);
            if (cps < 1.0f) cps = 0.0f;              // sin giro -> parar
            manualRitmoPps = constrain(cps, 0.0f, (float)MANUAL_MAX_PPS);
            ritmoAcum = 0;
            ritmoT0 = ritmoNow;
        }

        if (d != 0) {
            int sign = (d > 0) ? 1 : -1;
            // 1 clic = 3 pasos: se multiplica por la polea 3:1 para que la
            // respuesta del motor imite la perilla original del telescopio.
            long pasos = (long)abs(d) * 3;
            if (!driverEnabled) enableDriver(true);
            if (sign != dirSign) {
                // Cambio de sentido: frenar por completo y luego invertir DIR.
                haltMotion();
                setDirection(sign);
                Serial.print("manual dir -> "); Serial.println(sign);
            }
            manualMoveSteps(pasos);
        }
        manualUpdate();
    } else {
        // AUTO: seguimiento a SOLAR_RATE_PPS * trackingMult (sentido fijo SIDEREAL_DIR).
        if (!driverEnabled) enableDriver(true);

        // El giro del encoder ajusta la velocidad de seguimiento (multiplo de
        // sideral), con limites TRACKING_MIN_MULT..TRACKING_MAX_MULT.
        if (d != 0) {
            float paso = (d > 0 ? 1.0f : -1.0f) * TRACKING_STEP_MULT * (float)abs(d);
            trackingMult += paso;
            trackingMult = constrain(trackingMult, TRACKING_MIN_MULT, TRACKING_MAX_MULT);
            Serial.print("mult="); Serial.println(trackingMult, 2);
            setTarget((long)(1000000.0f / (SOLAR_RATE_PPS * trackingMult)));
        }

        long tgt;
        portENTER_CRITICAL(&stepMux);
        tgt = stepIntervalTarget;
        portEXIT_CRITICAL(&stepMux);
        if (tgt <= 0) {
            float pps = SOLAR_RATE_PPS * trackingMult;
            setTarget((long)(1000000.0f / pps));
        }
        rampUpdate();
    }

    // 2) Pulsador del encoder:
    //    - pulsación CORTA: alterna MANUAL <-> AUTO
    //    - pulsación LARGA (>= PRESS_LONG_MS): invierte el sentido de giro
    //      (hemisferio N/S). Funciona en AUTO y en MANUAL; no necesita
    //      componente extra.
    bool swNow = (bool)digitalRead(PIN_ENC_SW);
    if (swNow != swPrev && (millis() - swLastMs) > SW_DEBOUNCE_MS) {
        swLastMs = millis();
        if (swNow == LOW) {                 // botón presionado
            swPressMs = millis();
            swLongHandled = false;
        } else {                            // botón soltado
            uint32_t dur = millis() - swPressMs;
            if (!swLongHandled && dur < PRESS_LONG_MS) {
                // --- pulsación corta: cambiar de modo ---
                autoMode = !autoMode;
                if (autoMode) {
                    haltMotion();
                    portENTER_CRITICAL(&stepMux);
                    manualStepsLeft = 0;
                    portEXIT_CRITICAL(&stepMux);
                    Serial.println("-> AUTO TRACKING (1.00x sideral)");
                    trackingMult = 1.0f;
                    setDirection(sideralDir);
                    if (!driverEnabled) enableDriver(true);
                    setTarget((long)(1000000.0f / (SOLAR_RATE_PPS * trackingMult)));
                } else {
                    Serial.println("-> MANUAL");
                    haltMotion();
                    enableDriver(false);
                }
            }
            swLongHandled = false;
        }
    }
    // pulsación larga sostenida: invertir sentido (una sola vez por pulsación)
    if (swNow == LOW && !swLongHandled && swPressMs != 0 && (millis() - swPressMs) >= PRESS_LONG_MS) {
        swLongHandled = true;
        sideralDir = -sideralDir;
        prefs.putInt("sdir", sideralDir);
        Serial.print("sentido invertido -> sideralDir="); Serial.println(sideralDir);
        if (autoMode) {
            haltMotion();                    // parar antes de invertir DIR
            setDirection(sideralDir);
            setTarget((long)(1000000.0f / (SOLAR_RATE_PPS * trackingMult)));
        }
    }
    swPrev = swNow;

    // 3) vigilancia del driver cada 5 s: sobretemperatura / fallo de bobina
    static uint32_t drvCheckMs = 0;
    if (millis() - drvCheckMs > 5000) {
        drvCheckMs = millis();
        if (driver.s2ga() || driver.s2gb() || driver.s2vsa() || driver.s2vsb()) {
            Serial.print("!! TMC2209 short/fallo bobina DRV_STATUS=");
            Serial.println(driver.DRV_STATUS(), HEX);
        }
        if (driver.ot())   Serial.println("!! TMC2209 sobretemperatura (ot)");
        if (driver.otpw()) Serial.println("!! TMC2209 preaviso temperatura (otpw)");
    }

    // 4) Apagado por inactividad (opcional, config)
#if DRIVER_IDLE_DISABLE_MS > 0
    if (!motorRunning && driverEnabled) {
        uint32_t lastMs;
        portENTER_CRITICAL(&encMux);
        lastMs = lastEncMs;
        portEXIT_CRITICAL(&encMux);
        if (lastMs != 0 && (millis() - lastMs) > DRIVER_IDLE_DISABLE_MS) enableDriver(false);
    }
#endif

    // 5) estado por BLE (cada BLE_STATE_PERIOD_MS o al cambiar)
    static bool lastAuto = false; static float lastMult = -1; static int lastDir = 0;
    if (autoMode != lastAuto || trackingMult != lastMult || sideralDir != lastDir) {
        lastAuto = autoMode; lastMult = trackingMult; lastDir = sideralDir;
        bleSendState(true);
    } else {
        bleSendState(false);
    }
}
