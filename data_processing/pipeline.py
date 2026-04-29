# 数据处理模块 - 主入口
import os
import logging
from typing import Dict, List, Any, Optional, Tuple

import pandas as pd

from .cleaner import DataCleaner, clean_population_data
from .storage import DataStorage, import_population_data
from spiders.mock_data_generator import MockPopulationDataGenerator

logger = logging.getLogger(__name__)


class DataProcessingPipeline:
    """数据处理完整流程管道"""
    
    def __init__(self, db_config: Optional[Dict[str, Any]] = None):
        """
        初始化数据处理管道
        
        Args:
            db_config: 数据库配置
        """
        self.db_config = db_config
        self.cleaner = DataCleaner()
        self.storage = None
    
    def process(
        self,
        source: str = 'mock',
        source_path: Optional[str] = None,
        regions: Optional[List[str]] = None,
        start_year: int = 2010,
        end_year: int = 2023,
        save_intermediate: bool = True
    ) -> Dict[str, Any]:
        """
        执行完整的数据处理流程
        
        Args:
            source: 数据源类型 ('mock', 'csv', 'json', 'database')
            source_path: 数据源文件路径（对于csv和json类型）
            regions: 目标地区列表
            start_year: 起始年份
            end_year: 结束年份
            save_intermediate: 是否保存中间结果
            
        Returns:
            处理结果统计
        """
        results = {
            'source': source,
            'start_time': pd.Timestamp.now().isoformat(),
            'steps': {}
        }
        
        try:
            # Step 1: 获取原始数据
            logger.info("Step 1: 获取原始数据...")
            raw_data = self._get_raw_data(source, source_path, regions, start_year, end_year)
            results['steps']['extract'] = {
                'record_count': len(raw_data),
                'status': 'success'
            }
            logger.info(f"获取到 {len(raw_data)} 条原始数据")
            
            # Step 2: 数据清洗
            logger.info("Step 2: 数据清洗...")
            cleaned_df, cleaning_stats = self.cleaner.clean(raw_data)
            results['steps']['clean'] = {
                'valid_records': len(cleaned_df),
                'statistics': cleaning_stats,
                'status': 'success'
            }
            logger.info(f"清洗完成，有效数据 {len(cleaned_df)} 条")
            
            # 保存中间结果
            if save_intermediate:
                self._save_intermediate(cleaned_df, source)
            
            # Step 3: 数据存储
            logger.info("Step 3: 数据存储...")
            if not self.storage:
                self.storage = DataStorage(self.db_config)
            
            storage_stats = self.storage.insert_population_data(cleaned_df)
            results['steps']['store'] = {
                'inserted': storage_stats['inserted'],
                'updated': storage_stats['updated'],
                'skipped': storage_stats['skipped'],
                'status': 'success'
            }
            logger.info(f"存储完成: 插入 {storage_stats['inserted']}, 更新 {storage_stats['updated']}")
            
            results['end_time'] = pd.Timestamp.now().isoformat()
            results['status'] = 'success'
            results['summary'] = {
                'total_records': len(raw_data),
                'valid_records': len(cleaned_df),
                'stored_records': storage_stats['inserted'] + storage_stats['updated']
            }
            
        except Exception as e:
            logger.error(f"数据处理失败: {e}")
            results['status'] = 'failed'
            results['error'] = str(e)
            results['end_time'] = pd.Timestamp.now().isoformat()
        
        return results
    
    def _get_raw_data(
        self,
        source: str,
        source_path: Optional[str],
        regions: Optional[List[str]],
        start_year: int,
        end_year: int
    ) -> pd.DataFrame:
        """获取原始数据"""
        if source == 'mock':
            generator = MockPopulationDataGenerator(seed=42)
            data = generator.generate_all_regions_data(
                start_year=start_year,
                end_year=end_year,
                regions=regions
            )
            return pd.DataFrame(data)
        
        elif source == 'csv':
            if not source_path:
                raise ValueError("CSV源需要提供source_path")
            return pd.read_csv(source_path, encoding='utf-8-sig')
        
        elif source == 'json':
            if not source_path:
                raise ValueError("JSON源需要提供source_path")
            return pd.read_json(source_path)
        
        elif source == 'database':
            if not self.storage:
                self.storage = DataStorage(self.db_config)
            return self.storage.get_population_data(
                regions=regions,
                start_year=start_year,
                end_year=end_year
            )
        
        else:
            raise ValueError(f"不支持的数据源类型: {source}")
    
    def _save_intermediate(self, df: pd.DataFrame, source: str):
        """保存中间结果"""
        from config import Config
        
        timestamp = pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')
        filename = f'cleaned_{source}_{timestamp}.csv'
        filepath = os.path.join(Config.CLEANED_DATA_DIR, filename)
        
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        df.to_csv(filepath, index=False, encoding='utf-8-sig')
        logger.info(f"中间结果已保存到: {filepath}")
    
    def close(self):
        """关闭资源"""
        if self.storage:
            self.storage.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


# 便捷函数：运行完整数据处理流程
def run_data_pipeline(
    source: str = 'mock',
    source_path: Optional[str] = None,
    regions: Optional[List[str]] = None,
    start_year: int = 2010,
    end_year: int = 2023,
    db_config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    运行完整的数据处理流程
    
    Args:
        source: 数据源类型
        source_path: 数据源路径
        regions: 目标地区
        start_year: 起始年份
        end_year: 结束年份
        db_config: 数据库配置
        
    Returns:
        处理结果
    """
    with DataProcessingPipeline(db_config) as pipeline:
        return pipeline.process(
            source=source,
            source_path=source_path,
            regions=regions,
            start_year=start_year,
            end_year=end_year
        )


# 测试函数
if __name__ == '__main__':
    import sys
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("=" * 60)
    print("人口普查数据处理管道测试")
    print("=" * 60)
    
    # 测试使用模拟数据
    print("\n1. 测试数据清洗...")
    generator = MockPopulationDataGenerator(seed=42)
    mock_data = generator.generate_all_regions_data(start_year=2020, end_year=2022, regions=['北京市', '上海市'])
    
    cleaner = DataCleaner()
    cleaned_df, stats = cleaner.clean(mock_data)
    
    print(f"   原始数据: {len(mock_data)} 条")
    print(f"   清洗后: {len(cleaned_df)} 条")
    print(f"   清洗统计: {stats}")
    
    print("\n" + "=" * 60)
    print("测试完成！")
    print("=" * 60)
