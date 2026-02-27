##%%
import rqdatac as rq
import pandas as pd
from tqdm import tqdm
import pickle
import warnings
import os
import argparse


if __name__ == "__main__":
    # 设置命令行参数解析
    parser = argparse.ArgumentParser(description="Specify the time period")

    # 设置--time_period参数，默认值为 '20240101-20241101'
    parser.add_argument('-t', '--time_period', type=str, default='20210101-20260114',
                        help="Time period in format YYYYMMDD-YYYYMMDD (default: '20240101-20241101')")

    # 解析命令行参数
    args = parser.parse_args()
    time_period = args.time_period  # 获取传入的 time_period 参数，类型为字符串

    warnings.filterwarnings("ignore")
    names = ['AG', 'AL', 'AU', 'BC', 'BU', 'CU', 'FU', 'HC', 'LU', 'NI', 'NR', 'PB', 'RB','RU', 'SC', 'SN', 'SP', 'SS', 'WR', 'ZN', 'A', 'B', 'BB', 'C', 'CS', 'EB','EG', 'FB', 'I', 'J', 'JD', 'JM', 'L', 'LH', 'M', 'P', 'PG', 'PP', 'RR', 'V','Y', 'AP', 'CF', 'CJ', 'CY', 'FG', 'JR', 'LR', 'MA', 'OI', 'PF', 'PK', 'PM','RI', 'RM', 'RS', 'SA', 'SF', 'SM', 'SR', 'TA', 'UR', 'WH', 'ZC', 'LC','IC', 'IF', 'IH', 'IM', 'T', 'TF', 'TS', 'TL', 'SH', 'AO', 'EC','SI','PS','PX', 'LG','PR','AD','PL','BZ']
    rq.init("tcp://13333333303:jiyou_intern3@61.172.245.226:16010")

    typelst = ['889']
    time_type = '60m'
    index_type = 'datetime'

    os.makedirs(f'./{time_period}', exist_ok=True)
    # %%
    # TODO 纯数据 88 888 99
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

        data.to_csv(f'./{time_period}/future{time_type}{_type}_{time_period}.csv')
        with open(f'./{time_period}/future{time_type}{_type}_{time_period}.txt', 'wb') as f:
            pickle.dump(data, f)
    # %% md
    ### 分时没有settlement
    # %%
    #################################################################
    # %%
    # TODO 合并含贴水价格
    with open(f'./{time_period}/future{time_type}88_{time_period}.txt', 'rb') as f:
        data_88 = pickle.load(f)

    with open(f'./{time_period}/future{time_type}888_{time_period}.txt', 'rb') as f:
        data_888 = pickle.load(f)
    # 日频
    # lst = ['open','close','high','low','settlement']
    # lstw = ['openw','closew','highw','loww','settlementw']
    # 分时
    lst = ['open', 'close', 'high', 'low']
    lstw = ['openw', 'closew', 'highw', 'loww']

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

    data.to_csv(f'./{time_period}/future{time_type}_{time_period}_agio.csv')
    with open(f'./{time_period}/future{time_type}_{time_period}_agio.txt', 'wb') as f:
        pickle.dump(data, f)
    # %%
    ####################################################################
    # %%
    # TODO 从99获取成交量成交额数据
    with open(f'./{time_period}/future{time_type}_{time_period}_agio.txt', 'rb') as f:
        data_all = pickle.load(f)

    with open(f'./{time_period}/future{time_type}99_{time_period}.txt', 'rb') as f:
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

    print('数据处理完毕！')

    data.to_csv(f'./{time_period}/future_all{time_type}data_{time_period}.csv')
    with open(f'./{time_period}/future_all{time_type}data_{time_period}.txt', 'wb') as f:
        pickle.dump(data, f)
    # %% md
    # 以下 全品种全合约
    # %%
    '''''
    ####################################################################
    ##%% TODO 更新全合约日数据
    with open(f'./{time_period}/future_all{time_type}data_{time_period}.txt', 'rb') as f:
        data_all_1 = pickle.load(f)
    
    # with open('全品种全合约20100104-20230705.txt','rb') as f:
    #     data_dct = pickle.load(f)
    with open(f'./{time_period}/全品种全合约20100104-20231113.txt', 'rb') as f:
        data_dct = pickle.load(f)
    
    data_all = data_all_1[len(data_dct) - 100:].copy()
    data_new = pd.DataFrame()
    for name in tqdm(names):
        lst = data_all[name]['dominant_id'].to_list()
        lst_ = sorted(set(x for x in lst if not pd.isnull(x)), key=lst.index)
        data_ = pd.DataFrame()
        for name_l in lst_:
            # TODO  记得改两个日期！！ TODO
            _data = rq.get_price([name_l], start_date=20230706, end_date=20230731, frequency=time_type)
            if not isinstance(_data, pd.DataFrame):
                continue
            _data.index = _data.index.get_level_values(index_type).tolist()
            _data.columns = [[name for i in range(len(_data.columns))], [name_l for i in range(len(_data.columns))],
                             _data.columns.tolist()]
            if data_.empty:
                data_ = _data.copy()
            else:
                data_ = pd.concat([data_, _data], axis=1)
        if data_new.empty:
            data_new = data_.copy()
        else:
            data_new = pd.concat([data_new, data_], axis=1)
    
    # data_f = pd.concat([data_dct,data_new])
    data_f = pd.concat([data_dct, data_new], axis=1)
    with open(f'./{time_period}/全品种全合约_{time_period}.txt', 'wb') as f:
        pickle.dump(data_f, f)
    # %%
    data_f['SA'].to_csv('sadata.csv')
    # %% md
    # 分时全合约
    # %%
    
    ####################################################################
    ##%% TODO 更新全合约分时数据
    with open(f'./{time_period}/future_all{time_type}data_{time_period}_in_timelist.txt', 'rb') as f:
        data_all_1 = pickle.load(f)
    
    with open('./{time_period}/全品种全合约hour_20100104-20230705.txt', 'rb') as f:
        data_dct = pickle.load(f)
    
    data_all = data_all_1[-500:].copy()
    data_new = pd.DataFrame()
    for name in tqdm(names):
        lst = data_all[name]['dominant_id'].to_list()
        lst_ = sorted(set(x for x in lst if not pd.isnull(x)), key=lst.index)
        data_ = pd.DataFrame()
        for name_l in lst_:
            _data = rq.get_price([name_l], start_date=20230706, end_date=20230731, frequency=time_type)
            if not isinstance(_data, pd.DataFrame):
                continue
            _data.index = _data.index.get_level_values(index_type).tolist()
            _data.columns = [[name for i in range(len(_data.columns))], [name_l for i in range(len(_data.columns))],
                             _data.columns.tolist()]
            if data_.empty:
                data_ = _data.copy()
            else:
                data_ = pd.concat([data_, _data], axis=1)
        if data_new.empty:
            data_new = data_.copy()
        else:
            data_new = pd.concat([data_new, data_], axis=1)
    
    data_f = pd.concat([data_dct, data_new])
    
    # data_f.to_csv('全品种全合约20230424-20230519.csv')
    with open(f'./{time_period}/全品种全合约hour_{time_period}.txt', 'wb') as f:
        pickle.dump(data_f, f)
    # %%
    len(data_all_1)
    '''
    # %%
    # 分时
    ####################################################################
    # %%
    # TODO 分时提取数据
    with open(f'./{time_period}/future_all{time_type}data_{time_period}.txt', 'rb') as f:
        data_all = pickle.load(f)

    timelst = ['10:00:00', '11:00:00', '11:30:00', '14:00:00', '15:00:00', '22:00:00', '23:00:00']
    data_all['time'] = data_all.index.strftime("%H:%M:%S")
    _data_all = data_all[data_all['time'].isin(timelst)].copy()
    _data_all = _data_all.drop(['time'], axis=1)
    _data_all = _data_all.fillna(method='pad')

    for name in tqdm(names):
        # 计算 diff 列
        trading_dates = _data_all.loc[:, (name, 'trading_date')]
        _data_all.loc[:, (name, 'diff')] = (_data_all.loc[:, (name, 'open_interest99')] -
                                            _data_all.loc[:, (name, 'open_interest')])
        _data_all.loc[:, (name, 'diff_last')] = (_data_all.loc[:, (name, 'diff')]
                                                 .groupby(trading_dates).transform('last'))

        # 为每个交易日填充 test 列：引用上一个交易日的最后一个值
        unique_dates = trading_dates.drop_duplicates().tolist()
        for idx in range(1, len(unique_dates)):
            prev_date = unique_dates[idx - 1]
            prev_rows = _data_all.loc[_data_all.loc[:, (name, 'trading_date')] == prev_date, (name, 'diff_last')]
            # 检查是否存在符合条件的行
            if not prev_rows.empty:
                prev_value = prev_rows.iloc[-1]
                mask_current = trading_dates == unique_dates[idx]
                _data_all.loc[mask_current, (name, 'diff99')] = prev_value

        _data_all.loc[:, (name, 'open_interest9999')] = (_data_all.loc[:, (name, 'diff99')] +
                                                         _data_all.loc[:, (name, 'open_interest')])
        # 删除临时 diff列
        _data_all.drop(columns=(name, 'diff'), inplace=True)
        _data_all.drop(columns=(name, 'diff_last'), inplace=True)
        _data_all.drop(columns=(name, 'diff99'), inplace=True)

    # 按列排序以保持数据整齐
    _data_all = _data_all[sorted(_data_all.columns, key=lambda x: (x[0], x[1]))]

    _data_all.to_csv(f'./{time_period}/future_all{time_type}data_{time_period}_in_timelist.csv')
    with open(f'./{time_period}/future_all{time_type}data_{time_period}_in_timelist.txt', 'wb') as f:
        pickle.dump(_data_all, f)
    # %%
    '''''
    # 废弃
    ####################################################################
    ##%% TODO 合并/更新数据
    with open(f'future_alldailydata_2010-20230404.txt', 'rb') as f:
        data_old = pickle.load(f)
    
    with open(f'future_alldailydata_{time_period}.txt', 'rb') as f:
        data_new = pickle.load(f)
    
    data_update = pd.concat([data_old, data_new])
    
    data_update.to_csv('future_alldailydata_2010-20230421.csv')
    with open('future_alldailydata_2010-20230421.txt', 'wb') as f:
        pickle.dump(data_update, f)
    
    ##%% TODO 开盘价为0的品种
    name_lst = []
    for name in names:
        _data = _data_all[name]
        _df = _data[(_data['open'] == 0)].copy()
        if not _df.empty:
            name_lst.append(name)
    
    print(name_lst)
    ##%% TODO 0值所在行
    _name = 'CF'
    _data_all[_name][(_data_all[_name]['open'] == 0)].index
    
    _names = ['WR', 'BB', 'PM']
    data_2014high = pd.DataFrame()
    for name in _names:
        _df = pd.DataFrame(data_all[name][(data_all[name]['high'] == 0)].index.tolist(), columns=[name])
        if data_2014high.empty:
            data_2014high = _df.copy()
        else:
            data_2014high = pd.concat([data_2014high, _df], axis=1)
    
    data_2014high.to_csv('2014high0.csv')
    
    ##%% TODO 手动更改csv后再保存
    df_f = pd.read_csv('future_all60mfillna_2010-20230404_0.csv', header=[0, 1])
    df_f.index = _data_all.index.to_list()
    df_f = df_f.drop(['Unnamed: 0_level_0'], axis=1)
    df_f.to_csv('60m_v1.csv')
    with open('60m_v1.txt', 'wb') as f:
        pickle.dump(df_f, f)
    ###################################################
    
    # %%
    dct = {'CU9999.XSGE': {'closew': 1, 'kd': 1, 'br': -1, 'bias': 1, 'next': 0},
           'SP9999.XSGE': {'closew': 1, 'kd': -1, 'br': 1, 'bias': -1, 'next': 0},
           'HC9999.XSGE': {'closew': -1, 'kd': -1, 'br': -1, 'bias': 1, 'next': 0},
           'BU9999.XSGE': {'closew': 1, 'kd': 1, 'br': 1, 'bias': 1, 'next': -1},
           'FU9999.XSGE': {'closew': 1, 'kd': 1, 'br': 1, 'bias': 1, 'next': 1},
           'AL9999.XSGE': {'closew': 1, 'kd': 1, 'br': 1, 'bias': 1, 'next': -1},
           'RB9999.XSGE': {'closew': -1, 'kd': -1, 'br': -1, 'bias': 1, 'next': 0},
           'SS9999.XSGE': {'closew': 1, 'kd': 1, 'br': 1, 'bias': 1, 'next': 1},
           'RU9999.XSGE': {'closew': 1, 'kd': 1, 'br': 1, 'bias': 1, 'next': -1},
           'V9999.XDCE': {'closew': 1, 'kd': 1, 'br': 1, 'bias': -1, 'next': 0},
           'C9999.XDCE': {'closew': 1, 'kd': -1, 'br': -1, 'bias': 1, 'next': 1},
           'Y9999.XDCE': {'closew': 1, 'kd': 1, 'br': 1, 'bias': 1, 'next': -1},
           'EB9999.XDCE': {'closew': 1, 'kd': 1, 'br': 1, 'bias': 1, 'next': 0},
           'P9999.XDCE': {'closew': 1, 'kd': 1, 'br': 1, 'bias': 1, 'next': -1},
           'PG9999.XDCE': {'closew': 1, 'kd': 1, 'br': 1, 'bias': 1, 'next': 1},
           'JM9999.XDCE': {'closew': -1, 'kd': 1, 'br': 1, 'bias': -1, 'next': 0},
           'I9999.XDCE': {'closew': -1, 'kd': -1, 'br': 1, 'bias': 1, 'next': 1},
           'SA9999.XZCE': {'closew': -1, 'kd': -1, 'br': 1, 'bias': 1, 'next': 1},
           'TA9999.XZCE': {'closew': 1, 'kd': 1, 'br': 1, 'bias': 1, 'next': 1},
           'AP9999.XZCE': {'closew': 1, 'kd': 1, 'br': 1, 'bias': -1, 'next': 0},
           'CF9999.XZCE': {'closew': 1, 'kd': 1, 'br': 1, 'bias': 1, 'next': -1},
           'FG9999.XZCE': {'closew': 1, 'kd': 1, 'br': 1, 'bias': 1, 'next': 1},
           'SC9999.XINE': {'closew': 1, 'kd': 1, 'br': 1, 'bias': 1, 'next': -1},
           'MA9999.XZCE': {'closew': 1, 'kd': 1, 'br': 1, 'bias': 1, 'next': -1}}
    df = pd.DataFrame(dct)
    df.to_csv('信号20230427.csv')
    
    dct_df = {'CU9999.XSGE': 0.19999999999999998, 'SP9999.XSGE': 0.4, 'HC9999.XSGE': -0.4,
              'BU9999.XSGE': 0.20000000000000007, 'FU9999.XSGE': 1.0, 'AL9999.XSGE': 0.20000000000000007,
              'RB9999.XSGE': -0.4, 'SS9999.XSGE': 1.0, 'RU9999.XSGE': 0.20000000000000007, 'V9999.XDCE': 0.4,
              'C9999.XDCE': 0.6, 'Y9999.XDCE': 0.20000000000000007, 'EB9999.XDCE': 0.6000000000000001,
              'P9999.XDCE': 0.20000000000000007, 'PG9999.XDCE': 1.0, 'JM9999.XDCE': -0.19999999999999998,
              'I9999.XDCE': 0.4000000000000001, 'SA9999.XZCE': 0.4000000000000001, 'TA9999.XZCE': 1.0, 'AP9999.XZCE': 0.4,
              'CF9999.XZCE': 0.20000000000000007, 'FG9999.XZCE': 1.0, 'SC9999.XINE': 0.20000000000000007,
              'MA9999.XZCE': 0.20000000000000007}
    df_df = pd.DataFrame(dct_df, index=[0])
    df_df.to_csv('打分20230427.csv')
    
    ##%% #TODO 单品种所有合约调整closew
    with open('future_alldailydata_2010-20230421.txt', 'rb') as f:
        data_all = pickle.load(f)
    
    timelst = [1, 2, 6, 11, 21, 31]
    clolst = [f'closew{n}' for n in timelst]
    data_all_copy = data_all.copy()
    data_plus = pd.DataFrame()
    data_dct = {}
    
    for name in tqdm(names):
        lst = data_all[name]['dominant_id'].to_list()
        lst1 = [x for x in lst if not pd.isnull(x)]
        lst_ = list(set(lst1))
        lst_.sort(key=lst1.index)
        data_copy = data_all[name].copy()
        num_lst = []
    
        data_ = pd.DataFrame()
        for name_l in lst_:
            _data = rq.get_price([name_l], start_date=20100104, end_date=20230421, frequency='1d')
            _data.index = _data.index.get_level_values('date').tolist()
            _data.columns = [[name_l for i in range(len(_data.columns))], _data.columns.tolist()]
            if data_.empty:
                data_ = _data.copy()
            else:
                data_ = pd.concat([data_, _data], axis=1)
    
            with open(f'./单品种全合约2010-20230421/{name}.txt', 'wb') as f:
                pickle.dump(data_, f)
    
            index1 = str(data_copy.index[data_copy['dominant_id'] == name_l].tolist()[0])[:10]
            num_index1 = data_.index.get_loc(index1)
            num_lst.append(num_index1)
    
        data_dct[name] = data_
        num_lst.append(len(data_))
    
        for (future, _) in data_.columns:
    
            for n in timelst:
    
                if (future, 'closew' + str(n)) in data_.columns:
                    continue
    
                data_[(future, 'closew' + str(n))] = data_[(future, 'close')].shift(n)
    
        data_closew = pd.DataFrame()
        for i in range(len(num_lst) - 1):
            if data_closew.empty:
                data_closew = data_[lst_[i]][clolst][num_lst[i]:num_lst[i + 1]]
            else:
                data_closew = pd.concat([data_closew, data_[lst_[i]][clolst][num_lst[i]:num_lst[i + 1]]])
    
        data_closew.columns = [[name for i in range(len(data_closew.columns))], data_closew.columns.tolist()]
    
        if data_plus.empty:
            data_plus = data_closew
        else:
            data_plus = pd.concat([data_plus, data_closew], axis=1)
    
    dataf = pd.concat([data_all_copy, data_plus], axis=1)
    dataf.to_csv('testdataf.csv')
    with open('testdataf.txt', 'wb') as f:
        pickle.dump(dataf, f)
    
    with pd.ExcelWriter('./单品种全合约2010-20230421/全合约.xlsx', engine='openpyxl') as writer:
        for sheet_name, df in tqdm(data_dct.items()):
            df.to_excel(writer, sheet_name=sheet_name, index=True)
    # %%
    import pandas as pd
    from tqdm import tqdm
    import pickle
    import warnings
    
    warnings.filterwarnings("ignore")
    with open('future_alldailydata_2010-20230421.txt', 'rb') as f:
        data_all = pickle.load(f)
    
    with open('全品种全合约2010-20230421.txt', 'rb') as f:
        data_dct = pickle.load(f)
    
    name = 'SA'
    timelst = [1, 2, 6, 11, 21, 31]
    clolst = [f'close{n}' for n in timelst]
    data_pre = data_dct[name].copy()
    
    lst = data_all[name]['dominant_id'].to_list()
    lst_ = sorted(set(x for x in lst if not pd.isnull(x)), key=lst.index)
    data_copy = data_all[name].copy()
    
    data_ = pd.DataFrame(index=data_pre.index)
    data_ = pd.DataFrame.from_dict(
        {(future, 'closew' + str(n)): data_pre[(future, 'close')].shift(n) for (future, _) in data_pre.columns for n in
         timelst if (future, 'closew' + str(n)) not in data_.columns}, orient='index')
    data_ = data_.T
    
    num_lst = [data_.index.get_loc(str(data_copy.index[data_copy['dominant_id'] == name_l].tolist()[0])[:10]) for name_l in
               lst_]
    num_lst.append(len(data_))
    
    data_closew = pd.DataFrame()
    for i in range(len(num_lst) - 1):
        if data_closew.empty:
            data_closew = data_[lst_[i]][clolst][num_lst[i]:num_lst[i + 1]]
        else:
            data_closew = pd.concat([data_closew, data_[lst_[i]][clolst][num_lst[i]:num_lst[i + 1]]])
    '''