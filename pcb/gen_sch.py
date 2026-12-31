#!/usr/bin/env python3
"""
EQ1 Tracker v1 — generador de esquematico KiCad 9 (sin raton).
  python3 gen_sch.py
Salida: eq1-tracker.kicad_sch + eq1-tracker.kicad_pro
"""
import os, uuid, re

HERE = os.path.dirname(os.path.abspath(__file__))
LIBDIR = "/usr/share/kicad/symbols"

def u(): return str(uuid.uuid4())

# ---------- lectura de simbolos ----------
_cache = {}
def rawseg(lib, sym):
    key = (lib, sym)
    if key in _cache: return _cache[key]
    s = open(os.path.join(LIBDIR, lib + ".kicad_sym")).read()
    k = '(symbol "%s"' % sym
    i = s.index(k); depth = 0; j = i
    while j < len(s):
        if s[j] == '(': depth += 1
        elif s[j] == ')':
            depth -= 1
            if depth == 0: break
        j += 1
    _cache[key] = s[i:j+1]          # incluye el ')' de cierre
    return _cache[key]

def parent_of(lib, sym):
    m = re.search(r'\(extends "([^"]+)"\)', rawseg(lib, sym))
    return m.group(1) if m else None

def pins_of(lib, sym):
    """[(name, number, x, y, angle)] — sigue la cadena extends."""
    cur = sym
    while parent_of(lib, cur):
        cur = parent_of(lib, cur)
    seg = rawseg(lib, cur)
    toks = re.findall(r'\((name|number) "([^"]+)"', seg)
    pairs = []
    for k, (t, v) in enumerate(toks):
        if t == "name" and k + 1 < len(toks) and toks[k+1][0] == "number":
            pairs.append((v, toks[k+1][1]))
    coords = re.findall(r'\(pin \w+ \w+\s*\n?\s*\(at ([^\s]+) ([^\s]+) ([^\s]+)\)', seg)
    out = []
    for idx, (nm, num) in enumerate(pairs):
        if idx < len(coords):
            x, y, a = coords[idx]
            out.append((nm, num, float(x), float(y), float(a)))
        else:
            out.append((nm, num, 0.0, 0.0, 0.0))
    return out

# ---------- colocacion ----------
# (lib, symbol, ref, value, footprint, x, y, rot)
INST = [
 ("RF_Module",          "ESP32-S3-WROOM-1", "U1", "ESP32-S3-WROOM-1", "RF_Module:ESP32-S3-WROOM-1", 130, 110, 0),
 ("Regulator_Switching","LM2596S-5",        "U2", "LM2596S-5",        "Package_TO_SOT_SMD:TO-263-5_TabPin3", 55, 55, 0),
 ("Regulator_Linear",   "AMS1117-3.3",      "U3", "AMS1117-3.3",      "Package_TO_SOT_SMD:SOT-223-3_TabPin2", 55, 95, 0),
 ("Connector_Generic",  "Conn_01x02",       "J1", "12V IN",           "TerminalBlock:TerminalBlock_MaiXu_MX126-5.0-02P_1x02_P5.00mm", 25, 130, 0),
 ("Connector_Generic",  "Conn_01x05",       "J3", "ENCODER",          "Connector_JST:JST_XH_B5B-XH-A_1x05_P2.50mm_Vertical", 240, 55, 0),
 ("Connector_Generic",  "Conn_01x04",       "J4", "MOTOR",            "Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical", 240, 105, 0),
 ("Connector_Generic",  "Conn_02x08_Odd_Even","U4","TMC2209 socket", "Connector_PinHeader_2.54mm:PinHeader_2x08_P2.54mm_Vertical", 190, 150, 0),
 ("Device",             "C",                "C1", "100uF",            "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm", 20, 60, 0),
 ("Device",             "C",                "C2", "220uF",            "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", 95, 60, 0),
 ("Device",             "C",                "C3", "10uF",             "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P2.50mm", 95, 95, 0),
 ("Device",             "C",                "C4", "100nF",            "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P2.50mm", 95, 110, 0),
 ("Device",             "C",                "C5", "100uF/35V",        "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm", 215, 130, 0),
 ("Device",             "C",                "C6", "100nF",            "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P2.50mm", 215, 140, 0),
 ("Device",             "R",                "R1", "1k",              "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", 205, 70, 0),
 ("Device",             "R",                "R2", "1k",              "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", 205, 80, 0),
 ("Device",             "R",                "R3", "10k",             "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", 205, 90, 0),
 ("Device",             "R",                "R4", "1k",              "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", 240, 130, 0),
 ("Device",             "LED",              "LED1", "STATUS",         "LED_THT:LED_D5.0mm", 240, 140, 0),
 ("Switch",             "SW_Push",          "SW1", "BOOT",            "Button_Switch_THT:SW_PUSH_6mm", 240, 160, 0),
]

