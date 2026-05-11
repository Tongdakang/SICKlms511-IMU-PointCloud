import vtk

vlut = vtk.vtkLookupTable()
vlut.SetHueRange(0.83, 0)
vlut.SetAlphaRange(1, 1)
vlut.SetValueRange(1, 1)
vlut.SetSaturationRange(1, 1)
vlut.SetNumberOfTableValues(256)
vlut.Build()

return