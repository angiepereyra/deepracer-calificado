# Respuestas – Laboratorio calificado

**Código PUCP:**
**Firma (de `mis_parametros.json`):**

## Parte B – Misión
Pega aquí la salida de `ros2 run calificado_deepracer metricas` para tu misión:

```
(pegar aquí)
```

## Parte C – Controlador vs. red neuronal (semilla de prueba)

| | Pure pursuit | Red neuronal |
|---|---|---|
| Metas alcanzadas (de 5) | | |
| Tiempo total (s) | | |
| Distancia recorrida (m) | | |
| Error final medio (m) | | |
| Error medio de validación al entrenar (grados) | — | |

## Parte D – Análisis (responde con TUS números)

**D1.** Tu primer punto de entrega es (x₁, y₁) y el carro parte en (0, 0) mirando a +x. Calcula **a mano** la distancia *d*, el ángulo *α* y el ángulo de dirección inicial δ = atan(2·L·sin α / d), con L = 0.164 m (y aplica el límite de ±0.52 rad si corresponde). Compáralo con `cmd_giro` de la primera fila con meta de tu CSV de la misión. ¿Coinciden? Si no, ¿por qué?

**D2.** En tu CSV de la misión, busca la fila donde la diferencia entre `cmd_giro` (giro ordenado) y `direccion` (ángulo real de las ruedas) es **mayor**. Indica el tiempo `t`, ambos valores y explica por qué ocurre justo ahí.

**D3.** Según tu tabla de la Parte C, ¿la red generalizó a metas que no vio? Justifica con tus números. Propón **un** cambio concreto (en los datos, la red o el entrenamiento) que crees que mejoraría el resultado y explica por qué.
