# SICKlms511-IMU-PointCloud

这是一个基于 SICK LMS511 激光雷达与 IMU 数据的点云可视化项目。

- 使用 Python、Qt 和 VTK 实时显示点云与姿态数据
- 支持通过 `mainWindow.py` 或 `runlidar.bat` 启动应用
- `imu_uart/` 包含 IMU 串口协议解析与数据处理工具
- 样例点云文件：`1.ply`

运行前请安装 `PyQt5`、`vtk` 等依赖。
