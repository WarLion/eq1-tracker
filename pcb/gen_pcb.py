#!/usr/bin/env python3
"""
EQ1 Tracker v1 — generador de PCB KiCad 9 (formato actual, version 20241229).
  python3 gen_pcb.py
Entrada: netlist.net (exportado del esquematico con kicad-cli)
Salida : eq1-tracker.kicad_pcb
Coloca footprints reales (copiados de las librerias) con sus nets asignadas,
contorno de placa 100x70 mm y agujeros de montaje. El ruteo se hace en Pcbnew.
"""
import os, re, uuid, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
FPBASE = "/usr/share/kicad/footprints"
BW, BH = 100.0, 70.0

def u(): return str(uuid.uuid4())

# ---------------- netlist ----------------
def read_netlist(path):
    s = open(path).read()
    comps = {}
    for m in re.finditer(r'\(comp \(ref "([^"]+)"\)\s*\n?\s*\(value "([^"]*)"\)\s*\n?\s*\(footprint "([^"]*)"\)', s):
        comps[m.group(1)] = (m.group(2), m.group(3))
    nets = []
    for m in re.finditer(r'\(net \(code "(\d+)"\) \(name "([^"]+)"\)(.*?)(?=\(net \(code|\Z)', s, re.S):
        nodes = re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"', m.group(3))
        if nodes:
            nets.append((m.group(2), nodes))
    return comps, nets

# ---------------- footprint: copiar el bloque real ----------------
def load_fp(fp):
    lib, name = fp.split(":", 1)
    p = os.path.join(FPBASE, lib + ".pretty", name + ".kicad_mod")
    txt = open(p).read()
    i = txt.index("(")
    j = txt.rindex(")")
    inner = txt[i + 1: j]
    # quitar la cabecera del propio footprint: '(footprint "NAME"'
    inner = inner[inner.index(")") + 1:] if inner.lstrip().startswith("footprint") else inner
    # quitar (version ...) y (generator ...) del arranque (no van dentro del footprint)
    lines = []
    in_prop = 0
    for ln in inner.split("\n"):
        s = ln.strip()
        if s.startswith("(version ") or s.startswith("(generator ") or s.startswith("(layer "):
            continue
        if s.startswith("(property "):
            in_prop += s.count("(") - s.count(")")
            if in_prop <= 0:
                in_prop = 0
            continue
        if in_prop > 0:
            in_prop += s.count("(") - s.count(")")
            continue
        lines.append(ln)
    return "\n".join(lines), txt

def fp_pads_from_txt(txt):
    """lista de (num, x, y) leyendo los (pad ...) del .kicad_mod"""
    pads = []
    for m in re.finditer(r'\(pad "([^"]*)"\s+\w+\s+\w+\s*\n?\s*\(at ([-\d.]+) ([-\d.]+)', txt):
        pads.append((m.group(1), float(m.group(2)), float(m.group(3))))
    return pads

