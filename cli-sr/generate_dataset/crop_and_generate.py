import logging
import os

os.environ['HDF5_DISABLE_VERSION_CHECK'] = '2'
import os.path
import netCDF4
import h5py
import numpy as np
from tqdm import tqdm
import random
from datetime import datetime, timedelta
from transform import crop_nc_by_region
from metric import difference
from enum import Enum
import calendar

"""
指明LR气象要素和HR气象要素，裁剪一段时间内的气象数据，生成hdf5文件
"""

random.seed(1234)

HR_ROOT = "/home/houqy/data/hrcldas"
LR_ROOT = "/home/houqy/data/cldas"
OUTPUT_ROOT = "/home/houqy/data/cli-sr-rain"
if not os.path.exists(OUTPUT_ROOT):
    os.mkdir(OUTPUT_ROOT)

# 气象要素名以及排列顺序
ELEMS = ["TMP", "PRE", "SHU", "WIN", "PRS"]
# 记录降水和温度在ELEMS中的位置
PRE_ORDER = 1
TMP_ORDER = 0

# patch大小
LR_PATCH = 64
# HR_PATCH = LR_PATCH * ratio(6.25)
RATIO = 6.25
HR_PATCH = 400
PATCH_PER_IMG = 3

# threshold 降雨阈值设置
THRESHOLD = 0.1
RAINFALL_AREA = 0.03
# 图像相似性设置
SSIM = 0.85

"""
##################################### 构造文件路径 #####################################
"""


class System(Enum):
    LINUX = 0
    WINDOWS = 1


def get_lr_path(time: datetime, element: str, system: System = System.LINUX):
    """
    根据全局变量LR_ROOT，结合时间和element构造低分辨率气象要素文件名
    :param time:
    :param element:
    :param system: linux系统和windows系统的文件命名规则有区别，兼容在服务器跑和在本地跑
    :return: 根据本项目rename.py划分的CLDAS单个文件命名规则为/2018/TMP/TMP-2018010102.nc
    """
    yyyymmddhh = time.strftime('%Y%m%d%H')

    #  构造CLDAS目录结构
    if system == System.LINUX:
        lr_file_path = LR_ROOT + f"/{time.year}/{element}/{element}-{yyyymmddhh}.nc"
    else:
        lr_file_path = LR_ROOT + f"\\{time.year}\\{element}\\{element}-{yyyymmddhh}.nc"

    return lr_file_path


def get_hr_path(time: datetime, element: str, system: System = System.LINUX):
    """
    根据全局变量HR_ROOT，结合时间和element构造文件名
    :param time:
    :param element:
    :param system:  linux系统和windows系统的文件命名规则有区别，兼容在服务器跑和在本地跑
    :return: HRCLDAS单个文件命名规则为/temperature/2018/2018-01/heilongjiang-temperature-20180101Z.nc
    """
    elem_name_dict = {  # elems到高分辨率气象要素文件名的映射
        "PRE": "precip", "SHU": "humidity", "WIN": "wind_speed", "PRS": "pressure", "TMP": "temperature"
    }

    elem_name = elem_name_dict[element]
    year = time.year
    yyyy_mm = time.strftime('%Y-%m')
    yyyymmdd = time.strftime('%Y%m%d')

    if system == System.LINUX:
        hr_file_path = HR_ROOT + f"/{elem_name}/{year}/{yyyy_mm}/heilongjiang-{elem_name}-{yyyymmdd}Z.nc"
    else:
        hr_file_path = HR_ROOT + f"\\{elem_name}\\{year}\\{yyyy_mm}\\heilongjiang-{elem_name}-{yyyymmdd}Z.nc"

    return hr_file_path


"""
########################### 生成numpy高分辨率、低分辨率数据 ##############################
"""


