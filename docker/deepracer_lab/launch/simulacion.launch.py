"""
Lanza Gazebo con un mundo y hace aparecer el DeepRacer.

Uso:
  ros2 launch deepracer_lab simulacion.launch.py
  ros2 launch deepracer_lab simulacion.launch.py sensores:=front_facing_camera
  ros2 launch deepracer_lab simulacion.launch.py mundo:=libreria
  ros2 launch deepracer_lab simulacion.launch.py mundo:=arena_lab2   (Lab 2)
  ros2 launch deepracer_lab simulacion.launch.py ver_rayos:=true   (dibuja el LiDAR)

sensores:
  front_facing_camera_and_lidar  (DeepRacer Evo, por defecto)
  front_facing_camera            (DeepRacer original: una camara, sin LiDAR)
  stereo_cameras_and_lidar
  stereo_cameras
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument,
                            IncludeLaunchDescription,
                            OpaqueFunction)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
import xacro

import xml.etree.ElementTree as ET

# ---------------------------------------------------------------------------
# Por que no usamos ros2_control aqui:
# gazebo_ros2_control (Foxy) mueve la direccion con SetPosition en cada paso,
# es decir "teletransporta" la articulacion. Con piezas tan livianas como las
# del DeepRacer (~50 g) la fisica se vuelve inestable y las ruedas dan NaN:
# el carro "explota". En su lugar usamos el plugin Ackermann de Gazebo, que
# mueve direccion y traccion con fuerzas (PID). Se controla igual: /cmd_vel.
# ---------------------------------------------------------------------------
PLUGIN_ACKERMANN = """
<gazebo>
  <plugin name="ackermann_drive" filename="libgazebo_ros_ackermann_drive.so">
    <update_rate>1000.0</update_rate>
    <front_left_joint>left_front_wheel_joint</front_left_joint>
    <front_right_joint>right_front_wheel_joint</front_right_joint>
    <rear_left_joint>left_rear_wheel_joint</rear_left_joint>
    <rear_right_joint>right_rear_wheel_joint</rear_right_joint>
    <left_steering_joint>left_steering_hinge_joint</left_steering_joint>
    <right_steering_joint>right_steering_hinge_joint</right_steering_joint>
    <max_steer>0.523599</max_steer>
    <max_speed>4.0</max_speed>
    <left_steering_pid_gain>0.5 0 0.005</left_steering_pid_gain>
    <left_steering_i_range>0 0</left_steering_i_range>
    <right_steering_pid_gain>0.5 0 0.005</right_steering_pid_gain>
    <right_steering_i_range>0 0</right_steering_i_range>
    <!-- Solo P (sin integral): con la I el carro "se arrastraba" solo con /cmd_vel en 0 -->
    <linear_velocity_pid_gain>0.05 0 0</linear_velocity_pid_gain>
    <linear_velocity_i_range>0 0</linear_velocity_i_range>
    <publish_odom>true</publish_odom>
    <publish_odom_tf>true</publish_odom_tf>
    <publish_wheel_tf>false</publish_wheel_tf>
    <publish_distance>false</publish_distance>
    <odometry_frame>odom</odometry_frame>
    <robot_base_frame>base_link</robot_base_frame>
  </plugin>
  <plugin name="joint_states" filename="libgazebo_ros_joint_state_publisher.so">
    <update_rate>30</update_rate>
    <joint_name>left_front_wheel_joint</joint_name>
    <joint_name>right_front_wheel_joint</joint_name>
    <joint_name>left_rear_wheel_joint</joint_name>
    <joint_name>right_rear_wheel_joint</joint_name>
    <joint_name>left_steering_hinge_joint</joint_name>
    <joint_name>right_steering_hinge_joint</joint_name>
  </plugin>
