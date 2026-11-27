"""
Nodo de prueba: el DeepRacer avanza y frena si el LiDAR ve algo cerca.

  ros2 run deepracer_lab avanzar_y_frenar
  ros2 run deepracer_lab avanzar_y_frenar --ros-args -p distancia_freno:=0.8 -p velocidad:=0.3

Es la misma idea que luego se reemplaza por un modelo de IA:
  sensor (suscriptor)  ->  decision  ->  comando (publicador /cmd_vel)
"""
import math

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan


class AvanzarYFrenar(Node):
    def __init__(self):
        super().__init__('avanzar_y_frenar')
        self.declare_parameter('velocidad', 0.3)         # m/s
        self.declare_parameter('distancia_freno', 0.6)   # m
        self.declare_parameter('cono_frontal_grados', 30.0)
        # En el URDF el LiDAR esta girado 180 grados respecto al carro
        self.declare_parameter('yaw_lidar', math.pi)

        self.pub = self.create_publisher(Twist, 'cmd_vel', 10)
        self.create_subscription(LaserScan, 'scan', self.al_recibir_scan, 10)
        self.distancia_frente = math.inf
        self.create_timer(0.1, self.decidir)  # 10 Hz
        self.get_logger().info('Listo: avanzando hasta ver un obstaculo.')

    def al_recibir_scan(self, msg: LaserScan):
        cono = math.radians(self.get_parameter('cono_frontal_grados').value)
        yaw_lidar = self.get_parameter('yaw_lidar').value
        lecturas = []
        for i, r in enumerate(msg.ranges):
            # angulo de la lectura medido desde el frente del carro
            angulo = msg.angle_min + i * msg.angle_increment + yaw_lidar
            angulo = math.atan2(math.sin(angulo), math.cos(angulo))
            if abs(angulo) < cono / 2 and msg.range_min < r < msg.range_max:
                lecturas.append(r)
        self.distancia_frente = min(lecturas) if lecturas else math.inf

    def decidir(self):
        cmd = Twist()
        if self.distancia_frente > self.get_parameter('distancia_freno').value:
            cmd.linear.x = self.get_parameter('velocidad').value
        else:
            self.get_logger().info(
                f'Obstaculo a {self.distancia_frente:.2f} m -> FRENO', throttle_duration_sec=1.0)
        self.pub.publish(cmd)


def main():
    rclpy.init()
    nodo = AvanzarYFrenar()
    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    nodo.pub.publish(Twist())  # detener al salir
    nodo.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
