import vtk

# 动画参数
num_frames = 30  # 动画帧数
radius = 0.1      # 圆的半径
increment_angle = 360 / num_frames  # 每帧旋转角度

# 创建渲染器、渲染窗口和交互器
renderer = vtk.vtkRenderer()
renderer.SetBackground(25, 0, 10)  # 黑色背景
render_window = vtk.vtkRenderWindow()
render_window.AddRenderer(renderer)
render_window.SetSize(800, 800)
interactor = vtk.vtkRenderWindowInteractor()
interactor.SetRenderWindow(render_window)

# 创建点集合和线集合用于路径
points = vtk.vtkPoints()
lines = vtk.vtkCellArray()
path_poly_data = vtk.vtkPolyData()
path_poly_data.SetPoints(points)
path_poly_data.SetLines(lines)

# 创建路径的 Mapper 和 Actor
path_mapper = vtk.vtkPolyDataMapper()
path_mapper.SetInputData(path_poly_data)
path_actor = vtk.vtkActor()
path_actor.SetMapper(path_mapper)
path_actor.GetProperty().SetColor(0.0, 1.0, 1.0)  # 青色路径
renderer.AddActor(path_actor)

# 创建圆几何体
circle = vtk.vtkRegularPolygonSource()
circle.SetNumberOfSides(100)  # 圆的分段数
circle.SetRadius(radius)
circle.SetCenter(0, 0, 0)

# 动画状态
angle = 0  # 初始角度

def update_circle_and_path(obj, event):
    global angle
    if angle >= 360:  # 如果完成旋转，停止动画
        interactor.DestroyTimer(timer_id)
        return

    # 应用旋转变换
    transform = vtk.vtkTransform()
    transform.RotateX(angle)  # 围绕 X 轴旋转

    # 获取旋转后的点
    transform_filter = vtk.vtkTransformPolyDataFilter()
    transform_filter.SetInputConnection(circle.GetOutputPort())
    transform_filter.SetTransform(transform)
    transform_filter.Update()

    transformed_poly_data = transform_filter.GetOutput()
    num_points = transformed_poly_data.GetNumberOfPoints()

    # 添加旋转后的点到路径
    start_id = points.GetNumberOfPoints()
    for i in range(num_points):
        point = transformed_poly_data.GetPoint(i)
        points.InsertNextPoint(point)
        if i > 0:
            line = vtk.vtkLine()
            line.GetPointIds().SetId(0, start_id + i - 1)
            line.GetPointIds().SetId(1, start_id + i)
            lines.InsertNextCell(line)

    # 更新路径数据
    path_poly_data.Modified()

    # 更新旋转角度
    angle += increment_angle

    # 刷新渲染窗口
    render_window.Render()

# 初始化交互器并设置定时器
interactor.Initialize()
timer_id = interactor.CreateRepeatingTimer(30)  # 每 30 毫秒触发一次更新
interactor.AddObserver("TimerEvent", update_circle_and_path)
interactor.Start()