</gazebo>
"""

PLUGINS_A_QUITAR = ('libgazebo_ros_deepracer_drive.so', 'libgazebo_ros2_control.so')

# Contacto de las ruedas con el piso. El modelo de AWS trae mu=0.5 y kd=1:
# poca friccion y un contacto que "tiembla", y el carro quieto se desliza
# de a poco. Subimos la friccion y el amortiguamiento del contacto.
RUEDAS = ('left_front_wheel', 'right_front_wheel', 'left_rear_wheel', 'right_rear_wheel')
CONTACTO_RUEDAS = {'mu1': '1.0', 'mu2': '1.0', 'kd': '10.0', 'minDepth': '0.001'}


def _ajustar_contacto_ruedas(raiz):
    for gz in raiz.findall('gazebo'):
        # Cada rueda tiene varios bloques <gazebo>; solo tocamos el de friccion
        if gz.get('reference') not in RUEDAS or gz.find('mu1') is None:
            continue
        for nombre, valor in CONTACTO_RUEDAS.items():
            elem = gz.find(nombre)
            if elem is None:
                elem = ET.SubElement(gz, nombre)
            elem.attrib.clear()
            elem.text = valor


def urdf_para_simulacion(urdf: str) -> str:
    """Quita ros2_control y el plugin original de manejo, y agrega Ackermann."""
    raiz = ET.fromstring(urdf)
    for hijo in list(raiz):
        if hijo.tag == 'ros2_control':
            raiz.remove(hijo)
        elif hijo.tag == 'gazebo':
            for plugin in list(hijo.findall('plugin')):
                if plugin.get('filename') in PLUGINS_A_QUITAR:
                    hijo.remove(plugin)
            if len(hijo) == 0 and not hijo.attrib:
                raiz.remove(hijo)
    _ajustar_contacto_ruedas(raiz)
    raiz.append(ET.fromstring(PLUGIN_ACKERMANN))
    return ET.tostring(raiz, encoding='unicode')


def _robot(context):
    sensores = LaunchConfiguration('sensores').perform(context)
    xacro_path = os.path.join(get_package_share_directory('deepracer_description'),
                              'models', 'xacro', 'deepracer', 'deepracer.xacro')
    # El LiDAR va girado 180 grados en el URDF y por defecto barre +-150 grados,
    # lo que deja un punto ciego justo al frente del carro. En simulacion lo
    # abrimos a 360 grados para que los alumnos vean obstaculos de frente.
    urdf = xacro.process_file(xacro_path, mappings={
        'sensor_type': sensores,
        'lidar_360_degree_min_angle': '-3.14159',
        'lidar_360_degree_max_angle': '3.14159',
        'lidar_360_degree_sample': '720',
    }).toxml()
    urdf = urdf_para_simulacion(urdf)
    # Rayos azules del LiDAR en Gazebo: apagados salvo que se pida ver_rayos:=true
    if LaunchConfiguration('ver_rayos').perform(context) != 'true':
        urdf = urdf.replace('<visualize>true</visualize>', '<visualize>false</visualize>')

    robot_state_publisher = Node(
        package='robot_state_publisher', executable='robot_state_publisher',
        parameters=[{'robot_description': urdf, 'use_sim_time': True}],
        output='screen')

    spawn = Node(
        package='gazebo_ros', executable='spawn_entity.py',
        arguments=['-topic', 'robot_description', '-entity', 'deepracer',
                   '-x', '0', '-y', '0', '-z', '0.03'],
        output='screen')

    return [robot_state_publisher, spawn]


def _gazebo(context):
    mundo = LaunchConfiguration('mundo').perform(context)
    gui = LaunchConfiguration('gui').perform(context)
    if mundo == 'libreria':
        world = os.path.join(get_package_share_directory('aws_robomaker_bookstore_world'),
                             'worlds', 'bookstore.world')
    elif mundo in ('arena', 'arena_lab2'):
        world = os.path.join(get_package_share_directory('deepracer_lab'),
                             'worlds', mundo + '.world')
    else:
        world = mundo  # ruta completa a un .world propio

    gazebo_dir = get_package_share_directory('gazebo_ros')
    acciones = [IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(gazebo_dir, 'launch', 'gzserver.launch.py')),
        launch_arguments={'world': world, 'verbose': 'false'}.items())]
    if gui == 'true':
        acciones.append(IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(gazebo_dir, 'launch', 'gzclient.launch.py'))))
    return acciones


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('mundo', default_value='arena',
                              description='arena | arena_lab2 | libreria | ruta a un .world'),
        DeclareLaunchArgument('sensores', default_value='front_facing_camera_and_lidar'),
        DeclareLaunchArgument('gui', default_value='true'),
        DeclareLaunchArgument('ver_rayos', default_value='false',
                              description='true = dibujar los rayos del LiDAR en Gazebo'),
        OpaqueFunction(function=_gazebo),
        OpaqueFunction(function=_robot),
    ])
