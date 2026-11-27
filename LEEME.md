# Laboratorio calificado – DeepRacer en ROS 2

Trabajo **individual**. Todo corre en la nube con GitHub Codespaces: **no necesitas instalar Ubuntu ni Docker**, solo un navegador (Chrome o Edge).

---

## 0. Antes del día del laboratorio (15 min, en tu casa)

1. Crea una cuenta en [github.com](https://github.com) si no tienes. Recomendado: activa el **GitHub Student Developer Pack** con tu correo PUCP ([education.github.com](https://education.github.com)), que te da más horas gratis.
2. En esta página, botón verde **Use this template → Create a new repository**.
   - Owner: tu usuario. Nombre: `deepracer-calificado`. Visibilidad: **Private**.
3. En **tu** repositorio nuevo: botón verde **Code → Codespaces → Create codespace on main**.
4. La primera vez tarda unos minutos (descarga el entorno y compila). Cuando termine, en la parte de abajo abre la pestaña **PORTS**, busca el puerto **6080 (Escritorio (Gazebo))** y haz clic en el ícono del globo 🌐. Se abre un escritorio Linux en otra pestaña.
   Si VS Code pregunta **¿Confía en los autores de los archivos?**, elige **Confiar en la carpeta y continuar** (si no, la terminal no abre).
5. En la terminal de VS Code (abajo) lanza la simulación:
   ```bash
   ros2 launch deepracer_lab simulacion.launch.py mundo:=arena_lab2
   ```
   En la pestaña del escritorio debe aparecer Gazebo con la arena y el DeepRacer.
6. Detén el Codespace al terminar: menú ☰ (arriba a la izquierda) → **Codespaces → Stop Current Codespace**.

Si algo falla en este paso, avisa a la docente **antes** del laboratorio.

> Si el escritorio no aparece: en una terminal ejecuta `bash .devcontainer/escritorio.sh` y vuelve a abrir el puerto 6080.

---

## 1. Tus parámetros personales

Cada alumno tiene **valores distintos**, calculados a partir de su código PUCP. En la terminal, desde la carpeta del repositorio:

```bash
python3 herramientas/mis_parametros.py TU_CODIGO
```

Se crea `mis_parametros.json` con tus 3 puntos de entrega, `v_max`, `tolerancia`, `distancia_freno`, `pausa` y tus dos semillas. **Usa solo tus valores**: las entregas se revisan contra ellos.

### Cómo trabajar
- Cada programa va en **su propia terminal** (botón **+** en el panel de terminales).
- Terminal 1, siempre: `ros2 launch deepracer_lab simulacion.launch.py mundo:=arena_lab2`
- Para volver a empezar: cierra tus nodos con `Ctrl + C` y luego
  `ros2 service call /reset_world std_srvs/srv/Empty`
- Si creas un archivo nuevo, recompila: `colcon build --symlink-install && source install/setup.bash`
- Haz **commits frecuentes** (pestaña de control de código fuente, o `git add -A && git commit -m "..." && git push`). El historial de commits es parte de la evaluación.

---

## 2. Enunciado (20 puntos)

Los archivos que debes completar están en `src/calificado_deepracer/calificado_deepracer/` y tienen comentarios `TODO`.

### Parte A – Monitor de distancia (4 pts) · `monitor.py`
Completa el nodo que escucha `/odom`, acumula la **distancia recorrida** y la publica en `/monitor/distancia` (`std_msgs/Float32`) cada 0.5 s.

```bash
ros2 run calificado_deepracer monitor          # Terminal 2
ros2 topic echo /monitor/distancia             # Terminal 3: comprobar
```
Mueve el carro con `ros2 run teleop_twist_keyboard teleop_twist_keyboard` y verifica que la distancia aumente.

**Evidencia:** captura de pantalla con el monitor y `topic echo` funcionando → `evidencias/parteA.png`

### Parte B – Misión de reparto (6 pts) · `mision.py`
El carro debe visitar **tus 3 puntos en orden**, detenerse **tu `pausa`** en cada uno, frenar ante obstáculos a **tu `distancia_freno`** y quedar **quieto** al cerrar el nodo con `Ctrl + C`.

```bash
ros2 service call /reset_world std_srvs/srv/Empty
ros2 run lab2_deepracer registrador --ros-args -p periodo:=0.2    # Terminal 2: grabar
ros2 run calificado_deepracer mision                              # Terminal 3
# Al terminar la misión: Ctrl + C en el registrador
ros2 run calificado_deepracer metricas datos/<carpeta_de_tu_mision>
```

**Evidencia:** la carpeta de datos de la misión (se guarda sola en `datos/`) y una captura de Gazebo con el carro en el último punto → `evidencias/parteB.png`

### Parte C – Piloto con IA (6 pts)
1. **Juntar datos** con tu `semilla_entrenamiento`:
   ```bash
   ros2 service call /reset_world std_srvs/srv/Empty
   ros2 run lab2_deepracer registrador --ros-args -p periodo:=0.1
   ros2 run lab2_deepracer goal_to_goal --ros-args -p aleatorio:=true -p n_metas:=20 -p semilla:=<semilla_entrenamiento>
   ```
2. **Entrenar** la red (deja solo los datos de entrenamiento en `datos/` o indica la carpeta con `--datos`):
   ```bash
   ros2 run lab2_deepracer entrenar --datos datos/<carpeta_entrenamiento>
   ```
3. **Probar** con tu `semilla_prueba` (metas que la red nunca vio), grabando cada recorrido:
   ```bash
   # a) controlador pure pursuit
   ros2 run lab2_deepracer goal_to_goal --ros-args -p aleatorio:=true -p n_metas:=5 -p semilla:=<semilla_prueba>
   # b) red neuronal
   ros2 run lab2_deepracer piloto_red --ros-args -p aleatorio:=true -p n_metas:=5 -p semilla:=<semilla_prueba>
   ```
   (reinicia el mundo y lanza un registrador nuevo antes de cada uno)
4. Compara: `ros2 run calificado_deepracer metricas datos/<a> datos/<b>`

**Evidencia:** `modelos/curva_error.png`, las carpetas de datos y la tabla comparativa en `RESPUESTAS.md`.

### Parte D – Análisis de tus datos (4 pts) · `RESPUESTAS.md`
Responde las preguntas de `RESPUESTAS.md` **con tus propios números**.

---

## 3. Entrega

```bash
bash herramientas/entregar.sh TU_CODIGO
```
Esto crea `entrega_TU_CODIGO.zip` en la carpeta del repositorio. Descárgalo (clic derecho sobre el archivo en el explorador de VS Code → **Download**) y súbelo a Paideia.

Al terminar, **detén el Codespace** para no gastar tus horas gratuitas.
