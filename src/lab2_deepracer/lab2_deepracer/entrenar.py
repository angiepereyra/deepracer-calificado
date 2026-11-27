"""
=============================================================================
 PARTE C (1/2) - Entrenar una red neuronal con los datos registrados
=============================================================================
Que hace:
    Lee los CSV que guardo el registrador mientras el controlador goal-to-goal
    manejaba, y entrena una red neuronal pequena (PyTorch) que aprende a
    IMITAR al controlador:

        entrada:  distancia a la meta y angulo hacia la meta (sin y cos)
        salida:   angulo de la direccion (giro)

    Esto se llama "aprendizaje por imitacion" (behavior cloning): la red no
    conoce la formula del pure pursuit; la descubre a partir de ejemplos.

Como ejecutarlo (no necesita la simulacion abierta):
    ros2 run lab2_deepracer entrenar
    ros2 run lab2_deepracer entrenar --datos /root/labs_ws/datos --epocas 400

Resultado:
    /root/labs_ws/modelos/modelo_giro.pt      (la red entrenada)
    /root/labs_ws/modelos/curva_error.png     (como bajo el error)
"""
import argparse
import csv
import glob
import math
import os

import torch
from torch import nn

from lab2_deepracer.geometria import estado_hacia_meta, caracteristicas, GIRO_MAXIMO


# ----------------------------------------------------------------------------- 1. DATOS
def cargar_datos(carpeta):
    """Lee todos los datos.csv de la carpeta y arma pares (entrada, salida)."""
    X, Y = [], []
    archivos = sorted(glob.glob(os.path.join(carpeta, '**', 'datos.csv'), recursive=True))
    for ruta in archivos:
        with open(ruta) as f:
            for fila in csv.DictReader(f):
                gx, gy = float(fila['meta_x']), float(fila['meta_y'])
                cmd_v, giro = float(fila['cmd_v']), float(fila['cmd_giro'])
                if math.isnan(gx) or cmd_v <= 0.0:
                    continue          # sin meta o carro detenido: no ensena nada
                d, alfa = estado_hacia_meta(float(fila['x']), float(fila['y']),
                                            float(fila['yaw_rad']), gx, gy)
                X.append(caracteristicas(d, alfa))
                Y.append([giro])
    return archivos, X, Y


# ----------------------------------------------------------------------------- 2. MODELO
class RedGiro(nn.Module):
    """
    Perceptron multicapa: 3 entradas -> 32 -> 32 -> 1 salida.
    La ultima capa usa tanh (salida entre -1 y 1) multiplicada por el giro
    maximo, asi la red nunca pide un giro imposible para el carro.
    """
    def __init__(self, ocultas=32):
        super().__init__()
        self.capas = nn.Sequential(
            nn.Linear(3, ocultas), nn.ReLU(),
            nn.Linear(ocultas, ocultas), nn.ReLU(),
            nn.Linear(ocultas, 1), nn.Tanh(),
        )

    def forward(self, x):
        return self.capas(x) * GIRO_MAXIMO


# ----------------------------------------------------------------------------- 3. ENTRENAMIENTO
def entrenar(X, Y, epocas=400, lr=0.01, semilla=0):
    torch.manual_seed(semilla)
    X = torch.tensor(X, dtype=torch.float32)
    Y = torch.tensor(Y, dtype=torch.float32)

    # Separar 80 % para entrenar y 20 % para VALIDAR (datos que la red no ve al aprender)
    idx = torch.randperm(len(X))
    corte = int(0.8 * len(X))
    tr, va = idx[:corte], idx[corte:]

    red = RedGiro()
    optimizador = torch.optim.Adam(red.parameters(), lr=lr)
    perdida_fn = nn.MSELoss()                 # error cuadratico medio
    historia = []

    for epoca in range(1, epocas + 1):
        # --- un paso de aprendizaje ---
        red.train()
        pred = red(X[tr])                     # 1) la red predice
        perdida = perdida_fn(pred, Y[tr])     # 2) se mide el error
        optimizador.zero_grad()
        perdida.backward()                    # 3) se calcula como corregir cada peso
        optimizador.step()                    # 4) se corrigen los pesos

        # --- evaluar en validacion (sin aprender) ---
        red.eval()
        with torch.no_grad():
            perdida_va = perdida_fn(red(X[va]), Y[va]).item()
        historia.append((perdida.item(), perdida_va))
        if epoca % 50 == 0 or epoca == 1:
            print('epoca {:4d} | error entrenamiento {:.5f} | error validacion {:.5f}'
                  .format(epoca, perdida.item(), perdida_va))

    with torch.no_grad():
        err = (red(X[va]) - Y[va]).abs().mean().item()
    print('\nError medio en validacion: {:.3f} rad = {:.1f} grados de direccion'.format(err, math.degrees(err)))
    return red, historia


def graficar(historia, ruta):
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
    except ImportError:
        print('(matplotlib no esta instalado: no se guarda la grafica)')
        return
    tr, va = zip(*historia)
    plt.figure(figsize=(6, 3.5))
    plt.plot(tr, label='entrenamiento')
    plt.plot(va, label='validacion')
    plt.yscale('log'); plt.xlabel('epoca'); plt.ylabel('error cuadratico medio (rad^2)')
    plt.title('Aprendizaje de la red'); plt.legend(); plt.tight_layout()
    plt.savefig(ruta, dpi=120)
    print('Grafica guardada en', ruta)


def main():
    ap = argparse.ArgumentParser(description='Entrena la red que imita al controlador goal-to-goal')
    ap.add_argument('--datos', default=os.environ.get('LAB_DATOS', '/root/labs_ws/datos'))
    ap.add_argument('--salida', default=os.environ.get('LAB_MODELOS', '/root/labs_ws/modelos'))
    ap.add_argument('--epocas', type=int, default=400)
    ap.add_argument('--lr', type=float, default=0.01)
    args, _ = ap.parse_known_args()

    archivos, X, Y = cargar_datos(args.datos)
    print('{} archivos, {} muestras utiles'.format(len(archivos), len(X)))
    if len(X) < 100:
        print('Muy pocos datos: graba mas con el registrador a periodo:=0.1 y goal_to_goal aleatorio:=true')
        return

    red, historia = entrenar(X, Y, args.epocas, args.lr)

    os.makedirs(args.salida, exist_ok=True)
    ruta = os.path.join(args.salida, 'modelo_giro.pt')
    torch.save(red.state_dict(), ruta)
    print('Modelo guardado en', ruta)
    graficar(historia, os.path.join(args.salida, 'curva_error.png'))


if __name__ == '__main__':
    main()
