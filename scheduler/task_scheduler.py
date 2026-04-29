# 定时任务调度器
import os
import sys
import logging
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR, EVENT_JOB_MISSED

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import Config
from data_processing.pipeline import DataProcessingPipeline
from data_processing.storage import DataStorage
from visualization.visualizer import PopulationVisualizer
from spiders.mock_data_generator import MockPopulationDataGenerator

logger = logging.getLogger(__name__)


class SchedulerManager:
    """定时任务管理器"""
    
    def __init__(self):
        """初始化定时任务管理器"""
        self.scheduler = BackgroundScheduler()
        self.job_listeners = {}
        self._setup_listeners()
    
    def _setup_listeners(self):
        """设置任务监听器"""
        self.scheduler.add_listener(self._on_job_executed, EVENT_JOB_EXECUTED)
        self.scheduler.add_listener(self._on_job_error, EVENT_JOB_ERROR)
        self.scheduler.add_listener(self._on_job_missed, EVENT_JOB_MISSED)
    
    def _on_job_executed(self, event):
        """任务执行成功回调"""
        logger.info(f"任务执行成功: {event.job_id}")
        if event.job_id in self.job_listeners:
            self.job_listeners[event.job_id]['on_success'](event)
    
    def _on_job_error(self, event):
        """任务执行错误回调"""
        logger.error(f"任务执行失败: {event.job_id}, 错误: {event.exception}")
        if event.job_id in self.job_listeners:
            self.job_listeners[event.job_id]['on_error'](event)
    
    def _on_job_missed(self, event):
        """任务错过回调"""
        logger.warning(f"任务被错过: {event.job_id}")
        if event.job_id in self.job_listeners:
            self.job_listeners[event.job_id]['on_missed'](event)
    
    def add_cron_job(
        self,
        job_id: str,
        func: Callable,
        cron_expression: Dict[str, Any],
        args: tuple = (),
        kwargs: dict = None,
        on_success: Callable = None,
        on_error: Callable = None,
        on_missed: Callable = None
    ):
        """
        添加Cron定时任务
        
        Args:
            job_id: 任务ID
            func: 执行函数
            cron_expression: Cron表达式，如 {'hour': 2, 'minute': 0}
            args: 位置参数
            kwargs: 关键字参数
            on_success: 成功回调
            on_error: 错误回调
            on_missed: 错过回调
        """
        trigger = CronTrigger(**cron_expression)
        
        self.scheduler.add_job(
            func,
            trigger=trigger,
            id=job_id,
            args=args,
            kwargs=kwargs or {},
            replace_existing=True
        )
        
        self.job_listeners[job_id] = {
            'on_success': on_success or (lambda e: None),
            'on_error': on_error or (lambda e: None),
            'on_missed': on_missed or (lambda e: None)
        }
        
        logger.info(f"添加Cron任务: {job_id}, 表达式: {cron_expression}")
    
    def add_interval_job(
        self,
        job_id: str,
        func: Callable,
        interval: Dict[str, int],
        args: tuple = (),
        kwargs: dict = None,
        on_success: Callable = None,
        on_error: Callable = None,
        on_missed: Callable = None
    ):
        """
        添加间隔定时任务
        
        Args:
            job_id: 任务ID
            func: 执行函数
            interval: 间隔时间，如 {'hours': 1}
            args: 位置参数
            kwargs: 关键字参数
            on_success: 成功回调
            on_error: 错误回调
            on_missed: 错过回调
        """
        trigger = IntervalTrigger(**interval)
        
        self.scheduler.add_job(
            func,
            trigger=trigger,
            id=job_id,
            args=args,
            kwargs=kwargs or {},
            replace_existing=True
        )
        
        self.job_listeners[job_id] = {
            'on_success': on_success or (lambda e: None),
            'on_error': on_error or (lambda e: None),
            'on_missed': on_missed or (lambda e: None)
        }
        
        logger.info(f"添加间隔任务: {job_id}, 间隔: {interval}")
    
    def add_once_job(
        self,
        job_id: str,
        func: Callable,
        run_date: datetime = None,
        args: tuple = (),
        kwargs: dict = None
    ):
        """
        添加一次性任务
        
        Args:
            job_id: 任务ID
            func: 执行函数
            run_date: 执行时间，默认为立即执行
            args: 位置参数
            kwargs: 关键字参数
        """
        if run_date is None:
            run_date = datetime.now()
        
        self.scheduler.add_job(
            func,
            'date',
            run_date=run_date,
            id=job_id,
            args=args,
            kwargs=kwargs or {},
            replace_existing=True
        )
        
        logger.info(f"添加一次性任务: {job_id}, 执行时间: {run_date}")
    
    def remove_job(self, job_id: str):
        """移除任务"""
        self.scheduler.remove_job(job_id)
        if job_id in self.job_listeners:
            del self.job_listeners[job_id]
        logger.info(f"移除任务: {job_id}")
    
    def pause_job(self, job_id: str):
        """暂停任务"""
        self.scheduler.pause_job(job_id)
        logger.info(f"暂停任务: {job_id}")
    
    def resume_job(self, job_id: str):
        """恢复任务"""
        self.scheduler.resume_job(job_id)
        logger.info(f"恢复任务: {job_id}")
    
    def get_jobs(self) -> List[Dict[str, Any]]:
        """获取所有任务"""
        jobs = []
        for job in self.scheduler.get_jobs():
            jobs.append({
                'id': job.id,
                'next_run_time': str(job.next_run_time) if job.next_run_time else None,
                'trigger': str(job.trigger)
            })
        return jobs
    
    def start(self):
        """启动调度器"""
        if not self.scheduler.running:
            self.scheduler.start()
            logger.info("定时任务调度器已启动")
    
    def shutdown(self, wait: bool = True):
        """关闭调度器"""
        if self.scheduler.running:
            self.scheduler.shutdown(wait=wait)
            logger.info("定时任务调度器已关闭")


