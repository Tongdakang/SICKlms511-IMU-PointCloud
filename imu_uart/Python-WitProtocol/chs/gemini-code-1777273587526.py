# coding:UTF-8
"""
    JY901S 实时可视化测试文件
    包含：ZUPT(零速更新)、速度衰减、队列通信、Matplotlib实时绘图
"""
import time
import datetime
import platform
import math
import json
import queue
import collections
import threading

import lib.device_model as deviceModel
from lib.data_processor.roles.jy901s_dataProcessor import JY901SDataProcessor
from lib.protocol_resolver.roles.wit_protocol_resolver import WitProtocolResolver

# 导入绘图库
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib.font_manager import FontProperties

# 解决 Matplotlib 中文显示问题 (针对不同系统)
plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS'] # Windows 用 SimHei, Mac 用 Arial Unicode MS
plt.rcParams['axes.unicode_minus'] = False # 正常显示负号

# ================= 算法全局变量 =================
_prev_ts = None                   
_roll = 0.0                       
_pitch = 0.0                      
_yaw = 0.0                        
_vel_x = 0.0                      
_vel_y = 0.0                      
_pos_x = 0.0                      
_pos_y = 0.0                      
_cf_alpha = 0.98                  
_acc_deadband = 0.15              # 加速度死区
_vel_damping = 0.95               # 速度衰减系数

_acc_bias_x_g = 0.0
_acc_bias_y_g = 0.0
_enable_auto_bias_calib = True    
_bias_calib_duration_sec = 4    
_bias_calib_start_wall = None     
_bias_sum_x = 0.0
_bias_sum_y = 0.0
_bias_count = 0
_bias_auto_done = False

# ================= 绘图全局变量 =================
# 使用线程安全的队列将数据从 onUpdate 传递给画图线程
data_queue = queue.Queue()

# 使用 deque 设置滑动窗口大小（例如只显示最近的 150 个数据点）
WINDOW_SIZE = 150
t_data = collections.deque(maxlen=WINDOW_SIZE)
acc_data = collections.deque(maxlen=WINDOW_SIZE)
vel_data = collections.deque(maxlen=WINDOW_SIZE)
pos_data = collections.deque(maxlen=WINDOW_SIZE)
start_time_plt = time.time() # 记录绘图启动时间

def parse_chiptime_to_ts(chiptime):
    if not chiptime: return None
    try:
        date_part, time_part = chiptime.split(" ")
        hour, minute, sec_ms = time_part.split(":")
        sec_ms = sec_ms.split(".")
        second_str = sec_ms[0]
        milli_str = sec_ms[1] if len(sec_ms) > 1 else "0"
        time_only_ts = int(hour) * 3600 + int(minute) * 60 + int(second_str) + int(milli_str) / 1000.0
        return time_only_ts
    except Exception:
        return None

def onUpdate(deviceModel):
    """
    串口数据更新回调 (运行在 Wit-Motion SDK 的独立线程中)
    """
    global _prev_ts, _roll, _pitch, _yaw, _vel_x, _vel_y, _pos_x, _pos_y
    global _acc_bias_x_g, _acc_bias_y_g
    global _bias_calib_start_wall, _bias_sum_x, _bias_sum_y, _bias_count, _bias_auto_done
    
    chiptime = deviceModel.getDeviceData("Chiptime")
    acc_x_g = deviceModel.getDeviceData("accX")
    acc_y_g = deviceModel.getDeviceData("accY")
    acc_z_g = deviceModel.getDeviceData("accZ")
    gyro_x = deviceModel.getDeviceData("gyroX")
    gyro_y = deviceModel.getDeviceData("gyroY")
    gyro_z = deviceModel.getDeviceData("gyroZ")

    if None in (chiptime, acc_x_g, acc_y_g, acc_z_g, gyro_x, gyro_y, gyro_z):
        return

    # 1. 自动零偏标定
    if _enable_auto_bias_calib and (not _bias_auto_done):
        if _bias_calib_start_wall is None:
            _bias_calib_start_wall = time.time()
            print(f"开始自动零偏标定，请保持静止约 {_bias_calib_duration_sec} 秒...")
        _bias_sum_x += acc_x_g
        _bias_sum_y += acc_y_g
        _bias_count += 1
        elapsed = time.time() - _bias_calib_start_wall
        if elapsed >= _bias_calib_duration_sec and _bias_count > 0:
            _acc_bias_x_g = _bias_sum_x / _bias_count
            _acc_bias_y_g = _bias_sum_y / _bias_count
            _bias_auto_done = True
            print(f"标定完成: biasX={_acc_bias_x_g:.4f}g, biasY={_acc_bias_y_g:.4f}g")
        return

    cur_ts = parse_chiptime_to_ts(chiptime)
    if cur_ts is None: return

    ax_w_log = 0.0

    if _prev_ts is not None:
        dt = cur_ts - _prev_ts
        if 0 < dt < 1:
            # 物理量转换
            ax = (acc_x_g - _acc_bias_x_g) * 9.80665
            ay = (acc_y_g - _acc_bias_y_g) * 9.80665
            az = acc_z_g * 9.80665
            gx, gy, gz = math.radians(gyro_x), math.radians(gyro_y), math.radians(gyro_z)

            # 互补滤波算姿态
            roll_acc = math.atan2(ay, az)
            pitch_acc = math.atan2(-ax, math.sqrt(ay * ay + az * az))
            _roll = _cf_alpha * (_roll + gx * dt) + (1.0 - _cf_alpha) * roll_acc
            _pitch = _cf_alpha * (_pitch + gy * dt) + (1.0 - _cf_alpha) * pitch_acc
            _yaw += gz * dt

            sr, cr = math.sin(_roll), math.cos(_roll)
            sp, cp = math.sin(_pitch), math.cos(_pitch)
            sy, cy = math.sin(_yaw), math.cos(_yaw)

            # 机体系 -> 世界系
            ax_w = cy * cp * ax + (cy * sp * sr - sy * cr) * ay + (cy * sp * cr + sy * sr) * az
            ay_w = sy * cp * ax + (sy * sp * sr + cy * cr) * ay + (sy * sp * cr - cy * sr) * az

            # X轴 ZUPT 与 积分
            if abs(ax_w) < _acc_deadband:
                ax_w = 0.0
                _vel_x *= _vel_damping
                if abs(_vel_x) < 0.01: _vel_x = 0.0
            
            # Y轴 ZUPT 与 积分
            if abs(ay_w) < _acc_deadband:
                ay_w = 0.0
                _vel_y *= _vel_damping
                if abs(_vel_y) < 0.01: _vel_y = 0.0

            _vel_x += ax_w * dt
            _vel_y += ay_w * dt
            _pos_x += _vel_x * dt
            _pos_y += _vel_y * dt
            
            ax_w_log = ax_w

    _prev_ts = cur_ts

    # ========= 将计算好的 X 轴数据压入队列，供主线程绘图 =========
    # 存入格式：(时间, 世界系X加速度, X速度, X位移)
    if _bias_auto_done: 
        current_time_offset = time.time() - start_time_plt
        try:
            # 使用非阻塞 put 防止卡死回调
            data_queue.put_nowait((current_time_offset, ax_w_log, _vel_x, _pos_x))
        except queue.Full:
            pass

