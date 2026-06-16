import numpy as np
from scipy.interpolate import RectBivariateSpline
from scipy.ndimage import gaussian_filter


def positive_ratio(arr: np.ndarray):
    """
    统计 >0 的数值在总数组中的比例
    :param arr:
    :return:
    """
    positive_count = np.sum(arr > 0.01)  # 计算大于0的元素数量
    total_elements = arr.size  # 计算总元素数量
    return positive_count / total_elements


def ssim(img1: np.ndarray, img2: np.ndarray, dynamic_range=140):

    # Parameters for SSIM calculation
    k1 = 0.01
    k2 = 0.03
    sigma = 1.5

    # Convert images to float64 for accurate calculations
    img1 = img1.astype(np.float64)
    img2 = img2.astype(np.float64)

    L = dynamic_range
    C1 = (k1 * L) ** 2
    C2 = (k2 * L) ** 2

    # Apply Gaussian filter to calculate mean values
    mu1 = gaussian_filter(img1, sigma=sigma, mode='constant')
    mu2 = gaussian_filter(img2, sigma=sigma, mode='constant')

    mu1_sq = mu1 ** 2
    mu2_sq = mu2 ** 2
    mu1_mu2 = mu1 * mu2

    # Apply Gaussian filter to calculate variance and covariance values
    sigma1_sq = gaussian_filter(img1 ** 2, sigma=sigma, mode='constant') - mu1_sq
    sigma2_sq = gaussian_filter(img2 ** 2, sigma=sigma, mode='constant') - mu2_sq
    sigma12 = gaussian_filter(img1 * img2, sigma=sigma, mode='constant') - mu1_mu2

    # Calculate SSIM map
    ssim_map = ((2 * mu1_mu2 + C1) * (2 * sigma12 + C2)) / ((mu1_sq + mu2_sq + C1) * (sigma1_sq + sigma2_sq + C2))

    # Compute the mean SSIM value for the entire image
    mean_ssim = np.mean(ssim_map)

    return mean_ssim


def difference(lr: np.ndarray, hr: np.ndarray, method="SSIM", dynamic_range=140):
    """
    统计lr图片和hr图片的差异
    :param dynamic_range:
    :param method: 标准，可选SSIM
    :param lr:
    :param hr:
    :return:
    """
    lr_size = lr.shape
    hr_size = hr.shape

    # 创建RectBivariateSpline对象，用于对LR图像进行插值
    lr_spline = RectBivariateSpline(np.arange(lr_size[0]), np.arange(lr_size[1]), lr)
    # 在HR图像的位置上进行LR图像的插值
    lr_resized = lr_spline(np.linspace(0, lr_size[0] - 1, hr_size[0]), np.linspace(0, lr_size[1] - 1, hr_size[1]))

    if method == "SSIM":
        score = ssim(hr, lr_resized, dynamic_range)  # 计算HR图像和插值后的LR图像之间的SSIM
        # print(f'SSIM = {ssim_score}')
    elif method == "MAE":
        non_zero_mask = (hr != 0) | (lr_resized != 0)  # 创建一个掩码，指示非零部分
        mae = np.mean(np.abs(hr - lr_resized)[non_zero_mask])  # 计算非零部分的MAE
        score = mae
    return score
