import h5py
import numpy as np
from display.plot import plot_lr_and_hr_multi


file_path = "/home/houqy/data/cli-sr/2022_7.hdf5"


with h5py.File(file_path, 'r') as h5_file:  # 打开HDF5文件
    data_length = len(h5_file) // 2
    for index in range(data_length):
        hr = h5_file[str(index) + "hr"][()].astype(np.float32)
        lr = h5_file[str(index) + "lr"][()].astype(np.float32)
        plot_lr_and_hr_multi(lr, hr, hr_var_list=["TMP", "PRE", "SHU", "WIN", "PRS"])
        print()