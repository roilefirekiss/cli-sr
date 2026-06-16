import netCDF4 as nc
import numpy as np
import h5py
import os


LONGJIANG_RANGE = (43.0, 50, 122, 132)


def select_by_region(lats: np.ndarray, lons: np.ndarray, element: np.ndarray, region: tuple):
    """
    :param lons: 经度
    :param lats: 纬度
    :param element: 气象要素
    :param region: 元组，(纬度下界，纬度上界，经度下界，经度上界)
    :return: new_lons, new_lats, new_element
    """
    # 根据经纬度大小，获取old_lats的索引范围x1,x2，old_lons的索引范围y1,y2
    x1 = np.searchsorted(lats, region[0])
    x2 = np.searchsorted(lats, region[1])
    y1 = np.searchsorted(lons, region[2])
    y2 = np.searchsorted(lons, region[3])

    # 得到新的经纬度
    new_lats = lats[x1:x2]
    new_lons = lons[y1:y2]

    if len(element.shape) == 2:
        new_element = element[:][x1:x2, y1:y2]
    elif len(element.shape) == 3:
        new_element = element[:][:, x1:x2, y1:y2]

    return new_lats, new_lons, new_element


def crop_nc_by_region(dataset: nc.Dataset, element: str, region: tuple):
    """
    按照经纬度裁剪nc文件的region区域element，对其flip从而得到正确的形式，返回numpy.ndarray
    :param dataset:
    :param element:
    :param region:
    :return: numpy.ndarray
    """

    try:
        lats = dataset.variables["LAT"][:]
        lons = dataset.variables["LON"][:]
    except Exception:
        lats = dataset.variables["lat"][:]
        lons = dataset.variables["LON"][:]

    elements = dataset.variables[element][:]

    new_lats, new_lons, new_element = select_by_region(lats, lons, elements, region)

    # 把element进行翻转（用panoply比对后确认需要flip
    new_element = np.flipud(new_element)
    new_lats = np.flip(new_lats)

    return new_element
