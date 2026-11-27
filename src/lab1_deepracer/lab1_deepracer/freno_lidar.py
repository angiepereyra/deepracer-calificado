"""
=============================================================================
 PARTE C - Frenado de emergencia con LiDAR (SUSCRIPTOR + PUBLICADOR)
=============================================================================
Que hace:
    El carro avanza mientras el camino este libre y frena si el LiDAR
    detecta algo cerca al frente.

Como ejecutarlo:
    ros2 run lab1_deepracer freno_lidar
    ros2 run lab1_deepracer freno_lidar --ros-args -p velocidad:=0.6 -p distancia_freno:=0.3

Idea clave: el patron de TODO robot autonomo
    SENSOR (/scan)  ->  DECISION (este codigo)  ->  ACCION (/cmd_vel)

Como es un mensaje LaserScan (sensor_msgs/msg/LaserScan):
    ranges           lista de distancias en metros, una por rayo
    angle_min        angulo del primer rayo (rad)
    angle_increment  separacion entre rayos (rad)
    range_min/max    distancias validas; fuera de ese rango la lectura no sirve
    => el rayo i apunta al angulo: angle_min + i * angle_increment
"""
import math

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan


def distancia_al_frente(scan, cono_grados=30.0, yaw_lidar=math.pi):
    """
    Devuelve la distancia (m) al obstaculo mas cercano dentro de un cono
    de 'cono_grados' frente al carro. Si no hay nada, devuelve infinito.

    yaw_lidar: en el DeepRacer el LiDAR esta montado GIRADO 180 grados
    (pi radianes). Su angulo 0 apunta hacia ATRAS del carro, asi que hay
    que sumarle pi para medir los angulos desde el FRENTE del carro.
    """
    cono = math.radians(cono_grados)   # grados -> radianes
    minima = math.inf                  # empezamos suponiendo "no hay nada"

    for i, r in enumerate(scan.ranges):          # recorrer cada rayo
        # 1) Angulo del rayo i medido desde el frente del carro
        angulo = scan.angle_min + i * scan.angle_increment + yaw_lidar

        # 2) Normalizar a [-pi, pi]: por ejemplo 3.5 rad se vuelve -2.78 rad.
        #    atan2(sin, cos) es el truco estandar para "dar la vuelta" al circulo.
        angulo = math.atan2(math.sin(angulo), math.cos(angulo))

        # 3) Quedarnos solo con rayos dentro del cono frontal y lecturas validas
        dentro_del_cono = abs(angulo) < cono / 2
        lectura_valida = scan.range_min < r < scan.range_max
        if dentro_del_cono and lectura_valida:
            minima = min(minima, r)              # guardar la mas cercana

    return minima


class FrenoLidar(Node):
    def __init__(self):
        super().__init__('freno_lidar')
        self.declare_parameter('velocidad', 0.3)        # m/s cuando el camino esta libre
        self.declare_parameter('distancia_freno', 0.6)  # m: mas cerca que esto -> frenar

        # PUBLICADOR (la accion): ordenes de movimiento
        self.publicador = self.create_publisher(Twist, 'cmd_vel', 10)

        # SUSCRIPTOR (el sensor): cada vez que llegue un mensaje por 'scan',
        # ROS 2 llama automaticamente a self.al_recibir_scan(mensaje).
        # A esa funcion se le llama "callback".
        self.create_subscription(LaserScan, 'scan', self.al_recibir_scan, 10)

        self.get_logger().info('Freno LiDAR listo')

    def al_recibir_scan(self, scan):
        """Callback: se ejecuta cada vez que llega una lectura del LiDAR (~10 Hz)."""
        d = distancia_al_frente(scan)       # PERCEPCION: que tan lejos esta el obstaculo
        cmd = Twist()                       # por defecto: detenido

        # DECISION
        if d > self.get_parameter('distancia_freno').value:
            cmd.linear.x = self.get_parameter('velocidad').value      # libre: avanzar
        else:
            # throttle_duration_sec evita llenar la terminal: maximo 1 aviso por segundo
            self.get_logger().info('Obstaculo a {:.2f} m -> FRENO'.format(d),
                                   throttle_duration_sec=1.0)

        # ACCION
        self.publicador.publish(cmd)


def main():
    rclpy.init()
    nodo = FrenoLidar()
    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    nodo.publicador.publish(Twist())   # detener al salir
    nodo.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
