"""
=============================================================================
 PARTE A - Goal-to-goal: ir a una posicion relativa al robot
=============================================================================
Que hace:
    Lleva el DeepRacer a una meta dada RELATIVA a su posicion inicial
    ("goal_x metros adelante, goal_y metros a la izquierda") usando solo sus
    sensores:
        /odom          -> donde esta y hacia donde mira (x, y, yaw)
        /joint_states  -> angulo real de la direccion (se muestra en el log)
        /scan (LiDAR)  -> opcional: freno de emergencia si hay algo al frente

Como ejecutarlo:
    ros2 run lab2_deepracer goal_to_goal --ros-args -p goal_x:=2.0 -p goal_y:=1.0
    ros2 run lab2_deepracer goal_to_goal --ros-args -p goal_x:=1.5 -p goal_y:=-1.0 -p v_max:=0.4
    # Muchas metas al azar seguidas (sirve para juntar datos en la Parte C):
    ros2 run lab2_deepracer goal_to_goal --ros-args -p aleatorio:=true -p n_metas:=20 -p semilla:=1

Publica:
    /cmd_vel      ordenes al carro
    /lab2/meta    la meta actual en coordenadas de /odom (la usa el registrador)
"""
import math
import random

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist, PointStamped
from nav_msgs.msg import Odometry
from sensor_msgs.msg import JointState, LaserScan

from lab2_deepracer.geometria import (yaw_de_cuaternion, meta_absoluta,
                                      estado_hacia_meta, pure_pursuit)

# Zona segura para metas aleatorias en el mundo del Lab 2 (coordenadas de /odom).
# Los objetos de colores estan pegados a las paredes, fuera de esta zona.
ZONA_ALEATORIA = (-1.2, 1.2, -1.2, 1.2)   # x_min, x_max, y_min, y_max


def metas_aleatorias(n, semilla, zona=ZONA_ALEATORIA, separacion=0.8):
    """n metas al azar dentro de la zona, cada una a mas de 'separacion' m de la anterior."""
    rnd = random.Random(semilla)        # misma semilla -> mismas metas (experimento repetible)
    metas, previa = [], (0.0, 0.0)
    while len(metas) < n:
        g = (rnd.uniform(zona[0], zona[1]), rnd.uniform(zona[2], zona[3]))
        if math.hypot(g[0] - previa[0], g[1] - previa[1]) >= separacion:
            metas.append(g)
            previa = g
    return metas


def distancia_al_frente(scan, cono_grados=30.0, yaw_lidar=math.pi):
    """Igual que en el Lab 1: distancia minima dentro de un cono frontal (LiDAR girado 180 grados)."""
    cono = math.radians(cono_grados)
    minima = math.inf
    for i, r in enumerate(scan.ranges):
        a = math.atan2(math.sin(scan.angle_min + i * scan.angle_increment + yaw_lidar),
                       math.cos(scan.angle_min + i * scan.angle_increment + yaw_lidar))
        if abs(a) < cono / 2 and scan.range_min < r < scan.range_max:
            minima = min(minima, r)
    return minima