# ---------- red electrica ----------
# net -> [(ref, pin_name)]  (nombres exactos de pines del simbolo)
NETS = {
 # ---- alimentación ----
 "12V": [("J1","Pin_1"), ("C1","~"), ("U2","VIN"), ("U2","~{ON}/OFF"), ("U4","Pin_8")],
 "GND": [("J1","Pin_2"), ("C1","~"), ("C2","~"), ("C3","~"), ("C4","~"), ("U4","Pin_2"), ("U4","Pin_3"),
         ("U2","GND"), ("U3","GND"), ("J3","Pin_5"), ("J4","Pin_4"),
         ("C5","~"), ("C6","~"), ("R3","2"), ("SW1","2"), 
         ("LED1","K"), ("U1","GND"), ("U4","Pin_6"), ("U4","Pin_9")],
 "5V":  [("U2","OUT"), ("U2","FB"), ("C2","~"), ("U3","VI"), ("C4","~")],
 "3V3": [("U3","VO"), ("C3","~"), ("U1","3V3"), ("J3","Pin_4"), ("U4","Pin_10"), ("C6","~"), ("R3","~")],

 # ---- TMC2209 stepstick (2x8):
 #  1=EN 2=MS1 3=MS2 4=PDN_UART 5=STEP 6=GND 7=DIR 8=VM 9=GND 10=VIO
 # 11=M2B 12=M2A 13=M1A 14=M1B 15= 16=
 "TMC_EN":    [("U4","Pin_1"), ("U1","IO5")], "TMC_UART":  [("U4","Pin_4"), ("R1","1"), ("R2","1")],
 "TMC_STEP":  [("U4","Pin_5"), ("U1","IO6")],
 "TMC_DIR":   [("U4","Pin_7"), ("U1","IO7")],
 "TMC_UART_TX": [("R1","2"), ("U1","IO17")],
 "TMC_UART_RX": [("R2","2"), ("U1","IO18")],

 # ---- encoder EC11 (J3): 1=A 2=B 3=SW 4=3V3 5=GND
 "ENC_A":  [("J3","Pin_1"), ("U1","IO9")],
 "ENC_B":  [("J3","Pin_2"), ("U1","IO10")],
 "ENC_SW": [("J3","Pin_3"), ("U1","IO11"), ("SW1","1")],

 # ---- motor (J4): 1=A+ 2=A- 3=B+ 4=B-
 "MOT_A+": [("J4","Pin_1"), ("U4","Pin_13")],
 "MOT_A-": [("J4","Pin_2"), ("U4","Pin_14")],
 "MOT_B+": [("J4","Pin_3"), ("U4","Pin_12")],
 "MOT_B-": [("J4","Pin_4"), ("U4","Pin_11")],

 # ---- LED de estado y boot
 "LED":     [("R4","2"), ("LED1","A")],
 "LED_DRV": [("U1","IO12"), ("R4","1")],
 "BOOT_EN": [("U1","EN"), ("R3","1"), ("SW1","1")],
}

