from setuptools import setup

paquete = 'calificado_deepracer'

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
            'monitor = calificado_deepracer.monitor:main',
            'mision = calificado_deepracer.mision:main',
            'metricas = calificado_deepracer.metricas:main',
        ],
    },
)
