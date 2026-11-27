"""
=============================================================================
 PARTE D - Percepcion -> accion: ir hacia un objeto de color con la camara
=============================================================================
Que hace:
    Busca un objeto del color indicado, gira hacia el y se detiene cerca.

Como ejecutarlo (con el carro de espaldas a la caja roja):
    ros2 service call /reset_world std_srvs/srv/Empty
    gz model -m deepracer -x 0 -y 0 -z 0.03 -Y 3.14
    ros2 run lab1_deepracer ir_al_color
    ros2 run lab1_deepracer ir_al_color --ros-args -p color:=verde -p k_giro:=1.5

Ver lo que "ve" el nodo (en otra terminal):
    ros2 run rqt_image_view rqt_image_view /lab1/deteccion

Flujo de datos:
    /zed_camera_left_sensor/image_raw  (Image)
        -> CvBridge: mensaje ROS -> imagen OpenCV
        -> vision.detectar_color(): error_x y area
        -> decidir(): velocidad y giro  (control proporcional)
        -> /cmd_vel  (Twist)
"""
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from sensor_msgs.msg import Image
from cv_bridge import CvBridge          # traductor entre mensajes Image y matrices de OpenCV

from lab1_deepracer.vision import detectar_color, dibujar_deteccion

GIRO_MAXIMO = 0.52  # rad (~30 grados): limite fisico de la direccion del DeepRacer


def decidir(resultado, k_giro, velocidad, area_parada):
    """
    Convierte lo que se vio en una orden (velocidad, giro).

    CONTROL PROPORCIONAL: el giro es proporcional al error.
        error_x = 0     -> objeto centrado      -> giro 0 (seguir recto)
        error_x > 0     -> objeto a la DERECHA  -> giro negativo (girar a la derecha)
        error_x < 0     -> objeto a la IZQUIERDA-> giro positivo (girar a la izquierda)
    k_giro decide "que tan fuerte" corrige:
        muy bajo -> corrige lento y puede pasarse del objeto
        muy alto -> zigzaguea (oscila) de un lado a otro
    """
    # Caso 1: no se ve el objeto -> buscar.
    # Un carro Ackermann NO puede girar sobre su sitio: tiene que avanzar
    # con la direccion al maximo para dar vueltas en circulo.
    if not resultado['encontrado']:
        return 0.15, GIRO_MAXIMO

    # Caso 2: se ve -> control proporcional sobre error_x
    giro = -k_giro * resultado['error_x']
    giro = max(-GIRO_MAXIMO, min(GIRO_MAXIMO, giro))     # respetar el limite fisico

    # Caso 3: ya esta cerca (ocupa mucho de la imagen) -> detenerse
    if resultado['area'] >= area_parada:
        return 0.0, 0.0

    return velocidad, giro


class IrAlColor(Node):
    def __init__(self):
        super().__init__('ir_al_color')
        self.declare_parameter('color', 'rojo')           # rojo | verde | azul
        self.declare_parameter('k_giro', 0.8)             # ganancia del control proporcional
        self.declare_parameter('velocidad', 0.25)         # m/s al acercarse
        self.declare_parameter('area_parada', 0.30)       # 30 % de la imagen -> llegamos (~0.4 m)
        self.declare_parameter('topico_camara', '/zed_camera_left_sensor/image_raw')

        self.puente = CvBridge()

        # Publicadores: la orden de movimiento y una imagen de depuracion
        self.pub_cmd = self.create_publisher(Twist, 'cmd_vel', 10)
        self.pub_debug = self.create_publisher(Image, '/lab1/deteccion', 10)

        # Suscriptor: cada imagen nueva de la camara llama a al_recibir_imagen (~15 Hz)
        self.create_subscription(Image, self.get_parameter('topico_camara').value,
                                 self.al_recibir_imagen, 10)
        self.get_logger().info('Buscando objeto {}'.format(self.get_parameter('color').value))

    def al_recibir_imagen(self, msg):
        # 1) PERCEPCION: mensaje ROS -> imagen OpenCV (formato BGR) -> deteccion
        imagen = self.puente.imgmsg_to_cv2(msg, desired_encoding='bgr8')
        resultado = detectar_color(imagen, self.get_parameter('color').value)

        # 2) DECISION
        velocidad, giro = decidir(resultado,
                                  self.get_parameter('k_giro').value,
                                  self.get_parameter('velocidad').value,
                                  self.get_parameter('area_parada').value)

        # 3) ACCION
        cmd = Twist()
        cmd.linear.x = float(velocidad)
        cmd.angular.z = float(giro)
        self.pub_cmd.publish(cmd)

        # 4) DEPURACION: publicar la imagen con la deteccion dibujada
        debug = self.puente.cv2_to_imgmsg(dibujar_deteccion(imagen, resultado), encoding='bgr8')
        debug.header = msg.header
        self.pub_debug.publish(debug)


def main():
    rclpy.init()
    nodo = IrAlColor()
    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    nodo.pub_cmd.publish(Twist())
    nodo.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