def start_sensor():
    """初始化并启动传感器"""
    device = deviceModel.DeviceModel("我的JY901", WitProtocolResolver(), JY901SDataProcessor(), "51_0")
    if platform.system().lower() == 'linux':
        device.serialConfig.portName = "/dev/ttyUSB0"
    else:
        device.serialConfig.portName = "COM6"
    device.serialConfig.baud = 9600
    device.openDevice()
    device.dataProcessor.onVarChanged.append(onUpdate)
    return device

# ================= 动态绘图逻辑 =================
def update_plot(frame, line_acc, line_vel, line_pos, ax1, ax2, ax3):
    """Matplotlib 动画帧更新函数"""
    # 尽可能将队列里的所有最新数据取出来
    while not data_queue.empty():
        try:
            t, a, v, p = data_queue.get_nowait()
            t_data.append(t)
            acc_data.append(a)
            vel_data.append(v)
            pos_data.append(p)
        except queue.Empty:
            break

    # 如果有数据，更新线条
    if len(t_data) > 1:
        line_acc.set_data(t_data, acc_data)
        line_vel.set_data(t_data, vel_data)
        line_pos.set_data(t_data, pos_data)

        # 动态调整X轴范围以实现“时间卷轴”效果
        xlim_min, xlim_max = max(0, t_data[-1] - 5), max(5, t_data[-1])
        ax1.set_xlim(xlim_min, xlim_max)
        ax2.set_xlim(xlim_min, xlim_max)
        ax3.set_xlim(xlim_min, xlim_max)

        # 动态调整Y轴范围
        ax1.set_ylim(min(acc_data) - 0.5, max(acc_data) + 0.5)
        ax2.set_ylim(min(vel_data) - 0.2, max(vel_data) + 0.2)
        ax3.set_ylim(min(pos_data) - 0.2, max(pos_data) + 0.2)

    return line_acc, line_vel, line_pos

if __name__ == '__main__':
    print("正在启动传感器，请勿晃动以完成自动标定...")
    device = start_sensor()

    # 初始化绘图窗口
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(10, 8), sharex=True)
    fig.canvas.manager.set_window_title('JY901S 实时状态监控 (X轴)')
    fig.suptitle('JY901S X轴 物理量实时追踪', fontsize=16)

    # 绘制初始空线条
    line_acc, = ax1.plot([], [], 'r-', lw=2, label='加速度 (m/s²)')
    line_vel, = ax2.plot([], [], 'b-', lw=2, label='速度 (m/s)')
    line_pos, = ax3.plot([], [], 'g-', lw=2, label='位移 (m)')

    # 设置网格和图例
    for ax in [ax1, ax2, ax3]:
        ax.grid(True, linestyle='--', alpha=0.6)
        ax.legend(loc='upper left')

    ax3.set_xlabel('时间 (s)', fontsize=12)

    # 设置动画：间隔 50 毫秒刷新一次屏幕
    ani = animation.FuncAnimation(
        fig, update_plot, 
        fargs=(line_acc, line_vel, line_pos, ax1, ax2, ax3),
        interval=50, blit=False, cache_frame_data=False
    )

    # 显示窗口 (这行代码会阻塞主线程，直到关闭画图窗口)
    plt.tight_layout()
    plt.show()

    # 窗口关闭后，停止设备
    print("绘图窗口已关闭，断开传感器...")
    device.closeDevice()