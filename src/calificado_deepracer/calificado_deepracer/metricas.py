"""
=============================================================================
 Herramienta (ya resuelta) - Metricas de un recorrido grabado
=============================================================================
Lee un datos.csv del registrador y calcula, para cada meta:
    - el instante en que se llego (cuando la meta cambia o el carro se detiene),
    - la distancia final a la meta,
y para todo el recorrido: tiempo total, distancia recorrida y giro medio.

Uso:
    ros2 run calificado_deepracer metricas datos/20261127_101500
    ros2 run calificado_deepracer metricas datos/A datos/B      # compara dos recorridos
"""
import csv
import math
import os
import sys


def leer(carpeta):
    ruta = carpeta if carpeta.endswith('.csv') else os.path.join(carpeta, 'datos.csv')
    with open(ruta) as f:
        return [{k: float(v) if k != 'imagen' and v not in ('', 'nan') else (v if k == 'imagen' else math.nan)
                 for k, v in fila.items()} for fila in csv.DictReader(f)]


def metricas(filas):
    filas = [f for f in filas if not math.isnan(f['meta_x'])]
    if not filas:
        return None
    metas, actual = [], None
    for f in filas:
        m = (round(f['meta_x'], 3), round(f['meta_y'], 3))
        if m != actual:
            metas.append({'meta': m, 'filas': []})
            actual = m
        metas[-1]['filas'].append(f)
    t0 = filas[0]['t']
    resumen = []
    for i, m in enumerate(metas):
        ult = m['filas'][-1]
        resumen.append({
            'meta': i + 1, 'x': m['meta'][0], 'y': m['meta'][1],
            'llegada_s': round(ult['t'] - t0, 1),
            'error_final_m': round(math.hypot(ult['x'] - m['meta'][0], ult['y'] - m['meta'][1]), 3),
        })
    dist = sum(math.hypot(b['x'] - a['x'], b['y'] - a['y']) for a, b in zip(filas, filas[1:]))
    giro = sum(abs(f['cmd_giro']) for f in filas) / len(filas)
    return {'metas': resumen, 'tiempo_total_s': round(filas[-1]['t'] - t0, 1),
            'distancia_m': round(dist, 2), 'giro_medio_grados': round(math.degrees(giro), 1),
            'muestras': len(filas)}


def imprimir(nombre, r):
    print('\n=== {} ==='.format(nombre))
    if r is None:
        print('Sin metas registradas (¿estaba corriendo un nodo que publique /lab2/meta?)')
        return
    print('{:>4} {:>7} {:>7} {:>10} {:>14}'.format('meta', 'x', 'y', 'llegada(s)', 'error final(m)'))
    for m in r['metas']:
        print('{:>4} {:>7.2f} {:>7.2f} {:>10} {:>14}'.format(m['meta'], m['x'], m['y'], m['llegada_s'], m['error_final_m']))
    print('Tiempo total: {} s | distancia recorrida: {} m | giro medio: {} grados | muestras: {}'
          .format(r['tiempo_total_s'], r['distancia_m'], r['giro_medio_grados'], r['muestras']))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--ros-args')]
    if not args:
        print(__doc__)
        return 1
    for carpeta in args:
        imprimir(carpeta, metricas(leer(carpeta)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
