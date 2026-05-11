import vtk
import numpy as np

class VtkPointCloud:
    # 初始化点云相关的 VTK 对象
    def __init__(self, zMin=-10.0, zMax=10.0, maxNumPoints=1e8):
        # 最大允许的点数
        self.maxNumPoints = maxNumPoints
        # Z轴的颜色映射范围
        self.zMin = zMin
        self.zMax = zMax

        # 创建 VTK 的点集合，用于存储点坐标
        self.vtkPoints = vtk.vtkPoints()
        # 创建单元集合，用于定义几何结构（如点、线或面）
        self.vtkCells = vtk.vtkCellArray()
        # 深度数组，用于存储点的 Z 值（用于颜色映射）
        self.vtkDepth = vtk.vtkDoubleArray()
        self.vtkDepth.SetName('DepthArray')  # 命名深度数组

        # 创建 PolyData 对象，用于存储点云几何和属性
        self.vtkPolyData = vtk.vtkPolyData()
        # Mapper 用于将 PolyData 转换为可渲染对象
        self.mapper = vtk.vtkPolyDataMapper()
        # Actor 是渲染的具体对象
        self.vtkActor = vtk.vtkActor()

        # 将点集合和深度数组与 PolyData 关联
        self.vtkPolyData.SetPoints(self.vtkPoints)
        self.vtkPolyData.SetVerts(self.vtkCells)
        self.vtkPolyData.GetPointData().SetScalars(self.vtkDepth)
        self.vtkPolyData.GetPointData().SetActiveScalars('DepthArray')

        # 将 PolyData 绑定到 Mapper
        self.mapper.SetInputData(self.vtkPolyData)
        self.vtkActor.SetMapper(self.mapper)

        # 初始化点云和颜色设置
        self.clearPoints()
        self.mapperColorSet()

    # 返回当前点云的 Actor 对象（用于渲染）
    def getActor(self):
        return self.vtkActor

    # 使用新的 PolyData 更新当前点云
    def setOutPoly(self, polydata: vtk.vtkPolyData, *, colorOn=True):
        if colorOn:
            # 替换 PolyData 并重新构建点集合、深度数组等
            self.vtkPolyData = polydata
            self.vtkPoints = self.vtkPolyData.GetPoints()
            self.vtkCells = vtk.vtkCellArray()
            self.vtkDepth = vtk.vtkDoubleArray()
            self.vtkDepth.SetName('DepthArray')
            # 遍历新点云数据并重新插入
            for i in range(self.vtkPoints.GetNumberOfPoints()):
                point = self.vtkPoints.GetPoint(i)
                self.vtkDepth.InsertNextValue(point[2])  # Z 值作为深度
                self.vtkCells.InsertNextCell(1)  # 添加单元
                self.vtkCells.InsertCellPoint(i)
            # 更新点集合和深度数组
            self.vtkPoints.Modified()
            self.vtkCells.Modified()
            self.vtkDepth.Modified()
            self.vtkPolyData.SetVerts(self.vtkCells)
            self.vtkPolyData.GetPointData().SetScalars(self.vtkDepth)
            self.vtkPolyData.GetPointData().SetActiveScalars('DepthArray')
            self.mapper.SetInputData(self.vtkPolyData)
        else:
            # 不启用颜色，只显示白色点云
            _filter = vtk.vtkVertexGlyphFilter()
            _filter.AddInputData(polydata)
            self.mapper.SetInputConnection(_filter.GetOutputPort())

    # 返回当前点云的 PolyData 对象
    def getPoly(self):
        return self.vtkPolyData

    # 返回 Mapper 对象
    def getMapper(self):
        return self.mapper

    # 设置点的大小
    def setPointSize(self, n):
        if 1 <= n <= 10:
            self.vtkActor.GetProperty().SetPointSize(n)

    # 配置 Mapper 的颜色设置
    def mapperColorSet(self):
        # 使用 PointColor2 函数生成颜色映射表
        self.vlut = PointColor2()
        self.mapper.SetLookupTable(self.vlut)  # 设置颜色表
        self.mapper.SetScalarRange(self.zMin, self.zMax)  # 映射 Z 轴范围
        self.mapper.SetScalarVisibility(1)  # 启用颜色映射

    # 设置颜色范围
    def setColorRange(self, zMin, zMax):
        if zMin >= zMax:
            return
        self.zMin = zMin
        self.zMax = zMax
        self.mapper.SetScalarRange(zMin, zMax)

    # 添加单个点到点云
    def addPoint(self, point):
        if self.vtkPoints.GetNumberOfPoints() < self.maxNumPoints:
            # 插入点坐标
            pointId = self.vtkPoints.InsertNextPoint(point[:])
            # 插入深度值
            self.vtkDepth.InsertNextValue(point[2])
            # 创建单元
            self.vtkCells.InsertNextCell(1)
            self.vtkCells.InsertCellPoint(pointId)
        else:
            print('no space for point to add!')
        # 通知 VTK 数据已更新
        self.vtkCells.Modified()
        self.vtkPoints.Modified()
        self.vtkDepth.Modified()

    # 批量添加点
    def addPoints(self, points):
        if isinstance(points, list) and not points:
            return
        if isinstance(points, np.ndarray) and not points.any():
            return
        for point in points:
            self.addPoint(point)

    # 设置新的点云（覆盖现有点云）
    def setPoints(self, points):
        self.clearPoints()
        self.addPoints(points)

    # 清空当前点云
    def clearPoints(self):
        # 重建点集合、深度数组等
        self.vtkPoints = vtk.vtkPoints()
        self.vtkCells = vtk.vtkCellArray()
        self.vtkDepth = vtk.vtkDoubleArray()
        self.vtkDepth.SetName('DepthArray')
        self.vtkPolyData.SetPoints(self.vtkPoints)
        self.vtkPolyData.SetVerts(self.vtkCells)
        self.vtkPolyData.GetPointData().SetScalars(self.vtkDepth)
        self.vtkPolyData.GetPointData().SetActiveScalars('DepthArray')
        self.mapper.SetInputData(self.vtkPolyData)

# 生成简单的颜色映射表
def PointColor():
    vlut = vtk.vtkLookupTable()
    vlut.SetNumberOfColors(10)
    vlut.Build()
    return vlut

# 生成基于 HSV 的渐变颜色映射表
def PointColor2():
    vlut = vtk.vtkLookupTable()
    vlut.SetHueRange(0.83, 0)  # 定义颜色范围（从蓝到红）
    vlut.SetAlphaRange(1, 1)  # 设置透明度
    vlut.SetValueRange(1, 1)  # 设置颜色亮度
    vlut.SetSaturationRange(1, 1)  # 设置饱和度
    vlut.SetNumberOfTableValues(256)  # 设置颜色值的数量
    vlut.Build()  # 构建颜色映射表
    return vlut
