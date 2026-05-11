import sys
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QPushButton, QLabel

def main():
    app = QApplication(sys.argv)

    # 创建主窗口
    window = QWidget()
    window.setWindowTitle('Using QVBoxLayout')
    window.setGeometry(100, 100, 300, 200)

    # 创建垂直布局管理器
    layout = QVBoxLayout()

    # 创建一些控件
    label1 = QLabel("标签 1")
    button1 = QPushButton("按钮 1")
    label2 = QLabel("标签 2")
    button2 = QPushButton("按钮 2")

    # 将控件添加到布局中
    layout.addWidget(label1)
    layout.addWidget(button1)
    layout.addWidget(label2)
    layout.addWidget(button2)

    # 设置主窗口的布局
    window.setLayout(layout)

    # 显示主窗口
    window.show()

    # 进入应用程序的主循环
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()