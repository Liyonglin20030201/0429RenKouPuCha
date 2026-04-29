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
        if isinstance(data, list):
            df = pd.DataFrame(data)
        else:
            df = data.copy()
        
        logger.info(f"开始数据清洗，原始数据: {len(df)} 条记录")
        self.cleaning_stats['total_records'] = len(df)
        
        df = self._convert_field_types(df)
        
        df = self._handle_missing_values_numpy(df, cleaning_rules)
        
        df = self._handle_outliers_numpy(df)
        
        df = self._handle_duplicates_numpy(df)
        
        df = self._calculate_derived_metrics_numpy(df)
        
        df = self._validate_data(df)
        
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
                    df[column] = df[column].astype(str).str.replace(',', '').str.replace('，', '')
                    df[column] = pd.to_numeric(df[column], errors='coerce')
                elif expected_type == 'float':
                    df[column] = df[column].astype(str).str.replace(',', '').str.replace('，', '').str.replace('%', '')
                    df[column] = pd.to_numeric(df[column], errors='coerce')
                elif expected_type == 'str':
                    df[column] = df[column].astype(str).str.strip()
            except Exception as e:
                logger.warning(f"转换字段 {column} 类型失败: {e}")
        
        return df
    
    def _handle_missing_values_numpy(
        self,
        df: pd.DataFrame,
        rules: Optional[Dict[str, Any]] = None
    ) -> pd.DataFrame:
        """
        使用 NumPy 向量化运算处理缺失值
        
        核心优化点：
        1. 使用 np.isnan() 向量化检测缺失值
        2. 使用 np.where() 向量化条件填充
        3. 使用 np.interp() 向量化线性插值
        """
        logger.info("处理缺失值（NumPy向量化优化）...")
        
        data = df.to_dict('list')
        array_data = {}
        for col in data:
            try:
                if col in ['region_name', 'region_code', 'data_source', 'data_quality']:
                    array_data[col] = np.array(data[col], dtype=object)
                else:
                    array_data[col] = np.array(data[col], dtype=np.float64)
            except:
                array_data[col] = np.array(data[col], dtype=object)
        
        missing_stats = {}
        for col in array_data:
            if col in ['region_name', 'region_code']:
                mask = np.array([x is None or (isinstance(x, str) and x.strip() == '') or (isinstance(x, str) and x.lower() == 'nan') for x in array_data[col]], dtype=bool)
            else:
                try:
                    mask = np.isnan(array_data[col])
                except:
                    mask = np.array([False] * len(array_data[col]))
            
            missing_count = np.sum(mask)
            if missing_count > 0:
                missing_stats[col] = int(missing_count)
        
        self.cleaning_stats['missing_values'] = missing_stats
        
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
        
        if rules:
            default_rules.update(rules)
        
        rows_to_drop = np.zeros(len(df), dtype=bool)
        
        for column, rule in default_rules.items():
            if column not in array_data:
                continue
            
            method = rule.get('method', 'keep')
            
            if method == 'drop_row':
                if column in ['region_name', 'region_code']:
                    mask = np.array([
                        x is None or (isinstance(x, str) and x.strip() == '') or 
                        (isinstance(x, str) and x.lower() == 'nan')
                        for x in array_data[column]
                    ], dtype=bool)
                else:
                    try:
                        mask = np.isnan(array_data[column])
                    except:
                        mask = np.zeros(len(df), dtype=bool)
                
                rows_to_drop = np.logical_or(rows_to_drop, mask)
            
            elif method == 'fill_with':
                fill_value = rule.get('value', 0)
                if column in ['region_name', 'region_code']:
                    mask = np.array([
                        x is None or (isinstance(x, str) and x.strip() == '') or 
                        (isinstance(x, str) and x.lower() == 'nan')
                        for x in array_data[column]
                    ], dtype=bool)
                    array_data[column] = np.where(mask, fill_value, array_data[column])
                else:
                    try:
                        mask = np.isnan(array_data[column])
                        array_data[column] = np.where(mask, fill_value, array_data[column])
                    except:
                        pass
            
            elif method == 'interpolate':
                if column in ['region_name', 'region_code']:
                    continue
                
                try:
                    col_data = array_data[column]
                    nan_mask = np.isnan(col_data)
                    
                    if np.any(nan_mask):
                        x = np.arange(len(col_data))
                        x_valid = x[~nan_mask]
                        y_valid = col_data[~nan_mask]
                        
                        if len(x_valid) >= 2:
                            y_interp = np.interp(x, x_valid, y_valid)
                            array_data[column] = y_interp
                except Exception as e:
                    logger.warning(f"列 {column} 插值失败: {e}")
        
        if np.any(rows_to_drop):
            logger.info(f"将删除 {int(np.sum(rows_to_drop))} 条缺失关键字段的记录")
            
            for col in array_data:
                array_data[col] = array_data[col][~rows_to_drop]
        
        result_data = {}
        for col in array_data:
            if col in self.FIELD_TYPES:
                expected_type = self.FIELD_TYPES[col]
                if expected_type == 'int':
                    try:
                        result_data[col] = array_data[col].astype(np.float64).round().astype(np.int64)
                    except:
                        result_data[col] = array_data[col]
                elif expected_type == 'float':
                    try:
                        result_data[col] = array_data[col].astype(np.float64)
                    except:
                        result_data[col] = array_data[col]
                else:
                    result_data[col] = array_data[col]
            else:
                result_data[col] = array_data[col]
        
        return pd.DataFrame(result_data)
    
    def _handle_outliers_numpy(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        使用 NumPy 向量化运算处理异常值
        
        核心优化点：
        1. 使用 np.logical_or() 向量化构建异常值掩码
        2. 使用 np.where() 向量化替换异常值为 NaN
        """
        logger.info("处理异常值（NumPy向量化优化）...")
        
        outlier_stats = {}
        
        for column, (min_val, max_val) in self.VALUE_RANGES.items():
            if column not in df.columns:
                continue
            
            try:
                col_data = df[column].values
                
                if np.issubdtype(col_data.dtype, np.number):
                    outlier_mask = np.logical_or(col_data < min_val, col_data > max_val)
                    outlier_count = int(np.sum(outlier_mask))
                    
                    if outlier_count > 0:
                        outlier_stats[column] = outlier_count
                        logger.warning(f"字段 {column} 发现 {outlier_count} 个异常值")
                        
                        df.loc[:, column] = np.where(outlier_mask, np.nan, col_data)
            except Exception as e:
                logger.warning(f"处理列 {column} 异常值时出错: {e}")
        
        self.cleaning_stats['outliers'] = outlier_stats
        return df
    
    def _handle_duplicates_numpy(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        使用 NumPy 向量化运算处理重复数据
        
        核心优化点：
        1. 使用结构化数组和 np.unique() 检测重复
        """
        logger.info("处理重复数据（NumPy向量化优化）...")
        
        key_columns = ['region_name', 'year']
        existing_keys = [col for col in key_columns if col in df.columns]
        
        if not existing_keys or len(df) == 0:
            return df
        
        initial_count = len(df)
        
        try:
            key_data = df[existing_keys].values
            dt = np.dtype([(col, key_data.dtype if np.issubdtype(key_data.dtype, np.number) else object) for col in existing_keys])
            
            if len(existing_keys) == 1:
                structured = np.array([tuple([x]) for x in key_data.flatten()], dtype=dt)
            else:
                structured = np.array([tuple(row) for row in key_data], dtype=dt)
            
            _, unique_indices = np.unique(structured, return_index=True)
            keep_indices = np.sort(unique_indices)
            
            df = df.iloc[keep_indices].reset_index(drop=True)
            
            duplicate_count = initial_count - len(df)
            if duplicate_count > 0:
                self.cleaning_stats['duplicates'] = duplicate_count
                logger.info(f"删除了 {duplicate_count} 条重复记录")
        
        except Exception as e:
            logger.warning(f"NumPy去重失败，使用Pandas方式: {e}")
            initial_count = len(df)
            df = df.drop_duplicates(subset=existing_keys, keep='last').reset_index(drop=True)
            duplicate_count = initial_count - len(df)
            if duplicate_count > 0:
                self.cleaning_stats['duplicates'] = duplicate_count
        
        return df
    
    def _calculate_derived_metrics_numpy(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        使用 NumPy 向量化运算计算衍生指标
        
        核心优化点：
        1. 使用 NumPy 数组进行向量化计算，避免逐行操作
        2. 使用 np.where() 处理条件逻辑
        """
        logger.info("计算衍生指标（NumPy向量化优化）...")
        
        if len(df) == 0:
            return df
        
        if 'sex_ratio' not in df.columns:
            df['sex_ratio'] = np.nan
        
        if all(col in df.columns for col in ['male_population', 'female_population']):
            try:
                male = df['male_population'].values.astype(np.float64)
                female = df['female_population'].values.astype(np.float64)
                sex_ratio = df['sex_ratio'].values.astype(np.float64)
                
                valid_mask = (female > 0) & np.isnan(sex_ratio)
                
                if np.any(valid_mask):
                    sex_ratio[valid_mask] = (male[valid_mask] / female[valid_mask]) * 100
                    df['sex_ratio'] = np.round(sex_ratio, 2)
            except Exception as e:
                logger.warning(f"计算性别比失败: {e}")
        
        if 'urbanization_rate' not in df.columns:
            df['urbanization_rate'] = np.nan
        
        if all(col in df.columns for col in ['urban_population', 'population_total']):
            try:
                urban = df['urban_population'].values.astype(np.float64)
                total = df['population_total'].values.astype(np.float64)
                urban_rate = df['urbanization_rate'].values.astype(np.float64)
                
                valid_mask = (total > 0) & np.isnan(urban_rate)
                
                if np.any(valid_mask):
                    urban_rate[valid_mask] = (urban[valid_mask] / total[valid_mask]) * 100
                    df['urbanization_rate'] = np.round(urban_rate, 2)
            except Exception as e:
                logger.warning(f"计算城镇化率失败: {e}")
        
        if 'dependency_ratio' not in df.columns:
            df['dependency_ratio'] = np.nan
        
        if all(col in df.columns for col in ['age_0_14', 'age_15_64', 'age_65_plus']):
            try:
                age_0_14 = df['age_0_14'].values.astype(np.float64)
                age_15_64 = df['age_15_64'].values.astype(np.float64)
                age_65_plus = df['age_65_plus'].values.astype(np.float64)
                dep_ratio = df['dependency_ratio'].values.astype(np.float64)
                
                valid_mask = (age_15_64 > 0) & np.isnan(dep_ratio)
                
                if np.any(valid_mask):
                    dep_ratio[valid_mask] = ((age_0_14[valid_mask] + age_65_plus[valid_mask]) / age_15_64[valid_mask]) * 100
                    df['dependency_ratio'] = np.round(dep_ratio, 2)
            except Exception as e:
                logger.warning(f"计算抚养比失败: {e}")
        
        if 'aging_index' not in df.columns:
            df['aging_index'] = np.nan
        
        if all(col in df.columns for col in ['age_65_plus', 'age_0_14']):
            try:
                age_65_plus = df['age_65_plus'].values.astype(np.float64)
                age_0_14 = df['age_0_14'].values.astype(np.float64)
                aging_idx = df['aging_index'].values.astype(np.float64)
                
                valid_mask = (age_0_14 > 0) & np.isnan(aging_idx)
                
                if np.any(valid_mask):
                    aging_idx[valid_mask] = (age_65_plus[valid_mask] / age_0_14[valid_mask]) * 100
                    df['aging_index'] = np.round(aging_idx, 2)
            except Exception as e:
                logger.warning(f"计算老龄化指数失败: {e}")
        
        if all(col in df.columns for col in ['male_population', 'female_population', 'population_total']):
            try:
                male = df['male_population'].values.astype(np.float64)
                female = df['female_population'].values.astype(np.float64)
                total = df['population_total'].values.astype(np.float64)
                
                valid_mask = np.isnan(total) & ~np.isnan(male) & ~np.isnan(female)
                
                if np.any(valid_mask):
                    total[valid_mask] = male[valid_mask] + female[valid_mask]
                    df['population_total'] = total
            except Exception as e:
                logger.warning(f"计算总人口失败: {e}")
        
        return df
    
    def _validate_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """数据验证"""
        logger.info("执行数据验证...")
        
        if len(df) == 0:
            return df
        
        if 'region_name' in df.columns:
            try:
                region_vals = df['region_name'].values
                valid_mask = np.array([
                    x is not None and (not isinstance(x, str) or (x.strip() != '' and x.lower() != 'nan'))
                    for x in region_vals
                ], dtype=bool)
                df = df[valid_mask].reset_index(drop=True)
            except:
                pass
        
        if 'year' in df.columns and len(df) > 0:
            try:
                year_vals = df['year'].values.astype(np.float64)
                valid_mask = ~np.isnan(year_vals)
                df = df[valid_mask].reset_index(drop=True)
                
                if len(df) > 0:
                    year_vals = df['year'].values.astype(np.float64)
                    year_valid = (year_vals >= 2000) & (year_vals <= 2030)
                    df = df[year_valid].reset_index(drop=True)
                    
                    if len(df) > 0:
                        df['year'] = df['year'].astype(np.int64)
            except Exception as e:
                logger.warning(f"年份验证失败: {e}")
        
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
