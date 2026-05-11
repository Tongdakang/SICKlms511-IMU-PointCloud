import sys
from PyQt5.QtWidgets import QApplication, QWidget, QPushButton, QLabel

def main():
    app = QApplication(sys.argv)

    # 创建主窗口
    window = QWidget()
    window.setWindowTitle('Not Using QVBoxLayout')
    window.setGeometry(100, 100, 300, 200)

    # 创建一些控件
    label1 = QLabel("标签 1", window)
    button1 = QPushButton("按钮 1", window)
    label2 = QLabel("标签 2", window)
    button2 = QPushButton("按钮 2", window)

    # 手动设置控件的位置
    label1.move(50, 50)
    button1.move(50, 80)
    label2.move(50, 110)
    button2.move(50, 140)

    # 显示主窗口
    window.show()

    # 进入应用程序的主循环
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()