# coding:UTF-8
"""
IMU 测试程序 - 直接运行此文件测试 cart_pose_provider 的 IMU 融合功能
使用方法：修改下方的 IMU_PORT 和 IMU_BAUDRATE 来设置串口参数
"""
import sys
import time
from cart_pose_provider import CartPoseProvider

# ==================== IMU 串口配置 ====================
# 在这里修改串口参数
IMU_PORT = "COM6"       # IMU 连接的串口
IMU_BAUDRATE = 9600     # 波特率

def main():
    print("=" * 70)
    print("IMU 位姿融合测试程序")
    print("串口: {} @ {}".format(IMU_PORT, IMU_BAUDRATE))
    print("=" * 70)
    print("提示: 启动后请保持 IMU 静止约 4 秒进行零偏标定")
    print("按 Ctrl+C 退出")
    print("=" * 70)

    # 创建 IMU 模式的 pose provider
    pose_provider = CartPoseProvider(
        mode="imu",
        imu_port=IMU_PORT,
        imu_baudrate=IMU_BAUDRATE,
    )

    # 启动
    pose_provider.start()
    
    # 等待一下让串口初始化
    time.sleep(0.5)

    try:
        while True:
            # 获取位姿
            pose = pose_provider.get_pose()
            
            # 计算 yaw 角度（度）
            yaw_deg = pose["yaw"] * 180.0 / 3.1415926535
            
            # 打印一行完整信息（包含原始加速度和标定后加速度）
            print(
                "pos: x={:+.4f}m, y={:+.4f}m | "
                "yaw={:+.2f}deg | "
                "vx={:+.3f}m/s, vy={:+.3f}m/s | "
                "acc_raw(g): {:.3f},{:.3f},{:.3f} | "
                "acc_corr(g): {:.3f},{:.3f},{:.3f}".format(
                    pose["x"],
                    pose["y"],
                    yaw_deg,
                    pose_provider._vel_x,
                    pose_provider._vel_y,
                    # 原始加速度（从 _process_imu_data 中获取不到，这里用 0 占位）
                    0.0, 0.0, 0.0,
                    # 标定后加速度
                    0.0, 0.0, 0.0,
                )
            )
            
            time.sleep(0.2)  # 5Hz 更新


    except KeyboardInterrupt:
        print("\n正在停止...")
    finally:
        pose_provider.stop()
        print("程序结束")



if __name__ == "__main__":
    main()