def write_sch():
    parts = []
    insts = []
    for lib, sym, ref, val, fp, x, y, rot in INST:
        insts.append((lib, sym, ref, val, fp, x, y, rot))

    # uuid de proyecto
    proj_uuid = u()

    sch = []
    sch.append('(kicad_sch')
    sch.append('\t(version 20231120)')
    sch.append('\t(generator "eeschema")')
    sch.append('\t(generator_version "9.0")')
    sch.append('\t(uuid "%s")' % proj_uuid)
    sch.append('\t(paper "A4")')
    sch.append('\t(title_block')
    sch.append('\t\t(title "EQ1 Tracker v1")')
    sch.append('\t\t(date "2026-12-31")')
    sch.append('\t\t(rev "1.0")')
    sch.append('\t\t(comment 1 "ESP32-S3 + TMC2209 + encoder EC11")')
    sch.append('\t)')
    # --- lib_symbols: definiciones (KiCad resuelve pines/tipos desde aqui) ---
    seen = set()
    libsym_blocks = []
    for lib, sym, *_ in INST:
        if (lib, sym) in seen: continue
        seen.add((lib, sym))
        # si el simbolo tiene "extends", la definicion completa esta en el padre:
        # hay que usar el padre pero con el nombre calificado.
        cur = sym
        while parent_of(lib, cur):
            cur = parent_of(lib, cur)
        seg = rawseg(lib, cur)
        seg = seg.replace('(symbol "%s"' % cur, '(symbol "%s:%s"' % (lib, sym), 1)
        # las sub-symbols internas "cur_0_1" -> deben llamarse "sym_0_1"
        if cur != sym:
            seg = seg.replace('(symbol "%s_' % cur, '(symbol "%s_' % sym)
        libsym_blocks.append(seg)
    sch.append('\t(lib_symbols')
    for b in libsym_blocks:
        sch.append(b)
    sch.append('\t)')

    uid = 0
    pin_net = {}   # (ref, pin_number) -> net
    # construir mapa de red por (ref, pin_number)
    for net, conns in NETS.items():
        for ref, pname in conns:
            # encontrar el pin number correspondiente
            found = None
            for lib, sym, r, val, fp, x, y, rot in insts:
                if r != ref: continue
                for nm, num, px, py, pa in pins_of(lib, sym):
                    if nm == pname or num == pname:   # por nombre o por numero
                        found = num
                        break
                break
            if found is None:
                print("AVISO: pin no encontrado %s.%s (net %s)" % (ref, pname, net))
                continue
            pin_net[(ref, found)] = net

    for lib, sym, ref, val, fp, x, y, rot in insts:
        uid += 1
        inst_uuid = u()
        sch.append('\t(symbol')
        sch.append('\t\t(lib_id "%s:%s")' % (lib, sym))
        sch.append('\t\t(at %s %s %s)' % (x, y, rot))
        sch.append('\t\t(unit 1)')
        sch.append('\t\t(exclude_from_sim no)')
        sch.append('\t\t(in_bom yes)')
        sch.append('\t\t(on_board yes)')
        sch.append('\t\t(dnp no)')
        sch.append('\t\t(uuid "%s")' % inst_uuid)
        sch.append('\t\t(property "Reference" "%s" (at %s %s 0) (effects (font (size 1.27 1.27))))' % (ref, x + 2.54, y - 20))
        sch.append('\t\t(property "Value" "%s" (at %s %s 0) (effects (font (size 1.27 1.27))))' % (val, x + 2.54, y + 20))
        sch.append('\t\t(property "Footprint" "%s" (at %s %s 0) (effects (font (size 1.27 1.27)) hide))' % (fp, x, y))
        sch.append('\t\t(property "Datasheet" "" (at %s %s 0) (effects (font (size 1.27 1.27)) hide))' % (x, y))
        # pines con uuid
        for nm, num, px, py, pa in pins_of(lib, sym):
            sch.append('\t\t(pin "%s" (uuid "%s"))' % (num, u()))
        sch.append('\t\t(instances')
        sch.append('\t\t\t(project "eq1-tracker"')
        sch.append('\t\t\t\t(path "/%s"' % proj_uuid)
        sch.append('\t\t\t\t\t(reference "%s")' % ref)
        sch.append('\t\t\t\t\t(unit 1)')
        sch.append('\t\t\t\t)')
        sch.append('\t\t\t)')
        sch.append('\t\t)')
        sch.append('\t)')

    # ---- etiquetas de red y cables simples ----
    # Para cada pin conectado ponemos una label local con el nombre de la red
    # (KiCad une por nombre de label; no hace falta cableado dibujado).
    label_coords = []
    for lib, sym, ref, val, fp, x, y, rot in insts:
        for nm, num, px, py, pa in pins_of(lib, sym):
            net = pin_net.get((ref, num))
            if not net: continue
            ex, ey = x + px, y - py                 # extremo del pin en hoja
            # direccion en la que apunta el pin (0=izq, 180=der, 90=arriba, 270=abajo)
            if pa == 0:    lx, ly, ang = ex, ey, 0
            elif pa == 180: lx, ly, ang = ex, ey, 180
            elif pa == 90:  lx, ly, ang = ex, ey, 90
            else:           lx, ly, ang = ex, ey, 270
            label_coords.append((lx, ly, ang, net))

    for lx, ly, ang, net in label_coords:
        # label EXACTAMENTE en el extremo del pin (sin cable intermedio)
        sch.append('\t(label "%s" (at %.2f %.2f %s)' % (net, lx, ly, ang))
        sch.append('\t\t(effects (font (size 1.27 1.27)) (justify left bottom))')
        sch.append('\t\t(uuid "%s")' % u())
        sch.append('\t)')

    sch.append(')')
    out = os.path.join(HERE, "eq1-tracker.kicad_sch")
    open(out, "w").write("\n".join(sch) + "\n")
    print("escrito", out, len(label_coords), "etiquetas")

    # ---- proyecto ----
    proj = '''{
  "board": {
    "design_settings": {},
    "layer_presets": []
  },
  "meta": {
    "filename": "eq1-tracker.kicad_pro",
    "version": 1
  },
  "schematic": {
    "drawing": {
      "default_line_thickness": 6.0,
      "default_text_size": 50.0
    },
    "legacy_lib_dir": "",
    "legacy_lib_list": []
  },
  "libraries": {
    "pinned_footprint_libs": [],
    "pinned_symbol_libs": []
  },
  "sheets": [
    [
      "%s",
      "Root"
    ]
  ]
}
''' % proj_uuid
    open(os.path.join(HERE, "eq1-tracker.kicad_pro"), "w").write(proj)
    print("escrito eq1-tracker.kicad_pro")

if __name__ == "__main__":
    write_sch()
