# 数据清洗模块
import os
import logging
from typing import Dict, List, Any, Optional, Union, Tuple
from datetime import datetime

import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


class DataCleaner:
    """人口普查数据清洗器"""
    
    # 字段类型定义
    FIELD_TYPES = {
        'region_name': 'str',
        'region_code': 'str',
        'year': 'int',
        'population_total': 'int',
        'household_registration_pop': 'int',
        'permanent_resident_pop': 'int',
        'age_0_14': 'int',
        'age_15_64': 'int',
        'age_65_plus': 'int',
        'male_population': 'int',
        'female_population': 'int',
        'urban_population': 'int',
        'rural_population': 'int',
        'dependency_ratio': 'float',
        'aging_index': 'float',
        'sex_ratio': 'float',
        'urbanization_rate': 'float',
    }
    
    # 合理值范围定义
    VALUE_RANGES = {
        'year': (2000, 2030),
        'population_total': (0, 2_000_000_000),
        'household_registration_pop': (0, 2_000_000_000),
        'permanent_resident_pop': (0, 2_000_000_000),
        'age_0_14': (0, 500_000_000),
        'age_15_64': (0, 1_500_000_000),
        'age_65_plus': (0, 500_000_000),
        'male_population': (0, 1_500_000_000),
        'female_population': (0, 1_500_000_000),
        'urban_population': (0, 1_500_000_000),
        'rural_population': (0, 1_500_000_000),
        'dependency_ratio': (0, 200),
        'aging_index': (0, 500),
        'sex_ratio': (80, 150),
        'urbanization_rate': (0, 100),
    }
    
    def __init__(self):
        """初始化数据清洗器"""
        self.cleaning_stats = {
            'total_records': 0,
            'valid_records': 0,
            'invalid_records': 0,
            'missing_values': {},
            'outliers': {},
            'duplicates': 0
        }
    
    def clean(
        self,
        data: Union[pd.DataFrame, List[Dict[str, Any]]],
        cleaning_rules: Optional[Dict[str, Any]] = None
    ) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """
        执行完整的数据清洗流程
        
        Args:
            data: 原始数据（DataFrame或字典列表）
            cleaning_rules: 自定义清洗规则
            
        Returns:
            (清洗后的数据, 清洗统计信息)
        """
        # 转换为DataFrame
        if isinstance(data, list):
            df = pd.DataFrame(data)
        else:
            df = data.copy()
        
        logger.info(f"开始数据清洗，原始数据: {len(df)} 条记录")
        self.cleaning_stats['total_records'] = len(df)
        
        # 1. 转换字段类型
        df = self._convert_field_types(df)
        
        # 2. 处理缺失值
        df = self._handle_missing_values(df, cleaning_rules)
        
        # 3. 处理异常值
        df = self._handle_outliers(df)
        
        # 4. 处理重复数据
        df = self._handle_duplicates(df)
        
        # 5. 计算衍生指标
        df = self._calculate_derived_metrics(df)
        
        # 6. 数据验证
        df = self._validate_data(df)
        
        # 统计有效记录数
        self.cleaning_stats['valid_records'] = len(df)
        self.cleaning_stats['invalid_records'] = (
            self.cleaning_stats['total_records'] - self.cleaning_stats['valid_records']
        )
        
        logger.info(f"数据清洗完成，有效数据: {len(df)} 条记录")
        logger.info(f"清洗统计: {self.cleaning_stats}")
        
        return df, self.cleaning_stats
    
    def _convert_field_types(self, df: pd.DataFrame) -> pd.DataFrame:
        """转换字段类型"""
        logger.info("转换字段类型...")
        
        for column, expected_type in self.FIELD_TYPES.items():
            if column not in df.columns:
                continue
            
            try:
                if expected_type == 'int':
                    # 先处理可能的字符串格式（如带逗号的数字）
                    df[column] = df[column].astype(str).str.replace(',', '').str.replace('，', '')
                    df[column] = pd.to_numeric(df[column], errors='coerce').astype('Int64')
                elif expected_type == 'float':
                    df[column] = df[column].astype(str).str.replace(',', '').str.replace('，', '').str.replace('%', '')
                    df[column] = pd.to_numeric(df[column], errors='coerce')
                elif expected_type == 'str':
                    df[column] = df[column].astype(str).str.strip()
            except Exception as e:
                logger.warning(f"转换字段 {column} 类型失败: {e}")
        
        return df
    
    def _handle_missing_values(
        self,
        df: pd.DataFrame,
        rules: Optional[Dict[str, Any]] = None
    ) -> pd.DataFrame:
        """处理缺失值"""
        logger.info("处理缺失值...")
        
        # 统计缺失值
        missing_stats = df.isnull().sum().to_dict()
        self.cleaning_stats['missing_values'] = {
            k: int(v) for k, v in missing_stats.items() if v > 0
        }
        
        # 默认规则
        default_rules = {
            'region_name': {'method': 'drop_row'},
            'year': {'method': 'drop_row'},
            'population_total': {'method': 'interpolate', 'strategy': 'linear'},
            'household_registration_pop': {'method': 'fill_with', 'value': 0},
            'permanent_resident_pop': {'method': 'interpolate', 'strategy': 'linear'},
            'age_0_14': {'method': 'interpolate', 'strategy': 'linear'},
            'age_15_64': {'method': 'interpolate', 'strategy': 'linear'},
            'age_65_plus': {'method': 'interpolate', 'strategy': 'linear'},
            'male_population': {'method': 'interpolate', 'strategy': 'linear'},
            'female_population': {'method': 'interpolate', 'strategy': 'linear'},
            'urban_population': {'method': 'interpolate', 'strategy': 'linear'},
            'rural_population': {'method': 'interpolate', 'strategy': 'linear'},
        }
        
        # 合并用户规则
        if rules:
            default_rules.update(rules)
        
        # 按地区分组处理（更准确）
        if 'region_name' in df.columns:
            grouped = df.groupby('region_name', group_keys=False)
        else:
            grouped = [(None, df)]
        
        for group_name, group_df in grouped:
            for column, rule in default_rules.items():
                if column not in df.columns:
                    continue
                
                method = rule.get('method', 'keep')
                
                if method == 'drop_row':
                    # 删除关键字段缺失的行
                    df = df.dropna(subset=[column])
                elif method == 'fill_with':
                    # 用指定值填充
                    fill_value = rule.get('value', 0)
                    df[column] = df[column].fillna(fill_value)
                elif method == 'interpolate':
                    # 插值填充
                    strategy = rule.get('strategy', 'linear')
                    # Int64类型不支持interpolate，先转换为float
                    if df[column].dtype == 'Int64':
                        df[column] = df[column].astype('float64')
                    
                    if group_name:
                        # 按地区分组插值
                        mask = df['region_name'] == group_name
                        df.loc[mask, column] = df.loc[mask, column].interpolate(method=strategy)
                    else:
                        df[column] = df[column].interpolate(method=strategy)
                elif method == 'ffill':
                    # 向前填充
                    df[column] = df[column].ffill()
                elif method == 'bfill':
                    # 向后填充
                    df[column] = df[column].bfill()
        
        return df
    
    def _handle_outliers(self, df: pd.DataFrame) -> pd.DataFrame:
        """处理异常值"""
        logger.info("处理异常值...")
        
        outlier_stats = {}
        
        for column, (min_val, max_val) in self.VALUE_RANGES.items():
            if column not in df.columns:
                continue
            
            # 检查超出范围的值
            if df[column].dtype in ['int64', 'float64', 'Int64']:
                outliers = ((df[column] < min_val) | (df[column] > max_val)).sum()
                if outliers > 0:
                    outlier_stats[column] = int(outliers)
                    logger.warning(f"字段 {column} 发现 {outliers} 个异常值")
                    
                    # 将异常值设为NaN，后续由缺失值处理
                    df.loc[(df[column] < min_val) | (df[column] > max_val), column] = np.nan
        
        self.cleaning_stats['outliers'] = outlier_stats
        return df
    
    def _handle_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        """处理重复数据"""
        logger.info("处理重复数据...")
        
        # 按地区和年份去重
        key_columns = ['region_name', 'year']
        existing_keys = [col for col in key_columns if col in df.columns]
        
        if existing_keys:
            initial_count = len(df)
            df = df.drop_duplicates(subset=existing_keys, keep='last')
            duplicate_count = initial_count - len(df)
            
            if duplicate_count > 0:
                self.cleaning_stats['duplicates'] = duplicate_count
                logger.info(f"删除了 {duplicate_count} 条重复记录")
        
        return df
    
    def _calculate_derived_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算衍生指标"""
        logger.info("计算衍生指标...")
        
        # 计算性别比
        if all(col in df.columns for col in ['male_population', 'female_population']):
            mask = (df['female_population'] > 0) & df['sex_ratio'].isna()
            df.loc[mask, 'sex_ratio'] = (
                (df.loc[mask, 'male_population'] / df.loc[mask, 'female_population']) * 100
            ).round(2)
        
        # 计算城镇化率
        if all(col in df.columns for col in ['urban_population', 'population_total']):
            mask = (df['population_total'] > 0) & df['urbanization_rate'].isna()
            df.loc[mask, 'urbanization_rate'] = (
                (df.loc[mask, 'urban_population'] / df.loc[mask, 'population_total']) * 100
            ).round(2)
        
        # 计算抚养比
        if all(col in df.columns for col in ['age_0_14', 'age_15_64', 'age_65_plus']):
            mask = (df['age_15_64'] > 0) & df['dependency_ratio'].isna()
            df.loc[mask, 'dependency_ratio'] = (
                ((df.loc[mask, 'age_0_14'] + df.loc[mask, 'age_65_plus']) / df.loc[mask, 'age_15_64']) * 100
            ).round(2)
        
        # 计算老龄化指数
        if all(col in df.columns for col in ['age_65_plus', 'age_0_14']):
            mask = (df['age_0_14'] > 0) & df['aging_index'].isna()
            df.loc[mask, 'aging_index'] = (
                (df.loc[mask, 'age_65_plus'] / df.loc[mask, 'age_0_14']) * 100
            ).round(2)
        
        # 计算总人口（如果缺失但有性别数据）
        if all(col in df.columns for col in ['male_population', 'female_population', 'population_total']):
            mask = df['population_total'].isna() & df['male_population'].notna() & df['female_population'].notna()
            df.loc[mask, 'population_total'] = df.loc[mask, 'male_population'] + df.loc[mask, 'female_population']
        
        return df
    
    def _validate_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """数据验证"""
        logger.info("执行数据验证...")
        
        # 过滤掉关键字段缺失的记录
        if 'region_name' in df.columns:
            df = df[df['region_name'].notna() & (df['region_name'] != '')]
        
        if 'year' in df.columns:
            df = df[df['year'].notna()]
            df['year'] = df['year'].astype(int)
            df = df[(df['year'] >= 2000) & (df['year'] <= 2030)]
        
        return df
    
    def save_cleaned_data(
        self,
        df: pd.DataFrame,
        filepath: str,
        format: str = 'csv'
    ) -> str:
        """
        保存清洗后的数据
        
        Args:
            df: 清洗后的DataFrame
            filepath: 输出文件路径
            format: 格式（csv, json, excel）
            
        Returns:
            保存的文件路径
        """
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        if format.lower() == 'csv':
            df.to_csv(filepath, index=False, encoding='utf-8-sig')
        elif format.lower() == 'json':
            df.to_json(filepath, orient='records', force_ascii=False, indent=2, default_handler=str)
        elif format.lower() in ['excel', 'xlsx']:
            df.to_excel(filepath, index=False, engine='openpyxl')
        else:
            raise ValueError(f"不支持的格式: {format}")
        
        logger.info(f"清洗后的数据已保存到: {filepath}")
        return filepath
    
    def get_cleaning_report(self) -> Dict[str, Any]:
        """获取清洗报告"""
        return {
            'timestamp': datetime.now().isoformat(),
            'statistics': self.cleaning_stats,
            'field_types': self.FIELD_TYPES,
            'value_ranges': self.VALUE_RANGES
        }


# 便捷函数
def clean_population_data(
    data: Union[pd.DataFrame, List[Dict[str, Any]]],
    output_path: Optional[str] = None
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    便捷函数：清洗人口普查数据
    
    Args:
        data: 原始数据
        output_path: 输出文件路径（可选）
        
    Returns:
        (清洗后的数据, 清洗统计)
    """
    cleaner = DataCleaner()
    df, stats = cleaner.clean(data)
    
    if output_path:
        cleaner.save_cleaned_data(df, output_path)
    
    return df, stats
