#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
人口普查数据可视化分析系统 - 主入口文件

使用方法:
    python main.py              # 启动Web服务器
    python main.py --import     # 导入模拟数据
    python main.py --scheduler  # 启动定时任务调度器
    python main.py --generate   # 生成模拟数据
"""

import os
import sys
import argparse
import logging
from datetime import datetime

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# 确保工作目录正确
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# 导入模块
from config import Config, create_directories
from data_processing.pipeline import DataProcessingPipeline
from data_processing.cleaner import DataCleaner
from data_processing.storage import DataStorage
from visualization.visualizer import PopulationVisualizer
from spiders.mock_data_generator import MockPopulationDataGenerator


def print_banner():
    """打印系统横幅"""
    banner = """
╔══════════════════════════════════════════════════════════════╗
║           人口普查数据可视化分析系统                            ║
║           Population Census Data Visualization System          ║
╠══════════════════════════════════════════════════════════════╣
║  功能模块:                                                      ║
║    • 爬虫模块 (Scrapy + Requests)                              ║
║    • 数据清洗与存储 (Pandas + NumPy + MySQL)                  ║
║    • 可视化分析 (Matplotlib + Plotly + ECharts)               ║
║    • Web应用 (Flask)                                           ║
║    • 定时任务 (APScheduler)                                    ║
╠══════════════════════════════════════════════════════════════╣
║  版本: 1.0.0                                                   ║
║  日期: 2024                                                    ║
╚══════════════════════════════════════════════════════════════╝
"""
    print(banner)


def create_project_structure():
    """创建项目目录结构"""
    logger.info("创建项目目录结构...")
    create_directories()
    logger.info("项目目录结构创建完成")


def import_mock_data(start_year: int = 2010, end_year: int = 2023):
    """
    导入模拟数据
    
    Args:
        start_year: 起始年份
        end_year: 结束年份
    """
    logger.info(f"开始导入模拟数据，年份范围: {start_year}-{end_year}")
    
    # 生成模拟数据
    generator = MockPopulationDataGenerator(seed=42)
    mock_data = generator.generate_all_regions_data(
        start_year=start_year,
        end_year=end_year
    )
    
    logger.info(f"生成了 {len(mock_data)} 条模拟数据")
    
    # 数据清洗
    cleaner = DataCleaner()
    cleaned_df, cleaning_stats = cleaner.clean(mock_data)
    
    logger.info(f"数据清洗完成，有效数据: {len(cleaned_df)} 条")
    logger.info(f"清洗统计: {cleaning_stats}")
    
    # 尝试存储到数据库
    try:
        storage = DataStorage()
        if storage.test_connection():
            logger.info("数据库连接成功，开始存储数据...")
            storage_stats = storage.insert_population_data(cleaned_df)
            logger.info(f"数据存储完成: 插入 {storage_stats['inserted']}, 更新 {storage_stats['updated']}")
        else:
            logger.warning("数据库连接失败，跳过数据库存储")
    except Exception as e:
        logger.warning(f"数据库存储失败: {e}")
    
    # 保存到文件
    from config import Config
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # 保存JSON
    json_path = os.path.join(Config.RAW_DATA_DIR, f'mock_data_{timestamp}.json')
    os.makedirs(os.path.dirname(json_path), exist_ok=True)
    import json
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(mock_data, f, ensure_ascii=False, indent=2, default=str)
    logger.info(f"数据已保存到: {json_path}")
    
    # 保存CSV
    csv_path = os.path.join(Config.CLEANED_DATA_DIR, f'cleaned_data_{timestamp}.csv')
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    cleaned_df.to_csv(csv_path, index=False, encoding='utf-8-sig')
    logger.info(f"清洗后的数据已保存到: {csv_path}")
    
    return {
        'generated_records': len(mock_data),
        'cleaned_records': len(cleaned_df),
        'json_file': json_path,
        'csv_file': csv_path
    }


def generate_charts():
    """生成示例图表"""
    logger.info("开始生成示例图表...")
    
    # 生成模拟数据
    generator = MockPopulationDataGenerator(seed=42)
    data = generator.generate_all_regions_data(start_year=2018, end_year=2023)
    df = pd.DataFrame(data)
    
    # 创建可视化器
    visualizer = PopulationVisualizer()
    
    # 生成趋势图
    logger.info("生成人口趋势图...")
    trend_result = visualizer.plot_population_trend(
        df=df,
        regions=['北京市', '上海市', '广东省'],
        metric='population_total'
    )
    if trend_result.get('status') == 'success':
        logger.info(f"趋势图已保存到: {trend_result['save_path']}")
    
    # 生成人口金字塔
    logger.info("生成人口金字塔图...")
    pyramid_result = visualizer.plot_population_pyramid(
        df=df,
        region_name='北京市',
        year=2023
    )
    if pyramid_result.get('status') == 'success':
        logger.info(f"金字塔图已保存到: {pyramid_result['save_path']}")
    
    # 生成热力图
    logger.info("生成热力图...")
    heatmap_result = visualizer.plot_heatmap(
        df=df,
        metric='urbanization_rate'
    )
    if heatmap_result.get('status') == 'success':
        logger.info(f"热力图已保存到: {heatmap_result['save_path']}")
    
    logger.info("图表生成完成")


def start_web_server():
    """启动Flask Web服务器"""
    print("=" * 60)
    print("启动人口普查数据可视化分析系统 Web 服务器")
    print("=" * 60)
    print(f"服务地址: http://{Config.FlaskConfig.HOST}:{Config.FlaskConfig.PORT}")
    print(f"调试模式: {Config.FlaskConfig.DEBUG}")
    print("=" * 60)
    print("按 Ctrl+C 停止服务器")
    print("=" * 60)
    
    # 导入Flask应用
    from web.app import app
    
    # 启动服务器
    app.run(
        host=Config.FlaskConfig.HOST,
        port=Config.FlaskConfig.PORT,
        debug=Config.FlaskConfig.DEBUG,
        threaded=True
    )


def start_scheduler():
    """启动定时任务调度器"""
    logger.info("启动定时任务调度器...")
    
    from scheduler import get_scheduler, setup_default_jobs
    
    scheduler = get_scheduler()
    setup_default_jobs()
    
    # 显示已设置的任务
    jobs = scheduler.get_jobs()
    logger.info(f"已设置的任务: {len(jobs)} 个")
    for job in jobs:
        logger.info(f"  - {job['id']}: {job['trigger']}")
    
    # 启动调度器
    scheduler.start()
    
    logger.info("定时任务调度器已启动，按 Ctrl+C 停止")
    
    try:
        # 保持主线程运行
        import time
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("收到停止信号，正在关闭调度器...")
        scheduler.shutdown()
        logger.info("调度器已关闭")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='人口普查数据可视化分析系统',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例用法:
  python main.py                    # 启动Web服务器
  python main.py --import           # 导入模拟数据
  python main.py --import --start-year 2015 --end-year 2023
  python main.py --generate-charts  # 生成示例图表
  python main.py --scheduler        # 启动定时任务调度器
  python main.py --init             # 初始化项目结构
        '''
    )
    
    parser.add_argument('--init', action='store_true',
                        help='初始化项目目录结构')
    parser.add_argument('--import', dest='import_data', action='store_true',
                        help='导入模拟数据')
    parser.add_argument('--start-year', type=int, default=2010,
                        help='起始年份 (默认: 2010)')
    parser.add_argument('--end-year', type=int, default=2023,
                        help='结束年份 (默认: 2023)')
    parser.add_argument('--generate-charts', action='store_true',
                        help='生成示例图表')
    parser.add_argument('--scheduler', action='store_true',
                        help='启动定时任务调度器')
    parser.add_argument('--web', action='store_true', default=True,
                        help='启动Web服务器 (默认)')
    parser.add_argument('--no-web', action='store_true',
                        help='不启动Web服务器')
    
    args = parser.parse_args()
    
    # 打印横幅
    print_banner()
    
    # 创建项目结构
    create_project_structure()
    
    # 执行命令
    if args.import_data:
        import_mock_data(
            start_year=args.start_year,
            end_year=args.end_year
        )
    
    if args.generate_charts:
        generate_charts()
    
    if args.scheduler:
        start_scheduler()
    elif not args.no_web:
        # 默认启动Web服务器
        start_web_server()


if __name__ == '__main__':
    import pandas as pd
    main()
