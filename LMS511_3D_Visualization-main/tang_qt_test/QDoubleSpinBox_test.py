import sys
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QDoubleSpinBox, QLabel


def main():
    app = QApplication(sys.argv)

    # 创建主窗口
    window = QWidget()
    window.setWindowTitle('QDoubleSpinBox Example')
    window.setGeometry(100, 100, 300, 150)

    # 创建垂直布局管理器
    layout = QVBoxLayout()

    # 创建 QDoubleSpinBox 控件
    double_spin_box = QDoubleSpinBox()

    # 设置 QDoubleSpinBox 的属性
    double_spin_box.setMinimum(-100.0)  # 最小值
    double_spin_box.setMaximum(100.0)  # 最大值
    double_spin_box.setSingleStep(0.5)  # 步长
    double_spin_box.setValue(0.0)  # 初始值
    double_spin_box.setDecimals(2)  # 小数位数

    # 创建一个标签，用于显示当前值
    label = QLabel(f"当前值: {double_spin_box.value()}")

    # 连接信号和槽，当值改变时更新标签
    def on_value_changed(value):
        label.setText(f"当前值: {value}")

    double_spin_box.valueChanged.connect(on_value_changed)

    # 将控件添加到布局中
    layout.addWidget(double_spin_box)
    layout.addWidget(label)

    # 设置主窗口的布局
    window.setLayout(layout)

    # 显示主窗口
    window.show()

    # 进入应用程序的主循环
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()