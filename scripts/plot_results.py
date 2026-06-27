#!/usr/bin/env python3
"""
Lê as bags de resultado das 3 configs EKF e gera gráficos de comparação.
Uso: python3 plot_results.py
"""
import os
import math
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg") 
import matplotlib.pyplot as plt
import rosbag

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "../results")

CONFIGS = [
    {
        "name": "Odom only",
        "bag": "odom_only/result.bag",
        "topic": "/ekf_odom_only/odometry/filtered",
        "color": "tab:blue",
        "linestyle": "--",
        "zorder": 4,
    },
    {
        "name": "Odom + IMU",
        "bag": "odom_imu/result.bag",
        "topic": "/ekf_odom_imu/odometry/filtered",
        "color": "tab:orange",
        "linestyle": "-.",
        "zorder": 3,
    },
    {
        "name": "Odom + IMU + GPS",
        "bag": "odom_imu_gps/result.bag",
        "topic": "/ekf_odom_imu_gps/odometry/filtered",
        "color": "tab:green",
        "linestyle": "-",
        "zorder": 2,
    },
]

GT_TOPIC = "/gazebo_ground_truth/odom"


def read_odometry(bag_path, topic):
    """Lê mensagens de odometria de uma bag e retorna DataFrame com t, x, y, yaw."""
    records = []
    with rosbag.Bag(bag_path) as bag:
        for _, msg, t in bag.read_messages(topics=[topic]):
            yaw = quaternion_to_yaw(msg.pose.pose.orientation)
            records.append({
                "t": msg.header.stamp.to_sec(),
                "x": msg.pose.pose.position.x,
                "y": msg.pose.pose.position.y,
                "yaw": yaw,
            })
    return pd.DataFrame(records)


def quaternion_to_yaw(q):
    siny = 2.0 * (q.w * q.z + q.x * q.y)
    cosy = 1.0 - 2.0 * (q.y * q.y + q.z * q.z)
    return math.atan2(siny, cosy)


def sync_dataframes(df_ekf, df_gt):
    """Alinha EKF e ground truth pelo timestamp mais próximo."""
    df_ekf = df_ekf.sort_values("t").reset_index(drop=True)
    df_gt = df_gt.sort_values("t").reset_index(drop=True)
    merged = pd.merge_asof(df_ekf, df_gt, on="t", suffixes=("_ekf", "_gt"), direction="nearest")
    return merged


def compute_metrics(merged):
    pos_error = np.sqrt((merged.x_ekf - merged.x_gt)**2 + (merged.y_ekf - merged.y_gt)**2)
    rmse = np.sqrt((pos_error**2).mean())
    final_error = pos_error.iloc[-1]

    yaw_diff = merged.yaw_ekf - merged.yaw_gt
    yaw_diff = np.arctan2(np.sin(yaw_diff), np.cos(yaw_diff))  # normaliza [-pi, pi]
    yaw_rmse = np.sqrt((yaw_diff**2).mean())

    return pos_error, rmse, final_error, yaw_rmse


