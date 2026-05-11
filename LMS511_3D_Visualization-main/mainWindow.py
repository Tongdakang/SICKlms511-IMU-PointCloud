# sys pk
import sys
from functools import partial
# third pk
import vtk
from PyQt5.QtWidgets import *
from PyQt5.QtWidgets import QApplication

from PyQt5.QtWidgets import QMainWindow
from PyQt5.QtGui import *
from PyQt5.QtGui import QIcon
# from PyQt5.QtWidgets import QDesktopWidget
from PyQt5.QtWidgets import QTabWidget
from PyQt5.QtWidgets import QHBoxLayout
from PyQt5.QtWidgets import QVBoxLayout
from PyQt5.QtWidgets import QWidget
from PyQt5.QtWidgets import QPushButton

from PyQt5.QtCore import *
from PyQt5.QtCore import pyqtSignal

from PyQt5.QtWidgets import QFileDialog

# user pk
from VtkPointCloud import VtkPointCloud
from InformationWindow import InformationWindow
from mySock import MySock
from VtkWindow import VtkWindow
from TelegramProcess import *
from cart_pose_provider import CartPoseProvider

# Settings:
_ip = "192.168.1.102"
_port = 2111
# _scan = "\x02sRN LMDscandata\x03"
# Debug
Debug_ColorOn = False

Debug_Round_Period = 20  # (s)
Debug_Round_Gap = 0.02  # (s)

Debug_Round_Bottom = -0.5
Debug_Round_Top = 2.5
Debug_Round_anglemin = 0
Debug_Round_anglemax = 150
Debug_Cart_Speed = 1.0  # m/s, 无 IMU 时小车前进速度模拟值
Debug_Pose_Mode = "sim"  # "sim" or "serial" or "imu"
Debug_Sim_Motion = "straight"  # straight / turn / s
Debug_Serial_Port = "COM3"
Debug_Serial_Baudrate = 115200
# IMU 配置 - 可在此处修改串口参数
Debug_IMU_Port = "COM6"
Debug_IMU_Baudrate = 9600
Debug_Min_Distance = 1
Debug_Max_Distance = 2


