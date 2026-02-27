#!/usr/bin/env python3
"""
量化回测管理平台 - 主入口
"""

import argparse
import sys
from datetime import datetime

from core.data import DataManager
from skills import DataSkill, FactorSkill


def cmd_data(args):
    """数据管理命令 - 使用DataSkill"""
    # 初始化数据管理器和skill
    dm = DataManager(config_file=args.config)
    data_skill = DataSkill(data_manager=dm)

    if args.data_cmd == 'update':
        # 更新数据
        symbols = [s.strip().upper() for s in args.symbols.split(',')] if args.symbols else None

        data_skill.execute(
            command="update",
            symbols=symbols,
            start_date=args.start,
            end_date=args.end,
            frequency=args.frequency,
            adjust=args.adjust,
            incremental=args.incremental
        )

    elif args.data_cmd == 'status':
        # 查看数据状态
        data_skill.execute(command="status")

    elif args.data_cmd == 'info':
        # 查看详细信息
        data_skill.execute(
            command="info",
            frequency=args.frequency
        )

    elif args.data_cmd == 'report':
        # 生成详细报告
        data_skill.execute(
            command="report",
            frequency=args.frequency
        )

    elif args.data_cmd == 'save-for-ai':
        # 生成AI可读的状态文件
        output_file = data_skill.data_manager.data_root + "/data_status_for_ai.md"
        data_skill.save_status_for_ai(output_file=output_file)


def cmd_factor(args):
    """因子管理命令 - 使用FactorSkill"""
    dm = DataManager(config_file=args.config)
    factor_skill = FactorSkill(data_manager=dm)

    if args.factor_cmd == 'generate':
        factor_skill.execute(
            command="generate",
            idea=args.idea,
            name=args.name
        )

    elif args.factor_cmd == 'calculate':
        symbols = [s.strip().upper() for s in args.symbols.split(',')] if args.symbols else None
        factor_skill.execute(
            command="calculate",
            factor_id=args.factor_id,
            start_date=args.start,
            end_date=args.end,
            symbols=symbols
        )

    elif args.factor_cmd == 'list':
        factor_skill.execute(command="list")

    elif args.factor_cmd == 'get':
        factor_skill.execute(command="get", factor_id=args.factor_id)

    elif args.factor_cmd == 'delete':
        factor_skill.execute(command="delete", factor_id=args.factor_id)


