#!/usr/bin/env python3
"""测试修改后的数据清洗和数据库存储模块"""
import os
import sys
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def test_numpy_data_cleaner():
    """测试使用NumPy向量化的数据清洗器"""
    logger.info("=" * 60)
    logger.info("测试1: NumPy向量化数据清洗器")
    logger.info("=" * 60)
    
    import pandas as pd
    import numpy as np
    from data_processing.cleaner import DataCleaner
    
    test_data = [
        {'region_name': '北京市', 'year': 2020, 'population_total': 21540000, 'male_population': 11200000, 'female_population': 10340000, 'urbanization_rate': 87.5},
        {'region_name': '北京市', 'year': 2021, 'population_total': 21890000, 'male_population': 11350000, 'female_population': 10540000, 'urbanization_rate': 88.0},
        {'region_name': '北京市', 'year': 2022, 'population_total': None, 'male_population': 11400000, 'female_population': 10600000, 'urbanization_rate': 88.5},
        {'region_name': '上海市', 'year': 2020, 'population_total': 24870000, 'male_population': 13000000, 'female_population': 11870000, 'urbanization_rate': 150.0},
        {'region_name': '上海市', 'year': 2021, 'population_total': 24900000, 'male_population': None, 'female_population': 11900000, 'urbanization_rate': 89.5},
        {'region_name': '', 'year': 2022, 'population_total': 1000000, 'male_population': 500000, 'female_population': 500000, 'urbanization_rate': 50.0},
    ]
    
    df = pd.DataFrame(test_data)
    logger.info(f"原始数据: {len(df)} 条记录")
    logger.info(f"\n原始数据:\n{df}")
    
    cleaner = DataCleaner()
    cleaned_df, stats = cleaner.clean(df)
    
    logger.info(f"\n清洗后数据: {len(cleaned_df)} 条记录")
    logger.info(f"\n清洗后数据:\n{cleaned_df}")
    logger.info(f"\n清洗统计: {stats}")
    
    assert len(cleaned_df) == 5, f"期望5条有效记录，实际{len(cleaned_df)}条"
    
    beijing_2022 = cleaned_df[(cleaned_df['region_name'] == '北京市') & (cleaned_df['year'] == 2022)]
    assert not beijing_2022.empty and not pd.isna(beijing_2022['population_total'].iloc[0]), "2022年北京总人口应该被插值填充"
    
    assert 'sex_ratio' in cleaned_df.columns, "应该计算性别比"
    assert 'urbanization_rate' in cleaned_df.columns, "应该有城镇化率"
    
    shanghai_2020 = cleaned_df[(cleaned_df['region_name'] == '上海市') & (cleaned_df['year'] == 2020)]
    assert not shanghai_2020.empty and pd.isna(shanghai_2020['urbanization_rate'].iloc[0]), "异常的城镇化率应该被设为NaN"
    
    logger.info("✓ 数据清洗器测试通过!")
    return True


