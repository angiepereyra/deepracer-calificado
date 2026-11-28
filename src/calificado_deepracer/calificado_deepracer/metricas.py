"""
=============================================================================
 Herramienta (ya resuelta) - Metricas de un recorrido grabado
=============================================================================
Lee un datos.csv del registrador y calcula, para cada meta:
    - el instante en que se llego: el primer momento en que el carro queda
      a su distancia minima de la meta (no depende de cuando cortes el
      registrador con Ctrl + C),
    - la menor distancia a la que quedo de la meta (error final),
    - si se alcanzo (error final <= tolerancia).
Para todo el recorrido (desde la primera meta hasta la llegada a la ultima):
tiempo total, distancia recorrida, giro medio, metas alcanzadas y error
final medio.

La tolerancia se lee de mis_parametros.json si existe; si no, 0.15 m
(la de goal_to_goal). Se puede cambiar con --tol 0.2

Uso:
    ros2 run calificado_deepracer metricas datos/20261127_101500
    ros2 run calificado_deepracer metricas datos/A datos/B      # compara dos recorridos
"""
import csv
import json
import math
import os
import sys

MARGEN = 0.03   # m: "llego" = primera vez que esta a menos de (distancia minima + 3 cm)


def leer(carpeta):
    ruta = carpeta if carpeta.endswith('.csv') else os.path.join(carpeta, 'datos.csv')
    with open(ruta) as f:
        return [{k: float(v) if k != 'imagen' and v not in ('', 'nan') else (v if k == 'imagen' else math.nan)
                 for k, v in fila.items()} for fila in csv.DictReader(f)]


def tolerancia_por_defecto():
    for d in (os.environ.get('LAB_WS', ''), os.getcwd()):
        ruta = os.path.join(d, 'mis_parametros.json')
        if d and os.path.exists(ruta):
            try:
                return float(json.load(open(ruta))['tolerancia'])
            except (ValueError, KeyError, OSError):
                pass
    return 0.15


def metricas(filas, tol):
    filas = [f for f in filas if not math.isnan(f['meta_x'])]
    if not filas:
        return None
    # agrupar filas consecutivas con la misma meta
    metas, actual = [], None
    for i, f in enumerate(filas):
        m = (round(f['meta_x'], 3), round(f['meta_y'], 3))
        if m != actual:
            metas.append({'meta': m, 'idx': []})
            actual = m
        metas[-1]['idx'].append(i)
    t0 = filas[0]['t']
    resumen, fin = [], 0
    for k, m in enumerate(metas):
        d = [math.hypot(filas[i]['x'] - m['meta'][0], filas[i]['y'] - m['meta'][1]) for i in m['idx']]
        dmin = min(d)
        j = next(n for n, v in enumerate(d) if v <= dmin + MARGEN)
        llegada = m['idx'][j]
        if k == len(metas) - 1:
            fin = llegada            # el recorrido termina al llegar a la ultima meta
        resumen.append({
            'meta': k + 1, 'x': m['meta'][0], 'y': m['meta'][1],
            'llegada_s': round(filas[llegada]['t'] - t0, 1),
            'error_final_m': round(dmin, 3),
            'alcanzada': dmin <= tol,
        })
    tramo = filas[:fin + 1]
    dist = sum(math.hypot(b['x'] - a['x'], b['y'] - a['y']) for a, b in zip(tramo, tramo[1:]))
    giro = sum(abs(f['cmd_giro']) for f in tramo if not math.isnan(f['cmd_giro'])) / len(tramo)
    return {'metas': resumen, 'tiempo_total_s': round(tramo[-1]['t'] - t0, 1),
            'distancia_m': round(dist, 2), 'giro_medio_grados': round(math.degrees(giro), 1),
            'alcanzadas': sum(m['alcanzada'] for m in resumen),
            'error_medio_m': round(sum(m['error_final_m'] for m in resumen) / len(resumen), 3),
            'muestras': len(tramo), 'tol': tol}


def imprimir(nombre, r):
    print('\n=== {} ==='.format(nombre))
    if r is None:
        print('Sin metas registradas (¿estaba corriendo un nodo que publique /lab2/meta?)')
        return
    print('{:>4} {:>7} {:>7} {:>10} {:>14} {:>10}'.format('meta', 'x', 'y', 'llegada(s)', 'error final(m)', 'alcanzada'))
    for m in r['metas']:
        print('{:>4} {:>7.2f} {:>7.2f} {:>10} {:>14} {:>10}'.format(
            m['meta'], m['x'], m['y'], m['llegada_s'], m['error_final_m'], 'si' if m['alcanzada'] else 'NO'))
    print('Metas alcanzadas: {} de {} (tolerancia {} m) | error final medio: {} m'
          .format(r['alcanzadas'], len(r['metas']), r['tol'], r['error_medio_m']))
    print('Tiempo total: {} s | distancia recorrida: {} m | giro medio: {} grados | muestras: {}'
          .format(r['tiempo_total_s'], r['distancia_m'], r['giro_medio_grados'], r['muestras']))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--ros-args')]
    tol = tolerancia_por_defecto()
    if '--tol' in args:
        i = args.index('--tol')
        tol = float(args[i + 1])
        del args[i:i + 2]
    if not args:
        print(__doc__)
        return 1
    for carpeta in args:
        imprimir(carpeta, metricas(leer(carpeta), tol))
    return 0


if __name__ == '__main__':
    sys.exit(main())