def main():
    out_dir = os.path.join(RESULTS_DIR)
    os.makedirs(out_dir, exist_ok=True)

    all_data = []
    gt_df = None

    for cfg in CONFIGS:
        bag_path = os.path.join(RESULTS_DIR, cfg["bag"])
        if not os.path.exists(bag_path):
            print(f"[AVISO] Bag não encontrada: {bag_path}")
            continue

        print(f"Lendo {cfg['name']}...")
        df_ekf = read_odometry(bag_path, cfg["topic"])
        df_gt_raw = read_odometry(bag_path, GT_TOPIC)

        if gt_df is None:
            gt_df = df_gt_raw

        merged = sync_dataframes(df_ekf, df_gt_raw)
        pos_error, rmse, final_error, yaw_rmse = compute_metrics(merged)

        all_data.append({
            "cfg": cfg,
            "df_ekf": df_ekf,
            "merged": merged,
            "pos_error": pos_error,
            "rmse": rmse,
            "final_error": final_error,
            "yaw_rmse": yaw_rmse,
        })

        print(f"  RMSE posição:    {rmse:.4f} m")
        print(f"  Erro final:      {final_error:.4f} m")
        print(f"  RMSE orientação: {math.degrees(yaw_rmse):.2f} °")

    if not all_data:
        print("Nenhuma bag encontrada. Rode as 3 configs primeiro.")
        return

    # Plot 1: Trajetórias 
    fig, ax = plt.subplots(figsize=(9, 8))
    for d in all_data:
        df = d["df_ekf"]
        ax.plot(df.x.to_numpy(), df.y.to_numpy(),
                color=d["cfg"]["color"], linestyle=d["cfg"]["linestyle"],
                linewidth=1.8, alpha=0.85, label=d["cfg"]["name"],
                zorder=d["cfg"]["zorder"])

    if gt_df is not None:
        ax.plot(gt_df.x.to_numpy(), gt_df.y.to_numpy(),
                "k-", linewidth=2.5, label="Ground Truth", zorder=5)
        ax.plot(gt_df.x.iloc[0], gt_df.y.iloc[0], "ko", markersize=8, zorder=6)

    ax.set_xlabel("x (m)")
    ax.set_ylabel("y (m)")
    ax.set_title("Comparação de Trajetórias — EKF")
    ax.legend()
    ax.set_aspect("equal")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    path = os.path.join(out_dir, "trajectories.png")
    fig.savefig(path, dpi=150)
    print(f"\nSalvo: {path}")
    plt.close(fig)

    # Plot 2: Erro de posição ao longo do tempo 
    fig, ax = plt.subplots(figsize=(10, 4))
    for d in all_data:
        t = (d["merged"].t - d["merged"].t.iloc[0]).to_numpy()
        ax.plot(t, d["pos_error"].to_numpy(),
                color=d["cfg"]["color"], linestyle=d["cfg"]["linestyle"],
                linewidth=1.8, alpha=0.9, label=d["cfg"]["name"],
                zorder=d["cfg"]["zorder"])

    ax.set_xlabel("Tempo (s)")
    ax.set_ylabel("Erro de posição (m)")
    ax.set_title("Erro de Posição ao Longo do Tempo")
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    path = os.path.join(out_dir, "position_error.png")
    fig.savefig(path, dpi=150)
    print(f"Salvo: {path}")
    plt.close(fig)

    # Plot 3: RMSE comparativo (barras) 
    fig, ax = plt.subplots(figsize=(6, 4))
    names = [d["cfg"]["name"] for d in all_data]
    rmses = [d["rmse"] for d in all_data]
    colors = [d["cfg"]["color"] for d in all_data]
    bars = ax.bar(names, rmses, color=colors, edgecolor="black", width=0.5)

    for bar, val in zip(bars, rmses):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.005,
                f"{val:.3f} m", ha="center", va="bottom", fontsize=10)

    ax.set_ylabel("RMSE de posição (m)")
    ax.set_title("RMSE por Configuração EKF")
    ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    path = os.path.join(out_dir, "rmse_comparison.png")
    fig.savefig(path, dpi=150)
    print(f"Salvo: {path}")
    plt.close(fig)

    header = f"{'Config':<20} {'RMSE (m)':<12} {'Erro final (m)':<16} {'RMSE yaw (°)'}"
    lines = ["=== Métricas EKF (filtered x ground truth) ===", header, "-" * 65]
    for d in all_data:
        lines.append(
            f"{d['cfg']['name']:<20} {d['rmse']:<12.4f} {d['final_error']:<16.4f} "
            f"{math.degrees(d['yaw_rmse']):.2f}"
        )

    print("\n" + "\n".join(lines))

    metrics_path = os.path.join(out_dir, "metrics.txt")
    with open(metrics_path, "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"\nSalvo: {metrics_path}")


if __name__ == "__main__":
    main()