class DataUpdateTask:
    """数据更新任务"""
    
    def __init__(self, db_config: Dict[str, Any] = None):
        """
        初始化数据更新任务
        
        Args:
            db_config: 数据库配置
        """
        self.db_config = db_config
        self.last_update = None
        self.update_history = []
    
    def execute(self, use_mock: bool = True) -> Dict[str, Any]:
        """
        执行数据更新
        
        Args:
            use_mock: 是否使用模拟数据
            
        Returns:
            更新结果
        """
        logger.info(f"开始执行数据更新任务，时间: {datetime.now()}")
        
        result = {
            'start_time': datetime.now().isoformat(),
            'status': 'success',
            'message': '',
            'details': {}
        }
        
        try:
            if use_mock:
                # 使用模拟数据更新
                result['details'] = self._update_with_mock_data()
            else:
                # 执行真实爬虫更新
                result['details'] = self._update_with_crawler()
            
            self.last_update = datetime.now()
            self.update_history.append({
                'timestamp': datetime.now().isoformat(),
                'status': 'success',
                'details': result['details']
            })
            
            result['end_time'] = datetime.now().isoformat()
            result['message'] = '数据更新成功'
            
            logger.info(f"数据更新任务执行完成: {result['details']}")
            
        except Exception as e:
            logger.error(f"数据更新任务执行失败: {e}")
            result['status'] = 'failed'
            result['message'] = str(e)
            result['end_time'] = datetime.now().isoformat()
            
            self.update_history.append({
                'timestamp': datetime.now().isoformat(),
                'status': 'failed',
                'error': str(e)
            })
        
        return result
    
    def _update_with_mock_data(self) -> Dict[str, Any]:
        """使用模拟数据更新"""
        # 生成最近3年的模拟数据
        end_year = datetime.now().year
        start_year = end_year - 3
        
        generator = MockPopulationDataGenerator(seed=int(datetime.now().timestamp() % 10000))
        
        mock_data = generator.generate_all_regions_data(
            start_year=start_year,
            end_year=end_year
        )
        
        # 数据清洗
        from data_processing.cleaner import DataCleaner
        cleaner = DataCleaner()
        cleaned_df, stats = cleaner.clean(mock_data)
        
        # 存储数据
        storage_stats = {}
        try:
            storage = DataStorage(self.db_config)
            if storage.test_connection():
                storage_stats = storage.insert_population_data(cleaned_df)
                storage.close()
        except Exception as e:
            logger.warning(f"无法存储到数据库: {e}")
        
        return {
            'generated_records': len(mock_data),
            'cleaned_records': len(cleaned_df),
            'cleaning_stats': stats,
            'storage_stats': storage_stats,
            'year_range': f'{start_year}-{end_year}'
        }
    
    def _update_with_crawler(self) -> Dict[str, Any]:
        """使用爬虫更新（待实现）"""
        # TODO: 实现真实的爬虫更新逻辑
        return {
            'message': '真实爬虫更新功能待实现',
            'timestamp': datetime.now().isoformat()
        }


