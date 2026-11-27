# Laboratorio calificado – DeepRacer en ROS 2

Trabajo **individual**. Todo corre en la nube con GitHub Codespaces: **no necesitas instalar Ubuntu ni Docker**, solo un navegador (Chrome o Edge).

**Entrega única:** al final subes a Paideia, en la misma entrega, tu **informe en PDF** y tu archivo **zip**. Durante todo el laboratorio toma las **capturas** que se piden (C1, C2, …): van en el informe y tienen puntaje.

> Para tomar una captura en Windows: `Windows + Shift + S`, y pégala en tu informe (Word o Google Docs).

---

## 0. Preparar tu entorno (1 pt)

1. Crea una cuenta en [github.com](https://github.com) si no tienes.
   *Alternativa no obligatoria:* en [education.github.com](https://education.github.com) pide el **GitHub Student Developer Pack** con tu correo PUCP: te da más horas gratis de Codespaces. La aprobación puede tardar días.
2. En esta página, botón verde **Use this template → Create a new repository**.
   - Owner: tu usuario. Nombre: `deepracer-calificado`. Visibilidad: **Private**.
   - 📷 **C1:** la página de **tu** repositorio recién creado, donde se vea tu usuario, el nombre y la etiqueta **Private**.
3. En **tu** repositorio nuevo: botón verde **Code → Codespaces → Create codespace on main**. La primera vez tarda unos minutos (descarga el entorno y compila).
   Si VS Code pregunta **¿Confía en los autores de los archivos?**, elige **Confiar en la carpeta y continuar** (si no, la terminal no funciona).
4. En la terminal, genera tus parámetros (ver sección 1).
   - 📷 **C2:** la salida de `mis_parametros.py` en tu terminal.
5. En la parte de abajo abre la pestaña **PORTS / Puertos**, busca el puerto **6080 (Escritorio (Gazebo))** y haz clic en el ícono del globo 🌐. Se abre un escritorio Linux en otra pestaña.
6. En la terminal de VS Code lanza la simulación:
   ```bash
   ros2 launch deepracer_lab simulacion.launch.py mundo:=arena_lab2
   ```
   - 📷 **C3:** Gazebo en el escritorio, con la arena y el DeepRacer.
7. Detén el Codespace al terminar de trabajar: barra azul de abajo a la izquierda → **Stop Current Codespace**. Para volver, entra a [github.com/codespaces](https://github.com/codespaces).

> Si el escritorio no aparece: en una terminal ejecuta `bash .devcontainer/escritorio.sh` y vuelve a abrir el puerto 6080.

---

## 1. Tus parámetros personales

Cada alumno tiene **valores distintos**, calculados a partir de su código PUCP. En la terminal, desde la carpeta del repositorio:

```bash
python3 herramientas/mis_parametros.py TU_CODIGO
```

Se crea `mis_parametros.json` con tus 3 puntos de entrega, `v_max`, `tolerancia`, `distancia_freno`, `pausa`, tus dos semillas y una `firma`. **Usa solo tus valores y no modifiques el archivo**: las entregas se revisan contra ellos.

### Cómo trabajar
- Cada programa va en **su propia terminal** (botón **+** en el panel de terminales).
- Terminal 1, siempre: `ros2 launch deepracer_lab simulacion.launch.py mundo:=arena_lab2`
- Para volver a empezar: cierra tus nodos con `Ctrl + C` y luego
  `ros2 service call /reset_world std_srvs/srv/Empty`
- Si creas un archivo nuevo, recompila: `colcon build --symlink-install && source install/setup.bash`
- Haz **un commit al terminar cada parte** (A, B y C), con mensajes como `Parte A terminada`: pestaña de control de código fuente, o `git add -A && git commit -m "Parte A terminada" && git push`. **Cada commit vale puntos.**

---

## 2. Enunciado (20 puntos)

Los archivos que debes completar están en `src/calificado_deepracer/calificado_deepracer/` y tienen comentarios `TODO`.

### Parte A – Monitor de distancia (3.5 pts) · `monitor.py`
Completa el nodo que escucha `/odom`, acumula la **distancia recorrida** y la publica en `/monitor/distancia` (`std_msgs/Float32`) cada 0.5 s.

```bash
ros2 run calificado_deepracer monitor                     # Terminal 2
ros2 topic echo /monitor/distancia                        # Terminal 3: comprobar
ros2 run teleop_twist_keyboard teleop_twist_keyboard      # Terminal 4: mover el carro (i, j, l, k)
```

- 📷 **C4:** las terminales del monitor y de `topic echo` con la distancia **aumentando** mientras mueves el carro.
- Commit `Parte A terminada`.

### Parte B – Misión de reparto (5 pts) · `mision.py`
El carro debe visitar **tus 3 puntos en orden**, detenerse **tu `pausa`** en cada uno, frenar ante obstáculos a **tu `distancia_freno`** y quedar **quieto** al cerrar el nodo con `Ctrl + C`.

```bash
ros2 service call /reset_world std_srvs/srv/Empty
ros2 run lab2_deepracer registrador --ros-args -p periodo:=0.2    # Terminal 2: grabar
ros2 run calificado_deepracer mision                              # Terminal 3
# Al terminar la misión: Ctrl + C en el registrador y en la misión
ros2 run calificado_deepracer metricas datos/<carpeta_de_tu_mision>
```

- 📷 **C5:** la terminal de la misión con los 3 mensajes “Paquete k entregado en t = X.X s”.
- 📷 **C6:** Gazebo con el carro en tu **último** punto.
- 📷 **C7:** la salida de `metricas` de tu misión.
- Commit `Parte B terminada`.

### Parte C – Piloto con IA (5 pts)
1. **Juntar datos** con tu `semilla_entrenamiento`:
   ```bash
   ros2 service call /reset_world std_srvs/srv/Empty
   ros2 run lab2_deepracer registrador --ros-args -p periodo:=0.1
   ros2 run lab2_deepracer goal_to_goal --ros-args -p aleatorio:=true -p n_metas:=20 -p semilla:=<semilla_entrenamiento>
   ```
2. **Entrenar** la red:
   ```bash
   ros2 run lab2_deepracer entrenar --datos datos/<carpeta_entrenamiento>
   ```
   - 📷 **C8:** el final de la salida de `entrenar` (error de validación).
   - 📷 **C9:** la imagen `modelos/curva_error.png` abierta en VS Code.
3. **Probar** con tu `semilla_prueba` (metas que la red nunca vio), grabando cada recorrido (reinicia el mundo y lanza un registrador nuevo antes de cada uno):
   ```bash
   # a) controlador pure pursuit
   ros2 run lab2_deepracer goal_to_goal --ros-args -p aleatorio:=true -p n_metas:=5 -p semilla:=<semilla_prueba>
   # b) red neuronal
   ros2 run lab2_deepracer piloto_red --ros-args -p aleatorio:=true -p n_metas:=5 -p semilla:=<semilla_prueba>
   ```
4. **Comparar**: `ros2 run calificado_deepracer metricas datos/<a> datos/<b>`
   - 📷 **C10:** la salida de `metricas` con los dos recorridos.
   - En el informe, completa esta tabla con tus números:

     | | Pure pursuit | Red neuronal |
     |---|---|---|
     | Metas alcanzadas (de 5) | | |
     | Tiempo total (s) | | |
     | Distancia recorrida (m) | | |
     | Error final medio (m) | | |
     | Error medio de validación al entrenar (grados) | — | |
- Commit `Parte C terminada`.

### Parte D – Análisis de tus datos (4 pts) · en el informe
Responde **con tus propios números**. Las respuestas genéricas no tienen puntaje.

- **D1 (1.5 pts).** Tu primer punto es (x₁, y₁) y el carro parte en (0, 0) mirando a +x. Calcula **a mano** la distancia *d* = √(x₁² + y₁²), el ángulo *α* = atan2(y₁, x₁) y el giro inicial δ = atan(2·L·sin α / d), con L = 0.164 m, aplicando el límite de ±0.35 rad si corresponde.
  - 📷 **F1:** **foto** de tu hoja con los cálculos a mano (fórmulas, reemplazo de valores y resultado).
  - 📷 **C11:** tu `datos.csv` de la misión abierto en VS Code, con la primera fila con meta resaltada. Compara su `cmd_giro` con tu δ: ¿coinciden? Si no, ¿por qué?
- **D2 (1.5 pts).** En tu CSV de la misión, busca la fila donde la diferencia entre `cmd_giro` (giro ordenado) y `direccion` (ángulo real de las ruedas) es **mayor**.
  - 📷 **C12:** esa fila en el CSV. Indica el tiempo `t`, ambos valores y explica por qué ocurre justo ahí.
- **D3 (1 pt).** Según tu tabla de la Parte C, ¿la red generalizó a metas que no vio? Justifica con tus números y propón **un** cambio concreto (en los datos, la red o el entrenamiento) que mejoraría el resultado.

---

## 3. Informe (1.5 pts)

Un PDF con:
1. **Portada:** nombre, código PUCP y la `firma` de tu `mis_parametros.json`.
2. **Una sección por parte** (0, A, B, C, D) con sus capturas C1–C12 y la foto F1, cada una con su **número y un pie** que diga qué muestra.
3. La tabla de la Parte C y las respuestas D1–D3.
4. **Conclusiones** (3 a 5 líneas).

Las capturas deben ser **de tu propia simulación** y legibles. Nombre del archivo: `Codigo_PrimerApellido_PrimerNombre_LabDeepRacer.pdf`.

---

## 4. Rúbrica (20 puntos)

| Parte | Criterio | Pts |
|---|---|---|
| **0. Entorno (1)** | Capturas C1, C2 y C3 | 1 |
| **A. Monitor (3.5)** | Publicador, suscripción a `/odom` y temporizador (TODO A1) | 1 |
| | Distancia acumulada, publicada y mostrada (TODO A2, A3) | 1 |
| | Captura C4 con la distancia aumentando | 1 |
| | Commit de la Parte A | 0.5 |
| **B. Misión (5)** | Visita tus 3 puntos en orden (TODO B1) | 1.5 |
| | Pausa y mensaje en cada punto (TODO B2) | 1 |
| | Se detiene al cerrar el nodo; freno por LiDAR (TODO B3) | 0.5 |
| | Capturas C5, C6 y C7 | 1.5 |
| | Commit de la Parte B | 0.5 |
| **C. IA (5)** | Datos de entrenamiento y modelo entrenado; capturas C8 y C9 | 1.5 |
| | Prueba de ambos pilotos con tu semilla de prueba (carpetas en `datos/`) | 1.5 |
| | Comparación: captura C10 y tabla completa | 1.5 |
| | Commit de la Parte C | 0.5 |
| **D. Análisis (4)** | D1: foto F1 de los cálculos a mano y captura C11 | 1.5 |
| | D2: captura C12 y explicación | 1.5 |
| | D3: conclusión con tus números y una mejora | 1 |
| **Informe (1.5)** | Portada con firma, orden por partes, figuras numeradas con pie, legibles y conclusiones | 1.5 |

---

## 5. Entrega (única)

1. Haz un último **commit y push**.
2. En la terminal:
   ```bash
   bash herramientas/entregar.sh TU_CODIGO
   ```
   Esto crea `entrega_TU_CODIGO.zip`. Descárgalo: clic derecho sobre el archivo en el explorador de VS Code → **Descargar**.
3. Sube a Paideia, **en la misma entrega**, tu **informe PDF** y tu **zip**.
4. **Detén el Codespace** para no gastar tus horas gratuitas.
