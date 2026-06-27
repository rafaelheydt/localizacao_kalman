# ekf_localization_comparison

Comparação de três configurações de fusão sensorial com o
[`robot_localization`](http://docs.ros.org/en/noetic/api/robot_localization/html/index.html)
(EKF) para o robô **Clearpath Husky** na simulação Gazebo do
[LaR/UFBA](https://github.com/lar-deeufba/lar_gazebo) (ROS Noetic).

O objetivo é mostrar o que cada sensor agrega à estimativa de posição:

| Configuração | Fontes |
|---|---|
| **Odom only** | Odometria de roda | 
| **Odom + IMU** | Roda + IMU | 
| **Odom + IMU + GPS** | Roda + IMU + GPS |

## Como utilizar 

### 1. Subindo o container
Requer Docker, NVIDIA Container Toolkit, o containar pode ser iniciado com o script de setup: 

```bash
./setup.sh
```

Esse constrei a imagem `ekf-localization:noetic` (sobre `lar-gazebo:noetic`) e abre
um shell em `/ws` dentro do container.

### 2. Compilar o workspace

```bash
cd /ws
catkin build
source devel/setup.bash
```

### 3. Gravar a bag de sensores

Para esse experimento é gravado uma ros bag por meio da simulação no gazebo com as informações dos sensores apresentados anteriormente. O 
launch abaixo sobe a simulação Gazebo, o teleop por teclado e a gravação:

```bash
roslaunch ekf_localization_comparison record_experiment.launch
```

Dirija o robô pela janela do teleop (`teleop_twist_keyboard`, que abre em um `xterm`) e encerre com `Ctrl+C` ao concluir a trajetória. O launch grava os tópicos de sensores (`/husky_velocity_controller/odom`, `/imu/data`, `/navsat/fix`, `/gazebo_ground_truth/odom`, `/tf`, `/tf_static`, `/clock`) em `results/experiment.bag`. Para salvar novos experimetnos pode ser utilizado o comando abaixo:

> Salvar em outro arquivo: `... record_experiment.launch bag:=/caminho/nova.bag` 

### 4. Adicionar o GPS na bag

Gera `results/experiment_with_gps.bag` com o tópico `/gps/odom`.

```bash 
python3 src/ekf_localization_comparison/scripts/add_gps_to_bag.py
```

### 5. Rodar as três configurações

Cada launch reproduz a bag, roda o filtro de Kalman. Ele é um nó pronto do pacote `robot_localization` - `ekf_localization_node`, iniciado pelos arquivos de **launch** com as configurações (YAMLs) que definem cada uma das 3 cenários .

Cada launch grava a saída filtrada + ground truth em `results/<config>/result.bag`. Deixe cada uma terminar e encerre com `Ctrl+C`.

```bash
roslaunch ekf_localization_comparison ekf_odom_only.launch
roslaunch ekf_localization_comparison ekf_odom_imu.launch
roslaunch ekf_localization_comparison ekf_odom_imu_gps.launch
```

### Como os YAMLs controlam a fusão

O EKF mantém um estado 2D
`[x, y, z, roll, pitch, yaw, vx, vy, vz, vroll, vpitch, vyaw, ax, ay, az]`
(15 posições). Cada sensor tem um `_config` de 15 `true/false` indicando quais variáveis aquele sensor mede.

### 6. Gerar gráficos e métricas

```bash
python3 src/ekf_localization_comparison/scripts/plot_results.py
```
Salva `trajectories.png`, `position_error.png`, `rmse_comparison.png` e `metrics.txt` (tabela de RMSE, erro final e erro de orientação) em `results/`, além de imprimir a tabela no terminal.

## Resultados

Trajetória de ~25.8 s gravada em `results/experiment.bag` e reproduzida identicamente para as três configurações. Os resultados são apresentados na tabela abaixo:

| Configuração | RMSE posição | Erro final | RMSE yaw |
|---|---|---|---|
| Odom only | 1.17 m | 2.18 m | 49.0° |
| Odom + IMU | 0.37 m | 0.14 m | 0.47° |
| **Odom + IMU + GPS** | **0.061 m** | **0.0009 m** | 0.44° |

Na figura abaixo é apresentada a comparação das trajetórias de cada cenário. Nota-se que, com apenas a odometria, o robô acompanha inicialmente o percurso, mas após a primeira curva a trajetória diverge drasticamente. Ao integrar a IMU, verifica-se que o erro de orientação cai drasticamente, porém a estimativa ainda se mantém deslocada em relação ao ground truth. Por fim, ao integrar o GPS, a trajetória consegue acompanhar o ground truth com pequenas diferenças em relação à referência.

![Trajetórias](results/trajectories.png)

Acompanhando o erro ao longo do tempo, mostrado abaixo, nota-se que os instantes de maior erro coincidem com os momentos das curvas. Após as curvas, a única combinação capaz de recuperar a posição é a que utiliza o GPS.

![Erro ao longo do tempo](results/position_error.png)