def get_lr_data(time: datetime, elems: list):
    """
    根据elems的列表，获取对应低分辨率nc文件的黑龙江区域
    :param time:
    :param elems: 是ELEMS = ["TMP", "PRE", "SHU", "WIN", "PRS"]的子集
    :return:
    """
    lr_vars = []  # 存放从nc文件取出的已裁剪的各个elem

    elem_lr_dict = {
        "PRE": "PRCP", "SHU": "QAIR", "WIN": "WIND", "PRS": "PAIR", "TMP": "TAIR"
    }

    try:
        for elem in elems:
            lr_file_path = get_lr_path(time, elem)  # 得到文件路径
            lr_file = netCDF4.Dataset(lr_file_path, 'r')

            # 打开对应nc文件，取得变量，加入到lr_vars列表
            """
            flipud以后,  —— —— —— 经度增大,  hr(1013, 1390) lr(162, 222)，成为正常的图像
                        |
                        |
                        | 纬度减小
            """
            # lr图像由于降雨使用的是全国范围的数据，需要先进行crop，该函数内部已经实现了flip，故不用flip
            lr_var = crop_nc_by_region(lr_file, elem_lr_dict[elem], (43.05, 53.55, 121.1, 135.1))

            lr_var = lr_var[:162, :222]  # 裁剪一下，确保具有相同的形状

            if elem == "PRS":
                lr_var = lr_var / 100  # 气压的额外处理，单位换算为hpa
            elif elem == "TMP":
                lr_var = lr_var - 273.15  # 温度的额外处理：lr温度的单位要从K转为℃
            elif elem == "SHU":
                lr_var = lr_var * 100  # 相对湿度的额外处理，单位为%

            lr_vars.append(lr_var)  # 加入到lr_vars列表
            lr_file.close()  # 关闭lr文件

    except Exception as e:
        print("裁剪低分辨率图像失败，错误为：", e)
        logging.error("裁剪低分辨率图像失败，错误为：", e)
        return None

    lr_data = np.array(lr_vars)  # 转为numpy.ndarray
    return lr_data


def get_hr_data(time: datetime, elems: list):
    """
    根据elems的列表，获取对应高分辨率nc文件的黑龙江区域
    :param time:
    :param elems: 是ELEMS = ["TMP", "PRE", "SHU", "WIN", "PRS"]的子集
    :return:
    """

    hr_vars = []

    elem_hr_dict = {
        "PRE": "precip", "SHU": "humidity", "WIN": "wind_speed", "PRS": "pressure", "TMP": "temperature"
    }

    try:
        # 遍历选择的气象要素
        for elem in elems:
            hr_file_path = get_hr_path(time, elem)  # 得到文件路径
            hr_file = netCDF4.Dataset(hr_file_path, 'r')

            # 打开对应nc文件，取得变量
            """
            flipud以后,  —— —— —— 经度增大,  hr(1013, 1390) lr(162, 222)
                        |
                        |
                        | 纬度减小
            """
            # 暂时不考虑对hr图像进行crop，下载时已经限制了范围

            hr_var = hr_file.variables[elem_hr_dict[elem]][:][time.hour]
            hr_var = np.flipud(hr_var)

            # 加入到hr_vars列表
            hr_vars.append(hr_var)
            hr_file.close()

    except Exception as e:
        print("裁剪高分辨率图像失败，错误为：", e)
        logging.error("裁剪高分辨率图像失败，错误为：", e)
        return None

    hr_data = np.array(hr_vars)
    return hr_data


"""
########################### 从一张图像里裁剪相同区域的patch ##############################
"""


