"""
=============================================================================
 PARTE D (apoyo) - Vision por computadora: encontrar un objeto por su color
=============================================================================
No depende de ROS: son funciones de OpenCV que reciben una imagen y
devuelven numeros. Asi se pueden probar con cualquier foto.

Pasos:
    1. Pasar la imagen de BGR a HSV.
         H (hue / tono)       = el color en si (0-179 en OpenCV)
         S (saturacion)       = que tan "puro" es el color (0 = gris)
         V (value / brillo)   = que tan claro u oscuro es
       En HSV el color esta en un solo canal (H), por eso es mas facil
       separarlo de la iluminacion que en BGR.
    2. MASCARA: imagen blanco/negro con blanco donde el pixel cae en el
       rango del color buscado.
    3. Con la mascara calcular:
         error_x : donde esta el objeto en horizontal (-1 izq ... 0 centro ... +1 der)
         area    : fraccion de la imagen que ocupa (mas grande = mas cerca)
"""
import cv2
import numpy as np

# Rangos HSV (bajo, alto) para cada color. Se ajustan mirando la mascara.
# El rojo esta al inicio Y al final del circulo de tonos (0 y 179), por eso
# necesita DOS rangos.
COLORES = {
    'rojo':  [((0, 120, 50), (10, 255, 255)), ((170, 120, 50), (179, 255, 255))],
    'verde': [((40, 80, 50), (85, 255, 255))],
    'azul':  [((100, 120, 50), (130, 255, 255))],
}


def mascara_color(imagen_bgr, color):
    """Devuelve una imagen blanco/negro: blanco (255) donde esta el color buscado."""
    hsv = cv2.cvtColor(imagen_bgr, cv2.COLOR_BGR2HSV)          # paso 1: BGR -> HSV
    mascara = np.zeros(hsv.shape[:2], dtype=np.uint8)          # empezar toda negra
    for bajo, alto in COLORES[color]:
        # inRange pone 255 en los pixeles dentro del rango; | une los rangos (rojo)
        mascara |= cv2.inRange(hsv, np.array(bajo), np.array(alto))

    # Limpiar ruido: la "apertura" borra puntitos blancos sueltos de pocos pixeles
    nucleo = np.ones((5, 5), np.uint8)
    mascara = cv2.morphologyEx(mascara, cv2.MORPH_OPEN, nucleo)
    return mascara


def detectar_color(imagen_bgr, color, area_minima=0.002):
    """
    Busca un objeto de un color. Devuelve un diccionario:
      encontrado : True/False
      error_x    : -1 (borde izquierdo) ... 0 (centro) ... +1 (borde derecho)
      area       : fraccion de la imagen ocupada por el objeto (0 a 1)
      mascara    : la mascara usada (para dibujarla)
    """
    mascara = mascara_color(imagen_bgr, color)
    alto, ancho = mascara.shape

    # Area = pixeles blancos / pixeles totales
    area = cv2.countNonZero(mascara) / float(alto * ancho)

    # Si es casi nada (menos de 0.2 % de la imagen) lo tomamos como "no hay objeto"
    if area < area_minima:
        return {'encontrado': False, 'error_x': 0.0, 'area': area, 'mascara': mascara}

    # Momentos de la mascara: m00 = cantidad de pixeles blancos,
    # m10 = suma de sus coordenadas x  ->  centro x = m10 / m00
    m = cv2.moments(mascara, binaryImage=True)
    cx = m['m10'] / m['m00']

    # Pasar de pixeles a la escala -1 ... +1 (0 = centro de la imagen)
    error_x = (cx - ancho / 2.0) / (ancho / 2.0)
    return {'encontrado': True, 'error_x': error_x, 'area': area, 'mascara': mascara}


def dibujar_deteccion(imagen_bgr, resultado):
    """Dibuja la deteccion encima de la imagen (para verla en rqt_image_view)."""
    salida = imagen_bgr.copy()
    alto, ancho = salida.shape[:2]
    salida[resultado['mascara'] > 0] = (0, 255, 255)                    # pixeles detectados en amarillo
    cv2.line(salida, (ancho // 2, 0), (ancho // 2, alto), (255, 255, 255), 1)   # centro de la imagen (blanco)
    if resultado['encontrado']:
        cx = int((resultado['error_x'] + 1.0) * ancho / 2.0)
        cv2.line(salida, (cx, 0), (cx, alto), (0, 0, 255), 2)           # centro del objeto (rojo)
        texto = 'error_x={:+.2f}  area={:.3f}'.format(resultado['error_x'], resultado['area'])
    else:
        texto = 'sin objeto'
    cv2.putText(salida, texto, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    return salida