class ReportGenerator:
    """报表自动生成器"""
    
    def __init__(self, output_dir: str = None):
        """
        初始化报表生成器
        
        Args:
            output_dir: 输出目录
        """
        self.output_dir = output_dir or Config.EXPORT_DIR
        self.visualizer = PopulationVisualizer(output_dir=self.output_dir)
    
    def generate_daily_report(self, data: pd.DataFrame) -> Dict[str, Any]:
        """
        生成日报表
        
        Args:
            data: 人口数据DataFrame
            
        Returns:
            报表信息
        """
        logger.info("开始生成日报表...")
        
        result = {
            'generated_at': datetime.now().isoformat(),
            'report_type': 'daily',
            'files': [],
            'summary': {}
        }
        
        if len(data) == 0:
            logger.warning("没有数据可生成报表")
            return result
        
        try:
            # 获取最新年份
            latest_year = data['year'].max()
            
            # 1. 生成趋势图
            trend_result = self.visualizer.plot_population_trend(
                df=data,
                regions=data['region_name'].unique()[:5].tolist(),
                metric='population_total'
            )
            if trend_result.get('status') == 'success':
                result['files'].append(trend_result['save_path'])
            
            # 2. 为人口最多的3个地区生成人口金字塔
            latest_data = data[data['year'] == latest_year].copy()
            if len(latest_data) > 0:
                latest_data = latest_data.sort_values('population_total', ascending=False)
                top_regions = latest_data['region_name'].head(3).tolist()
                
                for region in top_regions:
                    pyramid_result = self.visualizer.plot_population_pyramid(
                        df=data,
                        region_name=region,
                        year=latest_year
                    )
                    if pyramid_result.get('status') == 'success':
                        result['files'].append(pyramid_result['save_path'])
            
            # 3. 生成热力图
            heatmap_result = self.visualizer.plot_heatmap(
                df=data,
                metric='population_total'
            )
            if heatmap_result.get('status') == 'success':
                result['files'].append(heatmap_result['save_path'])
            
            # 4. 生成地区分布图
            dist_result = self.visualizer.plot_regional_distribution(
                df=data,
                year=latest_year,
                metric='population_total'
            )
            if dist_result.get('status') == 'success':
                result['files'].append(dist_result['save_path'])
            
            # 生成统计摘要
            result['summary'] = {
                'total_records': len(data),
                'regions_count': data['region_name'].nunique(),
                'years_count': data['year'].nunique(),
                'latest_year': int(latest_year)
            }
            
            logger.info(f"日报表生成完成，生成了 {len(result['files'])} 个文件")
            
        except Exception as e:
            logger.error(f"生成日报表失败: {e}")
            result['error'] = str(e)
        
        return result
    
    def generate_monthly_report(self, data: pd.DataFrame) -> Dict[str, Any]:
        """
        生成月报表
        
        Args:
            data: 人口数据DataFrame
            
        Returns:
            报表信息
        """
        logger.info("开始生成月报表...")
        
        # 月报表包含日报表的内容，加上更详细的分析
        daily_report = self.generate_daily_report(data)
        
        result = {
            **daily_report,
            'report_type': 'monthly',
            'additional_analysis': []
        }
        
        try:
            # 添加额外的分析图表
            metrics = ['urbanization_rate', 'sex_ratio', 'aging_index', 'dependency_ratio']
            
            for metric in metrics:
                if metric in data.columns:
                    trend_result = self.visualizer.plot_population_trend(
                        df=data,
                        regions=data['region_name'].unique()[:3].tolist(),
                        metric=metric
                    )
                    if trend_result.get('status') == 'success':
                        result['files'].append(trend_result['save_path'])
                        result['additional_analysis'].append(metric)
            
            logger.info(f"月报表生成完成，共生成 {len(result['files'])} 个文件")
            
        except Exception as e:
            logger.error(f"生成月报表失败: {e}")
            result['error'] = str(e)
        
        return result
    
    def export_to_excel(self, data: pd.DataFrame, filename: str = None) -> str:
        """
        导出数据到Excel
        
        Args:
            data: 数据DataFrame
            filename: 文件名
            
        Returns:
            文件路径
        """
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'population_report_{timestamp}.xlsx'
        
        filepath = os.path.join(self.output_dir, filename)
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        data.to_excel(filepath, index=False, engine='openpyxl')
        logger.info(f"数据已导出到: {filepath}")
        
        return filepath


