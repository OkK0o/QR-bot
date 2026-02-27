##%%
import rqdatac as rq
import pandas as pd
from tqdm import tqdm
import pickle
import warnings
import os
import argparse


# 全部品种列表
ALL_SYMBOLS = [
    'AG', 'AL', 'AU', 'BC', 'BU', 'CU', 'FU', 'HC', 'LU', 'NI', 'NR', 'PB', 'RB',
    'RU', 'SC', 'SN', 'SP', 'SS', 'WR', 'ZN', 'A', 'B', 'BB', 'C', 'CS', 'EB',
    'EG', 'FB', 'I', 'J', 'JD', 'JM', 'L', 'LH', 'M', 'P', 'PG', 'PP', 'RR', 'V',
    'Y', 'AP', 'CF', 'CJ', 'CY', 'FG', 'JR', 'LR', 'MA', 'OI', 'PF', 'PK', 'PM',
    'RI', 'RM', 'RS', 'SA', 'SF', 'SM', 'SR', 'TA', 'UR', 'WH', 'ZC', 'LC',
    'IC', 'IF', 'IH', 'IM', 'T', 'TF', 'TS', 'TL', 'SH', 'AO', 'EC', 'SI', 'PS',
    'PX', 'LG', 'PR', 'AD', 'PL', 'BZ'
]


