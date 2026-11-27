"""
=============================================================================
 Geometria y control del Lab 2 (sin ROS: funciones puras, faciles de probar)
=============================================================================
Convenciones (las de ROS):
    x hacia ADELANTE del carro, y hacia la IZQUIERDA, angulos en radianes,
    positivos en sentido antihorario (girar a la izquierda).

Contenido:
    yaw_de_cuaternion()  -> orientacion del carro a partir de la odometria
    meta_absoluta()      -> pasa una meta RELATIVA al robot a coordenadas de /odom
    estado_hacia_meta()  -> distancia y angulo hacia la meta
    pure_pursuit()       -> controlador goal-to-goal para un carro Ackermann
    caracteristicas()    -> entradas de la red neuronal
"""
import math

L_EJES = 0.164        # distancia entre ejes del DeepRacer (m)
GIRO_MAXIMO = 0.35    # limite de la direccion (rad, ~20 grados; con mas, el carro simulado se traba al girar)
RADIO_MINIMO = L_EJES / math.tan(GIRO_MAXIMO)   # radio de giro mas cerrado (~0.45 m)


def normalizar(angulo):
    """Lleva un angulo al rango [-pi, pi]."""
    return math.atan2(math.sin(angulo), math.cos(angulo))


def yaw_de_cuaternion(q):
    """
    La odometria da la orientacion como cuaternion (x, y, z, w).
    Para un carro en el piso solo interesa el giro alrededor de z (yaw).
    """
    return math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))


def meta_absoluta(x0, y0, yaw0, dx, dy):
    """
    Meta RELATIVA al robot -> coordenadas del marco /odom.

    (dx, dy) = "dx metros hacia adelante y dy metros a la izquierda" medidos
    desde donde esta el carro AHORA (x0, y0, yaw0). Es una rotacion + traslacion:
        gx = x0 + cos(yaw0)*dx - sin(yaw0)*dy
        gy = y0 + sin(yaw0)*dx + cos(yaw0)*dy
    """
    gx = x0 + math.cos(yaw0) * dx - math.sin(yaw0) * dy
    gy = y0 + math.sin(yaw0) * dx + math.cos(yaw0) * dy
    return gx, gy


def estado_hacia_meta(x, y, yaw, gx, gy):
    """
    Devuelve (d, alfa):
        d    = distancia a la meta (m)
        alfa = angulo de la meta visto DESDE el carro (rad):
               0 = justo al frente, + = a la izquierda, - = a la derecha
    """
    d = math.hypot(gx - x, gy - y)
    alfa = normalizar(math.atan2(gy - y, gx - x) - yaw)
    return d, alfa


def pure_pursuit(d, alfa, v_max=0.3, tolerancia=0.15, k_v=0.6, v_min=0.1):
    """
    Controlador goal-to-goal "pure pursuit" para un carro Ackermann.

    Idea: el carro sigue el ARCO DE CIRCUNFERENCIA que pasa por su posicion
    (tangente a su direccion actual) y por la meta. La geometria Ackermann
    dice que para recorrer un arco de radio R se necesita un angulo de
    direccion delta = atan(L / R). Para el arco que llega a la meta:
        R = d / (2 sin(alfa))   =>   delta = atan(2 L sin(alfa) / d)

    - Si la meta queda dentro del circulo de giro minimo, se sigue recto.
    - Si la meta queda detras (|alfa| > 90 grados) se gira al maximo.
    - La velocidad baja al acercarse para no pasarse de la meta.
    Devuelve (velocidad, giro, llego).
    """
    if d < tolerancia:
        return 0.0, 0.0, True

    radio_necesario = d / (2.0 * abs(math.sin(alfa)) + 1e-9)
    if radio_necesario < RADIO_MINIMO:
        # La meta esta DENTRO del circulo de giro minimo: aunque gire al maximo
        # nunca llegaria (daria vueltas para siempre). Se sigue recto para
        # alejarse y volver a intentarlo con mas espacio.
        giro = 0.0
    elif abs(alfa) > math.pi / 2:
        giro = math.copysign(GIRO_MAXIMO, alfa)          # meta detras: girar al maximo
    else:
        giro = math.atan2(2.0 * L_EJES * math.sin(alfa), d)
    giro = max(-GIRO_MAXIMO, min(GIRO_MAXIMO, giro))

    v = max(v_min, min(v_max, k_v * d))
    return v, giro, False


def caracteristicas(d, alfa):
    """
    Entradas de la red neuronal. Se usa sin/cos del angulo (en vez del angulo
    solo) para que -179 y +179 grados, que son casi lo mismo, se vean parecidos.
    La distancia se recorta a 3 m para que todas las entradas tengan escala similar.
    """
    return [min(d, 3.0), math.sin(alfa), math.cos(alfa)]
