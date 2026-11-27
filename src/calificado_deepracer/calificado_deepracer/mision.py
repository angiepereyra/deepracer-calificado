"""
=============================================================================
 PARTE B (6 puntos) - Mision de reparto
=============================================================================
El carro debe entregar 3 paquetes: visitar TUS 3 puntos (mis_parametros.json)
en orden, detenerse TU tiempo de 'pausa' en cada uno y terminar quieto.

Este nodo HEREDA todo del goal-to-goal del Lab 2 (odometria, pure pursuit,
freno con LiDAR, publicacion de la meta para el registrador). Tu trabajo:

    B1. definir_metas(): usar TUS 3 puntos como lista de metas.
    B2. controlar(): cuando el carro llega a un punto, quedarse detenido
        'pausa' segundos antes de ir al siguiente, y escribir en la terminal
        "Paquete k entregado en t = X.X s".
    B3. main(): al cerrar con Ctrl+C, mandar una orden de PARAR al carro.

Los valores de v_max, tolerancia y distancia_freno se leen de tu
mis_parametros.json (ya esta hecho abajo).

Como ejecutarlo (desde la carpeta del repositorio):
    python3 herramientas/mis_parametros.py TU_CODIGO      # una sola vez
    ros2 run calificado_deepracer mision
"""
import json
import os

import rclpy
from rclpy.duration import Duration
from rclpy.parameter import Parameter
from geometry_msgs.msg import Twist

from lab2_deepracer.goal_to_goal import GoalToGoal


def cargar_parametros():
    ruta = os.path.join(os.environ.get('LAB_WS', '.'), 'mis_parametros.json')
    if not os.path.exists(ruta):
        raise SystemExit('No encuentro {}. Ejecuta primero: python3 herramientas/mis_parametros.py TU_CODIGO'
                         .format(ruta))
    with open(ruta) as f:
        return json.load(f)


class Mision(GoalToGoal):
    def __init__(self):
        super().__init__('mision')
        self.p = cargar_parametros()
        # Tus parametros personales reemplazan a los del goal-to-goal
        self.set_parameters([
            Parameter('v_max', value=float(self.p['v_max'])),
            Parameter('tolerancia', value=float(self.p['tolerancia'])),
            Parameter('distancia_freno', value=float(self.p['distancia_freno'])),
        ])
        self.inicio = self.get_clock().now()
        self.pausa_hasta = None          # instante hasta el que hay que esperar
        self.get_logger().info('Mision de {}: puntos {}'.format(self.p['codigo'], self.p['puntos']))

    def segundos(self):
        return (self.get_clock().now() - self.inicio).nanoseconds / 1e9

    # ------------------------------------------------------------------ B1
    def definir_metas(self):
        # TODO B1: self.metas debe ser la lista de tus 3 puntos, como tuplas (x, y) en /odom
        pass

    # ------------------------------------------------------------------ B2
    def controlar(self):
        # TODO B2: llama a super().controlar() y detecta cuando self.indice aumenta (llego a un punto). Ahi: escribe el mensaje, para el carro y espera self.p['pausa'] segundos publicando Twist() vacio antes de seguir
        pass


def main():
    rclpy.init()
    nodo = Mision()
    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    # TODO B3: publica una orden de parar antes de cerrar (si no, el carro sigue con la ultima orden)
    pass
    nodo.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