if __name__ == "__main__":
    # 设置命令行参数解析
    parser = argparse.ArgumentParser(description="下载期货日频数据")

    parser.add_argument('-t', '--time_period', type=str, default='20100101-20260204',
                        help="时间范围 YYYYMMDD-YYYYMMDD (默认: '20100101-20260204')")
    parser.add_argument('-s', '--symbols', type=str, default=None,
                        help="品种列表，逗号分隔，如: RB,HC,I (默认: 全部品种)")
    parser.add_argument('-a', '--adjust', type=str, default='889', choices=['88', '889'],
                        help="复权方式: 88=不复权, 889=后复权 (默认: 889)")
    parser.add_argument('--add_recent', action='store_true', default=False,
                        help="是否添加近月数据 (默认: False)")
    parser.add_argument('-o', '--output', type=str, default=None,
                        help="输出目录 (默认: ./{time_period})")

    args = parser.parse_args()
    time_period = args.time_period

    warnings.filterwarnings("ignore")

    # 解析品种列表
    if args.symbols:
        names = [s.strip().upper() for s in args.symbols.split(',')]
        print(f"使用指定品种: {names}")
    else:
        names = ALL_SYMBOLS
        print(f"使用全部品种: {len(names)}个")

    # 确定复权方式
    adjust_method = args.adjust
    print(f"复权方式: {adjust_method} ({'不复权' if adjust_method == '88' else '后复权'})")

    # 连接RiceQuant
    rq.init("tcp://13333333303:jiyou_intern3@61.172.245.226:16010")

    # %%
    # 根据复权方式决定下载哪些合约类型
    # 88: 不复权 - 只下载88
    # 889: 后复权 - 下载88+889，合并生成closew等字段
    if adjust_method == '88':
        typelst = ['88', '99']  # 不复权只需要88和99(成交量)
    else:
        typelst = ['88', '889', '99']  # 后复权需要88、889、99

    time_type = '1d'
    index_type = 'date'

    # 确定输出目录
    output_dir = args.output or f'./{time_period}'
    os.makedirs(output_dir, exist_ok=True)

    # %%
    # TODO 纯数据 88 889 99
    for _type in typelst:
        data = pd.DataFrame()
        for name in tqdm(names, desc=f"下载{_type}数据"):
            try:
                _data = rq.get_price(
                    order_book_ids=[name + _type],
                    start_date=time_period.split('-')[0],
                    end_date=time_period.split('-')[1],
                    frequency=time_type)

                if _data is None or _data.empty:
                    print(f"  ⚠️ {name}{_type} 无数据")
                    continue

                _data.index = _data.index.get_level_values(index_type).tolist()
                _data.columns = [[name for i in range(len(_data.columns))], _data.columns.tolist()]

                if args.add_recent and _type == '88':
                    fields = ['open', 'close', 'high', 'low', 'settlement']
                    for date in _data.index:
                        try:
                            recent_contract = rq.futures.get_contracts(underlying_symbol=name, date=date)[0]
                            recent_data = rq.get_price(
                                order_book_ids=recent_contract,
                                start_date=date,
                                end_date=date,
                                frequency=time_type,
                                fields=fields,
                            )
                            dominant = _data.loc[date, (name, 'dominant_id')]
                            _data.loc[date, (name, 'due_data')] = (
                                    (int(dominant[-4:-2]) - int(recent_contract[-4:-2])) * 12 +
                                    (int(dominant[-2:]) - int(recent_contract[-2:]))
                            )
                            for i in range(len(fields)):
                                _data.loc[date, (name, f'{fields[i]}_recent')] = recent_data.iloc[0, i]
                        except Exception:
                            continue

                if data.empty:
                    data = _data.copy()
                else:
                    data = pd.concat([data, _data], axis=1)

            except Exception as e:
                print(f"  ❌ {name}{_type} 下载失败: {e}")
                continue

        print(f'{_type}数据提取完毕！')

        data.to_csv(f'{output_dir}/future{time_type}{_type}_{time_period}.csv')
        with open(f'{output_dir}/future{time_type}{_type}_{time_period}.txt', 'wb') as f:
            pickle.dump(data, f)

    # %%
    #################################################################
    # %%
    # TODO 合并含贴水价格（仅当使用889后复权时）
    with open(f'{output_dir}/future{time_type}88_{time_period}.txt', 'rb') as f:
        data_88 = pickle.load(f)

    if adjust_method == '889':
        with open(f'{output_dir}/future{time_type}889_{time_period}.txt', 'rb') as f:
            data_889 = pickle.load(f)

        # 日频字段
        lst = ['open', 'close', 'high', 'low', 'settlement']
        lstw = ['openw', 'closew', 'highw', 'loww', 'settlementw']

        data = pd.DataFrame()
        for name in tqdm(names, desc="合并贴水数据"):
            try:
                _dataw = data_889[name][lst].copy()
                _dataw.columns = lstw
                _data = pd.concat([data_88[name], _dataw], axis=1)
                _data.columns = [[name for i in range(len(_data.columns))], _data.columns.tolist()]
                if data.empty:
                    data = _data.copy()
                else:
                    data = pd.concat([data, _data], axis=1)
            except KeyError:
                # 如果品种在889中不存在，只用88的数据
                try:
                    _data = data_88[name].copy()
                    _data.columns = [[name for i in range(len(_data.columns))], _data.columns.tolist()]
                    if data.empty:
                        data = _data.copy()
                    else:
                        data = pd.concat([data, _data], axis=1)
                except KeyError:
                    print(f"  ⚠️ {name} 数据缺失，跳过")
                    continue

        data.to_csv(f'{output_dir}/future{time_type}_{time_period}_agio.csv')
        with open(f'{output_dir}/future{time_type}_{time_period}_agio.txt', 'wb') as f:
            pickle.dump(data, f)
    else:
        # 不复权，直接使用88数据
        data = data_88

    # %%
    ####################################################################
    # %%
    # TODO 从99获取成交量成交额数据
    if adjust_method == '889':
        with open(f'{output_dir}/future{time_type}_{time_period}_agio.txt', 'rb') as f:
            data_all = pickle.load(f)
    else:
        data_all = data_88

    with open(f'{output_dir}/future{time_type}99_{time_period}.txt', 'rb') as f:
        data_v = pickle.load(f)

    lst = ['open_interest', 'volume']
    lstw = ['open_interest99', 'volume99']
    data = pd.DataFrame()
    for name in tqdm(names, desc="添加成交量数据"):
        try:
            _dataw = data_v[name][lst].copy()
            _dataw.columns = lstw
            _data = pd.concat([data_all[name], _dataw], axis=1)
            _data.columns = [[name for i in range(len(_data.columns))], _data.columns.tolist()]
            if data.empty:
                data = _data.copy()
            else:
                data = pd.concat([data, _data], axis=1)
        except KeyError:
            print(f"  ⚠️ {name} 成交量数据缺失，跳过")
            continue

    print('数据处理完毕！')

    # 保存最终数据，文件名包含复权方式
    final_filename = f'future_all{time_type}data_{time_period}'
    data.to_csv(f'{output_dir}/{final_filename}.csv')
    with open(f'{output_dir}/{final_filename}.txt', 'wb') as f:
        pickle.dump(data, f)

    print(f"\n✅ 数据保存完成:")
    print(f"   文件: {output_dir}/{final_filename}.txt")
    print(f"   品种数: {len(set([col[0] for col in data.columns]))}")
    print(f"   数据量: {len(data)} 行")
    print(f"   复权方式: {adjust_method} ({'不复权' if adjust_method == '88' else '后复权'})")