def test_sqlite_storage():
    """测试SQLite数据库存储"""
    logger.info("\n" + "=" * 60)
    logger.info("测试2: SQLite数据库存储")
    logger.info("=" * 60)
    
    import pandas as pd
    import numpy as np
    
    db_path = os.path.join(os.path.dirname(__file__), 'data', 'test_population.db')
    
    if os.path.exists(db_path):
        os.remove(db_path)
        logger.info(f"删除旧测试数据库: {db_path}")
    
    from data_processing.storage import DataStorage
    
    try:
        storage = DataStorage({
            'db_type': 'sqlite',
            'sqlite_path': db_path
        })
        
        logger.info(f"✓ SQLite数据库连接成功: {db_path}")
        logger.info(f"数据库类型: {storage.db_type}")
        
        test_regions = [
            {'region_code': '110000', 'region_name': '北京市'},
            {'region_code': '310000', 'region_name': '上海市'},
            {'region_code': '440000', 'region_name': '广东省'},
        ]
        
        for region in test_regions:
            region_id = storage.insert_region(region)
            logger.info(f"插入地区: {region['region_name']}, ID: {region_id}")
        
        regions = storage.get_all_regions()
        logger.info(f"\n所有地区:\n{regions}")
        assert len(regions) == 3, f"期望3个地区，实际{len(regions)}个"
        
        population_data = pd.DataFrame([
            {'region_name': '北京市', 'year': 2020, 'population_total': 21540000, 'male_population': 11200000, 'female_population': 10340000, 'urbanization_rate': 87.5},
            {'region_name': '北京市', 'year': 2021, 'population_total': 21890000, 'male_population': 11350000, 'female_population': 10540000, 'urbanization_rate': 88.0},
            {'region_name': '上海市', 'year': 2020, 'population_total': 24870000, 'male_population': 13000000, 'female_population': 11870000, 'urbanization_rate': 89.3},
            {'region_name': '广东省', 'year': 2020, 'population_total': 126010000, 'male_population': 66870000, 'female_population': 59140000, 'urbanization_rate': 74.15},
        ])
        
        stats = storage.insert_population_data(population_data)
        logger.info(f"\n数据插入结果: {stats}")
        assert stats['inserted'] == 4, f"期望插入4条，实际{stats['inserted']}条"
        
        data = storage.get_population_data()
        logger.info(f"\n查询所有数据:\n{data}")
        assert len(data) == 4, f"期望4条数据，实际{len(data)}条"
        
        beijing_data = storage.get_population_data(regions=['北京市'])
        logger.info(f"\n查询北京市数据:\n{beijing_data}")
        assert len(beijing_data) == 2, f"期望北京2条数据，实际{len(beijing_data)}条"
        
        years = storage.get_available_years()
        logger.info(f"\n可用年份: {years}")
        assert 2020 in years and 2021 in years, "应该包含2020和2021年"
        
        regions_list = storage.get_available_regions()
        logger.info(f"可用地区: {regions_list}")
        assert '北京市' in regions_list, "应该包含北京市"
        
        db_stats = storage.get_statistics()
        logger.info(f"\n数据库统计: {db_stats}")
        
        storage.close()
        logger.info("\n✓ SQLite数据库测试通过!")
        
        if os.path.exists(db_path):
            os.remove(db_path)
            logger.info(f"清理测试数据库: {db_path}")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ SQLite数据库测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_config():
    """测试配置文件"""
    logger.info("\n" + "=" * 60)
    logger.info("测试3: 配置文件")
    logger.info("=" * 60)
    
    from config import Config
    
    logger.info(f"默认数据库类型: {Config.DatabaseConfig.DB_TYPE}")
    logger.info(f"SQLite数据库路径: {Config.DatabaseConfig.SQLite_DB_PATH}")
    logger.info(f"连接URL: {Config.DatabaseConfig.get_connection_url()}")
    logger.info(f"是否SQLite: {Config.DatabaseConfig.is_sqlite()}")
    logger.info(f"是否MySQL: {Config.DatabaseConfig.is_mysql()}")
    
    assert Config.DatabaseConfig.DB_TYPE == 'sqlite', "默认应该是SQLite"
    assert Config.DatabaseConfig.is_sqlite(), "is_sqlite应该返回True"
    assert 'sqlite:///' in Config.DatabaseConfig.get_connection_url(), "连接URL应该包含sqlite:///"
    
    logger.info("\n✓ 配置文件测试通过!")
    return True


def run_all_tests():
    """运行所有测试"""
    logger.info("\n" + "=" * 60)
    logger.info("人口普查数据系统 - 修改后测试套件")
    logger.info("=" * 60)
    
    results = {}
    
    try:
        results['NumPy数据清洗器'] = test_numpy_data_cleaner()
    except Exception as e:
        logger.error(f"NumPy数据清洗器测试异常: {e}")
        import traceback
        traceback.print_exc()
        results['NumPy数据清洗器'] = False
    
    try:
        results['配置文件'] = test_config()
    except Exception as e:
        logger.error(f"配置文件测试异常: {e}")
        results['配置文件'] = False
    
    try:
        results['SQLite数据库'] = test_sqlite_storage()
    except Exception as e:
        logger.error(f"SQLite数据库测试异常: {e}")
        import traceback
        traceback.print_exc()
        results['SQLite数据库'] = False
    
    logger.info("\n" + "=" * 60)
    logger.info("测试结果汇总")
    logger.info("=" * 60)
    
    all_passed = True
    for name, status in results.items():
        status_str = "PASS" if status else "FAIL"
        logger.info(f"  {name}: {status_str}")
        if not status:
            all_passed = False
    
    if all_passed:
        logger.info("\n✓ 所有测试通过!")
    else:
        logger.error("\n✗ 部分测试失败!")
    
    return all_passed


if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)
