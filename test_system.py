#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
人口普查数据可视化分析系统 - 测试脚本

用于验证系统各模块的功能是否正常工作。
"""

import os
import sys
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 确保工作目录正确
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def test_imports():
    """测试模块导入"""
    logger.info("=" * 60)
    logger.info("测试1: 模块导入测试")
    logger.info("=" * 60)
    
    errors = []
    
    try:
        from config import Config, create_directories
        logger.info("  ✓ config 模块导入成功")
    except Exception as e:
        logger.error(f"  ✗ config 模块导入失败: {e}")
        errors.append(f"config: {e}")
    
    try:
        from spiders.mock_data_generator import MockPopulationDataGenerator
        logger.info("  ✓ spiders.mock_data_generator 模块导入成功")
    except Exception as e:
        logger.error(f"  ✗ spiders.mock_data_generator 模块导入失败: {e}")
        errors.append(f"mock_data_generator: {e}")
    
    try:
        from data_processing.cleaner import DataCleaner
        logger.info("  ✓ data_processing.cleaner 模块导入成功")
    except Exception as e:
        logger.error(f"  ✗ data_processing.cleaner 模块导入失败: {e}")
        errors.append(f"cleaner: {e}")
    
    try:
        from data_processing.storage import DataStorage
        logger.info("  ✓ data_processing.storage 模块导入成功")
    except Exception as e:
        logger.error(f"  ✗ data_processing.storage 模块导入失败: {e}")
        errors.append(f"storage: {e}")
    
    try:
        from visualization.visualizer import PopulationVisualizer
        logger.info("  ✓ visualization.visualizer 模块导入成功")
    except Exception as e:
        logger.error(f"  ✗ visualization.visualizer 模块导入失败: {e}")
        errors.append(f"visualizer: {e}")
    
    try:
        from scheduler.task_scheduler import SchedulerManager, DataUpdateTask, ReportGenerator
        logger.info("  ✓ scheduler.task_scheduler 模块导入成功")
    except Exception as e:
        logger.error(f"  ✗ scheduler.task_scheduler 模块导入失败: {e}")
        errors.append(f"task_scheduler: {e}")
    
    try:
        from web.app import app
        logger.info("  ✓ web.app 模块导入成功")
    except Exception as e:
        logger.error(f"  ✗ web.app 模块导入失败: {e}")
        errors.append(f"app: {e}")
    
    if errors:
        logger.error(f"\n  导入测试失败，共 {len(errors)} 个错误")
        return False
    else:
        logger.info("\n  ✓ 所有模块导入成功")
        return True


def test_data_generator():
    """测试模拟数据生成器"""
    logger.info("\n" + "=" * 60)
    logger.info("测试2: 模拟数据生成器测试")
    logger.info("=" * 60)
    
    try:
        from spiders.mock_data_generator import MockPopulationDataGenerator
        import pandas as pd
        
        # 创建生成器
        generator = MockPopulationDataGenerator(seed=42)
        logger.info("  ✓ MockPopulationDataGenerator 实例化成功")
        
        # 生成单条数据
        sample_data = generator.generate_region_data('北京市', 2023)
        logger.info(f"  ✓ 单条数据生成成功: {sample_data['region_name']} {sample_data['year']}年")
        logger.info(f"    总人口: {sample_data['population_total']:,}")
        logger.info(f"    城镇化率: {sample_data['urbanization_rate']}%")
        logger.info(f"    性别比: {sample_data['sex_ratio']}")
        
        # 生成多条数据
        all_data = generator.generate_all_regions_data(
            start_year=2020,
            end_year=2023,
            regions=['北京市', '上海市', '广东省']
        )
        logger.info(f"  ✓ 批量数据生成成功，共 {len(all_data)} 条记录")
        
        # 转换为DataFrame
        df = generator.to_dataframe(all_data)
        logger.info(f"  ✓ DataFrame 转换成功，形状: {df.shape}")
        
        # 验证数据完整性
        required_fields = ['region_name', 'year', 'population_total', 'urbanization_rate', 'sex_ratio']
        missing_fields = [f for f in required_fields if f not in df.columns]
        if missing_fields:
            logger.error(f"  ✗ 缺少关键字段: {missing_fields}")
            return False
        
        logger.info("  ✓ 数据完整性验证通过")
        
        return True
        
    except Exception as e:
        logger.error(f"  ✗ 数据生成器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_data_cleaner():
    """测试数据清洗器"""
    logger.info("\n" + "=" * 60)
    logger.info("测试3: 数据清洗器测试")
    logger.info("=" * 60)
    
    try:
        from spiders.mock_data_generator import MockPopulationDataGenerator
        from data_processing.cleaner import DataCleaner
        import pandas as pd
        import numpy as np
        
        # 生成测试数据
        generator = MockPopulationDataGenerator(seed=42)
        raw_data = generator.generate_all_regions_data(
            start_year=2020,
            end_year=2023,
            regions=['北京市', '上海市']
        )
        df = pd.DataFrame(raw_data)
        logger.info(f"  ✓ 原始数据准备完成，共 {len(df)} 条记录")
        
        # 人为添加一些脏数据用于测试
        df.loc[0, 'population_total'] = None  # 缺失值
        df.loc[1, 'urbanization_rate'] = 150  # 异常值（超过100%）
        logger.info("  ✓ 添加测试脏数据")
        
        # 创建清洗器
        cleaner = DataCleaner()
        logger.info("  ✓ DataCleaner 实例化成功")
        
        # 执行清洗
        cleaned_df, stats = cleaner.clean(df)
        logger.info(f"  ✓ 数据清洗完成")
        logger.info(f"    原始记录数: {stats['total_records']}")
        logger.info(f"    有效记录数: {stats['valid_records']}")
        logger.info(f"    缺失值: {stats['missing_values']}")
        logger.info(f"    异常值: {stats['outliers']}")
        
        # 验证清洗结果
        if len(cleaned_df) == 0:
            logger.error("  ✗ 清洗后数据为空")
            return False
        
        # 验证没有无效的城镇化率
        if 'urbanization_rate' in cleaned_df.columns:
            invalid_urban = cleaned_df[
                (cleaned_df['urbanization_rate'] < 0) | 
                (cleaned_df['urbanization_rate'] > 100)
            ]
            if len(invalid_urban) > 0:
                logger.warning(f"  ⚠ 仍然存在 {len(invalid_urban)} 条无效城镇化率数据")
        
        logger.info("  ✓ 数据清洗器测试通过")
        return True
        
    except Exception as e:
        logger.error(f"  ✗ 数据清洗器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_visualizer():
    """测试可视化器"""
    logger.info("\n" + "=" * 60)
    logger.info("测试4: 可视化器测试")
    logger.info("=" * 60)
    
    try:
        from spiders.mock_data_generator import MockPopulationDataGenerator
        from visualization.visualizer import PopulationVisualizer
        import pandas as pd
        
        # 生成测试数据
        generator = MockPopulationDataGenerator(seed=42)
        raw_data = generator.generate_all_regions_data(
            start_year=2018,
            end_year=2023,
            regions=['北京市', '上海市', '广东省', '江苏省', '浙江省']
        )
        df = pd.DataFrame(raw_data)
        logger.info(f"  ✓ 测试数据准备完成，共 {len(df)} 条记录")
        
        # 创建可视化器
        visualizer = PopulationVisualizer(
            output_dir='data/test_exports'
        )
        logger.info("  ✓ PopulationVisualizer 实例化成功")
        
        # 测试趋势图
        logger.info("  测试趋势图生成...")
        trend_result = visualizer.plot_population_trend(
            df=df,
            regions=['北京市', '上海市', '广东省'],
            metric='population_total'
        )
        
        if trend_result.get('status') == 'success':
            logger.info(f"  ✓ 趋势图生成成功: {trend_result['save_path']}")
        else:
            logger.error(f"  ✗ 趋势图生成失败: {trend_result.get('message')}")
            return False
        
        # 测试人口金字塔
        logger.info("  测试人口金字塔图生成...")
        pyramid_result = visualizer.plot_population_pyramid(
            df=df,
            region_name='北京市',
            year=2023
        )
        
        if pyramid_result.get('status') == 'success':
            logger.info(f"  ✓ 人口金字塔图生成成功: {pyramid_result['save_path']}")
        else:
            logger.warning(f"  ⚠ 人口金字塔图生成: {pyramid_result.get('message')}")
        
        # 测试热力图
        logger.info("  测试热力图生成...")
        heatmap_result = visualizer.plot_heatmap(
            df=df,
            metric='urbanization_rate'
        )
        
        if heatmap_result.get('status') == 'success':
            logger.info(f"  ✓ 热力图生成成功: {heatmap_result['save_path']}")
        else:
            logger.warning(f"  ⚠ 热力图生成: {heatmap_result.get('message')}")
        
        logger.info("  ✓ 可视化器测试通过")
        return True
        
    except Exception as e:
        logger.error(f"  ✗ 可视化器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_scheduler():
    """测试定时任务调度器"""
    logger.info("\n" + "=" * 60)
    logger.info("测试5: 定时任务调度器测试")
    logger.info("=" * 60)
    
    try:
        from scheduler.task_scheduler import SchedulerManager, DataUpdateTask, ReportGenerator
        import pandas as pd
        
        # 测试SchedulerManager
        scheduler = SchedulerManager()
        logger.info("  ✓ SchedulerManager 实例化成功")
        
        # 测试DataUpdateTask
        update_task = DataUpdateTask()
        logger.info("  ✓ DataUpdateTask 实例化成功")
        
        # 执行数据更新测试
        result = update_task.execute(use_mock=True)
        logger.info(f"  ✓ 数据更新任务执行完成")
        logger.info(f"    状态: {result['status']}")
        logger.info(f"    生成记录数: {result['details'].get('generated_records', 'N/A')}")
        logger.info(f"    清洗记录数: {result['details'].get('cleaned_records', 'N/A')}")
        
        # 测试ReportGenerator
        from spiders.mock_data_generator import MockPopulationDataGenerator
        generator = MockPopulationDataGenerator(seed=42)
        data = generator.generate_all_regions_data(start_year=2020, end_year=2023)
        df = pd.DataFrame(data)
        
        report_gen = ReportGenerator(output_dir='data/test_exports')
        logger.info("  ✓ ReportGenerator 实例化成功")
        
        # 生成测试报表
        report_result = report_gen.generate_daily_report(df)
        logger.info(f"  ✓ 日报表生成完成")
        logger.info(f"    生成文件数: {len(report_result['files'])}")
        logger.info(f"    记录数: {report_result['summary'].get('total_records', 'N/A')}")
        
        logger.info("  ✓ 定时任务调度器测试通过")
        return True
        
    except Exception as e:
        logger.error(f"  ✗ 定时任务调度器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_flask_app():
    """测试Flask应用"""
    logger.info("\n" + "=" * 60)
    logger.info("测试6: Flask应用测试")
    logger.info("=" * 60)
    
    try:
        from web.app import app
        
        # 创建测试客户端
        client = app.test_client()
        logger.info("  ✓ Flask 测试客户端创建成功")
        
        # 测试健康检查接口
        logger.info("  测试健康检查接口...")
        response = client.get('/api/health')
        assert response.status_code == 200
        data = response.get_json()
        assert data.get('success') == True
        logger.info(f"  ✓ 健康检查接口响应: {data}")
        
        # 测试指标接口
        logger.info("  测试指标接口...")
        response = client.get('/api/metrics')
        assert response.status_code == 200
        data = response.get_json()
        assert data.get('success') == True
        logger.info(f"  ✓ 指标接口返回 {data.get('count', 0)} 个指标")
        
        # 测试首页
        logger.info("  测试首页...")
        response = client.get('/')
        assert response.status_code == 200
        logger.info("  ✓ 首页响应成功")
        
        # 测试其他页面
        pages = ['/dashboard', '/trend', '/pyramid', '/distribution', '/compare', '/data', '/export']
        for page in pages:
            logger.info(f"  测试页面 {page}...")
            response = client.get(page)
            assert response.status_code == 200
        
        logger.info("  ✓ Flask应用测试通过")
        return True
        
    except Exception as e:
        logger.error(f"  ✗ Flask应用测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_all_tests():
    """运行所有测试"""
    print("\n" + "=" * 70)
    print("  人口普查数据可视化分析系统 - 测试套件")
    print("=" * 70)
    
    results = {}
    
    # 运行所有测试
    results['imports'] = test_imports()
    results['data_generator'] = test_data_generator()
    results['data_cleaner'] = test_data_cleaner()
    results['visualizer'] = test_visualizer()
    results['scheduler'] = test_scheduler()
    results['flask_app'] = test_flask_app()
    
    # 汇总结果
    print("\n" + "=" * 70)
    print("  测试结果汇总")
    print("=" * 70)
    
    test_names = {
        'imports': '模块导入测试',
        'data_generator': '数据生成器测试',
        'data_cleaner': '数据清洗器测试',
        'visualizer': '可视化器测试',
        'scheduler': '定时任务调度器测试',
        'flask_app': 'Flask应用测试'
    }
    
    passed = 0
    failed = 0
    
    for key, name in test_names.items():
        status = "✓ 通过" if results[key] else "✗ 失败"
        print(f"  {name}: {status}")
        if results[key]:
            passed += 1
        else:
            failed += 1
    
    print("-" * 70)
    print(f"  总计: {passed} 通过, {failed} 失败")
    print("=" * 70)
    
    if failed == 0:
        print("\n  ✓ 所有测试通过！系统可以正常运行。")
        print("\n  启动方式:")
        print("    python main.py                    # 启动Web服务器")
        print("    python main.py --import           # 导入模拟数据")
        print("    python main.py --generate-charts  # 生成示例图表")
        print("    python main.py --scheduler        # 启动定时任务调度器")
    else:
        print(f"\n  ✗ 有 {failed} 个测试失败，请检查错误信息。")
    
    return failed == 0


if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)
