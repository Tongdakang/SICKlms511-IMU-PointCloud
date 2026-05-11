import numpy as np
import math

TelegramList = ['Command Type', 'Command', 'Version Number', 'Device Number', 'Serial Number',
                'Device Status 1 00=OK', 'Device Status 2 00=OK', 'Telegram Counter',
                'Scan Counter', 'Time Since Start Up', 'Time of Transmission', 'Stats of Digital Input 1',
                'Stats of Digital Input2', 'Status of Digital Output 1', 'Status of Digital Output 2',
                'Reserved', 'Scan Frequency', 'Mesurement Frequency', 'Encoder Position', 'Encoder Speed',
                'Content', 'Scale Factor', 'Scale Factor Offset', 'Start Angle', 'Steps', 'Amount of Data',
                'Data']  # data
SubTgList = TelegramList[20:]  # telegram used
TelDict = {}


# data process with sRA
def data_process(dataB, min_distance_m=0.0, max_distance_m=120.0):
    """
    处理LMS511激光扫描仪返回的原始数据报文，解析有效激光点云坐标，输出指定距离范围（米）内的点云。
    坐标系说明：
        - X、Y输出单位为米（m）
        - Z固定为0（2D平面）
    参数:
        dataB (bytes): 原始报文数据（以空格分隔的十六进制ascii）
        min_distance_m (float): 点的最小距离过滤，单位为米（m）
        max_distance_m (float): 点的最大距离过滤，单位为米（m）
    返回:
        numpy.ndarray: N x 3的点云数组，单位均为米（m）
    """
    dataB = dataB[1:-1]
    dataStr = dataB.decode('ascii')
    datas = dataStr.split(' ')
    if not datas[0] == "sRA":
        return []

    ContentIndex = datas.index('DIST1')
    for index, comment in zip(range(len(SubTgList)), SubTgList):
        TelDict[comment] = ContentIndex + index
    # 回波系数，乘数
    factorHex = datas[TelDict['Scale Factor']]
    if factorHex == '40000000':
        factors = 2
    elif factorHex == '3F800000':
        factors = 1
    else:
        return []
    index2num = lambda _: int(datas[_], 16)
    comment2num = lambda _: int(datas[TelDict[_]], 16)
    # 起始角度
    startangle = comment2num('Start Angle') / 10000
    # 角度分辨率
    anglestep = 2.0 / round(20000.0 / comment2num('Steps'))
    # 测量得数据总量
    datanum = comment2num('Amount of Data')
    if datanum == 0:
        return []
    points = np.zeros((datanum, 3), dtype=np.float32)
    point = np.zeros(3, dtype=np.float32)
    min_distance_m = max(0.0, float(min_distance_m))
    max_distance_m = float(max_distance_m)
    for i in range(datanum):
        try:
            radius = index2num(TelDict['Data'] + i) / 1000 * factors
            if radius < min_distance_m or radius > max_distance_m:
                continue
            #        radius     ,      unit:mm , double or not         angle factor    ,          degree to arc
            point[0] = radius * math.cos(
                (startangle + i * anglestep) / 180 * math.pi)
            point[1] = radius * math.sin(
                (startangle + i * anglestep) / 180 * math.pi)
            point[2] = 0
            points[i] = point
        except Exception as e:
            print("exception:", e)
            print('i = %d ' % i + 'datanum: %d ' % datanum)
            # print('the raw data is : ' + raw_data)
            break
    return points


# sSN
# def Debug_rounddata_process(data_long, now_in_period, period):
#     # left lay down
#     # data_long = data_long.decode()
#     data_long = data_long[1:-1]
#     data = data_long.split(' ')
#     if not data[0] == "sSN":
#         print('error data:' + data_long)
#         return []
#     # if data[-1].endswith('\x03'):
#     #     data[-1] = data[-1][:-1]
#     if data[21] == '40000000':
#         factors = 2
#     elif data[21] == '3F800000':
#         factors = 1
#     else:
#         print('error data')
#         return []
#     print('start_time:', int(data[8], 16))
#     startangle = int(data[23], 16) / 10000
#     anglestep = 2.0 / round(20000.0 / int(data[24], 16))
#     datanum = int(data[25], 16)
#     points = []
#
#     phi = now_in_period / period * 2 * math.pi
#     for i in range(datanum):
#         try:
#             point = []
#             radius = int(data[26 + i], 16) / 1000 * factors
#             theta = (startangle + i * anglestep) / 180 * math.pi
#             point.append(radius * math.sin(theta) * math.cos(phi))  # X
#             point.append(radius * math.sin(theta) * math.sin(phi))  # Y
#             point.append(radius * math.cos(theta))  # Z
#             points.append(point)
#         except Exception as e:
#             print("exception:", e)
#             print("at time:%d, data num: %d, in [%d]" % (now_in_period, datanum, i))
#             # print('the raw data is : ' + raw_data)
#             print('i = %d ' % i + 'datanum: %d ' % datanum)
#             break
#     return


