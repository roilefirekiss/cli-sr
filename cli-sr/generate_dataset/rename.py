import os
import re
import shutil
from collections import defaultdict
from datetime import datetime
import logging
from tqdm import tqdm

"""
定义文件夹路径和目标文件夹路径，all中保存混杂的nc文件
此脚本将对CLDAS创建各个分类文件夹并完成分类，保留具有最新时间戳的气象要素文件
"""

source_folder = "E:\\数据\\CLDAS\\2020"
target_folder = "E:\\数据\\CLDAS-DIVIDE\\2020"

source_folder = "/home/houqy/data/cldas-raw/2020"
target_folder = "/home/houqy/data/cldas/2020"

# 创建目标文件夹（如果不存在）
os.makedirs(os.path.dirname(target_folder), exist_ok=True)

# 配置日志, 运行信息输出到文件
logging.basicConfig(filename=f'../log/rename_{target_folder[-4:]}_20240414.log', level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')


def rename(folder):
    """
    将源文件夹中的前缀文件rename，去除前缀和后缀
    :param folder:
    :return:
    """
    prefix = "Z_NAFP_C_BABJ_"

    for file in tqdm(os.listdir(folder)):
        newname = file
        # 提取出nc文件，如果提取不到nc文件直接进行下一次循环
        index = file.find('@')
        if index != -1:
            newname = file[:index]

        # 去除前缀
        if newname[:14] == prefix:
            newname = newname[14:]

        try:
            os.rename(os.path.join(folder, file), os.path.join(folder, newname))
        except Exception:
            print(file)

# rename(source_folder)


# 获取源文件夹中的所有文件，按照时间戳降序排序，即更新的文件将出现在前面
file_list = os.listdir(source_folder)
file_list = sorted(file_list, key=lambda x: x[:14], reverse=True)

# 创建一个空字典，遍历文件列表，按照element划分文件到该字典
element_files = defaultdict(list)
for filename in file_list:
    match = re.match(r"(\d{14})_P_CLDAS_RT_ASI_0P0625_HOR-(\w+)-(\d{10})\.nc", filename)
    if match:
        timestamp, element, time = match.groups()
        timestamp_dt = datetime.strptime(timestamp, "%Y%m%d%H%M%S")
        element_files[element].append((timestamp_dt, filename))

# 按照element遍历字典，
# 筛选每个元素对应的最大时间戳文件 (已按时间戳进行排序，所以遇到重名时不进行over-write即可)
# 并重命名并移动到目标文件夹
for element, files in tqdm(element_files.items()):

    # 要素文件夹是否存在，不存在时创建文件夹
    target_path = os.path.join(target_folder, element)
    os.makedirs(target_path, exist_ok=True)

    # 遍历文件名列表
    for file in files:
        # 提取时间戳timestamp 和 气象要素时间time
        timestamp, _, time = re.match(r"(\d{14})_P_CLDAS_RT_ASI_0P0625_HOR-(\w+)-(\d{10})\.nc", file[1]).groups()
        new_filename = f"{element}-{time}.nc"

        # 构建新文件路径 tgt_file_path
        new_file_name = f"{element}-{time}.nc"
        target_file_path = os.path.join(target_path, new_file_name)

        # 检查是否需要拷贝文件，文件名在文件夹中不存在就可以拷贝，否则不可以
        if not os.path.exists(target_file_path):
            source_file_path = os.path.join(source_folder, file[1])
            shutil.copy(source_file_path, target_file_path)
            # print(f"Copying {source_file_path} to {target_file_path}")
        else:
            logging.info(f"Copying to {target_file_path}. Timestamp is {timestamp}, but file already exists.")
