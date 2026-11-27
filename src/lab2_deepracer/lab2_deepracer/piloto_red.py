"""
=============================================================================
 PARTE C (2/2) - Piloto con red neuronal
=============================================================================
Que hace:
    Es el MISMO nodo goal-to-goal de la Parte A, pero el giro ya no lo
    calcula la formula del pure pursuit: lo decide la red neuronal entrenada
    con entrenar.py. Todo lo demas (odometria, meta, LiDAR, velocidad) es igual.

Como ejecutarlo:
    ros2 run lab2_deepracer piloto_red --ros-args -p goal_x:=2.0 -p goal_y:=1.0
    ros2 run lab2_deepracer piloto_red --ros-args -p aleatorio:=true -p semilla:=7

Comparar: misma meta con goal_to_goal y con piloto_red, grabando ambos con
el registrador, y ver las trayectorias.
"""
import os

import rclpy
import torch

from lab2_deepracer.goal_to_goal import GoalToGoal
from lab2_deepracer.geometria import caracteristicas, pure_pursuit
from lab2_deepracer.entrenar import RedGiro


class PilotoRed(GoalToGoal):                      # HEREDA todo de GoalToGoal
    def __init__(self):
        super().__init__('piloto_red')
        self.declare_parameter('modelo', os.path.join(os.environ.get('LAB_MODELOS', '/root/labs_ws/modelos'), 'modelo_giro.pt'))
        self.red = RedGiro()
        self.red.load_state_dict(torch.load(self.get_parameter('modelo').value))
        self.red.eval()                           # modo "usar", no "aprender"
        self.get_logger().info('Red cargada: el giro lo decide la IA')

    def decidir(self, d, alfa):
        # La velocidad y la condicion de llegada se calculan igual que antes...
        v, _, llego = pure_pursuit(d, alfa,
                                   v_max=self.get_parameter('v_max').value,
                                   tolerancia=self.get_parameter('tolerancia').value)
        if llego:
            return 0.0, 0.0, True
        # ...pero el GIRO lo predice la red
        with torch.no_grad():
            entrada = torch.tensor([caracteristicas(d, alfa)], dtype=torch.float32)
            giro = float(self.red(entrada)[0, 0])
        return v, giro, False


def main():
    rclpy.init()
    nodo = PilotoRed()
    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    from geometry_msgs.msg import Twist
    nodo.pub_cmd.publish(Twist())
    nodo.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
