import numpy as np
import vtk
from vtk.qt.QVTKRenderWindowInteractor import QVTKRenderWindowInteractor
from PyQt5.QtWidgets import QLayout

class VtkWindow(QVTKRenderWindowInteractor):
    def __init__(self, master: QLayout):
        # QVTKRenderWindowInteractor 包含 renderer（渲染器）、renderWindow（渲染窗口）和 interactor（交互器）
        # 通过 super() 初始化基类
        super().__init__()
        self.embed(master)  # 嵌入到 PyQt5 布局中

        # 渲染窗口和交互器
        self.renwin = self.GetRenderWindow()  # 获取渲染窗口
        self.iren = self.renwin.GetInteractor()  # 获取交互器

        # 创建渲染器
        self.renderer = vtk.vtkRenderer()
        colors = vtk.vtkNamedColors()
        self.renderer.SetBackground(colors.GetColor3d('Black'))  # 设置背景为黑色
        self.renwin.AddRenderer(self.renderer)  # 将渲染器添加到渲染窗口

        # 添加中心坐标轴
        self.central_axes = vtk.vtkAxesActor()  # 创建坐标轴
        transform = vtk.vtkTransform()  # 创建坐标轴的变换
        transform.Translate(0.0, 0.0, 0.0)  # 将坐标轴放置在原点
        self.central_axes.SetUserTransform(transform)  # 应用变换
        self.central_axes.GetXAxisCaptionActor2D().GetTextActor().SetTextScaleModeToNone()  # X轴标题不缩放
        self.central_axes.GetYAxisCaptionActor2D().GetTextActor().SetTextScaleModeToNone()  # Y轴标题不缩放
        self.central_axes.GetZAxisCaptionActor2D().GetTextActor().SetTextScaleModeToNone()  # Z轴标题不缩放
        self.renderer.AddActor(self.central_axes)  # 添加坐标轴到渲染器

        # 添加方向立方体（辅助视图标记）
        axes_actor = vtk.vtkAnnotatedCubeActor()
        axes_actor.SetFaceTextScale(0.2)  # 设置文本缩放比例
        axes_actor.SetXPlusFaceText('Left')  # 设置 X+ 面的文本
        axes_actor.SetXMinusFaceText('Right')  # 设置 X- 面的文本
        axes_actor.SetYMinusFaceText('Back')  # 设置 Y- 面的文本
        axes_actor.SetYPlusFaceText('Front')  # 设置 Y+ 面的文本
        axes_actor.SetZMinusFaceText('Bottom')  # 设置 Z- 面的文本
        axes_actor.SetZPlusFaceText('Top')  # 设置 Z+ 面的文本
        axes_actor.GetTextEdgesProperty().SetColor(colors.GetColor3d("Green"))  # 文本边框颜色
        axes_actor.GetTextEdgesProperty().SetLineWidth(1)  # 文本边框宽度
        axes_actor.GetCubeProperty().SetColor(colors.GetColor3d("Blue"))  # 立方体颜色

        # 添加方向标记部件（方向控件）
        self.axes = vtk.vtkOrientationMarkerWidget()
        self.axes.SetOrientationMarker(axes_actor)  # 设置方向标记
        self.axes.SetInteractor(self.iren)  # 设置交互器
        self.axes.EnabledOn()  # 启用方向标记
        self.axes.InteractiveOn()  # 允许交互

        # 设置交互样式为 TrackballCamera（滚动球相机样式）
        self.iren.SetInteractorStyle(vtk.vtkInteractorStyleTrackballCamera())
        # 距离测量控件，默认关闭
        self.distance_representation = vtk.vtkDistanceRepresentation3D()
        self.distance_widget = vtk.vtkDistanceWidget()
        self.distance_widget.SetInteractor(self.iren)
        self.distance_widget.SetRepresentation(self.distance_representation)
        self.distance_widget.EnabledOff()
        self.height_only_measure = True
        self._updating_distance = False
        self.distance_widget.AddObserver("InteractionEvent", self._on_distance_interaction)
        self.distance_widget.AddObserver("EndInteractionEvent", self._on_distance_interaction)
        # 区域框选测量（鼠标拖拽）
        self.area_picker = vtk.vtkAreaPicker()
        self.iren.SetPicker(self.area_picker)
        self.area_measure_enabled = False
        self.area_measure_callback = None
        self.area_picker.AddObserver("EndPickEvent", self._on_area_pick_finished)
        # XZ截面浏览模式（相机朝Y轴，滚轮沿Y平移）
        self.cross_section_mode = False
        self.cross_section_step = 0.2
        self.camera = self.renderer.GetActiveCamera()  # 获取当前相机
        self.iren.AddObserver("KeyPressEvent", self.keypress)  # 添加键盘事件监听
        self.iren.AddObserver("MouseWheelForwardEvent", self._on_mouse_wheel_forward)
        self.iren.AddObserver("MouseWheelBackwardEvent", self._on_mouse_wheel_backward)
        self.renderer.ResetCamera()  # 重置相机视角
        self.Initialize()  # 初始化交互器

    # 添加 Actor（渲染对象）到渲染器
    def addActor(self, a):
        self.renderer.AddActor(a)

    # 嵌入到 PyQt5 的布局中
    def embed(self, widget: QLayout):
        widget.addWidget(self)

    # 刷新渲染窗口
    def refresh(self):
        self.renwin.Render()

    # 启用/关闭鼠标距离测量
    def setDistanceMeasureEnabled(self, enabled: bool):
        if enabled:
            self.distance_widget.EnabledOn()
        else:
            self.distance_widget.EnabledOff()
        self.refresh()

    def setDistanceMeasureMode(self, height_only: bool = True):
        self.height_only_measure = bool(height_only)

    def _on_distance_interaction(self, obj, event):
        if not self.height_only_measure or self._updating_distance:
            return
        self._updating_distance = True
        try:
            p1 = [0.0, 0.0, 0.0]
            p2 = [0.0, 0.0, 0.0]
            self.distance_representation.GetPoint1WorldPosition(p1)
            self.distance_representation.GetPoint2WorldPosition(p2)
            # 仅保留高度差：尺子始终与 Z 轴平行（垂直方向）
            p2[0] = p1[0]
            p2[1] = p1[1]
            self.distance_representation.SetPoint2WorldPosition(p2)
            self.refresh()
        finally:
            self._updating_distance = False

    # 启用/关闭区域框选测量（返回 frustum 给上层做统计）
    def setAreaMeasureEnabled(self, enabled: bool, callback=None):
        self.area_measure_enabled = bool(enabled)
        if callback is not None:
            self.area_measure_callback = callback
        self._apply_interactor_style()
        self.refresh()

    def _on_area_pick_finished(self, picker, event):
        if not self.area_measure_enabled:
            return
        if self.area_measure_callback is None:
            return
        frustum = picker.GetFrustum()
        if frustum is None:
            return
        self.area_measure_callback(frustum)

    def setCrossSectionMode(self, enabled: bool):
        self.cross_section_mode = bool(enabled)
        if self.cross_section_mode:
            self.alignCameraToXZ()
        else:
            self.camera.ParallelProjectionOff()
        self._apply_interactor_style()
        self.refresh()

    def setCrossSectionStep(self, step: float):
        self.cross_section_step = max(0.01, float(step))

    def alignCameraToXZ(self):
        bounds = self.renderer.ComputeVisiblePropBounds()
        if bounds is None or bounds[0] > bounds[1]:
            center = (0.0, 0.0, 0.0)
            span = 5.0
        else:
            center = (
                0.5 * (bounds[0] + bounds[1]),
                0.5 * (bounds[2] + bounds[3]),
                0.5 * (bounds[4] + bounds[5]),
            )
            span = max(bounds[1] - bounds[0], bounds[5] - bounds[4], 1.0)
        # 从 -Y 方向看向点云中心 => 看到 XZ 截面
        self.camera.SetFocalPoint(center)
        self.camera.SetPosition(center[0], center[1] - span * 2.5, center[2])
        self.camera.SetViewUp(0.0, 0.0, 1.0)
        self.camera.ParallelProjectionOn()
        self.camera.SetParallelScale(max(span * 0.6, 1.0))
        self.renderer.ResetCameraClippingRange()

    def _apply_interactor_style(self):
        if self.cross_section_mode:
            self.iren.SetInteractorStyle(vtk.vtkInteractorStyleTrackballCamera())
        elif self.area_measure_enabled:
            self.iren.SetInteractorStyle(vtk.vtkInteractorStyleRubberBandPick())
        else:
            self.iren.SetInteractorStyle(vtk.vtkInteractorStyleTrackballCamera())

    def _move_camera_along_path(self, delta_y):
        pos = self.camera.GetPosition()
        foc = self.camera.GetFocalPoint()
        self.camera.SetPosition(pos[0], pos[1] + delta_y, pos[2])
        self.camera.SetFocalPoint(foc[0], foc[1] + delta_y, foc[2])
        self.renderer.ResetCameraClippingRange()
        self.refresh()

    def _on_mouse_wheel_forward(self, obj, event):
        if not self.cross_section_mode:
            return
        self._move_camera_along_path(self.cross_section_step)
        self.iren.SetAbortFlag(1)

    def _on_mouse_wheel_backward(self, obj, event):
        if not self.cross_section_mode:
            return
        self._move_camera_along_path(-self.cross_section_step)
        self.iren.SetAbortFlag(1)

    # 设置背景颜色
    def setColor(self, color):
        colors = vtk.vtkNamedColors()
        if isinstance(color, str):  # 如果颜色是字符串
            self.renderer.SetBackground(colors.GetColor3d(color))  # 设置背景颜色
        else:
            print("Wrong color to change!")  # 无效的颜色

    # 键盘事件，用于控制相机运动
    def keypress(self, obj, event):
        key = obj.GetKeySym()  # 获取按键符号
        CmrPosition = self.camera.GetPosition()  # 获取相机当前位置
        CmrFPosition = self.camera.GetFocalPoint()  # 获取相机焦点位置
        CmrDistance = self.camera.GetDistance()  # 获取相机到焦点的距离
        CmrDirection3 = self.camera.GetDirectionOfProjection()  # 获取相机的投影方向

        # 防止除以零的情况
        eps = 1e-10
        if abs(CmrDirection3[1]) < eps and abs(CmrDirection3[0]) < eps:
            return

        # 计算相机方向的角度
        theta = np.arctan2(CmrDirection3[1], CmrDirection3[0])
        (delta_x, delta_y) = (np.cos(theta), np.sin(theta))  # 方向向量

        speed = 0.03 * CmrDistance  # 相机移动速度

        # 根据按键移动相机
        if key == "c":  # 相机向下移动
            self.camera.SetPosition((CmrPosition[0], CmrPosition[1], CmrPosition[2] - speed))
            self.camera.SetFocalPoint((CmrFPosition[0], CmrFPosition[1], CmrFPosition[2] - speed))
            self.refresh()
        elif key == "space":  # 相机向上移动
            self.camera.SetPosition((CmrPosition[0], CmrPosition[1], CmrPosition[2] + speed))
            self.camera.SetFocalPoint((CmrFPosition[0], CmrFPosition[1], CmrFPosition[2] + speed))
            self.refresh()
        elif key == "w":  # 相机向前移动
            self.camera.SetPosition((CmrPosition[0] + speed * delta_x, CmrPosition[1] + speed * delta_y, CmrPosition[2]))
            self.camera.SetFocalPoint((CmrFPosition[0] + speed * delta_x, CmrFPosition[1] + speed * delta_y, CmrFPosition[2]))
            self.refresh()
        elif key == "s":  # 相机向后移动
            self.camera.SetPosition((CmrPosition[0] - speed * delta_x, CmrPosition[1] - speed * delta_y, CmrPosition[2]))
            self.camera.SetFocalPoint((CmrFPosition[0] - speed * delta_x, CmrFPosition[1] - speed * delta_y, CmrFPosition[2]))
            self.refresh()
        elif key == "a":  # 相机向左移动
            self.camera.SetPosition((CmrPosition[0] - speed * delta_y, CmrPosition[1] + speed * delta_x, CmrPosition[2]))
            self.camera.SetFocalPoint((CmrFPosition[0] - speed * delta_y, CmrFPosition[1] + speed * delta_x, CmrFPosition[2]))
            self.refresh()
        elif key == "d":  # 相机向右移动
            self.camera.SetPosition((CmrPosition[0] + speed * delta_y, CmrPosition[1] - speed * delta_x, CmrPosition[2]))
            self.camera.SetFocalPoint((CmrFPosition[0] + speed * delta_y, CmrFPosition[1] - speed * delta_x, CmrFPosition[2]))
            self.refresh()
