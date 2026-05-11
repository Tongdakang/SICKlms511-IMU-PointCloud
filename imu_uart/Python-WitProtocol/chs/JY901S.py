# coding:UTF-8
"""
    测试文件
    Test file
"""
import time
import datetime
import platform
import struct
import math
import json
import lib.device_model as deviceModel
from lib.data_processor.roles.jy901s_dataProcessor import JY901SDataProcessor
from lib.protocol_resolver.roles.wit_protocol_resolver import WitProtocolResolver

welcome = """
欢迎使用维特智能示例程序    Welcome to the Wit-Motoin sample program
"""
_writeF = None                    #写文件  Write file
_IsWriteF = False                 #写文件标识    Write file identification
_prev_ts = None                   # 上一帧时间戳（秒）
_roll = 0.0                       # 互补滤波后的横滚角（rad）
_pitch = 0.0                      # 互补滤波后的俯仰角（rad）
_yaw = 0.0                        # 航向角（rad，六轴下由陀螺积分）
_vel_x = 0.0                      # 世界坐标X速度（m/s）
_vel_y = 0.0                      # 世界坐标Y速度（m/s）
_pos_x = 0.0                      # 世界坐标X位移（m）
_pos_y = 0.0                      # 世界坐标Y位移（m）
_cf_alpha = 0.98                  # 互补滤波系数：越大越信任陀螺
_acc_deadband = 0.15              # 【修改】适当调大线性加速度死区（m/s^2），抵抗重力泄漏
_vel_damping = 0.9               # 【新增】速度衰减系数：无加速度时速度快速衰减，防止无限滑行

# 静止零偏（单位:g），可按你的实测值手动修改
_acc_bias_x_g = 0.0
_acc_bias_y_g = 0.0
_enable_auto_bias_calib = True    # 启动时自动标定零偏
_bias_calib_duration_sec = 4      # 自动标定时长（秒）
_bias_calib_start_wall = None     # 自动标定开始时刻（系统时间）
_bias_sum_x = 0.0
_bias_sum_y = 0.0
_bias_count = 0
_bias_auto_done = False

