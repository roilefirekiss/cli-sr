import numpy as np
from matplotlib import pyplot as plt
import matplotlib.cm as cm

ELEMS: list[str] = ["TMP", "PRE", "SHU", "WIN", "PRS"]
"""
Noto Sans CJK JP, Noto Serif CJK JP, Droid Sans Fallback
"""
plt.rcParams['font.family'] = 'Noto Serif CJK JP'

def plot_lr_and_hr(lr: np.ndarray, hr: np.ndarray):
    """
    :param lr:
    :param hr:
    :return: 显示一个气象要素
    """
    # 创建一个包含2个子图的图像
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 5))

    # 绘制LR图像
    im1 = ax1.imshow(lr, cmap='viridis')
    ax1.set_title('Low Resolution (LR)')
    ax1.axis('off')

    # 绘制HR图像
    im2 = ax2.imshow(hr, cmap='viridis')
    ax2.set_title('High Resolution (HR)')
    ax2.axis('off')

    # 创建一个共享的colorbar
    cbar = plt.colorbar(im2, ax=[ax1, ax2], orientation='vertical')
    cbar.set_label('Intensity')

    plt.show()


def plot_lr_and_hr_multi(lr: np.ndarray, hr: np.ndarray, lr_var_list: list = ELEMS, hr_var_list: list = ELEMS):
    """
    显示一部分气象要素
    :param lr:
    :param hr:
    :param lr_var_list: 待展示的气象要素elems列表, 是ELEMS = ["TMP", "PRE", "SHU", "WIN", "PRS"]的子集，不传默认选择全部
    :param hr_var_list: 待展示的气象要素elems列表 , 是ELEMS = ["TMP", "PRE", "SHU", "WIN", "PRS"]的子集
    :return:
    """

    """
    lr = lr[:, :32, :32]
    hr = hr[:, :200, :200]
    """



    # 将气象要素list转化为下标
    index = {"TMP": 0, "PRE": 1, "SHU": 2, "WIN": 3, "PRS": 4}
    lr_var_set = set([index[var] for var in lr_var_list])
    hr_var_set = set([index[var] for var in hr_var_list])

    name = {0: "温度", 1: "降水", 2: "湿度", 3: "风速", 4: "气压"}

    # 创建颜色映射字典
    cmap_dict = {
        0: cm.get_cmap('viridis'),  # Temperature
        1: cm.get_cmap('PuBu'),  # Precipitation
        2: cm.get_cmap('GnBu'),  # Humidity
        3: cm.get_cmap('PuBu'),  # Wind Speed
        4: cm.get_cmap('RdYlBu')  # Air Pressure
    }

    fig, axes = plt.subplots(nrows=2, ncols=5, figsize=(15, 6), dpi=300)

    for i in range(5):

        lr_ax = axes[0, i]
        if i in lr_var_set:
            # 显示 lr 图片
            lr_img = lr[i][:32,:32]
            lr_im = lr_ax.imshow(lr_img, cmap=cmap_dict[i])  # 更改cmap为您想要的色彩映射
            lr_ax.set_title(f'{name[i]}', fontsize=18)
        lr_ax.axis('off')

        hr_ax = axes[1, i]
        if i in hr_var_set:
            # 显示 hr 图片
            hr_img = hr[i][:200,:200]
            hr_im = hr_ax.imshow(hr_img, cmap=cmap_dict[i])  # 更改cmap为您想要的色彩映射
        hr_ax.axis('off')

    # 调整子图布局
    plt.subplots_adjust(wspace=0.05, hspace=0.05)
    fig.text(0.1, 0.69, '\n'.join('低分辨率'), fontsize=18, ha='center', va='center')
    fig.text(0.1, 0.29, '\n'.join('高分辨率'), fontsize=18, ha='center', va='center')
    plt.show()
    print()