# 全局调度器实例
_scheduler_instance = None


def get_scheduler() -> SchedulerManager:
    """获取全局调度器实例"""
    global _scheduler_instance
    if _scheduler_instance is None:
        _scheduler_instance = SchedulerManager()
    return _scheduler_instance


def setup_default_jobs():
    """设置默认定时任务"""
    scheduler = get_scheduler()
    
    # 数据更新任务：每天凌晨2点执行
    data_update_task = DataUpdateTask()
    
    scheduler.add_cron_job(
        job_id='daily_data_update',
        func=data_update_task.execute,
        cron_expression={'hour': 2, 'minute': 0},
        kwargs={'use_mock': True}
    )
    
    # 报表生成任务：每天凌晨3点执行
    report_generator = ReportGenerator()
    
    # 使用模拟数据生成报表
    def generate_report_job():
        generator = MockPopulationDataGenerator(seed=42)
        data = generator.generate_all_regions_data(start_year=2018, end_year=2023)
        df = pd.DataFrame(data)
        return report_generator.generate_daily_report(df)
    
    scheduler.add_cron_job(
        job_id='daily_report_generation',
        func=generate_report_job,
        cron_expression={'hour': 3, 'minute': 0}
    )
    
    logger.info("默认定时任务已设置")


# 测试函数
if __name__ == '__main__':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("=" * 60)
    print("定时任务调度器测试")
    print("=" * 60)
    
    # 测试数据更新任务
    print("\n1. 测试数据更新任务...")
    update_task = DataUpdateTask()
    result = update_task.execute(use_mock=True)
    print(f"   更新结果: {result['status']}")
    print(f"   详情: {result['details']}")
    
    # 测试报表生成
    print("\n2. 测试报表生成...")
    generator = MockPopulationDataGenerator(seed=42)
    data = generator.generate_all_regions_data(start_year=2020, end_year=2023)
    df = pd.DataFrame(data)
    
    report_gen = ReportGenerator()
    report_result = report_gen.generate_daily_report(df)
    print(f"   生成报表数: {len(report_result['files'])}")
    print(f"   报表摘要: {report_result['summary']}")
    
    print("\n" + "=" * 60)
    print("测试完成！")
    print("=" * 60)