def main():
    comps, nets = read_netlist(os.path.join(HERE, "netlist.net"))
    net_of = {}
    for name, nodes in nets:
        for ref, pin in nodes:
            net_of[(ref, pin)] = name

    # colocacion (mm) en 100x70 — separada usando los bbox reales de cada footprint
    PLACE = {
      "U1": (40, 30, 0),      # bbox ~25..57 x 25..42
      "U2": (14, 10, 0), "C1": (6, 20, 0), "C2": (22, 20, 0),
      "U3": (14, 48, 0), "C3": (6, 52, 0), "C4": (24, 52, 0),
      "U4": (80, 14, 0), "C5": (92, 14, 0), "C6": (92, 24, 0),
      "R1": (10, 60, 0), "R2": (10, 64, 0), "R3": (10, 68, 0), "R4": (92, 40, 0),
      "LED1": (92, 48, 0), "SW1": (70, 62, 0),
      "J1": (30, 66, 0), "J3": (62, 44, 0), "J4": (46, 60, 0),
    }

    out = []
    out.append('(kicad_pcb')
    out.append('\t(version 20241229)')
    out.append('\t(generator "pcbnew")')
    out.append('\t(generator_version "9.0")')
    out.append('\t(general (thickness 1.6) (legacy_teardrops no))')
    out.append('\t(paper "A4")')
    out.append('\t(title_block (title "EQ1 Tracker v1") (date "2026-12-31") (rev "1.0") (comment 1 "ESP32-S3 + TMC2209"))')
    out.append('\t(layers')
    LAY = [(0,"F.Cu","signal",None),(4,"In1.Cu","signal",None),(6,"In2.Cu","signal",None),(2,"B.Cu","signal",None),
           (9,"F.Adhes","user","F.Adhesive"),(11,"B.Adhes","user","B.Adhesive"),
           (13,"F.Paste","user",None),(15,"B.Paste","user",None),
           (5,"F.SilkS","user","F.Silkscreen"),(7,"B.SilkS","user","B.Silkscreen"),
           (1,"F.Mask","user",None),(3,"B.Mask","user",None),
           (17,"Dwgs.User","user","User.Drawings"),(19,"Cmts.User","user","User.Comments"),
           (21,"Eco1.User","user","User.Eco1"),(23,"Eco2.User","user","User.Eco2"),
           (25,"Edge.Cuts","user",None),(27,"Margin","user",None),
           (31,"F.CrtYd","user","F.Courtyard"),(29,"B.CrtYd","user","B.Courtyard"),
           (35,"F.Fab","user",None),(33,"B.Fab","user",None)]
    for idx, nm, typ, usr in LAY:
        if usr:
            out.append('\t\t(%d "%s" %s "%s")' % (idx, nm, typ, usr))
        else:
            out.append('\t\t(%d "%s" %s)' % (idx, nm, typ))
    out.append('\t)')
    out.append('\t(setup')
    out.append('\t\t(pad_to_mask_clearance 0)')
    out.append('\t\t(allow_soldermask_bridges_in_footprints no)')
    out.append('\t)')
    out.append('\t(net 0 "")')

    netcodes = {"": 0}
    code = 1
    for name, nodes in nets:
        netcodes[name] = code
        out.append('\t(net %d "%s")' % (code, name))
        code += 1

    def edge(x1, y1, x2, y2):
        out.append('\t(gr_line (start %s %s) (end %s %s) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "%s"))'
                   % (x1, y1, x2, y2, u()))
    edge(0, 0, BW, 0); edge(BW, 0, BW, BH); edge(BW, BH, 0, BH); edge(0, BH, 0, 0)

    for ref, (value, fp) in sorted(comps.items()):
        if ref not in PLACE:
            print("SIN POSICION:", ref)
            continue
        x0, y0, rot = PLACE[ref]
        inner, txt = load_fp(fp)
        pads = fp_pads_from_txt(txt)

        out.append('\t(footprint "%s"' % fp)
        out.append('\t\t(layer "F.Cu")')
        out.append('\t\t(uuid "%s")' % u())
        out.append('\t\t(at %s %s %s)' % (x0, y0, rot))
        out.append('\t\t(property "Reference" "%s" (at %s %s 0) (layer "F.SilkS") (uuid "%s") (effects (font (size 1 1) (thickness 0.15))))'
                   % (ref, x0, y0 - 5, u()))
        out.append('\t\t(property "Value" "%s" (at %s %s 0) (layer "F.Fab") (uuid "%s") (effects (font (size 1 1) (thickness 0.15))))'
                   % (value, x0, y0 + 5, u()))

        # copiar el cuerpo del footprint (graficos, silkscreen, courtyard, fab)
        # y sustituir sus (pad ...) por pads con net.
        # Estrategia: extraer cada bloque (pad ...) y reemplazarlo por una version con net.
        # Los graficos (fp_line/fp_rect/fp_circle/fp_text) que el footprint trae en
        # capas de cobre (F.Cu) se pasan a F.Fab: en el board son solo documentacion
        # y en Cu provocarian cortos que DRC marca (y el fabricante rechaza).
        body = inner
        def _fix_cu(blk):
            return re.sub(r'\(layer "F\.Cu"\)', '(layer "F.Fab")', blk)
        body = _fix_cu(body)
        # Inyectar (net N "name") al final de cada bloque (pad ...) balanceado.
        body = body
        res = []
        pos = 0
        while True:
            k = body.find('(pad "', pos)
            if k < 0:
                res.append(body[pos:]); break
            res.append(body[pos:k])
            # encontrar el cierre balanceado de este pad
            d = 0; e = k
            while e < len(body):
                if body[e] == '(': d += 1
                elif body[e] == ')':
                    d -= 1
                    if d == 0: break
                e += 1
            block = body[k:e+1]
            m = re.match(r'\(pad "([^"]*)"', block)
            pn = m.group(1) if m else None
            net = net_of.get((ref, pn)) if pn is not None else None
            if net:
                nc = netcodes.get(net, 0)
                block = block[:-1] + '\t(net %d "%s")\n\t)' % (nc, net)
            res.append(block)
            pos = e + 1
        out.append("".join(res))
        out.append('\t)')

    out.append(')')
    dst = os.path.join(HERE, "eq1-tracker.kicad_pcb")
    open(dst, "w").write("\n".join(out) + "\n")
    print("escrito", dst, "| comps:", len(comps), "| nets:", len(nets))

if __name__ == "__main__":
    main()