class MainWindow(QMainWindow):
    Debug_info_widget_open = False
    refresh_signal = pyqtSignal()
    round_data_signal = pyqtSignal(object, float, float)
    round_progress_signal = pyqtSignal(int)
    round_scan_state_signal = pyqtSignal(bool)

    later_process_signal = pyqtSignal(int)

    def __init__(self):
        #
        super().__init__()
        # 先放置UI控件
        # 初始化VTK窗口
        # 初始化网络接口
        # 按钮连接最后执行

        ### set mainFrame UI
        ##  main window settings
        self.setGeometry(200, 100, 1000, 800)  # this is nonsense
        # self.frameGeometry().moveCenter(QDesktopWidget.availableGeometry().center())
        self.setWindowTitle("LMS511_Connector")
        self.setWindowIcon(QIcon('lidar.ico'))
        self.setIconSize(QSize(20, 20))

        # add Tab to main window
        mainTab = QTabWidget()
        self.setCentralWidget(mainTab)
        ## tab settings
        # add first tab, control
        tabControl = QWidget()
        mainTab.addTab(tabControl, "Controller")
        # tab control has a horizonal field, include two vertical field , containing button and others
        control_layout = QHBoxLayout()
        cleft_panel = QVBoxLayout()
        cright_panel = QVBoxLayout()
        tabControl.setLayout(control_layout)  # goes h
        control_layout.addLayout(cleft_panel)  # v
        control_layout.addLayout(cright_panel)  # v
        # controller's items
        # on the left
        # net connector , includes texts , your input ip and port , a button
        ip_group = IpGroup()
        cleft_panel.addWidget(ip_group)
        # grouped panel of all setting items .
        settings_group = QGroupBox()
        settings_group.setTitle("设置面板")
        settings_panel = QVBoxLayout()
        settings_group.setLayout(settings_panel)
        cleft_panel.addWidget(settings_group)
        # settings: log in
        self.login_btn = QPushButton("log in")
        self.logout_btn = QPushButton("log out")
        self.savepara_btn = QPushButton("save paraments")
        login_panel = QHBoxLayout()
        login_panel.addWidget(self.login_btn)
        login_panel.addWidget(self.logout_btn)
        login_panel.addWidget(self.savepara_btn)
        login_group = QGroupBox()
        login_group.setTitle("登录控制")
        login_group.setLayout(login_panel)
        settings_panel.addWidget(login_group)
        # frequency & resolution
        self.frequency_list = QComboBox()
        self.resolution_list = QComboBox()
        self.frequency_btn = QPushButton("change frequency resolution")
        temp = QStandardItemModel()
        for str_ in ["25", "35", "50", "75", "100"]:
            temp2 = QStandardItem(str_ + 'hz')
            temp2.setData(str_ + '00', Qt.ToolTipRole)
            temp.appendRow(temp2)
        self.frequency_list.setModel(temp)
        self.frequency_list.setCurrentIndex(2)
        temp3 = QStandardItemModel()
        for str_, str_res in zip(["0.1667°", "0.25°", "0.3333°", "0.5°", "0.667°", "1°"],
                                 ["1667", "2500", "3333", "5000", "6670", "10000"]):
            temp4 = QStandardItem(str_)
            temp4.setData(str_res, Qt.ToolTipRole)
            temp3.appendRow(temp4)
        self.resolution_list.setModel(temp3)
        self.resolution_list.setCurrentIndex(3)
        freq_panel = QHBoxLayout()
        freq_panel.addWidget(self.frequency_list)
        freq_panel.addWidget(self.resolution_list)
        freq_panel.addWidget(self.frequency_btn)
        freq_group = QGroupBox()
        freq_group.setLayout(freq_panel)
        freq_group.setTitle("扫描频率及角度分辨率")
        settings_panel.addWidget(freq_group)
        # change scanning angle
        self.angle_min = QSpinBox()
        self.angle_max = QSpinBox()
        self.angle_btn = QPushButton("change angle")
        angle_panel = QHBoxLayout()
        angle_panel.addWidget(self.angle_min)
        self.angle_min.setRange(-5, 185)
        self.angle_min.setValue(Debug_Round_anglemin)
        angle_panel.addWidget(self.angle_max)
        self.angle_max.setRange(-5, 185)
        self.angle_max.setValue(Debug_Round_anglemax)
        
        angle_panel.addWidget(self.angle_btn)
        angle_group = QGroupBox()
        angle_group.setLayout(angle_panel)
        angle_group.setTitle("扫描角度范围")
        settings_panel.addWidget(angle_group)
        # other hardware settings
        hardware_group = QGroupBox()
        hardware_panel = QVBoxLayout()
        hardware_group.setLayout(hardware_panel)
        hardware_group.setTitle("其他及硬件控制")
        # rewrite ip addr
        ipchange_panel = QHBoxLayout()
        ipchange_edit = QLineEdit(_ip)
        ipchange_btn = QPushButton("change device ip")
        ipchange_panel.addWidget(ipchange_edit)
        ipchange_panel.addWidget(ipchange_btn)
        hardware_panel.addLayout(ipchange_panel)
        # reboot
        reboot_btn = QPushButton("reboot device")
        hardware_panel.addWidget(reboot_btn)
        settings_panel.addWidget(hardware_group)
        #
        cleft_panel.addStretch(1)
        # on the right
        self.showInformationButton = QPushButton("Debug info window")
        cright_panel.addWidget(self.showInformationButton)
        # self.showInformationButton.setCheckable(True)
        # round settings
        self.round_period = QDoubleSpinBox()
        self.round_gap = QDoubleSpinBox()
        round_panel = QHBoxLayout()
        round_panel.addWidget(QLabel("Round Period"))
        round_panel.addWidget(self.round_period)
        self.round_period.setRange(1, 100)
        self.round_period.setValue(Debug_Round_Period)
        round_panel.addWidget(QLabel("Gap"))
        self.round_gap.setRange(0.010, 1.000)
        self.round_gap.setSingleStep(0.001)
        self.round_gap.setDecimals(3)
        self.round_gap.setValue(Debug_Round_Gap)
        round_panel.addWidget(self.round_gap)
        round_panel.addWidget(QLabel("Cart Speed(m/s)"))
        self.cart_speed = QDoubleSpinBox()
        self.cart_speed.setRange(0.01, 20.0)
        self.cart_speed.setSingleStep(0.05)
        self.cart_speed.setDecimals(2)
        self.cart_speed.setValue(Debug_Cart_Speed)
        round_panel.addWidget(self.cart_speed)
        round_panel.addStretch(1)
        round_group = QGroupBox()
        round_group.setLayout(round_panel)
        round_group.setTitle("旋转扫描参数")
        cright_panel.addWidget(round_group)
        #
        cright_panel.addWidget(QPushButton("unused"))
        cright_panel.addWidget(QPushButton("unused"))
        #
        cright_panel.addStretch(1)

        # tab visual
        tabVisualization = QWidget()
        visualization_layout = QVBoxLayout()
        vtop_panel = QHBoxLayout()
        vbottom_container = QHBoxLayout()
        vleft_panel = QVBoxLayout()
        vright_panel = QVBoxLayout()
        mainTab.addTab(tabVisualization, "Visualization")
        tabVisualization.setLayout(visualization_layout)  # |
        visualization_layout.addLayout(vtop_panel)  # -
        visualization_layout.addLayout(vbottom_container)  # --
        vbottom_container.addLayout(vleft_panel)  # |
        vbottom_container.addLayout(vright_panel)  # |
        # visual items
        self.DEM_min = QDoubleSpinBox()
        # QLineEdit(str(Debug_Round_Bottom))
        self.DEM_max = QDoubleSpinBox()
        # QLineEdit(str(Debug_Round_Top))
        self.colorOn_btn = QPushButton("DEM on")
        self.startMeasure_btn = QPushButton("start measure")
        self.measureDistance_btn = QPushButton("distance measure")
        self.measureArea_btn = QPushButton("area measure")
        self.minDistance_spin = QDoubleSpinBox()
        self.maxDistance_spin = QDoubleSpinBox()
        self.sliceStep_spin = QDoubleSpinBox()
        self.loadPoint_btn = QPushButton("load")
        self.savePoint_btn = QPushButton("save")
        # self.default_login_btn = QtWidgets.QPushButton("default login")
        self.read_once_btn = QPushButton("read once")
        self.read_always_btn = QPushButton()
        self.RoundModeBtn = QPushButton("Round Scan")
        self.progressBar = QProgressBar()

        vtop_panel.addStretch(1)
        vtop_panel.addWidget(self.DEM_min)
        self.DEM_min.setRange(-100, 100)
        self.DEM_min.setValue(Debug_Round_Bottom)
        vtop_panel.addWidget(self.DEM_max)
        self.DEM_max.setRange(-100, 100)
        self.DEM_max.setValue(Debug_Round_Top)
        vtop_panel.addWidget(self.colorOn_btn)
        self.colorOn_btn.setCheckable(True)
        vtop_panel.addWidget(QLabel("range min(m)"))
        self.minDistance_spin.setRange(0.0, 200.0)
        self.minDistance_spin.setDecimals(2)
        self.minDistance_spin.setSingleStep(0.05)
        self.minDistance_spin.setValue(Debug_Min_Distance)
        vtop_panel.addWidget(self.minDistance_spin)
        vtop_panel.addWidget(QLabel("range max(m)"))
        self.maxDistance_spin.setRange(0.1, 500.0)
        self.maxDistance_spin.setDecimals(2)
        self.maxDistance_spin.setSingleStep(0.1)
        self.maxDistance_spin.setValue(Debug_Max_Distance)
        vtop_panel.addWidget(self.maxDistance_spin)
        vtop_panel.addWidget(self.startMeasure_btn)
        self.startMeasure_btn.setCheckable(True)
        vtop_panel.addWidget(QLabel("scroll step(m)"))
        self.sliceStep_spin.setRange(0.01, 5.0)
        self.sliceStep_spin.setSingleStep(0.01)
        self.sliceStep_spin.setDecimals(2)
        self.sliceStep_spin.setValue(0.20)
        vtop_panel.addWidget(self.sliceStep_spin)
        vtop_panel.addWidget(self.measureDistance_btn)
        self.measureDistance_btn.setCheckable(True)
        vtop_panel.addWidget(self.measureArea_btn)
        self.measureArea_btn.setCheckable(True)
        vtop_panel.addWidget(self.loadPoint_btn)
        vtop_panel.addWidget(self.savePoint_btn)
        vleft_panel.addWidget(self.read_once_btn)
        vleft_panel.addWidget(self.read_always_btn)
        vleft_panel.addWidget(self.RoundModeBtn)
        vleft_panel.addStretch(1)
        vleft_panel.addWidget(self.progressBar)

        self.progressBar.setMaximumWidth(200)
        # self.progressBar.setTextVisible(True)
        self.progressBar.setValue(0)
        self.progressBar.setVisible(True)
        # self.progressBar.setVisible(False)

        #
        # self.buttonpanel.addWidget(self.defaultlogin)
        # self.left_panel.addStretch(1)
        # points screen
        self.vtkWindow = VtkWindow(vright_panel)
        self.vtkWindow.setDistanceMeasureMode(height_only=True)
        # self.right_panel.addWidget(self.qvtkinteract)

        # others
        self.mysock = MySock(self)
        self.pose_provider = CartPoseProvider(
            mode=Debug_Pose_Mode,
            serial_port=Debug_Serial_Port,
            baudrate=Debug_Serial_Baudrate,
            sim_mode=Debug_Sim_Motion,
            sim_speed=Debug_Cart_Speed,
            imu_port=Debug_IMU_Port,
            imu_baudrate=Debug_IMU_Baudrate,
        )
        self.pose_provider.start()
        self.pointCloud = VtkPointCloud(zMin=Debug_Round_Bottom, zMax=Debug_Round_Top)
        self.last_track_forward = None
        self._init_cart_track_actor()
        # display
        self.vtkWindow.addActor(self.pointCloud.getActor())
        self.vtkWindow.addActor(self.track_actor)
        # status message
        self.statusBar().showMessage("unconnected")
        # Information Window
        self.informationWindow = InformationWindow()

        # functions , buttons
        # set button press
        # self.connect_btn.clicked.connect(
        #     lambda: self.mysock.connect((self.connect_ip.text(), int(self.connect_port.text()))))
        ip_group.connect(self.mysock.connect)  # use class instead
        self.login_btn.clicked.connect(self.mysock.login)
        self.logout_btn.clicked.connect(self.mysock.logout)
        self.savepara_btn.clicked.connect(self.mysock.savepara)
        self.frequency_btn.clicked.connect(
            lambda: self.mysock.change_freq(self.frequency_list.currentData(Qt.ToolTipRole),
                                            self.resolution_list.currentData(Qt.ToolTipRole)))
        self.angle_btn.clicked.connect(
            lambda: self.mysock.change_angle(self.angle_min.value(), self.angle_max.value()))
        ipchange_btn.clicked.connect(lambda: self.mysock.changeip(ipchange_edit.text()))
        reboot_btn.clicked.connect(self.mysock.reboot)

        self.showInformationButton.clicked.connect(self.show_information_window)

        self.read_once_btn.clicked.connect(self.mysock.readonce)
        self.read_always_btn.clicked.connect(self.mysock.readalways)
        self.DEM_max.valueChanged.connect(
            lambda: self.pointCloud.setColorRange(float(self.DEM_min.text()), float(self.DEM_max.text())))
        self.DEM_min.valueChanged.connect(
            lambda: self.pointCloud.setColorRange(float(self.DEM_min.text()), float(self.DEM_max.text())))
        # self.colorOn_btn.toggled.connect(
        #     lambda: self.pointCloud.setColorRange(float(self.DEM_min.text()), float(self.DEM_max.text())))
        self.savePoint_btn.clicked.connect(self.savePointCloud)
        self.loadPoint_btn.clicked.connect(self.loadPointCloud)
        self.RoundModeBtn.clicked.connect(
            lambda: self.mysock.round_read(self.round_period.value(), self.round_gap.value()))
        self.RoundModeBtn.setShortcut("Left")
        self.startMeasure_btn.toggled.connect(self._on_start_measure_toggled)
        self.sliceStep_spin.valueChanged.connect(self.vtkWindow.setCrossSectionStep)
        self.measureDistance_btn.toggled.connect(self.vtkWindow.setDistanceMeasureEnabled)
        self.measureDistance_btn.toggled.connect(self._on_distance_measure_toggled)
        self.measureArea_btn.toggled.connect(self._on_area_measure_toggled)
        self.refresh_signal.connect(self.refresh_fun)
        self.round_data_signal.connect(self.process_round_data)
        self.round_progress_signal.connect(self.progressBar.setValue)
        self.round_scan_state_signal.connect(self._on_round_scan_state_changed)
        # Button Text
        # eg:
        self.read_always_btn.Text_Off = lambda: self.read_always_btn.setText("read always")
        self.read_always_btn.Text_On = partial(self.read_always_btn.setText, "stop reading")
        self.read_always_btn.Text_Off()

        # Show
        self.showMaximized()

    # solve returned data to add in screen----------------------------------
    def process_once_data(self, data):
        points = data_process(
            data, min_distance_m=self.minDistance_spin.value(), max_distance_m=self.maxDistance_spin.value()
        )
        self.pointCloud.setPoints(points)
        self.refresh()
        # self.qvtkinteract.GetRenderWindow().Render()

    def process_round_data(self, data, now_in_period, period):
        # clear in thread
        # 新一轮扫描开始时重置轨迹
        if self.last_track_forward is not None and now_in_period < self.last_track_forward:
            self.reset_cart_track()
        self.last_track_forward = now_in_period

        points = Debug_rounddata_process(
            data,
            now_in_period,
            period,
            cart_speed=self.cart_speed.value(),
            imu_pose_getter=self.get_cart_pose,
            min_distance_m=self.minDistance_spin.value(),
            max_distance_m=self.maxDistance_spin.value(),
        )
        self.pointCloud.addPoints(points)
        pose = self.get_cart_pose(now_in_period)
        self.update_cart_track(pose["x"], pose["y"], pose.get("z", 0.0))
        self.refresh()

    def _on_round_scan_state_changed(self, started):
        if started:
            self.pointCloud.clearPoints()
            self.reset_cart_track()
            self.progressBar.setVisible(True)
            self.progressBar.setValue(0)
            self.RoundModeBtn.setText("Press to stop")
        else:
            self.progressBar.setValue(100)
            self.RoundModeBtn.setText("Round Scan")

    def _init_cart_track_actor(self):
        # 用加粗管线模拟轨道中心线（可视上更接近“宽轨道”）
        self.track_points = vtk.vtkPoints()
        self.track_lines = vtk.vtkCellArray()
        self.track_poly = vtk.vtkPolyData()
        self.track_poly.SetPoints(self.track_points)
        self.track_poly.SetLines(self.track_lines)

        self.track_tube = vtk.vtkTubeFilter()
        self.track_tube.SetInputData(self.track_poly)
        self.track_tube.SetRadius(0.04)
        self.track_tube.SetNumberOfSides(16)
        self.track_tube.CappingOn()

        self.track_mapper = vtk.vtkPolyDataMapper()
        self.track_mapper.SetInputConnection(self.track_tube.GetOutputPort())
        self.track_actor = vtk.vtkActor()
        self.track_actor.SetMapper(self.track_mapper)
        self.track_actor.GetProperty().SetColor(0.7, 0.7, 0.7)
        self.track_actor.GetProperty().SetOpacity(0.95)

    def reset_cart_track(self):
        self.track_points = vtk.vtkPoints()
        self.track_lines = vtk.vtkCellArray()
        self.track_poly.SetPoints(self.track_points)
        self.track_poly.SetLines(self.track_lines)
        self.track_poly.Modified()
        self.last_track_forward = None

    def get_cart_pose(self, elapsed_s=None):
        pose = self.pose_provider.get_pose(elapsed_s)
        if self.pose_provider.mode == "sim":
            # 允许通过 UI 的速度值实时调节仿真速度
            self.pose_provider.sim_speed = float(self.cart_speed.value())
        return pose

    def update_cart_track(self, x, y, z=0.0):
        point_id = self.track_points.InsertNextPoint(float(x), float(y), float(z))
        if point_id > 0:
            self.track_lines.InsertNextCell(2)
            self.track_lines.InsertCellPoint(point_id - 1)
            self.track_lines.InsertCellPoint(point_id)
        self.track_points.Modified()
        self.track_lines.Modified()
        self.track_poly.Modified()
        # 避免在扫描线程里主动 Update 引起并发管线报错

    def _old_process_round_data(self, data, temp_time, total_times):
        if temp_time == 0:
            self.pointCloud.clearPoints()
        points = Debug_rounddata_process(data, temp_time, total_times)
        self.pointCloud.addPoints(points)
        self.refresh()

    def _old_process_round_data_later(self, data, temp_time, total_times):

        if temp_time == 0:
            self.pointCloud.clearPoints()
            self.later_data = []
            # self.later_process_signal=QtCore.pyqtSignal(int)  # class attr
            self.later_process_signal.connect(self.process_round_data_final)

        self.later_data.append(data)

        if temp_time == total_times - 1:
            self.later_process_signal.emit(total_times)

    def _old_process_round_data_final(self, total_times):
        ii = 0
        for data in self.later_data:
            points = Debug_rounddata_process(data, ii, total_times)
            self.pointCloud.addPoints(points)
            self.refresh()
            ii = ii + 1

    # save point cloud-------------------------------------
    def savePointCloud(self):
        # import os
        # cwd = os.getcwd()
        # filename = QtWidgets.QFileDialog.getSaveFileName(self,directory=)
        filename_long, f_type = QFileDialog.getSaveFileName(self,
                                                            caption="保存点云",
                                                            filter="PLY Files (*.ply);;STL Files (*.stl)")
        filename = filename_long.split('/')[-1]
        # print(filename, f_type, type(f_type))
        if filename:
            if f_type == "PLY Files (*.ply)":
                try:
                    plyWriter = vtk.vtkPLYWriter()
                    plyWriter.SetFileName(filename)
                    plyWriter.SetInputData(self.pointCloud.getPoly())
                    plyWriter.Write()
                except Exception as e:
                    print(e)
            elif f_type == 'STL Files (*.stl)':
                try:
                    stlWriter = vtk.vtkSTLWriter()
                    stlWriter.SetFileName(filename)
                    stlWriter.SetInputData(self.pointCloud.getPoly())
                    stlWriter.Write()
                except Exception as e:
                    print(e)
        else:
            print('no file saved')

    # load point cloud
    def loadPointCloud(self):
        # import os
        # cwd = os.getcwd()
        # filename = QtWidgets.QFileDialog.getSaveFileName(self,directory=)
        try:
            filename_long, f_type = QFileDialog.getOpenFileName(self,
                                                                caption="读取点云", filter="PLY Files (*.ply)")
            filename = filename_long.split('/')[-1]
            if filename:
                try:
                    self.pointCloud.clearPoints()
                    reader = vtk.vtkPLYReader()
                    reader.SetFileName(filename)
                    reader.Update()
                    polydata = reader.GetOutput()
                    self.pointCloud.setOutPoly(polydata, colorOn=self.colorOn_btn.isChecked())
                    self.refresh()
                except Exception as e:
                    print(e)

            else:
                self.add_information('no file loaded')
        except Exception as e:
            print(e)

    # Refresh Screen-----------------------------------------
    def refresh(self):
        self.refresh_signal.emit()

    def refresh_fun(self):
        self.vtkWindow.refresh()
        # self.renderer.Render()

    def _on_distance_measure_toggled(self, enabled):
        # 防止两种测量交互方式冲突
        if enabled and self.measureArea_btn.isChecked():
            self.measureArea_btn.blockSignals(True)
            self.measureArea_btn.setChecked(False)
            self.measureArea_btn.blockSignals(False)
        if enabled and not self.startMeasure_btn.isChecked():
            self.startMeasure_btn.blockSignals(True)
            self.startMeasure_btn.setChecked(True)
            self.startMeasure_btn.blockSignals(False)
            self._on_start_measure_toggled(True)
        if enabled:
            self.vtkWindow.setAreaMeasureEnabled(False)

    def _on_area_measure_toggled(self, enabled):
        # 防止两种测量交互方式冲突
        if enabled and self.measureDistance_btn.isChecked():
            self.measureDistance_btn.blockSignals(True)
            self.measureDistance_btn.setChecked(False)
            self.measureDistance_btn.blockSignals(False)
            self.vtkWindow.setDistanceMeasureEnabled(False)
        if enabled and not self.startMeasure_btn.isChecked():
            self.startMeasure_btn.blockSignals(True)
            self.startMeasure_btn.setChecked(True)
            self.startMeasure_btn.blockSignals(False)
            self._on_start_measure_toggled(True)
        self.vtkWindow.setAreaMeasureEnabled(enabled, self._handle_area_measure)
        if enabled:
            self.showInMessageBar("区域测量已开启：在三维窗口中拖拽框选")
        else:
            self.showInMessageBar("区域测量已关闭")

    def _on_start_measure_toggled(self, enabled):
        self.vtkWindow.setCrossSectionMode(False)
        if enabled:
            self.showInMessageBar("测量模式：自由测量（仅高度信息，拉尺子自动保持垂直）")
        else:
            self.showInMessageBar("测量模式已关闭")

    def _handle_area_measure(self, frustum):
        try:
            poly = self.pointCloud.getPoly()
            if poly is None or poly.GetNumberOfPoints() == 0:
                self.warning_information("当前点云为空，无法区域测量")
                return

            extractor = vtk.vtkExtractGeometry()
            extractor.SetInputData(poly)
            extractor.SetImplicitFunction(frustum)
            extractor.ExtractInsideOn()
            extractor.ExtractBoundaryCellsOn()
            extractor.Update()
            selected = extractor.GetOutput()

            if selected is None or selected.GetNumberOfPoints() == 0:
                self.warning_information("框选区域内没有有效点")
                self.showInMessageBar("框选区域无点")
                return

            xmin, xmax, ymin, ymax, zmin, zmax = selected.GetBounds()
            x_len = xmax - xmin
            y_len = ymax - ymin
            z_height = zmax - zmin
            horizontal_len = (x_len * x_len + y_len * y_len) ** 0.5
            space_diag = (x_len * x_len + y_len * y_len + z_height * z_height) ** 0.5
            num_points = selected.GetNumberOfPoints()

            msg = (
                "区域测量结果:\n"
                f"点数: {num_points}\n"
                f"X方向长度: {x_len:.3f} m\n"
                f"Y方向长度: {y_len:.3f} m\n"
                f"高度差(Zmax-Zmin): {z_height:.3f} m\n"
                f"水平斜长(sqrt(X^2+Y^2)): {horizontal_len:.3f} m\n"
                f"空间对角线: {space_diag:.3f} m"
            )
            self.add_information(msg.replace("\n", " | "))
            self.showInMessageBar(f"区域高度差 {z_height:.3f} m, 水平长度 {horizontal_len:.3f} m")
            QMessageBox.information(self, "区域测量结果", msg)
        except Exception as e:
            print(e)
            self.warning_information(f"区域测量失败: {str(e)}")

    def showInMessageBar(self, s):
        self.statusBar().showMessage(s)

    # Window ,show information----------------------------------------
    def show_information_window(self):
        if not self.informationWindow.isShow:
            self.informationWindow.show()
        else:
            self.informationWindow.close()

    def add_information(self, s):
        if self.informationWindow.isShow:
            try:
                self.informationWindow.append(s)
            except Exception as e:
                print(e)

    def warning_information(self, s):
        try:
            self.informationWindow.warning(s)
        except Exception as e:
            print(e)

    def closeEvent(self, event):
        try:
            self.pose_provider.stop()
        except Exception as e:
            print(e)
        super().closeEvent(event)