def cmd_strategy(args):
    """策略管理命令"""
    print("策略管理功能开发中...")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="量化回测管理平台",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:

  # 数据管理（支持自然语言日期）
  python main.py data update                                    # 增量更新所有品种
  python main.py data update -s RB,HC,I                         # 更新指定品种
  python main.py data update --start 最近一年                   # 最近一年的数据
  python main.py data update --start 2020年 --end 今天          # 从2020年到今天
  python main.py data update -s IF,IC -a 88                     # 不复权数据
  python main.py data update -s RB -a 后复权                    # 后复权数据（默认）
  python main.py data update -f 60m                             # 小时数据
  python main.py data update --no-incremental                   # 全量更新
  python main.py data status                                    # 查看数据状态
  python main.py data info -f 1d                                # 查看数据详情
  python main.py data report                                    # 生成详细报告
  python main.py data save-for-ai                               # 生成AI可读的状态文件

  # 日期支持格式: 20200101, 2020-01-01, 今天, 昨天, 最近一年, 3年前, 年初, 去年
  # 复权方式: 889/后复权(默认), 88/不复权

  # 因子管理
  python main.py factor generate "20日动量因子"             # 生成动量因子
  python main.py factor generate "5日RSI" -n my_rsi        # 指定名称
  python main.py factor generate "成交量加权价格偏离"       # VWAP偏离因子
  python main.py factor calculate momentum_20d             # 计算因子值
  python main.py factor calculate my_rsi -s RB,HC,I        # 指定品种
  python main.py factor list                               # 列出所有因子
  python main.py factor get momentum_20d                   # 查看因子详情
  python main.py factor delete momentum_20d                # 删除因子

  # 支持的因子类型: 动量, 均线偏离, 波动率, 成交量, 持仓量, RSI, VWAP, 价格范围

  # 策略管理（开发中）
  python main.py strategy analyze bt_001
        """
    )

    parser.add_argument('--config', default='config.yaml', help='配置文件路径')

    subparsers = parser.add_subparsers(dest='command', help='子命令')

    # ===== 数据管理命令 =====
    parser_data = subparsers.add_parser('data', help='数据管理')
    data_subparsers = parser_data.add_subparsers(dest='data_cmd', help='数据子命令')

    # data update
    parser_data_update = data_subparsers.add_parser('update', help='更新数据')
    parser_data_update.add_argument('--symbols', '-s', type=str,
                                     help='品种列表（逗号分隔），如: RB,HC,I')
    parser_data_update.add_argument('--start', type=str,
                                     help='开始日期，支持: YYYYMMDD, 最近一年, 3年前, 2020年 等')
    parser_data_update.add_argument('--end', type=str,
                                     help='结束日期，支持: YYYYMMDD, 今天, 昨天 等')
    parser_data_update.add_argument('--frequency', '-f', type=str, default='1d',
                                     choices=['1d', '60m', '30m', '15m', '5m', '1m'],
                                     help='数据频率')
    parser_data_update.add_argument('--adjust', '-a', type=str, default='889',
                                     help='复权方式: 889/后复权(默认), 88/不复权')
    parser_data_update.add_argument('--no-incremental', dest='incremental',
                                     action='store_false', default=True,
                                     help='禁用增量更新，进行全量更新')

    # data status
    parser_data_status = data_subparsers.add_parser('status', help='查看数据状态')

    # data info
    parser_data_info = data_subparsers.add_parser('info', help='查看数据详情（品种、字段等）')
    parser_data_info.add_argument('--frequency', type=str, default='1d',
                                  help='数据频率')

    # data report
    parser_data_report = data_subparsers.add_parser('report', help='生成详细的数据状态报告')
    parser_data_report.add_argument('--frequency', type=str, default='1d',
                                    help='数据频率')

    # data save-for-ai
    parser_data_ai = data_subparsers.add_parser('save-for-ai', help='生成AI可读的数据状态文件')

    # ===== 因子管理命令 =====
    parser_factor = subparsers.add_parser('factor', help='因子管理')
    factor_subparsers = parser_factor.add_subparsers(dest='factor_cmd', help='因子子命令')

    # factor generate
    parser_factor_gen = factor_subparsers.add_parser('generate', help='生成因子代码')
    parser_factor_gen.add_argument('idea', type=str, help='因子想法描述，如: "20日动量因子"')
    parser_factor_gen.add_argument('--name', '-n', type=str, help='因子名称（可选）')

    # factor calculate
    parser_factor_calc = factor_subparsers.add_parser('calculate', help='计算因子值')
    parser_factor_calc.add_argument('factor_id', type=str, help='因子ID或名称')
    parser_factor_calc.add_argument('--start', type=str, help='开始日期')
    parser_factor_calc.add_argument('--end', type=str, help='结束日期')
    parser_factor_calc.add_argument('--symbols', '-s', type=str, help='品种列表（逗号分隔）')

    # factor list
    parser_factor_list = factor_subparsers.add_parser('list', help='列出所有因子')

    # factor get
    parser_factor_get = factor_subparsers.add_parser('get', help='获取因子详情')
    parser_factor_get.add_argument('factor_id', type=str, help='因子ID或名称')

    # factor delete
    parser_factor_del = factor_subparsers.add_parser('delete', help='删除因子')
    parser_factor_del.add_argument('factor_id', type=str, help='因子ID或名称')

    # ===== 策略管理命令 =====
    parser_strategy = subparsers.add_parser('strategy', help='策略管理（开发中）')

    # 解析参数
    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(1)

    # 执行命令
    try:
        if args.command == 'data':
            if args.data_cmd is None:
                parser_data.print_help()
            else:
                cmd_data(args)
        elif args.command == 'factor':
            if args.factor_cmd is None:
                parser_factor.print_help()
            else:
                cmd_factor(args)
        elif args.command == 'strategy':
            cmd_strategy(args)
    except Exception as e:
        print(f"\n❌ 错误: {e}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
