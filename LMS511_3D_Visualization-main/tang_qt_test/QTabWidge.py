import sys
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QTabWidget, QLabel, QPushButton, QLineEdit

def main():
    app = QApplication(sys.argv)

    # 创建主窗口
    window = QWidget()
    window.setWindowTitle('QTabWidget Example')
    window.setGeometry(100, 100, 400, 300)

    # 创建垂直布局管理器
    layout = QVBoxLayout()

    # 创建 QTabWidget
    tab_widget = QTabWidget()

    # 创建第一个标签页
    tab1 = QWidget()
    tab1_layout = QVBoxLayout()
    label1 = QLabel("这是第一个标签页")
    button1 = QPushButton("点击我")
    tab1_layout.addWidget(label1)
    tab1_layout.addWidget(button1)
    tab1.setLayout(tab1_layout)

    # 创建第二个标签页
    tab2 = QWidget()
    tab2_layout = QVBoxLayout()
    label2 = QLabel("这是第二个标签页")
    line_edit = QLineEdit("输入一些文本")
    tab2_layout.addWidget(label2)
    tab2_layout.addWidget(line_edit)
    tab2.setLayout(tab2_layout)

    # 将标签页添加到 QTabWidget
    tab_widget.addTab(tab1, "标签页 1")
    tab_widget.addTab(tab2, "标签页 2")

    # 将 QTabWidget 添加到主窗口的布局中
    layout.addWidget(tab_widget)

    # 设置主窗口的布局
    window.setLayout(layout)

    # 显示主窗口
    window.show()

    # 进入应用程序的主循环
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()