# SICK LMS511 激光雷达 + IMU 点云可视化系统

基于 **SICK LMS511** 激光雷达与 **Wit-Motion（维特智能）** IMU 的实时点云采集与 3D 可视化系统。使用 Python + PyQt5 + VTK 构建桌面 GUI 应用，支持单线扫描、旋转扫描、IMU 姿态融合、点云保存/加载、距离测量和面积测量等功能。

---

## 主要功能

### 激光雷达控制
- **TCP 连接管理**：通过 SOPAS ASCII 协议与 LMS511 建立 TCP 通信（默认 IP: `192.168.1.102:2111`）
- **参数配置**：支持动态修改扫描频率、角度分辨率、扫描角度范围
- **单次扫描**：手动触发 `sRN LMDscandata` 获取一帧数据
- **连续扫描**：后台线程持续轮询，实时更新点云显示
- **旋转扫描**：结合 IMU 位姿，将多帧 2D 扫描拼接为 3D 点云

### 3D 可视化
- 基于 **VTK** 的高性能点云渲染，支持 Z 轴高度伪彩色映射（蓝→红）
- 世界坐标系与方位指示器（Orientation Widget）
- **WASD 键盘漫游**：W/S 前进/后退，A/D 左右平移，Space/C 上下移动
- **距离测量**：点击两个点测量三维距离（支持 Z 轴锁定模式）
- **面积测量**：框选视锥区域，统计区域内点云数量并估算覆盖面积
- **断面模式**：自动将相机对齐到 XZ 平面，滚轮沿 Y 轴移动，观察内部结构

### 位姿估计（CartPoseProvider）
- **仿真模式**：三种内置轨迹（直线、转弯、S 形），用于脱机调试
- **IMU 模式**：通过串口读取 Wit-Motion 传感器（JY901S / WT901C485）
  - 11 字节 Wit 协议帧解析（加速度、角速度、角度、时间戳）
  - 互补滤波器（α=0.98）融合加速度计与陀螺仪数据
  - 自动零偏标定（静止 4 秒检测）
  - 加速度死区滤波与双重积分 → 速度 / 位置估计
- **串口直读模式**：直接从串口读取位姿文本行

### 点云 I/O
- **保存**：导出为 `.ply` 或 `.stl` 格式
- **加载**：导入 `.ply` / `.stl` 文件回放查看

### IMU 传感器工具包（`imu_uart/`）
- 完整 Wit 协议解析库（UART 11 字节帧 & Modbus-RTU 485 协议）
- 设备模型层：串口管理、数据回调分发
- 支持型号：**JY901S**（UART）、**WT901C485**（RS485）
- 附带 matplotlib 实时绘图示例

---

## 系统架构

```
┌──────────────────────────────────────────────────────────────┐
│                    MainWindow (PyQt5)                        │
│  ┌───────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │ Controller │  │ Visualization│  │  InformationWindow   │  │
│  │   Tab      │  │    Tab       │  │  (调试日志窗口)       │  │
│  └─────┬─────┘  └──────┬───────┘  └──────────────────────┘  │
│        │               │                                     │
├────────┼───────────────┼─────────────────────────────────────┤
│        │               │                                     │
│   ┌────▼────┐    ┌─────▼────────┐                            │
│   │ MySock  │    │  VtkWindow   │                            │
│   │ (TCP)   │    │ (VTK渲染器)   │                            │
│   └────┬────┘    └──────┬───────┘                            │
│        │                │                                    │
│   ┌────▼────┐     ┌─────▼────────┐                           │
│   │Telegram │     │VtkPointCloud │                           │
│   │Process  │     │(点云数据管理)  │                           │
│   └─────────┘     └──────────────┘                           │
│                                                              │
│   ┌──────────────────┐                                       │
│   │ CartPoseProvider │  ← 串口 / 仿真                        │
│   │ (位姿估计线程)    │                                       │
│   └──────────────────┘                                       │
└──────────────────────────────────────────────────────────────┘
```

### 数据流

1. **LMS511 激光雷达** → TCP（SOPAS ASCII 协议）→ `MySock` 读取原始报文
2. **TelegramProcess** 解析报文 → N×3 点云数组（X, Y, Z 米）
3. **CartPoseProvider** 线程实时估计小车位姿（仿真或 IMU 推算）
4. **旋转扫描模式**：每帧 2D 扫描结合当前位姿 → 变换到世界坐标系 → 拼接为 3D 点云
5. **VtkPointCloud** 管理点云数据，Z 轴高度伪彩色映射
6. **VtkWindow** 渲染点云，支持交互测量与键盘漫游

---

## 目录结构

