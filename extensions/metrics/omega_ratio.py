"""
Metric: omega_ratio
描述: Omega比率 - 上行收益/下行收益
创建时间: 2026-02-12 10:01:37
"""

import pandas as pd
import numpy as np


def omega_ratio(returns, threshold=0):
    gains = returns[returns > threshold].sum()
    losses = -returns[returns < threshold].sum()
    return gains / losses if losses > 0 else float('inf')
