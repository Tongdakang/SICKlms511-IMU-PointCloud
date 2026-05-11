import sys
from PyQt5.QtWidgets import *
from PyQt5.QtGui import *

def main():
    app = QApplication(sys.argv)

    # 创建主窗口
    window = QMainWindow()
    window.setWindowTitle('QStandardItemModel Example')
    window.setGeometry(100, 100, 400, 300)

    # 创建 QTreeView
    tree_view = QTreeView()

    # 创建 QStandardItemModel
    model = QStandardItemModel()

    # 设置模型的列数
    model.setColumnCount(8)

    # 创建根节点
    root_item = model.invisibleRootItem()

    # 创建第一级节点
    item1 = QStandardItem("项目 1")
    item2 = QStandardItem("项目 2")

    # 创建第二级节点
    sub_item1 = QStandardItem("子项目 1.1")
    sub_item2 = QStandardItem("子项目 1.2")
    sub_item3 = QStandardItem("子项目 2.1")

    # 将第二级节点添加到第一级节点
    item1.appendRow(sub_item1)
    item1.appendRow(sub_item2)
    item2.appendRow(sub_item3)

    # 将第一级节点添加到根节点
    root_item.appendRow(item1)
    root_item.appendRow(item2)

    # 设置 QTreeView 的模型
    tree_view.setModel(model)

    # 将 QTreeView 设置为主窗口的中心部件
    window.setCentralWidget(tree_view)

    # 显示主窗口
    window.show()

    # 进入应用程序的主循环
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()