```
├── .gitignore
├── README.md
├── runlidar.bat                    # 启动脚本 (conda py36)
│
├── LMS511_3D_Visualization-main/  # 核心源码目录
│   ├── mainWindow.py               # 主窗口 (应用入口)
│   ├── mySock.py                   # LMS511 TCP 通信与状态机
│   ├── TelegramProcess.py          # 激光雷达报文解析
│   ├── VtkPointCloud.py            # VTK 点云数据结构与颜色映射
│   ├── VtkWindow.py                # VTK/Qt 3D 可视化窗口
│   ├── cart_pose_provider.py       # 小车位姿估计 (IMU/仿真)
│   ├── InformationWindow.py        # 调试日志浮窗
│   ├── test_imu_main.py            # IMU 独立测试
│   ├── test1.py / TelegramInterpretTest.py  # 单元测试
│   └── urat.py                     # 串口工具
│
├── imu_uart/                       # Wit-Motion IMU 传感器 SDK
│   ├── Python-WitProtocol/
│   │   └── chs/
│   │       ├── JY901S.py           # JY901S 测试 (UART)
│   │       ├── WT901C485.py        # WT901C485 测试 (RS485)
│   │       ├── gemini-code-*.py    # Matplotlib 实时绘图
│   │       └── lib/
│   │           ├── device_model.py                  # 串口设备模型
│   │           ├── protocol_resolver/                # 协议解析器
│   │           │   ├── roles/wit_protocol_resolver.py    # Wit UART 11字节帧
│   │           │   └── roles/protocol_485_resolver.py    # Modbus-RTU 485
│   │           └── data_processor/roles/jy901s_dataProcessor.py
│   └── README.md
│
├── *.txt                           # 激光雷达采集的原始样本数据
├── *.ply                           # 点云样本文件 (PLY 格式)
├── *.jpg / *.png / *.gif           # 截图与资源
└── debug-c379a7.log                # 调试日志
```

---

## 依赖安装

| 依赖 | 用途 | 安装命令 |
|------|------|----------|
| PyQt5 | GUI 框架 | `pip install PyQt5` |
| vtk | 3D 可视化 | `pip install vtk` |
| numpy | 数值计算 | `pip install numpy` |
| pyserial | 串口通信 (IMU) | `pip install pyserial` |
| matplotlib | 可选 - IMU 实时绘图 | `pip install matplotlib` |

建议使用 conda 虚拟环境（Python 3.6+）：

```bash
conda create -n py36 python=3.6
conda activate py36
pip install PyQt5 vtk numpy pyserial
```

---

## 使用说明

### 启动应用

```bash
# 方式一：直接运行
cd LMS511_3D_Visualization-main
python mainWindow.py

# 方式二：使用批处理脚本
runlidar.bat
```

### 基本操作

1. **连接激光雷达**：在 Controller 标签页输入 IP 和端口，点击 Connect
2. **单次扫描**：点击 Read Once 获取一帧数据
3. **连续扫描**：点击 Read Always 实时扫描
4. **旋转扫描**：设置采集时长和间隔，点击 Round Read 开始 3D 扫描
5. **点云保存/加载**：使用 Save / Load 按钮导出或导入 `.ply` 文件
6. **测量**：在 Visualization 标签页使用 Distance / Area 测量工具

### 键盘控制（3D 视窗）

| 按键 | 功能 |
|------|------|
| W / S | 前后移动 |
| A / D | 左右平移 |
| Space / C | 上下移动 |
| 鼠标左键拖拽 | 旋转视角 |
| 鼠标滚轮 | 缩放 |

---

## 核心模块说明

### `mySock.py` — LMS511 通信
基于有限状态机的 TCP 客户端，协议为 **SOPAS ASCII**。状态包括：`unconnect` → `running` → `setting` / `reading` / `round reading`。支持登录认证、频率/角度参数配置、IP 修改等。

### `TelegramProcess.py` — 报文解析
解析 LMS511 的 `sRA` 响应报文，提取缩放因子、起始角度、角度步长和距离数据，转换为笛卡尔坐标系下以米为单位的 N×3 点云数组。旋转扫描模式下结合位姿信息将 2D 扫描变换到 3D 世界坐标系。

### `VtkPointCloud.py` — 点云管理
封装 `vtkPolyData`，支持设置/添加/清空点云，提供基于 Z 轴高度的 HSV 伪彩色映射（蓝色→红色）。

### `cart_pose_provider.py` — 位姿估计
多线程位姿提供器。IMU 模式下实现完整的 Wit 协议帧解析（加速度 0x51、角速度 0x52、角度 0x53），互补滤波融合，自动归零校准，加速度双重积分得到位移估计。

### `imu_uart/` — IMU 传感器 SDK
官方 SDK 结构，支持 JY901S 和 WT901C485。采用策略模式设计：`IProtocolResolver` 抽象接口 → `WitProtocolResolver`（UART 11 字节）/ `Protocol485Resolver`（Modbus-RTU）实现，配合 `IDataProcessor` 数据回调分发。

---

## 远程仓库

- GitHub: [Tongdakang/SICKlms511-IMU-PointCloud](https://github.com/Tongdakang/SICKlms511-IMU-PointCloud.git)

---

## 许可证

本项目仅供学习和研究使用。
