cmake_minimum_required(VERSION 3.0.2)
project(ekf_localization_comparison)

find_package(catkin REQUIRED COMPONENTS
  rospy
  nav_msgs
  sensor_msgs
  geometry_msgs
  tf2_ros
  robot_localization
)

catkin_package()

catkin_install_python(PROGRAMS
  scripts/add_gps_to_bag.py
  scripts/plot_results.py
  DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION}
)

install(DIRECTORY launch config
  DESTINATION ${CATKIN_PACKAGE_SHARE_DESTINATION}
)
