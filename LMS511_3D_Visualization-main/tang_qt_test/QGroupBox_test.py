import sys
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QRadioButton, QGroupBox

# QMainWindow的一些常用成员函数包括：
# setCentralWidget()：设置中心窗口部件
# setMenuBar()：设置菜单栏
# addToolBar()：添加工具栏
# statusBar()：获取状态栏
# show()：显示主窗口


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()

    def initUI(self):
        # 设置窗口标题和大小
        self.setWindowTitle('QGroupBox Example')
        self.setGeometry(100, 100, 300, 200)

        # 创建垂直布局管理器
        layout = QVBoxLayout()

        # 创建 QGroupBox 并设置其标题
        groupBox = QGroupBox("这是一个分组框")  #分组框容器，可以将相关的组件放到一个分组框中，使它们更易于组织和查看。

        # 创建两个单选按钮
        radioButton1 = QRadioButton("选项 1")
        radioButton2 = QRadioButton("选项 2")

        # 将单选按钮添加到 QGroupBox 内部的垂直布局中
        groupBoxLayout = QVBoxLayout()
        groupBoxLayout.addWidget(radioButton1)
        groupBoxLayout.addWidget(radioButton2)
        groupBox.setLayout(groupBoxLayout)

        # 将 QGroupBox 添加到主窗口的布局中
        layout.addWidget(groupBox)

        # 设置主窗口的布局
        self.setLayout(layout)


if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())