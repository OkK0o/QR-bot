import rqdatac as rq
import pandas as pd
from tqdm import tqdm
import pickle
import warnings
import os
import re
import sys
from tqdm import tqdm
warnings.filterwarnings("ignore")
rq.init("tcp://13333333303:jiyou_intern3@61.172.245.226:16010")

names = ['AG', 'AL', 'AU', 'BC', 'BU', 'CU', 'FU', 'HC', 'LU', 'NI', 'NR', 'PB', 'RB','RU', 'SC', 'SN', 'SP', 'SS', 'WR', 'ZN', 'A', 'B', 'BB', 'C', 'CS', 'EB','EG', 'FB', 'I', 'J', 'JD', 'JM', 'L', 'LH', 'M', 'P', 'PG', 'PP', 'RR', 'V','Y', 'AP', 'CF', 'CJ', 'CY', 'FG', 'JR', 'LR', 'MA', 'OI', 'PF', 'PK', 'PM','RI', 'RM', 'RS', 'SA', 'SF', 'SM', 'SR', 'TA', 'UR', 'WH', 'ZC', 'LC','IC', 'IF', 'IH', 'IM', 'T', 'TF', 'TS', 'TL', 'SH', 'AO', 'EC','SI','PS','PX', 'LG','PR','AD','PL','BZ']
typelst = ['88', '888', '99']
time_type = '1m'
index_type = 'datetime'
time_period = '20150101-20250817' #'20100101-20250321'
os.makedirs(f'./data_min', exist_ok=True)


data_dir = './data_min'
file_prefix = 'future_all1mdata'  # 文件前缀（用于查找已有数据）
file_extension = '.txt'  # 选择要读取的文件类型（.txt 或 .csv）
existing_file = None
for file in os.listdir(data_dir):
    if file.startswith(file_prefix) and file.endswith(file_extension):
        existing_file = os.path.join(data_dir, file)
        break  # 只读取一个文件

print(f"✅ 发现已有数据文件: {existing_file}")

# 读取已有数据，确定时间范围
target_start, target_end = time_period.split('-')
def load_existing_date(file_path):
    """从文件名中提取已有数据的起止日期"""
    if not file_path:
        return None, None

    # 使用正则从文件名中提取日期
    match = re.search(r'(\d{8})-(\d{8})', file_path)
    if match:
        existing_start = match.group(1)
        existing_end = match.group(2)
        print(f"📊 已有数据时间范围（从文件名解析）: {existing_start} - {existing_end}")
        return existing_start, existing_end
    else:
        print("⚠️ 文件名中未找到时间范围")
        return  None, None

existing_start, existing_end = load_existing_date(existing_file) if existing_file else (None, None)
print(f'目标时间{time_period}')
if existing_file is not None and target_end > existing_end:
    next_start_date = (pd.to_datetime(existing_end) + pd.Timedelta(days=1)).strftime("%Y%m%d")
    time_period = f'{next_start_date}-{target_end}'
    print(f"🔧 增量时间范围为: {time_period}")
    with open(existing_file, 'rb') as f:
        existing_data = pickle.load(f)
elif existing_file is not None and target_end <= existing_end:
    print(f"⏸️ 当前已有数据已覆盖目标时间范围 {time_period}，无需更新。")
    sys.exit(0)




# # %%
# # TODO 纯数据 88 888 99
for _type in typelst:
    data = pd.DataFrame()
    for name in tqdm(names):
        _data = rq.get_price([name + _type], start_date=time_period.split('-')[0], end_date=time_period.split('-')[1],
                             frequency=time_type)
        _data.index = _data.index.get_level_values(index_type).tolist()
        _data.columns = [[name for i in range(len(_data.columns))], _data.columns.tolist()]
        if data.empty:
            data = _data.copy()
        else:
            data = pd.concat([data, _data], axis=1)

    print(f'{_type}数据提取完毕！')

    data.to_csv(f'./data_min/future{time_type}{_type}_{time_period}.csv')
    with open(f'./data_min/future{time_type}{_type}_{time_period}.txt', 'wb') as f:
        pickle.dump(data, f)
# %%
#################################################################
# %%
# TODO 合并含贴水价格
with open(f'./data_min/future{time_type}88_{time_period}.txt', 'rb') as f:
    data_88 = pickle.load(f)

with open(f'./data_min/future{time_type}888_{time_period}.txt', 'rb') as f:
    data_888 = pickle.load(f)

lst = ['open','close','high','low']
lstw = ['openw','closew','highw','loww']

data = pd.DataFrame()
for name in tqdm(names):
    _dataw = data_888[name][lst].copy()
    _dataw.columns = lstw
    _data = pd.concat([data_88[name], _dataw], axis=1)
    # _data = pd.concat([data_88[name]['close'],_dataw],axis=1)
    # _data = _dataw
    _data.columns = [[name for i in range(len(_data.columns))], _data.columns.tolist()]
    if data.empty:
        data = _data.copy()
    else:
        data = pd.concat([data, _data], axis=1)

data.to_csv(f'./data_min/future{time_type}_{time_period}_agio.csv')
with open(f'./data_min/future{time_type}_{time_period}_agio.txt', 'wb') as f:
    pickle.dump(data, f)
# %%
####################################################################
# %%
# TODO 从99获取成交量成交额数据
with open(f'./data_min/future{time_type}_{time_period}_agio.txt', 'rb') as f:
    data_all = pickle.load(f)

with open(f'./data_min/future{time_type}99_{time_period}.txt', 'rb') as f:
    data_v = pickle.load(f)

lst = ['open_interest', 'volume']
lstw = ['open_interest99', 'volume99']
data = pd.DataFrame()
for name in tqdm(names):
    _dataw = data_v[name][lst].copy()
    _dataw.columns = lstw
    _data = pd.concat([data_all[name], _dataw], axis=1)
    _data.columns = [[name for i in range(len(_data.columns))], _data.columns.tolist()]
    if data.empty:
        data = _data.copy()
    else:
        data = pd.concat([data, _data], axis=1)

def convert_to_float32(df):
    float64_cols = df.select_dtypes(include=['float64']).columns
    df[float64_cols] = df[float64_cols].astype('float32')
    return df


print('数据处理完毕！')
data = pd.concat([existing_data, data], axis=0, copy=False) if existing_file is not None else data
print("数据拼接完毕！")
time_period = f'{target_start}-{target_end}'

data = convert_to_float32(data)
data.to_csv(f'./data_min/future_all{time_type}data_{time_period}.csv')
with open(f'./data_min/future_all{time_type}data_{time_period}.txt', 'wb') as f:
    pickle.dump(data, f)