def sample_patch(lr_data: np.ndarray, hr_data: np.ndarray):
    count = 0
    patches = []

    height = lr_data.shape[1]
    width = lr_data.shape[2]

    for _ in range(20):
        # 在lr_img中随机抽样
        r_h = random.randint(0, height - LR_PATCH)
        r_w = random.randint(0, width - LR_PATCH)
        lr_patch = lr_data[:, r_h: r_h + LR_PATCH, r_w: r_w + LR_PATCH]
        # 根据降雨情况进行筛选, 至少得下点儿吧
        if lr_patch[PRE_ORDER].max() > THRESHOLD:
            r_h_hr = int(r_h * RATIO)
            r_w_hr = int(r_w * RATIO)
            hr_patch = hr_data[:, r_h_hr: r_h_hr + HR_PATCH, r_w_hr: r_w_hr + HR_PATCH]
            # 根据温度SSIM相似性进行筛选，检验发现温度SSIM比较接近，基本上是相同的图片，省去此步以加速
            # if difference(lr_patch[TMP_ORDER] / 10, hr_patch[TMP_ORDER], dynamic_range=40) > 0.8:
            # 根据降水相似性进行筛选
            if difference(lr_patch[PRE_ORDER], hr_patch[PRE_ORDER], dynamic_range=np.max(hr_patch[PRE_ORDER])) > SSIM:
               # and np.sum(hr_patch[PRE_ORDER] > 0.004) / hr_patch.size > RAINFALL_AREA:
               # plot_lr_and_hr_multi(lr_patch, hr_patch)  # 可视化
                patches.append({"hr": hr_patch, "lr": lr_patch})
                count += 1
        # 数量是否足够
        if count > PATCH_PER_IMG:
            break

    return patches


def crop_patch(year: int, month: int, lr_elems: list, hr_elems: list):
    """
    按年份生成hdf5文件，得到高、低分辨率data，随机裁剪，加入hdf5文件。若文件已存在，采用覆盖而非追加的方式更新。
    :param year:
    :param lr_elems: 是ELEMS = ["TMP", "PRE", "SHU", "WIN", "PRS"]的子集，低分辨率气象要素列表
    :param hr_elems: 是ELEMS = ["TMP", "PRE", "SHU", "WIN", "PRS"]的子集，高分辨率气象要素列表
    :return:
    """
    total_count = 0

    output_path = OUTPUT_ROOT + f"/{year}_{month}.hdf5"
    h5file = h5py.File(output_path, 'w')

    # 起始时间
    start = datetime(year, month, 1)
    end = datetime(year, month, calendar.monthrange(year, month)[1])
    cur = start

    # 计算循环总次数，方便使用tqdm来显示进度条
    total_iterations = int((end - start).total_seconds() / 3600) + 1

    for _ in tqdm(range(total_iterations), desc=f"Processing year {year}"):

        # 得到该时间下的高、低分辨率数据
        hr_data = get_hr_data(cur, hr_elems)
        lr_data = get_lr_data(cur, lr_elems)

        # 有文件不存在或者有别的错误
        if hr_data is None or lr_data is None:
            cur += timedelta(hours=1)
            continue

        # 随机裁剪得到一些patch
        patch_pairs = sample_patch(lr_data, hr_data)

        for pair in patch_pairs:
            h5file.create_dataset(str(total_count) + "hr", data=pair["hr"])
            h5file.create_dataset(str(total_count) + "lr", data=pair["lr"])
            total_count += 1

        cur += timedelta(hours=1)

    logging.info(f"Commit {year} {month} data into the database......")
    logging.info(f"Totally {total_count} patches.")

    h5file.close()


if __name__ == '__main__':
    # 配置日志, 运行信息输出到文件
    logging.basicConfig(filename=f'/home/houqy/code/cli-sr/log/2024-06-14_generate_dataset.log', level=logging.INFO,
                        format='%(asctime)s - %(levelname)s - %(message)s')

    LR_ELEMS = ["TMP", "PRE", "SHU", "WIN", "PRS"]
    HR_ELEMS = ["TMP", "PRE", "SHU", "WIN", "PRS"]

    for year in range(2022, 2023):
        for month in range(1, 13):
            crop_patch(year, month, LR_ELEMS, HR_ELEMS)

    for year in range(2023, 2024):
        for month in range(1, 5):
            crop_patch(year, month, LR_ELEMS, HR_ELEMS)