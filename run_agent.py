"""
量化研究 Agent 交互入口
"""

import sys
import os

# 启用 readline 支持（修复终端输入删除问题）
try:
    import readline
except ImportError:
    pass  # Windows 下可能没有 readline

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def check_environment():
    """检查环境依赖"""
    missing = []

    try:
        import pandas
    except ImportError:
        missing.append("pandas")

    try:
        import numpy
        if numpy.__version__.startswith("2."):
            print(f"⚠️  numpy 版本 {numpy.__version__} 可能有兼容问题")
            print("   建议: pip install numpy==1.26.4")
    except ImportError:
        missing.append("numpy")

    try:
        import langchain_openai
    except ImportError:
        missing.append("langchain-openai")

    if missing:
        print("❌ 缺少依赖:")
        for m in missing:
            print(f"   - {m}")
        print("\n安装方法:")
        print("   pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple")
        sys.exit(1)


def main():
    # 检查环境
    check_environment()

    from core.llm.langchain_client import create_quant_agent
    print("=" * 60)
    print("量化研究 Agent")
    print("=" * 60)
    print("输入自然语言指令，Agent 会自动调用工具完成任务")
    print("输入 'quit' 或 'exit' 退出")
    print("输入 'clear' 清空对话历史")
    print("=" * 60)

    # API Key (优先使用环境变量)
    api_key = os.getenv('DEEPSEEK_API_KEY', 'sk-aa02f2daa6e04c7fb9bb2442426d1f02')

    # 创建 Agent
    agent = create_quant_agent(
        api_key=api_key,
        verbose=True
    )

    print("\n示例指令:")
    print("  - 列出已有的因子")
    print("  - 创建一个10日RSI因子")
    print("  - 用黑色系品种池回测 momentum_20d")
    print("  - 生成因子分析图表")
    print()

    while True:
        try:
            query = input("\n> ").strip()

            if not query:
                continue

            if query.lower() in ['quit', 'exit', 'q']:
                print("再见!")
                break

            if query.lower() == 'clear':
                agent.clear_memory()
                print("对话历史已清空")
                continue

            # 运行 Agent
            print("\n[Agent]")
            response = agent.run(query)
            print(f"\n{response}")

        except KeyboardInterrupt:
            print("\n再见!")
            break
        except Exception as e:
            print(f"\n错误: {e}")


if __name__ == "__main__":
    main()
