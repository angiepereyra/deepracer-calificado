"""
Genera los parametros UNICOS de cada alumno a partir de su codigo PUCP.

Uso (alumno):   python3 herramientas/mis_parametros.py 20201234
Uso (docente):  python3 herramientas/mis_parametros.py --lista codigos.txt > parametros.csv

El mismo codigo produce siempre los mismos valores: la docente puede
recalcularlos para revisar cada entrega.
"""
import argparse
import hashlib
import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'lab2_deepracer'))
from lab2_deepracer.geometria import estado_hacia_meta, pure_pursuit, L_EJES  # noqa: E402

SAL = 'deepracer-calificado-2026-2'   # cambiarla cada ciclo para que los valores cambien

# Zona libre del mundo arena_lab2 (coordenadas de /odom; el carro parte en (0, 0) mirando a +x)
ZONA = (-1.1, 1.1, -1.1, 1.1)


def _puntos(h):
    """3 puntos de entrega dentro de la zona, separados >= 0.9 m entre si y del origen."""
    puntos, previo, i = [], (0.0, 0.0), 0
    while len(puntos) < 3:
        bx = int.from_bytes(h[i:i + 2], 'big') / 65535
        by = int.from_bytes(h[i + 2:i + 4], 'big') / 65535
        i = (i + 4) % 28
        h = hashlib.sha256(h).digest() if i == 0 else h
        p = (round(ZONA[0] + bx * (ZONA[1] - ZONA[0]), 1), round(ZONA[2] + by * (ZONA[3] - ZONA[2]), 1))
        if len(puntos) == 0 and p[0] < 0.6:          # el primero, adelante del carro
            continue
        if all(math.hypot(p[0] - q[0], p[1] - q[1]) >= 0.9 for q in puntos + [previo, (0.0, 0.0)]):
            puntos.append(p)
            previo = p
    return puntos


def _margen(puntos, v_max, tolerancia):
    """Simula el recorrido con pure pursuit y devuelve la menor distancia a paredes/objetos."""
    x = y = yaw = delta = t = 0.0
    margen = math.inf
    for g in puntos:
        while t < 300:
            d, a = estado_hacia_meta(x, y, yaw, *g)
            v, giro, llego = pure_pursuit(d, a, v_max=v_max, tolerancia=tolerancia)
            if llego:
                break
            delta += (giro - delta) * 0.33
            x += v * math.cos(yaw) * 0.05
            y += v * math.sin(yaw) * 0.05
            yaw += v / L_EJES * math.tan(delta) * 0.05
            t += 0.05
            margen = min(margen, 2.85 - max(abs(x), abs(y)),
                         math.hypot(x - 2.4, y) - 0.15, math.hypot(x + 2.4, y - 1.2) - 0.2,
                         math.hypot(x, y + 2.4) - 0.15)
        else:
            return -1.0
    return margen


def parametros(codigo):
    codigo = codigo.strip()
    if not (codigo.isdigit() and len(codigo) == 8):
        raise ValueError('El codigo PUCP debe tener 8 digitos: {!r}'.format(codigo))
    h = hashlib.sha256((SAL + '|' + codigo).encode()).digest()
    v_max = round(0.25 + (h[0] % 4) * 0.05, 2)
    tolerancia = round(0.10 + (h[1] % 3) * 0.05, 2)
    # Puntos: se prueban candidatos hasta que el recorrido quede a >= 0.5 m de paredes y objetos
    h2 = hashlib.sha256(h).digest()
    puntos = _puntos(h2)
    while _margen(puntos, v_max, tolerancia) < 0.5:
        h2 = hashlib.sha256(h2).digest()
        puntos = _puntos(h2)
    return {
        'codigo': codigo,
        'puntos': [list(p) for p in puntos],            # en /odom (m)
        'v_max': v_max,                                        # 0.25 a 0.40 m/s
        'tolerancia': tolerancia,                              # 0.10 a 0.20 m
        'distancia_freno': round(0.25 + (h[2] % 5) * 0.05, 2), # 0.25 a 0.45 m
        'pausa': 1 + h[3] % 3,                                  # 1 a 3 s en cada punto
        'semilla_entrenamiento': 1 + int.from_bytes(h[4:6], 'big') % 499,
        'semilla_prueba': 500 + int.from_bytes(h[6:8], 'big') % 499,
        'firma': h.hex()[:8],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('codigo', nargs='?')
    ap.add_argument('--lista', help='archivo con un codigo por linea (para la docente)')
    a = ap.parse_args()

    if a.lista:
        cols = ['codigo', 'puntos', 'v_max', 'tolerancia', 'distancia_freno', 'pausa',
                'semilla_entrenamiento', 'semilla_prueba', 'firma']
        print(';'.join(cols))
        for linea in open(a.lista):
            if linea.strip():
                p = parametros(linea)
                print(';'.join(str(p[c]) for c in cols))
        return

    if not a.codigo:
        a.codigo = input('Tu codigo PUCP (8 digitos): ')
    p = parametros(a.codigo)
    with open('mis_parametros.json', 'w') as f:
        json.dump(p, f, indent=2)
    print(json.dumps(p, indent=2))
    print('\nGuardado en mis_parametros.json (en la carpeta donde ejecutaste el comando).')


if __name__ == '__main__':
    sys.exit(main())