# sRA 回放数据处理函数：将原始sRA电报解析为点云（世界坐标），支持输入当前时刻、小车速度和IMU位姿读取回调
def Debug_rounddata_process(
    dataB,
    now_in_period,
    period,
    cart_speed=0.5,
    imu_pose_getter=None,
    laser_angle_offset_deg=0.0,
    keep_positive_z_only=True,
    min_distance_m=0.0,
    max_distance_m=120.0,
):
    # 数据预处理：去除头尾控制符并转ASCII字符串
    dataB = dataB[1:-1]
    dataStr = dataB.decode('ascii')
    datas = dataStr.split(' ')
    if not datas[0] == "sRA":
        print('error data:' + dataStr)
        return []

    # 查找DIST1数据块的起始下标
    ContentIndex = datas.index('DIST1')

    # 构建电报关键标签（SubTgList）=> 其索引号的映射表 TelDict
    for index, comment in zip(range(len(SubTgList)), SubTgList):
        TelDict[comment] = ContentIndex + index

    # 获取距离测量的缩放因子（区别两种规格数据）
    factorHex = datas[TelDict['Scale Factor']]
    if factorHex == '40000000':
        factors = 2
    elif factorHex == '3F800000':
        factors = 1
    else:
        print('error data:' + dataStr)
        return []

    # 帮助函数：按索引或按标签取16进制转10进制
    index2num = lambda _: int(datas[_], 16)
    comment2num = lambda _: int(datas[TelDict[_]], 16)

    # 解析雷达参数
    startangle = comment2num('Start Angle') / 10000         # 起始角度（°）
    anglestep = 2.0 / round(20000.0 / comment2num('Steps')) # 角度分辨率（°）
    datanum = comment2num('Amount of Data')                 # 本次扫描的数据点数
    if datanum == 0:
        return []
    points = []

    # 计算小车世界坐标系下的位置和航向角
    cart_position = None
    if callable(imu_pose_getter):
        try:
            cart_position = imu_pose_getter(now_in_period)
        except Exception:
            cart_position = None
    if cart_position is None:
        cart_x = 0.0
        cart_y = now_in_period * float(cart_speed)
        cart_z = 0.0
        cart_yaw = 0.0
    elif isinstance(cart_position, dict):
        cart_x = float(cart_position.get("x", 0.0))
        cart_y = float(cart_position.get("y", 0.0))
        cart_z = float(cart_position.get("z", 0.0))
        cart_yaw = float(cart_position.get("yaw", 0.0))
    else:
        cart_x = 0.0
        cart_y = float(cart_position)
        cart_z = 0.0
        cart_yaw = 0.0

    cos_yaw = math.cos(cart_yaw)
    sin_yaw = math.sin(cart_yaw)


    # 遍历每个雷达点，解算至世界坐标
    min_distance_m = max(0.0, float(min_distance_m))
    max_distance_m = float(max_distance_m)
    for i in range(datanum):
        try:
            radius = index2num(TelDict['Data'] + i) / 1000 * factors                # 距离，单位meter
            if radius < min_distance_m or radius > max_distance_m:
                continue
            theta = (startangle + i * anglestep + laser_angle_offset_deg) / 180 * math.pi  # 角度，单位弧度

            # 【修改点】雷达朝上扫描，扫描平面为 X-Z 平面（横向+竖直），local_y不变
            # 局部坐标：X=水平横向偏移，Y=0（无前进方向偏移），Z=竖直偏移
            local_x = radius * math.cos(theta)   # 横向偏移（左右），对应X
            local_y = 0.0                        # Y轴始终为0（无前进方向分量）
            local_z = radius * math.sin(theta)   # 竖直偏移（上下），对应Z

            if keep_positive_z_only and local_z < 0:
                continue

            # 坐标变换（融合小车航向和位置到世界坐标系，local_y不变，其他轴对应于X和Z）
            world_x = cart_x + local_x * cos_yaw - local_y * sin_yaw
            world_y = cart_y + local_x * sin_yaw + local_y * cos_yaw
            world_z = cart_z + local_z
            points.append([world_x, world_y, world_z])
        except Exception as e:
            print("exception:", e)
            print("at time:%d, data num: %d, in [%d]" % (now_in_period, datanum, i))
            print('i = %d ' % i + 'datanum: %d ' % datanum)
            break
    if not points:
        return np.zeros((0, 3), dtype=np.float32)
    return np.asarray(points, dtype=np.float32)