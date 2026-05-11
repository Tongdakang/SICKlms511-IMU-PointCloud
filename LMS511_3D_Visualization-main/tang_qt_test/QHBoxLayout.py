import sys
from PyQt5.QtWidgets import QApplication, QWidget, QPushButton, QHBoxLayout

def main():
    app = QApplication(sys.argv)

    # 创建主窗口
    window = QWidget()
    window.setWindowTitle('QHBoxLayout with addStretch Example')
    window.setGeometry(100, 100, 400, 100)

    # 创建 QHBoxLayout 实例
    layout = QHBoxLayout()

    # 创建按钮并添加到布局中
    button1 = QPushButton('按钮 1')
    button2 = QPushButton('按钮 2')
    button3 = QPushButton('按钮 3')

    layout.addWidget(button1)
    layout.addStretch(1)  # 添加可伸缩空间
    layout.addWidget(button2)
    layout.addStretch(1)  # 添加可伸缩空间
    layout.addWidget(button3)

    # 将布局设置为主窗口的布局
    window.setLayout(layout)

    # 显示主窗口
    window.show()

    # 进入应用程序的主循环
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()