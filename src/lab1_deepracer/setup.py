from setuptools import setup

paquete = 'lab1_deepracer'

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
            'mi_primer_nodo = lab1_deepracer.mi_primer_nodo:main',
            'freno_lidar = lab1_deepracer.freno_lidar:main',
            'ir_al_color = lab1_deepracer.ir_al_color:main',
        ],
    },
)
