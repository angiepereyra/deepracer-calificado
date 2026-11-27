from setuptools import setup

paquete = 'lab2_deepracer'

setup(
    name=paquete,
    version='1.0.0',
    packages=[paquete],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + paquete]),
        ('share/' + paquete, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    entry_points={
        'console_scripts': [
            'goal_to_goal = lab2_deepracer.goal_to_goal:main',
            'registrador = lab2_deepracer.registrador:main',
            'entrenar = lab2_deepracer.entrenar:main',
            'piloto_red = lab2_deepracer.piloto_red:main',
        ],
    },
)