# #region agent log
def _agent_log(run_id, hypothesis_id, location, message, data):
    try:
        payload = {
            "sessionId": "c379a7",
            "runId": run_id,
            "hypothesisId": hypothesis_id,
            "location": location,
            "message": message,
            "data": data,
            "timestamp": int(time.time() * 1000)
        }
        with open("debug-c379a7.log", "a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
    except Exception:
        pass
# #endregion

def parse_chiptime_to_ts(chiptime):
    """
    将芯片时间字符串转换为Unix时间戳（秒）
    """
    if not chiptime:
        return None
    try:
        date_part, time_part = chiptime.split(" ")
        hour, minute, sec_ms = time_part.split(":")
        if "." in sec_ms:
            second_str, milli_str = sec_ms.split(".")
        else:
            second_str, milli_str = sec_ms, "0"
        hour_i = int(hour)
        minute_i = int(minute)
        second_i = int(second_str)
        milli_i = int(milli_str)
        time_only_ts = hour_i * 3600 + minute_i * 60 + second_i + milli_i / 1000.0

        year, month, day = [int(x) for x in date_part.split("-")]
        if month <= 0 or day <= 0:
            return time_only_ts

        dt = datetime.datetime(
            year=year,
            month=month,
            day=day,
            hour=hour_i,
            minute=minute_i,
            second=second_i,
            microsecond=milli_i * 1000
        )
        return dt.timestamp()
    except Exception:
        return None

def readConfig(device):
    tVals = device.readReg(0x02,3)
    if (len(tVals)>0):
        print("返回结果：" + str(tVals))
    else:
        print("无返回")
    tVals = device.readReg(0x23,2)
    if (len(tVals)>0):
        print("返回结果：" + str(tVals))
    else:
        print("无返回")

def setConfig(device):
    device.unlock()
    time.sleep(0.1)
    device.writeReg(0x03, 6)
    time.sleep(0.1)
    device.writeReg(0x23, 0)
    time.sleep(0.1)
    device.writeReg(0x24, 0)
    time.sleep(0.1)
    device.save()

def AccelerationCalibration(device):
    device.AccelerationCalibration()
    print("加计校准结束")

def FiledCalibration(device):
    device.BeginFiledCalibration()
    if input("请分别绕XYZ轴慢速转动一圈，三轴转圈完成后，结束校准（Y/N)？").lower()=="y":
        device.EndFiledCalibration()
        print("结束磁场校准")

def onUpdate(deviceModel):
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

    # 启动后前3秒自动静止标定零偏（建议此时保持IMU绝对静止）
    if _enable_auto_bias_calib and (not _bias_auto_done):
        if _bias_calib_start_wall is None:
            _bias_calib_start_wall = time.time()
            print("开始自动零偏标定，请保持静止约" + str(_bias_calib_duration_sec) + "秒...")
        _bias_sum_x += acc_x_g
        _bias_sum_y += acc_y_g
        _bias_count += 1
        elapsed = time.time() - _bias_calib_start_wall
        if elapsed >= _bias_calib_duration_sec and _bias_count > 0:
            _acc_bias_x_g = _bias_sum_x / _bias_count
            _acc_bias_y_g = _bias_sum_y / _bias_count
            _bias_auto_done = True
            print(
                "自动零偏标定完成: biasX(g)=" + str(round(_acc_bias_x_g, 6)) +
                ", biasY(g)=" + str(round(_acc_bias_y_g, 6)) +
                ", 样本数=" + str(_bias_count)
            )
        return

    cur_ts = parse_chiptime_to_ts(chiptime)
    if cur_ts is None:
        return

    if _prev_ts is not None:
        dt = cur_ts - _prev_ts
        if 0 < dt < 1:
            # 去除零偏并转换到 m/s^2
            ax = (acc_x_g - _acc_bias_x_g) * 9.80665
            ay = (acc_y_g - _acc_bias_y_g) * 9.80665
            az = acc_z_g * 9.80665

            gx = math.radians(gyro_x)
            gy = math.radians(gyro_y)
            gz = math.radians(gyro_z)

            # 互补滤波计算姿态
            roll_acc = math.atan2(ay, az)
            pitch_acc = math.atan2(-ax, math.sqrt(ay * ay + az * az))

            roll_gyro = _roll + gx * dt
            pitch_gyro = _pitch + gy * dt
            _yaw += gz * dt

            _roll = _cf_alpha * roll_gyro + (1.0 - _cf_alpha) * roll_acc
            _pitch = _cf_alpha * pitch_gyro + (1.0 - _cf_alpha) * pitch_acc

            sr = math.sin(_roll)
            cr = math.cos(_roll)
            sp = math.sin(_pitch)
            cp = math.cos(_pitch)
            sy = math.sin(_yaw)
            cy = math.cos(_yaw)

            # 机体系加速度 -> 世界系加速度
            ax_w = cy * cp * ax + (cy * sp * sr - sy * cr) * ay + (cy * sp * cr + sy * sr) * az
            ay_w = sy * cp * ax + (sy * sp * sr + cy * cr) * ay + (sy * sp * cr - cy * sr) * az

            # 【核心修改区：零速更新与衰减】
            # X 轴处理
            if abs(ax_w) < _acc_deadband:
                ax_w = 0.0
                _vel_x *= _vel_damping  # 无明显加速度时，强制速度衰减
                if abs(_vel_x) < 0.01:  # 速度极小时，彻底清零防漂移
                    _vel_x = 0.0
            
            # Y 轴处理
            if abs(ay_w) < _acc_deadband:
                ay_w = 0.0
                _vel_y *= _vel_damping  # 无明显加速度时，强制速度衰减
                if abs(_vel_y) < 0.01:  # 速度极小时，彻底清零防漂移
                    _vel_y = 0.0

            # 速度与位移积分
            _vel_x += ax_w * dt
            _vel_y += ay_w * dt
            _pos_x += _vel_x * dt
            _pos_y += _vel_y * dt

    _prev_ts = cur_ts

    roll_deg = math.degrees(_roll)
    pitch_deg = math.degrees(_pitch)
    yaw_deg = math.degrees(_yaw)
    acc_corr_x_g = acc_x_g - _acc_bias_x_g
    acc_corr_y_g = acc_y_g - _acc_bias_y_g
    acc_corr_z_g = acc_z_g
    
    print(
        "加速度(g):" + str(acc_x_g) + "," + str(acc_y_g) + "," + str(acc_z_g),
        "校正后世界加(m/s2):" + str(round(ax_w if 'ax_w' in locals() else 0, 3)) + "," + str(round(ay_w if 'ay_w' in locals() else 0, 3)),
        "当前速度(m/s):" + str(round(_vel_x, 3)) + "," + str(round(_vel_y, 3)),
        "位移XY(m):" + str(round(_pos_x, 4)) + "," + str(round(_pos_y, 4))
    )
    
    if (_IsWriteF):    
        Tempstr = " " + str(deviceModel.getDeviceData("Chiptime"))
        Tempstr += "\t"+str(deviceModel.getDeviceData("accX")) + "\t"+str(deviceModel.getDeviceData("accY"))+"\t"+ str(deviceModel.getDeviceData("accZ"))
        Tempstr += "\t" + str(deviceModel.getDeviceData("gyroX")) +"\t"+ str(deviceModel.getDeviceData("gyroY")) +"\t"+ str(deviceModel.getDeviceData("gyroZ"))
        Tempstr += "\t" + str(deviceModel.getDeviceData("angleX")) +"\t" + str(deviceModel.getDeviceData("angleY")) +"\t"+ str(deviceModel.getDeviceData("angleZ"))
        Tempstr += "\t" + str(deviceModel.getDeviceData("temperature"))
        Tempstr += "\t" + str(deviceModel.getDeviceData("magX")) +"\t" + str(deviceModel.getDeviceData("magY")) +"\t"+ str(deviceModel.getDeviceData("magZ"))
        Tempstr += "\t" + str(deviceModel.getDeviceData("lon")) + "\t" + str(deviceModel.getDeviceData("lat"))
        Tempstr += "\t" + str(deviceModel.getDeviceData("Yaw")) + "\t" + str(deviceModel.getDeviceData("Speed"))
        Tempstr += "\t" + str(deviceModel.getDeviceData("q1")) + "\t" + str(deviceModel.getDeviceData("q2"))
        Tempstr += "\t" + str(deviceModel.getDeviceData("q3")) + "\t" + str(deviceModel.getDeviceData("q4"))
        Tempstr += "\t" + str(round(roll_deg, 3)) + "\t" + str(round(pitch_deg, 3)) + "\t" + str(round(yaw_deg, 3))
        Tempstr += "\t" + str(round(_pos_x, 4)) + "\t" + str(round(_pos_y, 4))
        Tempstr += "\r\n"
        _writeF.write(Tempstr)

def startRecord():
    global _writeF
    global _IsWriteF
    _writeF = open(str(datetime.datetime.now().strftime('%Y%m%d%H%M%S')) + ".txt", "w")
    _IsWriteF = True
    
    Tempstr = "Chiptime"
    Tempstr +=  "\tax(g)\tay(g)\taz(g)"
    Tempstr += "\twx(deg/s)\twy(deg/s)\twz(deg/s)"
    Tempstr += "\tAngleX(deg)\tAngleY(deg)\tAngleZ(deg)"
    Tempstr += "\tT(°)"
    Tempstr += "\tmagx\tmagy\tmagz"
    Tempstr += "\tlon\tlat"
    Tempstr += "\tYaw\tSpeed"
    Tempstr += "\tq1\tq2\tq3\tq4"
    Tempstr += "\tcfRoll(deg)\tcfPitch(deg)\tcfYaw(deg)"
    Tempstr += "\tposX(m)\tposY(m)"
    Tempstr += "\r\n"
    
    _writeF.write(Tempstr)
    print("开始记录数据")

def endRecord():
    global _writeF
    global _IsWriteF
    _IsWriteF = False
    _writeF.close()
    print("结束记录数据")

if __name__ == '__main__':
    print(welcome)
    device = deviceModel.DeviceModel(
        "我的JY901",
        WitProtocolResolver(),
        JY901SDataProcessor(),
        "51_0"
    )
    print('a')
    if (platform.system().lower() == 'linux'):
        device.serialConfig.portName = "/dev/ttyUSB0"
    else:
        device.serialConfig.portName = "COM6"
    device.serialConfig.baud = 9600
    device.openDevice()
    
    # #region agent log
    _agent_log(
        "pre-fix",
        "H31",
        "chs/JY901S.py:322",
        "after openDevice in main",
        {"serialPortIsNone": device.serialPort is None, "isOpen": device.isOpen}
    )
    # #endregion
    
    readConfig(device)
    device.dataProcessor.onVarChanged.append(onUpdate)

    startRecord()
    print('按下回车停止记录数据')
    input()
    device.closeDevice()
    endRecord()