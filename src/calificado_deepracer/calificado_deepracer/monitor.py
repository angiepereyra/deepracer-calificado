"""
=============================================================================
 PARTE A (4 puntos) - Monitor de distancia recorrida
=============================================================================
Que debe hacer este nodo:
    1. Suscribirse a /odom (nav_msgs/Odometry).
    2. Acumular la DISTANCIA RECORRIDA por el carro: en cada mensaje, sumar la
       distancia entre la posicion actual y la anterior.
    3. Publicar esa distancia en el topico /monitor/distancia
       (std_msgs/Float32) dos veces por segundo (cada 0.5 s).
    4. Mostrar en la terminal, cada 0.5 s:  "Distancia recorrida: X.XX m"

Como ejecutarlo:
    ros2 run calificado_deepracer monitor
Como comprobarlo (en otra terminal):
    ros2 topic echo /monitor/distancia
"""
import math

import rclpy
from rclpy.node import Node
from nav_msgs.msg import Odometry
from std_msgs.msg import Float32


class Monitor(Node):
    def __init__(self):
        super().__init__('monitor')
        self.distancia = 0.0      # metros acumulados
        self.anterior = None      # (x, y) del mensaje anterior

        # TODO A1: crea el publicador (Float32 en /monitor/distancia), la suscripcion a 'odom' (callback al_recibir_odom) y un timer de 0.5 s (callback publicar)
        pass

    def al_recibir_odom(self, msg):
        x = msg.pose.pose.position.x
        y = msg.pose.pose.position.y
        # TODO A2: suma a self.distancia lo que avanzo desde self.anterior y actualiza self.anterior
        pass

    def publicar(self):
        # TODO A3: publica self.distancia como Float32 y muestrala en la terminal
        pass


def main():
    rclpy.init()
    nodo = Monitor()
    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    nodo.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