class IpGroup(QGroupBox):
    def __init__(self):
        super().__init__()
        self.connect_ip = QLineEdit(_ip)
        self.connect_port = QLineEdit(str(_port))
        self.connect_btn = QPushButton("connect")
        ip_panel = QGridLayout()
        temp = QLabel("IP:")
        # temp.setFixedWidth(30)
        ip_panel.addWidget(temp, 0, 0)
        # ip_panel.addSpacing(1)
        # self.connect_ip.setMaximumWidth(150)
        self.connect_ip.setMaxLength(15)
        ip_panel.addWidget(self.connect_ip, 1, 0)
        temp = QLabel("port:")
        # temp.setFixedWidth(30)
        ip_panel.addWidget(temp, 0, 1)
        # ip_panel.addSpacing(1)
        # self.connect_port.setMaximumWidth(40)
        # self.connect_port.setFixedWidth(40)
        self.connect_port.setMaxLength(5)
        ip_panel.addWidget(self.connect_port, 1, 1)
        # self.connect_btn.setFixedWidth(100)
        ip_panel.addWidget(self.connect_btn, 1, 2)
        # self.connect_btn.setMaximumWidth(200)
        # ip_group = QGroupBox()  # zip all in one box
        # ip_group.setTitle("Connection")
        self.setTitle("Connection")
        # ip_group.setGeometry(QRect(0,0,500,200))
        # ip_group.setLayout(ip_panel)
        self.setLayout(ip_panel)

    def ip(self):
        return self.connect_ip.text()

    def port(self):
        return int(self.connect_port.text())

    def addr(self):
        return self.ip(), self.port()

    def connect(self, fun_connect):
        # self.connect_fun = fun
        # self.connect_btn.clicked.connect(lambda: fun('hello'))
        # addr = (self.ip(), self.port())
        self.connect_btn.clicked.connect(lambda: fun_connect(self.addr()))


def main():
    app = QApplication(sys.argv)
    MainWindow()
    sys.exit(app.exec_())



if __name__ == "__main__":
    main()
