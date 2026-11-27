# =============================================================================
#  DeepRacer en simulacion para GitHub Codespaces
#  Ubuntu 20.04 + ROS 2 Foxy + Gazebo Classic 11 + escritorio web (noVNC)
#  La construye el workflow .github/workflows/imagen.yml y la publica en GHCR.
# =============================================================================
FROM osrf/ros:foxy-desktop

ENV DEBIAN_FRONTEND=noninteractive
SHELL ["/bin/bash", "-c"]

# --- 1. Renovar la llave del repositorio de ROS --------------------------------
# La llave original vencio en 2025 y sin esto "apt update" falla.
RUN rm -f /etc/apt/sources.list.d/ros*.list /usr/share/keyrings/ros*.gpg \
 && apt-get update \
 && apt-get install -y --no-install-recommends curl ca-certificates gnupg \
 && curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key \
      -o /usr/share/keyrings/ros-archive-keyring.gpg \
 && echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu focal main" \
      > /etc/apt/sources.list.d/ros2.list

# --- 2. Gazebo 11 + ros2_control + herramientas para los labs -----------------
RUN apt-get update && apt-get install -y --no-install-recommends \
      git nano python3-pip python3-colcon-common-extensions \
      ros-foxy-gazebo-ros-pkgs \
      ros-foxy-gazebo-ros2-control \
      ros-foxy-ros2-control \
      ros-foxy-ros2-controllers \
      ros-foxy-xacro \
      ros-foxy-robot-state-publisher \
      ros-foxy-joint-state-publisher \
      ros-foxy-joint-state-publisher-gui \
      ros-foxy-robot-localization \
      ros-foxy-tf2-geometry-msgs \
      ros-foxy-teleop-twist-keyboard \
      ros-foxy-rqt-image-view \
      ros-foxy-rqt-graph \
      ros-foxy-rqt-plot \
      python3-opencv \
      python3-matplotlib \
      ros-foxy-cv-bridge \
      ros-foxy-turtlesim \
      tigervnc-standalone-server fluxbox novnc websockify xterm dbus-x11 \
 && rm -rf /var/lib/apt/lists/*

# --- 2b. PyTorch solo CPU (Lab 2): ~200 MB, sin CUDA ---------------------------
RUN python3 -m pip install --no-cache-dir "pip<25" \
 && python3 -m pip install --no-cache-dir "torch==2.4.1+cpu" \
      --extra-index-url https://download.pytorch.org/whl/cpu

# --- 3. Codigo del DeepRacer (modelo 3D + plugin de manejo) -------------------
WORKDIR /root/deepracer_ws/src
RUN git clone --depth 1 https://github.com/aws-deepracer/aws-deepracer.git \
 && git clone --depth 1 -b ros2 https://github.com/aws-robotics/aws-robomaker-bookstore-world.git \
 # Los nodos del carro fisico (servos, camara real) no se usan en simulacion
 && touch aws-deepracer/deepracer_nodes/COLCON_IGNORE

# Paquete propio con el mundo y los launch de los labs
COPY deepracer_lab ./deepracer_lab

# --- 4. Compilar ---------------------------------------------------------------
WORKDIR /root/deepracer_ws
RUN source /opt/ros/foxy/setup.bash \
 && colcon build --symlink-install

# --- 5. Escritorio web (noVNC) ------------------------------------------------
COPY escritorio.sh /opt/escritorio.sh
RUN chmod +x /opt/escritorio.sh \
 && printf '<meta http-equiv="refresh" content="0; url=vnc.html?autoconnect=true&resize=scale">' \
      > /usr/share/novnc/index.html

# --- 6. Entorno listo al abrir una terminal -------------------------------------
# GAZEBO_MODEL_DATABASE_URI vacio: evita que Gazebo se cuelgue buscando modelos en internet
RUN echo 'source /opt/ros/foxy/setup.bash' >> ~/.bashrc \
 && echo 'source /root/deepracer_ws/install/setup.bash' >> ~/.bashrc \
 && echo 'source /usr/share/gazebo/setup.sh' >> ~/.bashrc \
 && echo 'export GAZEBO_MODEL_DATABASE_URI=""' >> ~/.bashrc \
 && echo 'export GAZEBO_RESOURCE_PATH=/usr/share/gazebo-11:$GAZEBO_RESOURCE_PATH' >> ~/.bashrc \
 && echo '[ -n "$LAB_WS" ] && [ -f "$LAB_WS/install/setup.bash" ] && source "$LAB_WS/install/setup.bash"' >> ~/.bashrc

ENV DISPLAY=:1
CMD ["bash"]
