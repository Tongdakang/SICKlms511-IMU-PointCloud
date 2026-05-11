import vtk

# 创建点云数据
points = vtk.vtkPoints()
points.InsertNextPoint(0, 0, 0)
points.InsertNextPoint(1, 0, 0)
points.InsertNextPoint(0, 1, 0)
points.InsertNextPoint(4, 0, 0)
points.InsertNextPoint(2, 0, 0)
points.InsertNextPoint(3, 1, 0)
points.InsertNextPoint(5, 0, 0)
points.InsertNextPoint(6, 0, 0)
points.InsertNextPoint(7, 1, 0)
points.InsertNextPoint(9, 0, 0)
points.InsertNextPoint(10, 0, 0)
points.InsertNextPoint(11, 1, 0)

# 创建多边形数据对象
polyData = vtk.vtkPolyData()
polyData.SetPoints(points)

# 创建单元集合
cells = vtk.vtkCellArray()
cells.InsertNextCell(1)
cells.InsertCellPoint(0)
cells.InsertNextCell(1)
cells.InsertCellPoint(1)
cells.InsertNextCell(1)
cells.InsertCellPoint(2)

polyData.SetVerts(cells)

# 创建多边形数据映射器
mapper = vtk.vtkPolyDataMapper()
mapper.SetInputData(polyData)

# 创建演员对象
actor = vtk.vtkActor()
actor.SetMapper(mapper)

# 设置演员的颜色
actor.GetProperty().SetColor(1.0, 0.0, 0.0)  # 红色

# 设置演员的透明度
actor.GetProperty().SetOpacity(0.5)

# 创建渲染器
renderer = vtk.vtkRenderer()
renderer.AddActor(actor)

# 创建渲染窗口
renderWindow = vtk.vtkRenderWindow()
renderWindow.AddRenderer(renderer)

# 创建交互器
interactor = vtk.vtkRenderWindowInteractor()
interactor.SetRenderWindow(renderWindow)

# 开始交互
interactor.Initialize()
interactor.Start()