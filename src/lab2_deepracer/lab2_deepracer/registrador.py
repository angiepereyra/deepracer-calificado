"""
=============================================================================
 PARTE B - Registro de datos (datalogger)
=============================================================================
Que hace:
    Cada 'periodo' segundos guarda una fila en un CSV con el estado del carro
    y una foto de la camara. Es el "cuaderno de bitacora" del robot: con
    estos datos se analiza lo que paso y se entrena la red de la Parte C.

Como ejecutarlo (en otra terminal, ANTES de mover el carro):
    ros2 run lab2_deepracer registrador                       # 1 muestra por segundo
    ros2 run lab2_deepracer registrador --ros-args -p periodo:=0.1   # 10 por segundo (para entrenar)

Se crea una carpeta nueva por cada ejecucion:
    /root/labs_ws/datos/AAAAMMDD_HHMMSS/
        datos.csv
        imagenes/000001.jpg, 000002.jpg, ...
(/root/labs_ws es ~/deepracer_labs en tu Ubuntu: los datos quedan en tu computadora.)

Columnas del CSV:
    t            tiempo desde el inicio (s)
    x, y         posicion segun la odometria (m)
    yaw_rad/deg  orientacion del carro
    v            velocidad medida hacia adelante (m/s)
    w            velocidad de giro medida (rad/s)
    direccion    angulo REAL de las ruedas delanteras, de /joint_states (rad)
    cmd_v        velocidad ORDENADA en /cmd_vel (m/s)
    cmd_giro     giro ORDENADO en /cmd_vel (rad)
    meta_x/y     meta actual (si algun nodo la publica en /lab2/meta)
    imagen       nombre del archivo de la foto
"""
import csv
import math
import os
from datetime import datetime

import cv2
import rclpy
from rclpy.node import Node
from cv_bridge import CvBridge
from geometry_msgs.msg import Twist, PointStamped
from nav_msgs.msg import Odometry
from sensor_msgs.msg import Image, JointState

from lab2_deepracer.geometria import yaw_de_cuaternion

COLUMNAS = ['t', 'x', 'y', 'yaw_rad', 'yaw_deg', 'v', 'w', 'direccion',
            'cmd_v', 'cmd_giro', 'meta_x', 'meta_y', 'imagen']


class Registrador(Node):
    def __init__(self):
        super().__init__('registrador')
        self.declare_parameter('periodo', 1.0)                      # s entre muestras
        self.declare_parameter('carpeta', os.environ.get('LAB_DATOS', '/root/labs_ws/datos'))
        self.declare_parameter('topico_camara', '/zed_camera_left_sensor/image_raw')
        self.declare_parameter('guardar_imagenes', True)

        # Carpeta de esta ejecucion
        nombre = datetime.now().strftime('%Y%m%d_%H%M%S')
        self.dir = os.path.join(self.get_parameter('carpeta').value, nombre)
        self.dir_img = os.path.join(self.dir, 'imagenes')
        os.makedirs(self.dir_img, exist_ok=True)
        self.archivo = open(os.path.join(self.dir, 'datos.csv'), 'w', newline='')
        self.csv = csv.writer(self.archivo)
        self.csv.writerow(COLUMNAS)

        # Ultimo valor recibido de cada sensor (se guardan "fotos" del estado)
        self.odom = None
        self.direccion = float('nan')
        self.cmd = Twist()
        self.meta = (float('nan'), float('nan'))
        self.imagen = None
        self.n = 0
        self.t0 = self.get_clock().now()
        self.puente = CvBridge()

        # Suscripciones: cada una solo actualiza su variable
        self.create_subscription(Odometry, 'odom', lambda m: setattr(self, 'odom', m), 10)
        self.create_subscription(JointState, 'joint_states', self.al_recibir_joints, 10)
        self.create_subscription(Twist, 'cmd_vel', lambda m: setattr(self, 'cmd', m), 10)
        self.create_subscription(PointStamped, '/lab2/meta',
                                 lambda m: setattr(self, 'meta', (m.point.x, m.point.y)), 10)
        self.create_subscription(Image, self.get_parameter('topico_camara').value,
                                 lambda m: setattr(self, 'imagen', m), 10)

        # El temporizador decide CUANDO se guarda una muestra
        self.create_timer(self.get_parameter('periodo').value, self.guardar)
        self.get_logger().info('Guardando en {}'.format(self.dir))

    def al_recibir_joints(self, msg):
        angulos = [p for nombre, p in zip(msg.name, msg.position) if 'steering_hinge' in nombre]
        if angulos:
            self.direccion = sum(angulos) / len(angulos)

    def guardar(self):
        if self.odom is None:
            return                                   # todavia no hay odometria
        self.n += 1
        p = self.odom.pose.pose
        tw = self.odom.twist.twist
        yaw = yaw_de_cuaternion(p.orientation)

        nombre_img = ''
        if self.imagen is not None and self.get_parameter('guardar_imagenes').value:
            nombre_img = '{:06d}.jpg'.format(self.n)
            img = self.puente.imgmsg_to_cv2(self.imagen, desired_encoding='bgr8')
            cv2.imwrite(os.path.join(self.dir_img, nombre_img), img)

        t = (self.get_clock().now() - self.t0).nanoseconds / 1e9
        fila = [t, p.position.x, p.position.y, yaw, math.degrees(yaw), tw.linear.x, tw.angular.z,
                self.direccion, self.cmd.linear.x, self.cmd.angular.z,
                self.meta[0], self.meta[1], nombre_img]
        self.csv.writerow(['{:.4f}'.format(v) if isinstance(v, float) else v for v in fila])
        self.archivo.flush()                         # escribir ya, por si se corta el programa

        if self.n % 10 == 0:
            self.get_logger().info('{} muestras guardadas'.format(self.n))

    def cerrar(self):
        self.archivo.close()
        self.get_logger().info('Listo: {} muestras en {}'.format(self.n, self.dir))


def main():
    rclpy.init()
    nodo = Registrador()
    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    nodo.cerrar()
    nodo.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
