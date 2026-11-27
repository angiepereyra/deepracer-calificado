"""
=============================================================================
 PARTE B - Mi primer nodo: un PUBLICADOR
=============================================================================
Que hace:
    Publica ordenes de movimiento en el topico /cmd_vel durante unos segundos
    y luego detiene el carro.

Como ejecutarlo (dentro del contenedor):
    ros2 run lab1_deepracer mi_primer_nodo
    ros2 run lab1_deepracer mi_primer_nodo --ros-args -p velocidad:=0.4 -p giro:=0.4 -p duracion:=8.0

Idea clave:
    Un NODO es un programa. Este nodo no lee ningun sensor: solo HABLA
    (publica) por el canal /cmd_vel. El DeepRacer (en Gazebo o el real)
    ESCUCHA ese canal y mueve sus ruedas.

    En un carro Ackermann el mensaje Twist se interpreta asi:
        linear.x  = velocidad hacia adelante en m/s (negativo = reversa)
        angular.z = angulo de la direccion en radianes (max ~0.52 rad = 30 grados)
                    positivo = izquierda, negativo = derecha
"""
import rclpy                                  # libreria de ROS 2 para Python
from rclpy.node import Node                   # clase base de todos los nodos
from geometry_msgs.msg import Twist           # tipo de mensaje: velocidad + giro


class MiPrimerNodo(Node):                     # nuestro nodo HEREDA de Node
    def __init__(self):
        # 1) Darle un nombre al nodo. Es el que aparece en `ros2 node list`.
        super().__init__('mi_primer_nodo')

        # 2) PARAMETROS: valores que se pueden cambiar al ejecutar, sin tocar
        #    el codigo (con --ros-args -p nombre:=valor).
        self.declare_parameter('velocidad', 0.3)   # m/s
        self.declare_parameter('giro', 0.0)        # rad
        self.declare_parameter('duracion', 5.0)    # s

        # 3) PUBLICADOR: "voy a hablar por el topico cmd_vel con mensajes Twist".
        #    El 10 es el tamano de la cola: cuantos mensajes guardar si la red
        #    va lenta.
        self.publicador = self.create_publisher(Twist, 'cmd_vel', 10)

        # 4) Guardamos la hora de inicio para saber cuanto tiempo ha pasado.
        self.inicio = self.get_clock().now()

        # 5) TEMPORIZADOR: llama a self.publicar() cada 0.1 s (10 veces por
        #    segundo). Se repite el comando porque el carro, por seguridad,
        #    espera ordenes constantes; un solo mensaje no basta.
        self.create_timer(0.1, self.publicar)

        self.get_logger().info('Nodo iniciado: el carro se movera unos segundos')

    def publicar(self):
        """Se ejecuta 10 veces por segundo gracias al temporizador."""
        # Tiempo transcurrido en segundos (el reloj de ROS da nanosegundos)
        transcurrido = (self.get_clock().now() - self.inicio).nanoseconds / 1e9

        # Un Twist nuevo empieza con todo en cero (= carro detenido)
        cmd = Twist()

        if transcurrido < self.get_parameter('duracion').value:
            # Todavia estamos dentro del tiempo: llenar velocidad y giro
            cmd.linear.x = self.get_parameter('velocidad').value
            cmd.angular.z = self.get_parameter('giro').value
        # Si ya paso el tiempo, cmd sigue en cero y el carro se detiene

        # Enviar el mensaje por el topico /cmd_vel
        self.publicador.publish(cmd)


def main():
    rclpy.init()                  # arrancar ROS 2 en este programa
    nodo = MiPrimerNodo()         # crear nuestro nodo
    try:
        rclpy.spin(nodo)          # "girar": atender temporizadores y mensajes para siempre
    except KeyboardInterrupt:     # Ctrl + C
        pass
    nodo.publicador.publish(Twist())   # por seguridad: dejar el carro detenido
    nodo.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
