import json
import math
import threading
import time

try:
    import serial
except Exception:
    serial = None


# ==================== IMU 融合参数 ====================
# 可通过构造函数或属性修改
DEFAULT_IMU_PORT = "COM6"
DEFAULT_IMU_BAUDRATE = 9600
DEFAULT_CF_ALPHA = 0.98          # 互补滤波系数：越大越信任陀螺
DEFAULT_ACC_DEADBAND = 0.08      # 线性加速度死区 (m/s^2)
DEFAULT_BIAS_CALIB_DURATION = 4  # 自动零偏标定时长 (秒)


class CartPoseProvider:
    """
    小车位姿提供器：
    - mode='sim'：内部仿真（直行/转弯）
    - mode='serial'：从串口读取位姿 (x,y,z,yaw 格式)
    - mode='imu'：从 IMU 串口读取数据并进行互补滤波融合
    """

    def __init__(
        self,
        mode="sim",
        serial_port="COM3",
        baudrate=115200,
        sim_mode="turn",
        sim_speed=1.0,
        sim_yaw_rate_deg=8.0,
        # IMU 相关参数
        imu_port=DEFAULT_IMU_PORT,
        imu_baudrate=DEFAULT_IMU_BAUDRATE,
        cf_alpha=DEFAULT_CF_ALPHA,
        acc_deadband=DEFAULT_ACC_DEADBAND,
        bias_calib_duration=DEFAULT_BIAS_CALIB_DURATION,
    ):
        self.mode = mode
        self.serial_port = serial_port
        self.baudrate = baudrate

        # IMU 串口配置
        self.imu_port = imu_port
        self.imu_baudrate = imu_baudrate

        # 互补滤波参数
        self.cf_alpha = cf_alpha
        self.acc_deadband = acc_deadband
        self.bias_calib_duration = bias_calib_duration

        # IMU 状态变量
        self._prev_ts = None
        self._roll = 0.0
        self._pitch = 0.0
        self._yaw = 0.0
        self._vel_x = 0.0
        self._vel_y = 0.0
        self._pos_x = 0.0
        self._pos_y = 0.0

        # 零偏标定变量（加速度零偏 + 陀螺零偏）
        self._acc_bias_x_g = 0.0
        self._acc_bias_y_g = 0.0
        self._gyro_bias_x = 0.0  # 陀螺 X 轴零偏 (deg/s)
        self._gyro_bias_y = 0.0  # 陀螺 Y 轴零偏 (deg/s)
        self._gyro_bias_z = 0.0  # 陀螺 Z 轴零偏 (deg/s)
        self._bias_calib_start_wall = None
        self._bias_sum_x = 0.0
        self._bias_sum_y = 0.0
        self._bias_sum_gx = 0.0
        self._bias_sum_gy = 0.0
        self._bias_sum_gz = 0.0
        self._bias_count = 0
        self._bias_auto_done = False


        self.sim_mode = sim_mode
        self.sim_speed = float(sim_speed)
        self.sim_yaw_rate = math.radians(float(sim_yaw_rate_deg))

        self._lock = threading.Lock()
        self._latest_pose = {"x": 0.0, "y": 0.0, "z": 0.0, "yaw": 0.0}

        self._stop_event = threading.Event()
        self._serial_thread = None
        self._sim_t0 = time.time()

    def start(self):
        if self.mode == "imu" and serial is not None:
            self._stop_event.clear()
            self._serial_thread = threading.Thread(target=self._imu_loop, daemon=True)
            self._serial_thread.start()
        elif self.mode == "serial" and serial is not None:
            self._stop_event.clear()
            self._serial_thread = threading.Thread(target=self._serial_loop, daemon=True)
            self._serial_thread.start()
        else:
            self.mode = "sim"
            self._sim_t0 = time.time()

    def stop(self):
        self._stop_event.set()
        if self._serial_thread is not None and self._serial_thread.is_alive():
            self._serial_thread.join(timeout=1.0)

    def get_pose(self, elapsed_s=None):
        if self.mode == "sim":
            if elapsed_s is None:
                elapsed_s = time.time() - self._sim_t0
            pose = self._simulate_pose(float(elapsed_s))
            with self._lock:
                self._latest_pose = pose
            return pose
        with self._lock:
            return dict(self._latest_pose)

    def reset_imu(self):
        """重置 IMU 融合状态"""
        with self._lock:
            self._prev_ts = None
            self._roll = 0.0
            self._pitch = 0.0
            self._yaw = 0.0
            self._vel_x = 0.0
            self._vel_y = 0.0
            self._pos_x = 0.0
            self._pos_y = 0.0
            self._bias_calib_start_wall = None
            self._bias_sum_x = 0.0
            self._bias_sum_y = 0.0
            self._bias_count = 0
            self._bias_auto_done = False
            self._latest_pose = {"x": 0.0, "y": 0.0, "z": 0.0, "yaw": 0.0}

    def _check_checksum(self, frame):
        """维特协议校验和验证：前10字节之和的低8位 == 第11字节"""
        checksum = sum(frame[:10]) & 0xFF
        return checksum == frame[10]

    def _parse_int16(self, low, high):
        """解析有符号16位整数"""
        value = (high << 8) | low
        if value >= 32768:
            value -= 65536
        return value

    def _process_imu_data(self, acc_x_g, acc_y_g, acc_z_g, gyro_x, gyro_y, gyro_z):
        """IMU 互补滤波融合算法 - 完全仿照 JY901S.py 的 onUpdate 逻辑"""
        cur_ts = time.time()

        # 自动零偏标定（启动时保持静止，前4秒求平均零偏）
        # 同时标定加速度零偏和陀螺零偏
        if not self._bias_auto_done:
            if self._bias_calib_start_wall is None:
                self._bias_calib_start_wall = cur_ts
                print("开始 IMU 自动零偏标定，请保持静止约{}秒...".format(self.bias_calib_duration))
            self._bias_sum_x += acc_x_g
            self._bias_sum_y += acc_y_g
            self._bias_sum_gx += gyro_x
            self._bias_sum_gy += gyro_y
            self._bias_sum_gz += gyro_z
            self._bias_count += 1
            elapsed = cur_ts - self._bias_calib_start_wall
            if elapsed >= self.bias_calib_duration and self._bias_count > 0:
                self._acc_bias_x_g = self._bias_sum_x / self._bias_count
                self._acc_bias_y_g = self._bias_sum_y / self._bias_count
                self._gyro_bias_x = self._bias_sum_gx / self._bias_count
                self._gyro_bias_y = self._bias_sum_gy / self._bias_count
                self._gyro_bias_z = self._bias_sum_gz / self._bias_count
                self._bias_auto_done = True
                print(
                    "IMU 自动零偏标定完成: "
                    "acc_bias(g) x={:.6f}, y={:.6f} | "
                    "gyro_bias(deg/s) x={:.4f}, y={:.4f}, z={:.4f} | "
                    "样本数={}".format(
                        self._acc_bias_x_g, self._acc_bias_y_g,
                        self._gyro_bias_x, self._gyro_bias_y, self._gyro_bias_z,
                        self._bias_count
                    )
                )
            return


        if self._prev_ts is not None:
            dt = cur_ts - self._prev_ts
            if 0 < dt < 1:
                # 先做零偏补偿，再转换到 m/s^2（与 JY901S.py 完全一致）
                ax = (acc_x_g - self._acc_bias_x_g) * 9.80665
                ay = (acc_y_g - self._acc_bias_y_g) * 9.80665
                az = acc_z_g * 9.80665

                # 陀螺仪减去零偏后积分
                gx = math.radians(gyro_x - self._gyro_bias_x)
                gy = math.radians(gyro_y - self._gyro_bias_y)
                gz = math.radians(gyro_z - self._gyro_bias_z)

                # 加速度计计算姿态
                roll_acc = math.atan2(ay, az)
                pitch_acc = math.atan2(-ax, math.sqrt(ay * ay + az * az))

                # 陀螺仪积分姿态（减去零偏后，静止时陀螺输出接近0，姿态不再漂移）
                roll_gyro = self._roll + gx * dt
                pitch_gyro = self._pitch + gy * dt
                self._yaw += gz * dt


                # 互补滤波（与 JY901S.py 一致）
                self._roll = self.cf_alpha * roll_gyro + (1.0 - self.cf_alpha) * roll_acc
                self._pitch = self.cf_alpha * pitch_gyro + (1.0 - self.cf_alpha) * pitch_acc

                # 坐标变换：机体系加速度 -> 世界系加速度
                sr = math.sin(self._roll)
                cr = math.cos(self._roll)
                sp = math.sin(self._pitch)
                cp = math.cos(self._pitch)
                sy = math.sin(self._yaw)
                cy = math.cos(self._yaw)

                ax_w = cy * cp * ax + (cy * sp * sr - sy * cr) * ay + (cy * sp * cr + sy * sr) * az
                ay_w = sy * cp * ax + (sy * sp * sr + cy * cr) * ay + (sy * sp * cr - cy * sr) * az

                # 加速度死区过滤
                if abs(ax_w) < self.acc_deadband:
                    ax_w = 0.0
                if abs(ay_w) < self.acc_deadband:
                    ay_w = 0.0

                # 积分得到速度和位移
                self._vel_x += ax_w * dt
                self._vel_y += ay_w * dt
                self._pos_x += self._vel_x * dt
                self._pos_y += self._vel_y * dt

                # 更新位姿
                with self._lock:
                    self._latest_pose = {
                        "x": self._pos_x,
                        "y": self._pos_y,
                        "z": 0.0,
                        "yaw": self._yaw
                    }

                # 打印加速度信息（与 JY901S.py 一致）
                roll_deg = math.degrees(self._roll)
                pitch_deg = math.degrees(self._pitch)
                yaw_deg = math.degrees(self._yaw)
                acc_corr_x_g = acc_x_g - self._acc_bias_x_g
                acc_corr_y_g = acc_y_g - self._acc_bias_y_g
                acc_corr_z_g = acc_z_g
                print(
                    "加速度(g): {:.3f},{:.3f},{:.3f} | "
                    "校正加速度(g): {:.4f},{:.4f},{:.4f} | "
                    "姿态角(deg): {:.2f},{:.2f},{:.2f} | "
                    "位移XY(m): {:.4f},{:.4f}".format(
                        acc_x_g, acc_y_g, acc_z_g,
                        acc_corr_x_g, acc_corr_y_g, acc_corr_z_g,
                        roll_deg, pitch_deg, yaw_deg,
                        self._pos_x, self._pos_y,
                    )
                )

        self._prev_ts = cur_ts



    def _imu_loop(self):
        """IMU 数据读取和融合循环 - 维特智能协议"""
        print("IMU 线程启动, 等待数据...")
        try:
            with serial.Serial(self.imu_port, self.imu_baudrate, timeout=0.1) as ser:
                buffer = bytearray()
                frame_count = 0
                # 用字典暂存所有最新数据
                imu_data = {
                    "accX": 0.0, "accY": 0.0, "accZ": 0.0,
                    "gyroX": 0.0, "gyroY": 0.0, "gyroZ": 0.0,
                    "angleX": 0.0, "angleY": 0.0, "angleZ": 0.0,
                }
                while not self._stop_event.is_set():
                    # 读取可用数据
                    if ser.in_waiting > 0:
                        data = ser.read(ser.in_waiting)
                        buffer.extend(data)
                        if frame_count < 5:
                            print("收到 {} 字节数据".format(len(data)))

                    # 处理缓冲区中的数据
                    while len(buffer) >= 11:
                        # 查找帧头 0x55
                        idx = buffer.find(0x55)
                        if idx == -1:
                            buffer.clear()
                            break
                        if idx > 0:
                            buffer = buffer[idx:]

                        if len(buffer) < 11:
                            break

                        # 解析维特协议帧
                        frame = buffer[:11]
                        buffer = buffer[11:]

                        # 校验和验证
                        if not self._check_checksum(frame):
                            continue

                        frame_count += 1
                        data_type = frame[1]

                        # 0x50: 芯片时间, 0x51: 加速度, 0x52: 陀螺仪, 0x53: 角度
                        if data_type == 0x50:  # 芯片时间包
                            pass
                        elif data_type == 0x51:  # 加速度计
                            acc_x = self._parse_int16(frame[2], frame[3]) / 32768.0 * 16.0
                            acc_y = self._parse_int16(frame[4], frame[5]) / 32768.0 * 16.0
                            acc_z = self._parse_int16(frame[6], frame[7]) / 32768.0 * 16.0
                            imu_data["accX"] = acc_x
                            imu_data["accY"] = acc_y
                            imu_data["accZ"] = acc_z
                            if frame_count % 100 == 0:
                                print("ACC: x={:.3f}, y={:.3f}, z={:.3f}".format(acc_x, acc_y, acc_z))
                        elif data_type == 0x52:  # 陀螺仪
                            gyro_x = self._parse_int16(frame[2], frame[3]) / 32768.0 * 2000.0
                            gyro_y = self._parse_int16(frame[4], frame[5]) / 32768.0 * 2000.0
                            gyro_z = self._parse_int16(frame[6], frame[7]) / 32768.0 * 2000.0
                            imu_data["gyroX"] = gyro_x
                            imu_data["gyroY"] = gyro_y
                            imu_data["gyroZ"] = gyro_z
                            if frame_count % 100 == 0:
                                print("GYRO: x={:.2f}, y={:.2f}, z={:.2f}".format(gyro_x, gyro_y, gyro_z))
                        elif data_type == 0x53:  # 角度包 - 触发融合处理
                            angle_x = self._parse_int16(frame[2], frame[3]) / 32768.0 * 180.0
                            angle_y = self._parse_int16(frame[4], frame[5]) / 32768.0 * 180.0
                            angle_z = self._parse_int16(frame[6], frame[7]) / 32768.0 * 180.0
                            imu_data["angleX"] = angle_x
                            imu_data["angleY"] = angle_y
                            imu_data["angleZ"] = angle_z
                            self._process_imu_data(
                                imu_data["accX"], imu_data["accY"], imu_data["accZ"],
                                imu_data["gyroX"], imu_data["gyroY"], imu_data["gyroZ"],
                            )

                            if frame_count % 100 == 0:
                                print("ANGLE: roll={:.2f}, pitch={:.2f}, yaw={:.2f}deg".format(
                                    angle_x, angle_y, angle_z))
                    time.sleep(0.01)
        except Exception as e:
            print("CartPoseProvider IMU loop stopped:", e)
            import traceback
            traceback.print_exc()
            self.mode = "sim"
            self._sim_t0 = time.time()


    def _simulate_pose(self, t):

        """
        根据仿真类型(sim_mode)，生成小车在给定时间t的仿真位姿(x, y, yaw)。
        支持直线前进、匀速转弯和S型轨迹三种模式。
        """
        if self.sim_mode == "straight":
            # 直线运动：x轴不变，y轴匀速前进，yaw为0
            x = 0.0
            y = self.sim_speed * t
            yaw = 0.0
        elif self.sim_mode == "turn":
            # 匀速转弯模型（圆弧运动）：
            # 假设小车沿着一个半径为r的圆以恒定速度self.sim_speed运动，角速度为self.sim_yaw_rate。
            # 设定坐标系：初始时刻小车位于圆弧最低点（x=0, y=0），朝y正方向前进。
            # t为经过的时间，yaw为当前航向角（相对于初始朝向，单位为弧度）。
            #
            # · yaw: 当前时刻小车的朝向（累计旋转角），由角速度*时间得到
            yaw = self.sim_yaw_rate * t  # 当前朝向角（弧度）

            # · omega: 角速度绝对值（防止分母为0），单位rad/s
            omega = max(abs(self.sim_yaw_rate), 1e-6)

            # · r: 转弯半径，等于线速度/角速度。例如1m/s除以0.5rad/s，半径为2m。
            r = self.sim_speed / omega

            # · x, y: 计算当前位置（世界坐标系下，左手笛卡尔坐标系）
            #   - x = r * (1 - cos(yaw))：水平偏移（初始=0），随着yaw增大，x偏移先变大后收敛
            #   - y = r * sin(yaw)：前进方向的移动量
            x = r * (1.0 - math.cos(yaw))
            y = r * math.sin(yaw)

            # · 如果角速度是负值（逆时针转弯），则x结果左右取反，轨迹仍为圆，但绕相反方向转
            if self.sim_yaw_rate < 0:
                x = -x
        else:
            # S型轨迹：主轴前进，横向按正弦变化，yaw为切线方向
            y = self.sim_speed * t
            # 增大幅度和频率使轨迹更弯曲
            amplitude = 1.5  # 增大振幅
            freq = 0.35      # 增大频率
            x = amplitude * math.sin(freq * t)
            # yaw为运动切线方向
            yaw = math.atan2(amplitude * freq * math.cos(freq * t), self.sim_speed)
        # 一律z轴为0
        return {"x": x, "y": y, "z": 0.0, "yaw": yaw}

    def _serial_loop(self):
        try:
            with serial.Serial(self.serial_port, self.baudrate, timeout=0.1) as ser:
                while not self._stop_event.is_set():
                    line = ser.readline().decode("utf-8", errors="ignore").strip()
                    if not line:
                        continue
                    pose = self._parse_pose_line(line)
                    if pose is None:
                        continue
                    with self._lock:
                        self._latest_pose = pose
        except Exception as e:
            print("CartPoseProvider serial loop stopped:", e)
            self.mode = "sim"
            self._sim_t0 = time.time()

    def _parse_pose_line(self, line):
        # 支持两种格式：
        # 1) JSON: {"x":0.1,"y":1.2,"z":0.0,"yaw":0.3}
        # 2) CSV : x,y,z,yaw   (yaw 单位: rad)
        try:
            if line.startswith("{"):
                obj = json.loads(line)
                x = float(obj.get("x", 0.0))
                y = float(obj.get("y", 0.0))
                z = float(obj.get("z", 0.0))
                yaw = float(obj.get("yaw", 0.0))
                return {"x": x, "y": y, "z": z, "yaw": yaw}

            parts = [p.strip() for p in line.split(",")]
            if len(parts) < 4:
                return None
            x, y, z, yaw = map(float, parts[:4])
            return {"x": x, "y": y, "z": z, "yaw": yaw}
        except Exception:
            return None
