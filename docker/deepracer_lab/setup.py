from glob import glob
from setuptools import setup

paquete = 'deepracer_lab'

setup(
    name=paquete,
    version='0.1.0',
    packages=[paquete],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + paquete]),
        ('share/' + paquete, ['package.xml']),
        ('share/' + paquete + '/launch', glob('launch/*.launch.py')),
        ('share/' + paquete + '/worlds', glob('worlds/*.world')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    entry_points={
        'console_scripts': [
            'avanzar_y_frenar = deepracer_lab.avanzar_y_frenar:main',
        ],
    },
)
