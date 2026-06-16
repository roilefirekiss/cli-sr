from datetime import datetime, timedelta
import netCDF4 as nc
import numpy as np
from generate_dataset.transform import crop_nc_by_region
from plot import plot_lr_and_hr

"""
迭代某段时间，画出nc原文件HR和LR的对比图
"""

elements = {"precip", "temperature", "pressure", "", ""}

year = 2019

HRCLDAS = f"/home/houqy/data/hrcldas/precip/{year}/"
CLDAS = f"/home/houqy/data/cldas/{year}/PRE/"
# CLDAS = "/home/houqy/data/cldas/PRE/CLDAS_V2.0/"

start_date = datetime(2019, 7, 15)
end_date = datetime(2019, 12, 3)
current_date = start_date

while current_date <= end_date:

    hour = current_date.hour
    yyyymm = current_date.strftime('%Y-%m')
    yyyymmdd = current_date.strftime('%Y%m%d')
    yyyymmddhh = current_date.strftime('%Y%m%d%H')
    yyyymmdd_hh = current_date.strftime('%Y%m%d_%H')

    hr_file_path = HRCLDAS + f"{yyyymm}/heilongjiang-precip-{yyyymmdd}Z.nc"
    # lr_file_path = CLDAS + f"PRE-{yyyymmddhh}.nc"
    lr_file_path = CLDAS + f"CLDAS_{yyyymmdd_hh}_PRCP.nc"

    try:
        hr_file = nc.Dataset(hr_file_path, 'r')
        lr_file = nc.Dataset(lr_file_path, 'r')
        hr_img = hr_file.variables["precip"][:][hour]
        hr_img = np.flipud(hr_img)
        # lr_img = lr_file.variables["PRCP"][:]
        lr_img = crop_nc_by_region(lr_file, "PRCP", (43.0, 53, 121, 135))
        plot_lr_and_hr(lr_img, hr_img)
        hr_file.close()
        lr_file.close()
        print()
    except:
        pass

    current_date += timedelta(days=1)
