#!/usr/bin/env python3
"""
Lê experiment.bag, converte /navsat/fix -> /gps/odom e escreve experiment_with_gps.bag.
Uso: python3 add_gps_to_bag.py
"""
import os
import math
import rosbag
from nav_msgs.msg import Odometry

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "../results")
INPUT_BAG  = os.path.join(RESULTS_DIR, "experiment.bag")
OUTPUT_BAG = os.path.join(RESULTS_DIR, "experiment_with_gps.bag")

EARTH_RADIUS = 6371000.0
GPS_VARIANCE = 0.5          # m² — incerteza fixa de posição do GPS (x, y)
datum_lat = None
datum_lon = None


def latlon_to_xy(lat, lon):
    dlat = math.radians(lat - datum_lat)
    dlon = math.radians(lon - datum_lon)
    x = dlon * EARTH_RADIUS * math.cos(math.radians(datum_lat))
    y = dlat * EARTH_RADIUS
    return x, y


def main():
    global datum_lat, datum_lon

    print(f"Lendo: {INPUT_BAG}")
    with rosbag.Bag(INPUT_BAG, "r") as inbag, rosbag.Bag(OUTPUT_BAG, "w") as outbag:

        for topic, msg, t in inbag.read_messages():
            outbag.write(topic, msg, t)

            if topic == "/navsat/fix":
                if math.isnan(msg.latitude) or msg.status.status < 0:
                    continue

                if datum_lat is None:
                    datum_lat = msg.latitude
                    datum_lon = msg.longitude
                    print(f"Datum: lat={datum_lat:.8f} lon={datum_lon:.8f}")
                    continue

                x, y = latlon_to_xy(msg.latitude, msg.longitude)

                odom = Odometry()
                odom.header.stamp = msg.header.stamp
                odom.header.frame_id = "odom"
                odom.child_frame_id = "base_link"
                odom.pose.pose.position.x = x
                odom.pose.pose.position.y = y
                odom.pose.pose.orientation.w = 1.0

                cov = [0.0] * 36
                cov[0] = cov[7] = GPS_VARIANCE                 # x, y
                cov[14] = cov[21] = cov[28] = cov[35] = 1e6    # z, roll, pitch, yaw ignorar
                odom.pose.covariance = cov
                odom.twist.covariance = [1e6] * 36

                outbag.write("/gps/odom", odom, t)

    print(f"Salvo: {OUTPUT_BAG}")


if __name__ == "__main__":
    main()
