from riverbank.geometry import point_in_polygon, anchor_xy

def test_point_in_polygon():
    poly=[(0,0),(100,0),(100,100),(0,100)]
    assert point_in_polygon((50,50),poly)
    assert not point_in_polygon((150,50),poly)

def test_bottom_anchor():
    assert anchor_xy((10,20,30,60),"bottom")== (20.0,60.0)