class GoalToGoal(Node):
    def __init__(self, nombre='goal_to_goal'):
        super().__init__(nombre)
        # --- Parametros -------------------------------------------------------
        self.declare_parameter('goal_x', 2.0)        # m hacia adelante (relativo al robot)
        self.declare_parameter('goal_y', 1.0)        # m hacia la izquierda (relativo al robot)
        self.declare_parameter('v_max', 0.3)         # m/s
        self.declare_parameter('tolerancia', 0.15)   # m: "llegue" si estoy mas cerca que esto
        self.declare_parameter('usar_lidar', True)   # freno de emergencia con LiDAR
        self.declare_parameter('distancia_freno', 0.3)
        self.declare_parameter('aleatorio', False)   # True: n_metas al azar seguidas
        self.declare_parameter('n_metas', 20)
        self.declare_parameter('semilla', 0)

        # --- Estado -------------------------------------------------------------
        self.pose = None          # (x, y, yaw) segun /odom
        self.metas = None         # lista de metas absolutas (marco /odom)
        self.indice = 0
        self.direccion_real = 0.0
        self.obstaculo = math.inf
        self.terminado = False
        self.d, self.alfa = 0.0, 0.0

        # --- Comunicacion --------------------------------------------------------
        self.pub_cmd = self.create_publisher(Twist, 'cmd_vel', 10)
        self.pub_meta = self.create_publisher(PointStamped, '/lab2/meta', 10)
        self.create_subscription(Odometry, 'odom', self.al_recibir_odom, 10)
        self.create_subscription(JointState, 'joint_states', self.al_recibir_joints, 10)
        if self.get_parameter('usar_lidar').value:
            self.create_subscription(LaserScan, 'scan', self.al_recibir_scan, 10)

        self.create_timer(0.05, self.controlar)       # lazo de control a 20 Hz
        self.create_timer(1.0, self.informar)         # mensaje en la terminal cada 1 s
        self.get_logger().info('Esperando la primera odometria...')

    # ---------------------------------------------------------------- sensores
    def al_recibir_odom(self, msg):
        p = msg.pose.pose
        self.pose = (p.position.x, p.position.y, yaw_de_cuaternion(p.orientation))
        if self.metas is None:
            self.definir_metas()

    def al_recibir_joints(self, msg):
        # Angulo de la direccion = promedio de las dos bisagras delanteras
        angulos = [pos for nombre, pos in zip(msg.name, msg.position) if 'steering_hinge' in nombre]
        if angulos:
            self.direccion_real = sum(angulos) / len(angulos)

    def al_recibir_scan(self, msg):
        self.obstaculo = distancia_al_frente(msg)

    # ---------------------------------------------------------------- metas
    def definir_metas(self):
        x0, y0, yaw0 = self.pose
        if self.get_parameter('aleatorio').value:
            self.metas = metas_aleatorias(int(self.get_parameter('n_metas').value),
                                          int(self.get_parameter('semilla').value))
            self.get_logger().info('{} metas aleatorias'.format(len(self.metas)))
        else:
            dx = self.get_parameter('goal_x').value
            dy = self.get_parameter('goal_y').value
            self.metas = [meta_absoluta(x0, y0, yaw0, dx, dy)]
            self.get_logger().info('Meta relativa ({:.2f}, {:.2f}) -> en /odom ({:.2f}, {:.2f})'
                                   .format(dx, dy, *self.metas[0]))

    # ---------------------------------------------------------------- control
    def controlar(self):
        if self.pose is None or self.terminado:
            return
        gx, gy = self.metas[self.indice]
        x, y, yaw = self.pose

        # Publicar la meta para el registrador
        m = PointStamped()
        m.header.stamp = self.get_clock().now().to_msg()
        m.header.frame_id = 'odom'
        m.point.x, m.point.y = gx, gy
        self.pub_meta.publish(m)

        # 1) PERCEPCION: donde esta la meta respecto al carro
        self.d, self.alfa = estado_hacia_meta(x, y, yaw, gx, gy)

        # 2) DECISION: que velocidad y que giro (ver el metodo decidir)
        v, giro, llego = self.decidir(self.d, self.alfa)

        # Freno de emergencia (LiDAR opcional)
        if self.obstaculo < self.get_parameter('distancia_freno').value and v > 0:
            v = 0.0
            self.get_logger().warn('Obstaculo a {:.2f} m: detenido'.format(self.obstaculo),
                                   throttle_duration_sec=1.0)

        if llego:
            self.get_logger().info('Meta {} alcanzada ({:.2f}, {:.2f})'.format(self.indice + 1, gx, gy))
            self.indice += 1
            if self.indice >= len(self.metas):
                self.terminado = True
                self.get_logger().info('Listo: todas las metas alcanzadas')

        # 3) ACCION
        cmd = Twist()
        cmd.linear.x = float(v)
        cmd.angular.z = float(giro)
        self.pub_cmd.publish(cmd)

    def decidir(self, d, alfa):
        """Controlador pure pursuit (geometria.py). El piloto con red neuronal
        (piloto_red.py) reemplaza SOLO este metodo."""
        return pure_pursuit(d, alfa,
                            v_max=self.get_parameter('v_max').value,
                            tolerancia=self.get_parameter('tolerancia').value)

    def informar(self):
        if self.pose is None or self.terminado:
            return
        self.get_logger().info(
            'pos=({:.2f}, {:.2f}) yaw={:.0f} grados | meta a {:.2f} m, angulo {:.0f} grados | direccion real {:.2f} rad'
            .format(self.pose[0], self.pose[1], math.degrees(self.pose[2]), self.d,
                    math.degrees(self.alfa), self.direccion_real))


def main():
    rclpy.init()
    nodo = GoalToGoal()
    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    nodo.pub_cmd.publish(Twist())
    nodo.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
