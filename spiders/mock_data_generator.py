# 模拟人口普查数据生成器
import random
import os
import json
from datetime import datetime
from typing import Dict, List, Any

import pandas as pd
import numpy as np


class MockPopulationDataGenerator:
    """模拟人口普查数据生成器"""
    
    # 省份数据配置（基于真实数据的近似值）
    PROVINCE_CONFIG = {
        '北京市': {'base_pop': 21890000, 'growth_rate': 0.005, 'code': '110000'},
        '天津市': {'base_pop': 13730000, 'growth_rate': 0.003, 'code': '120000'},
        '河北省': {'base_pop': 74480000, 'growth_rate': -0.001, 'code': '130000'},
        '山西省': {'base_pop': 34800000, 'growth_rate': -0.002, 'code': '140000'},
        '内蒙古自治区': {'base_pop': 24000000, 'growth_rate': -0.001, 'code': '150000'},
        '辽宁省': {'base_pop': 42290000, 'growth_rate': -0.008, 'code': '210000'},
        '吉林省': {'base_pop': 23750000, 'growth_rate': -0.010, 'code': '220000'},
        '黑龙江省': {'base_pop': 31250000, 'growth_rate': -0.012, 'code': '230000'},
        '上海市': {'base_pop': 24890000, 'growth_rate': 0.002, 'code': '310000'},
        '江苏省': {'base_pop': 85050000, 'growth_rate': 0.001, 'code': '320000'},
        '浙江省': {'base_pop': 65770000, 'growth_rate': 0.006, 'code': '330000'},
        '安徽省': {'base_pop': 61020000, 'growth_rate': -0.002, 'code': '340000'},
        '福建省': {'base_pop': 41870000, 'growth_rate': 0.003, 'code': '350000'},
        '江西省': {'base_pop': 45170000, 'growth_rate': -0.001, 'code': '360000'},
        '山东省': {'base_pop': 101530000, 'growth_rate': -0.001, 'code': '370000'},
        '河南省': {'base_pop': 98720000, 'growth_rate': -0.003, 'code': '410000'},
        '湖北省': {'base_pop': 57750000, 'growth_rate': -0.001, 'code': '420000'},
        '湖南省': {'base_pop': 66040000, 'growth_rate': -0.002, 'code': '430000'},
        '广东省': {'base_pop': 126840000, 'growth_rate': 0.008, 'code': '440000'},
        '广西壮族自治区': {'base_pop': 50270000, 'growth_rate': 0.001, 'code': '450000'},
        '海南省': {'base_pop': 10200000, 'growth_rate': 0.004, 'code': '460000'},
        '重庆市': {'base_pop': 32120000, 'growth_rate': 0.001, 'code': '500000'},
        '四川省': {'base_pop': 83670000, 'growth_rate': -0.001, 'code': '510000'},
        '贵州省': {'base_pop': 38520000, 'growth_rate': -0.001, 'code': '520000'},
        '云南省': {'base_pop': 46900000, 'growth_rate': 0.001, 'code': '530000'},
        '西藏自治区': {'base_pop': 3640000, 'growth_rate': 0.008, 'code': '540000'},
        '陕西省': {'base_pop': 39530000, 'growth_rate': 0.000, 'code': '610000'},
        '甘肃省': {'base_pop': 24900000, 'growth_rate': -0.003, 'code': '620000'},
        '青海省': {'base_pop': 5940000, 'growth_rate': 0.004, 'code': '630000'},
        '宁夏回族自治区': {'base_pop': 7250000, 'growth_rate': 0.005, 'code': '640000'},
        '新疆维吾尔自治区': {'base_pop': 25850000, 'growth_rate': 0.006, 'code': '650000'}
    }
    
    def __init__(self, seed: int = 42):
        """
        初始化生成器
        
        Args:
            seed: 随机种子，确保数据可重现
        """
        random.seed(seed)
        np.random.seed(seed)
    
    def generate_region_data(self, region_name: str, year: int) -> Dict[str, Any]:
        """
        生成单个地区单年的人口数据
        
        Args:
            region_name: 地区名称
            year: 年份
            
        Returns:
            包含人口数据的字典
        """
        config = self.PROVINCE_CONFIG.get(region_name, {
            'base_pop': 50000000,
            'growth_rate': 0.001,
            'code': '000000'
        })
        
        # 计算年份偏移（以2020年为基准）
        year_offset = year - 2020
        
        # 计算总人口（考虑增长率和随机波动）
        base_pop = config['base_pop']
        growth_rate = config['growth_rate']
        
        # 应用复利增长/下降
        population_total = int(base_pop * (1 + growth_rate) ** year_offset)
        
        # 添加随机波动（±2%）
        fluctuation = random.uniform(0.98, 1.02)
        population_total = int(population_total * fluctuation)
        
        # 计算各年龄段人口比例（基于真实统计数据）
        # 假设2020年的年龄结构，随年份变化
        age_0_14_ratio = self._get_age_ratio(0, 14, year)
        age_15_64_ratio = self._get_age_ratio(15, 64, year)
        age_65_plus_ratio = self._get_age_ratio(65, 120, year)
        
        # 归一化
        total_ratio = age_0_14_ratio + age_15_64_ratio + age_65_plus_ratio
        age_0_14_ratio /= total_ratio
        age_15_64_ratio /= total_ratio
        age_65_plus_ratio /= total_ratio
        
        # 计算各年龄段人口
        age_0_14 = int(population_total * age_0_14_ratio)
        age_15_64 = int(population_total * age_15_64_ratio)
        age_65_plus = int(population_total * age_65_plus_ratio)
        
        # 性别比例（女=100，约105左右）
        sex_ratio = random.uniform(102, 108)
        female_population = int(population_total * 100 / (100 + sex_ratio))
        male_population = population_total - female_population
        
        # 城镇化率（随年份增长）
        base_urban_rate = 0.63  # 2020年全国平均
        urban_growth = 0.01 * year_offset  # 每年约增长1个百分点
        urbanization_rate = min(0.9, max(0.3, base_urban_rate + urban_growth + random.uniform(-0.02, 0.02)))
        
        urban_population = int(population_total * urbanization_rate)
        rural_population = population_total - urban_population
        
        # 户籍人口与常住人口的差异
        # 发达地区常住人口大于户籍人口，欠发达地区相反
        household_ratio = random.uniform(0.85, 1.15)
        if region_name in ['北京市', '上海市', '广东省', '浙江省', '江苏省']:
            household_ratio = random.uniform(0.8, 0.95)
        elif region_name in ['河南省', '四川省', '安徽省', '湖南省', '湖北省']:
            household_ratio = random.uniform(1.05, 1.2)
        
        household_registration_pop = int(population_total * household_ratio)
        permanent_resident_pop = population_total
        
        # 计算衍生指标
        if age_15_64 > 0:
            dependency_ratio = round(((age_0_14 + age_65_plus) / age_15_64) * 100, 2)
        else:
            dependency_ratio = None
        
        if age_0_14 > 0:
            aging_index = round((age_65_plus / age_0_14) * 100, 2)
        else:
            aging_index = None
        
        # 随机缺失部分数据（模拟真实情况）
        if random.random() < 0.1:  # 10%概率缺失某字段
            missing_field = random.choice([
                'household_registration_pop', 'age_0_14', 'age_15_64', 'age_65_plus'
            ])
            if missing_field in locals():
                locals()[missing_field] = None
        
        return {
            'region_name': region_name,
            'region_code': config['code'],
            'year': year,
            'population_total': population_total,
            'household_registration_pop': household_registration_pop,
            'permanent_resident_pop': permanent_resident_pop,
            'age_0_14': age_0_14,
            'age_15_64': age_15_64,
            'age_65_plus': age_65_plus,
            'male_population': male_population,
            'female_population': female_population,
            'urban_population': urban_population,
            'rural_population': rural_population,
            'dependency_ratio': dependency_ratio,
            'aging_index': aging_index,
            'sex_ratio': round(sex_ratio, 2),
            'urbanization_rate': round(urbanization_rate * 100, 2),
            'data_source': 'mock_generator',
            'data_quality': 'high',
            'is_estimated': 0
        }
    
    def _get_age_ratio(self, age_min: int, age_max: int, year: int) -> float:
        """
        获取特定年龄段的人口比例（随年份变化）
        
        Args:
            age_min: 最小年龄
            age_max: 最大年龄
            year: 年份
            
        Returns:
            比例值
        """
        # 基于2020年的基准比例
        base_ratios = {
            (0, 14): 0.1795,
            (15, 64): 0.6855,
            (65, 120): 0.1350
        }
        
        base = base_ratios.get((age_min, age_max), 0.5)
        
        # 模拟人口老龄化趋势
        year_offset = year - 2020
        
        if age_min >= 65:
            # 65岁以上人口比例逐年增加
            base += year_offset * 0.005
        elif age_max <= 14:
            # 0-14岁人口比例逐年减少
            base -= year_offset * 0.003
        else:
            # 劳动年龄人口先增后减
            base += min(year_offset * 0.001, 0.02) if year_offset < 5 else 0.02 - (year_offset - 5) * 0.002
        
        # 添加随机波动
        base += random.uniform(-0.01, 0.01)
        
        return max(0.05, min(0.9, base))
    
    def generate_all_regions_data(
        self,
        start_year: int = 2010,
        end_year: int = 2023,
        regions: List[str] = None
    ) -> List[Dict[str, Any]]:
        """
        生成所有地区多年的人口数据
        
        Args:
            start_year: 起始年份
            end_year: 结束年份
            regions: 目标地区列表，为None则生成所有地区
            
        Returns:
            人口数据列表
        """
        if regions is None:
            regions = list(self.PROVINCE_CONFIG.keys())
        
        all_data = []
        
        for region in regions:
            for year in range(start_year, end_year + 1):
                data = self.generate_region_data(region, year)
                all_data.append(data)
        
        return all_data
    
    def to_dataframe(self, data: List[Dict[str, Any]]) -> pd.DataFrame:
        """
        将数据转换为DataFrame
        
        Args:
            data: 人口数据列表
            
        Returns:
            pandas DataFrame
        """
        return pd.DataFrame(data)
    
    def to_json(self, data: List[Dict[str, Any]], filepath: str) -> None:
        """
        将数据保存为JSON文件
        
        Args:
            data: 人口数据列表
            filepath: 输出文件路径
        """
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2, default=str)
    
    def to_csv(self, data: List[Dict[str, Any]], filepath: str) -> None:
        """
        将数据保存为CSV文件
        
        Args:
            data: 人口数据列表
            filepath: 输出文件路径
        """
        df = self.to_dataframe(data)
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        df.to_csv(filepath, index=False, encoding='utf-8-sig')


# 测试生成器
if __name__ == '__main__':
    generator = MockPopulationDataGenerator(seed=42)
    
    # 生成2010-2023年所有省份的数据
    print("生成模拟人口普查数据...")
    data = generator.generate_all_regions_data(start_year=2010, end_year=2023)
    
    print(f"共生成 {len(data)} 条记录")
    
    # 转换为DataFrame查看
    df = generator.to_dataframe(data)
    print("\n数据样例：")
    print(df[['region_name', 'year', 'population_total', 'urbanization_rate']].head())
    
    # 保存数据
    output_dir = os.path.join(os.path.dirname(__file__), '..', 'data', 'raw')
    os.makedirs(output_dir, exist_ok=True)
    
    json_path = os.path.join(output_dir, 'mock_population_data.json')
    csv_path = os.path.join(output_dir, 'mock_population_data.csv')
    
    generator.to_json(data, json_path)
    generator.to_csv(data, csv_path)
    
    print(f"\n数据已保存到：")
    print(f"JSON: {json_path}")
    print(f"CSV: {csv_path}")
