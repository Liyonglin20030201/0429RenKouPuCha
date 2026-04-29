# Flask Web应用 - 人口普查数据可视化分析系统
import os
import sys
import json
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional

from flask import Flask, render_template, request, jsonify, send_file, make_response, url_for
from flask_cors import CORS
import pandas as pd
import numpy as np

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 导入本地模块
from config import Config
from data_processing.storage import DataStorage
from data_processing.cleaner import DataCleaner
from data_processing.pipeline import DataProcessingPipeline
from visualization.visualizer import PopulationVisualizer
from spiders.mock_data_generator import MockPopulationDataGenerator

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 创建Flask应用
app = Flask(
    __name__,
    static_folder=os.path.join(os.path.dirname(__file__), '..', 'static'),
    template_folder=os.path.join(os.path.dirname(__file__), '..', 'templates')
)

# 配置Flask
app.config['SECRET_KEY'] = Config.FlaskConfig.SECRET_KEY
app.config['MAX_CONTENT_LENGTH'] = Config.FlaskConfig.MAX_CONTENT_LENGTH

# 启用CORS
CORS(app, origins=Config.FlaskConfig.CORS_ORIGINS)

# 全局变量
data_storage = None
visualizer = None


def get_data_storage():
    """获取数据存储实例"""
    global data_storage
    if data_storage is None:
        try:
            data_storage = DataStorage()
            logger.info("数据库连接成功")
        except Exception as e:
            logger.warning(f"数据库连接失败: {e}，将使用模拟数据")
    return data_storage


def get_visualizer():
    """获取可视化器实例"""
    global visualizer
    if visualizer is None:
        visualizer = PopulationVisualizer(
            output_dir=Config.EXPORT_DIR
        )
    return visualizer


# ========== 页面路由 ==========

@app.route('/')
def index():
    """首页 - 数据概览"""
    return render_template('index.html')


@app.route('/dashboard')
def dashboard():
    """综合仪表盘页面"""
    return render_template('dashboard.html')


@app.route('/trend')
def trend_page():
    """趋势分析页面"""
    return render_template('trend.html')


@app.route('/distribution')
def distribution_page():
    """地区分布页面"""
    return render_template('distribution.html')


@app.route('/pyramid')
def pyramid_page():
    """人口金字塔页面"""
    return render_template('pyramid.html')


@app.route('/compare')
def compare_page():
    """多地区对比页面"""
    return render_template('compare.html')


@app.route('/data')
def data_page():
    """数据管理页面"""
    return render_template('data.html')


@app.route('/export')
def export_page():
    """数据导出页面"""
    return render_template('export.html')


# ========== API路由 - 基础数据 ==========

@app.route('/api/regions', methods=['GET'])
def get_regions():
    """获取所有地区列表"""
    try:
        storage = get_data_storage()
        
        if storage and storage.test_connection():
            regions = storage.get_available_regions()
        else:
            # 使用模拟数据
            regions = list(MockPopulationDataGenerator.PROVINCE_CONFIG.keys())
        
        return jsonify({
            'success': True,
            'data': regions,
            'count': len(regions)
        })
    
    except Exception as e:
        logger.error(f"获取地区列表失败: {e}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@app.route('/api/years', methods=['GET'])
def get_years():
    """获取所有可用年份"""
    try:
        storage = get_data_storage()
        
        if storage and storage.test_connection():
            years = storage.get_available_years()
        else:
            # 使用模拟数据
            years = list(range(2010, 2024))
        
        return jsonify({
            'success': True,
            'data': years,
            'count': len(years)
        })
    
    except Exception as e:
        logger.error(f"获取年份列表失败: {e}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@app.route('/api/metrics', methods=['GET'])
def get_metrics():
    """获取可用指标列表"""
    metrics = [
        {'key': 'population_total', 'name': '总人口', 'unit': '人'},
        {'key': 'household_registration_pop', 'name': '户籍人口', 'unit': '人'},
        {'key': 'permanent_resident_pop', 'name': '常住人口', 'unit': '人'},
        {'key': 'age_0_14', 'name': '0-14岁人口', 'unit': '人'},
        {'key': 'age_15_64', 'name': '15-64岁人口', 'unit': '人'},
        {'key': 'age_65_plus', 'name': '65岁以上人口', 'unit': '人'},
        {'key': 'male_population', 'name': '男性人口', 'unit': '人'},
        {'key': 'female_population', 'name': '女性人口', 'unit': '人'},
        {'key': 'urban_population', 'name': '城镇人口', 'unit': '人'},
        {'key': 'rural_population', 'name': '乡村人口', 'unit': '人'},
        {'key': 'urbanization_rate', 'name': '城镇化率', 'unit': '%'},
        {'key': 'sex_ratio', 'name': '性别比', 'unit': ''},
        {'key': 'aging_index', 'name': '老龄化指数', 'unit': '%'},
        {'key': 'dependency_ratio', 'name': '抚养比', 'unit': '%'}
    ]
    
    return jsonify({
        'success': True,
        'data': metrics,
        'count': len(metrics)
    })


# ========== API路由 - 数据查询 ==========

def get_data_for_query(regions: Optional[List[str]] = None,
                        start_year: Optional[int] = None,
                        end_year: Optional[int] = None) -> pd.DataFrame:
    """
    根据查询条件获取数据（优先使用数据库，否则使用模拟数据）
    
    Args:
        regions: 地区列表
        start_year: 起始年份
        end_year: 结束年份
        
    Returns:
        DataFrame
    """
    storage = get_data_storage()
    
    if storage and storage.test_connection():
        # 从数据库获取
        df = storage.get_population_data(
            regions=regions,
            start_year=start_year,
            end_year=end_year
        )
        return df
    else:
        # 使用模拟数据
        generator = MockPopulationDataGenerator(seed=42)
        
        if regions is None:
            regions = list(MockPopulationDataGenerator.PROVINCE_CONFIG.keys())
        
        if start_year is None:
            start_year = 2010
        if end_year is None:
            end_year = 2023
        
        data = generator.generate_all_regions_data(
            start_year=start_year,
            end_year=end_year,
            regions=regions
        )
        
        return pd.DataFrame(data)


@app.route('/api/data/query', methods=['GET', 'POST'])
def query_data():
    """
    查询人口数据
    
    参数:
    - regions: 地区列表（逗号分隔）
    - start_year: 起始年份
    - end_year: 结束年份
    - metrics: 指标列表（逗号分隔）
    """
    try:
        # 获取参数
        if request.method == 'POST':
            data = request.get_json() or {}
        else:
            data = request.args
        
        regions_str = data.get('regions')
        regions = [r.strip() for r in regions_str.split(',')] if regions_str else None
        
        start_year = data.get('start_year')
        start_year = int(start_year) if start_year else None
        
        end_year = data.get('end_year')
        end_year = int(end_year) if end_year else None
        
        metrics_str = data.get('metrics')
        metrics = [m.strip() for m in metrics_str.split(',')] if metrics_str else None
        
        # 获取数据
        df = get_data_for_query(regions, start_year, end_year)
        
        if len(df) == 0:
            return jsonify({
                'success': True,
                'data': [],
                'count': 0,
                'message': '未找到匹配的数据'
            })
        
        # 筛选指标
        if metrics:
            base_cols = ['region_name', 'region_code', 'year']
            select_cols = [c for c in base_cols if c in df.columns]
            select_cols.extend([m for m in metrics if m in df.columns])
            df = df[select_cols]
        
        # 转换为JSON格式
        result = df.to_dict('records')
        
        # 格式化数值（处理NaN）
        for record in result:
            for key, value in record.items():
                if pd.isna(value) or value is pd.NA:
                    record[key] = None
                elif isinstance(value, (np.int64, np.int32)):
                    record[key] = int(value)
                elif isinstance(value, (np.float64, np.float32)):
                    record[key] = float(value)
        
        return jsonify({
            'success': True,
            'data': result,
            'count': len(result),
            'columns': list(df.columns)
        })
    
    except Exception as e:
        logger.error(f"查询数据失败: {e}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@app.route('/api/data/summary', methods=['GET'])
def get_data_summary():
    """获取数据统计摘要"""
    try:
        df = get_data_for_query()
        
        if len(df) == 0:
            return jsonify({
                'success': True,
                'summary': {},
                'message': '无数据'
            })
        
        # 计算统计摘要
        summary = {
            'total_records': len(df),
            'regions_count': df['region_name'].nunique(),
            'years_count': df['year'].nunique(),
            'year_range': {
                'min': int(df['year'].min()),
                'max': int(df['year'].max())
            },
            'total_population_latest': None,
            'urbanization_rate_avg': None,
            'sex_ratio_avg': None
        }
        
        # 最新年份的总人口
        latest_year = df['year'].max()
        latest_data = df[df['year'] == latest_year]
        
        if 'population_total' in latest_data.columns:
            summary['total_population_latest'] = int(latest_data['population_total'].sum())
        
        if 'urbanization_rate' in latest_data.columns:
            summary['urbanization_rate_avg'] = float(latest_data['urbanization_rate'].mean())
        
        if 'sex_ratio' in latest_data.columns:
            summary['sex_ratio_avg'] = float(latest_data['sex_ratio'].mean())
        
        return jsonify({
            'success': True,
            'summary': summary
        })
    
    except Exception as e:
        logger.error(f"获取数据摘要失败: {e}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


# ========== API路由 - 图表数据 ==========

@app.route('/api/chart/trend', methods=['GET'])
def get_trend_chart_data():
    """
    获取趋势图数据
    
    参数:
    - regions: 地区列表
    - metric: 指标
    - start_year: 起始年份
    - end_year: 结束年份
    """
    try:
        regions_str = request.args.get('regions')
        regions = [r.strip() for r in regions_str.split(',')] if regions_str else None
        
        metric = request.args.get('metric', 'population_total')
        
        start_year = request.args.get('start_year')
        start_year = int(start_year) if start_year else None
        
        end_year = request.args.get('end_year')
        end_year = int(end_year) if end_year else None
        
        df = get_data_for_query(regions, start_year, end_year)
        
        if len(df) == 0:
            return jsonify({
                'success': True,
                'data': {},
                'message': '无数据'
            })
        
        # 准备ECharts格式数据
        years = sorted(df['year'].unique().tolist())
        
        series = []
        for region in df['region_name'].unique():
            region_data = df[df['region_name'] == region].sort_values('year')
            
            values = []
            for year in years:
                year_data = region_data[region_data['year'] == year]
                if len(year_data) > 0 and metric in year_data.columns:
                    val = year_data[metric].iloc[0]
                    values.append(float(val) if pd.notna(val) else None)
                else:
                    values.append(None)
            
            series.append({
                'name': region,
                'type': 'line',
                'data': values,
                'smooth': True,
                'symbol': 'circle',
                'symbolSize': 8
            })
        
        return jsonify({
            'success': True,
            'data': {
                'years': years,
                'series': series,
                'metric': metric
            }
        })
    
    except Exception as e:
        logger.error(f"获取趋势图数据失败: {e}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@app.route('/api/chart/pyramid', methods=['GET'])
def get_pyramid_chart_data():
    """
    获取人口金字塔数据
    
    参数:
    - region: 地区
    - year: 年份
    """
    try:
        region = request.args.get('region')
        year = request.args.get('year')
        year = int(year) if year else None
        
        if not region or not year:
            return jsonify({
                'success': False,
                'message': '缺少必要参数: region或year'
            }), 400
        
        df = get_data_for_query([region], year, year)
        
        if len(df) == 0:
            return jsonify({
                'success': False,
                'message': f'未找到 {region} {year} 年的数据'
            }), 404
        
        row = df.iloc[0]
        
        # 年龄组数据
        age_groups = ['0-14岁', '15-64岁', '65岁以上']
        
        # 各年龄段人口
        age_values = [
            row.get('age_0_14', 0) or 0,
            row.get('age_15_64', 0) or 0,
            row.get('age_65_plus', 0) or 0
        ]
        
        # 男女人口总数
        male_total = row.get('male_population', 0) or 0
        female_total = row.get('female_population', 0) or 0
        total_pop = row.get('population_total', 0) or 0
        
        # 按比例分配各年龄段的男女人口
        if total_pop > 0:
            male_ratio = male_total / total_pop
            female_ratio = female_total / total_pop
        else:
            male_ratio = 0.5
            female_ratio = 0.5
        
        male_by_age = [int(v * male_ratio) for v in age_values]
        female_by_age = [int(v * female_ratio) for v in age_values]
        
        return jsonify({
            'success': True,
            'data': {
                'region': region,
                'year': year,
                'age_groups': age_groups,
                'male': male_by_age,
                'female': female_by_age,
                'summary': {
                    'total_population': int(total_pop),
                    'male_total': int(male_total),
                    'female_total': int(female_total),
                    'sex_ratio': float(row.get('sex_ratio', 0)) if pd.notna(row.get('sex_ratio')) else None,
                    'urbanization_rate': float(row.get('urbanization_rate', 0)) if pd.notna(row.get('urbanization_rate')) else None
                }
            }
        })
    
    except Exception as e:
        logger.error(f"获取金字塔数据失败: {e}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@app.route('/api/chart/heatmap', methods=['GET'])
def get_heatmap_data():
    """
    获取热力图数据
    
    参数:
    - metric: 指标
    - start_year: 起始年份
    - end_year: 结束年份
    """
    try:
        metric = request.args.get('metric', 'population_total')
        
        start_year = request.args.get('start_year')
        start_year = int(start_year) if start_year else None
        
        end_year = request.args.get('end_year')
        end_year = int(end_year) if end_year else None
        
        df = get_data_for_query(start_year=start_year, end_year=end_year)
        
        if len(df) == 0:
            return jsonify({
                'success': True,
                'data': {},
                'message': '无数据'
            })
        
        # 创建透视表
        pivot_df = df.pivot_table(
            index='region_name',
            columns='year',
            values=metric,
            aggfunc='first'
        )
        
        # 按最新年份排序
        latest_year = pivot_df.columns.max()
        pivot_df = pivot_df.sort_values(by=latest_year, ascending=False)
        
        # 准备ECharts格式数据
        regions = pivot_df.index.tolist()
        years = pivot_df.columns.tolist()
        
        # 转换数据格式 [行索引, 列索引, 值]
        data = []
        for i, region in enumerate(regions):
            for j, year in enumerate(years):
                value = pivot_df.loc[region, year]
                if pd.notna(value):
                    data.append([j, i, float(value)])
        
        return jsonify({
            'success': True,
            'data': {
                'regions': regions,
                'years': years,
                'values': data,
                'metric': metric
            }
        })
    
    except Exception as e:
        logger.error(f"获取热力图数据失败: {e}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@app.route('/api/chart/distribution', methods=['GET'])
def get_distribution_chart_data():
    """
    获取地区分布数据
    
    参数:
    - year: 年份
    - metric: 指标
    """
    try:
        year = request.args.get('year')
        year = int(year) if year else None
        
        metric = request.args.get('metric', 'population_total')
        
        if not year:
            # 如果没有指定年份，使用最新年份
            df = get_data_for_query()
            if len(df) > 0:
                year = int(df['year'].max())
            else:
                year = 2023
        
        df = get_data_for_query(start_year=year, end_year=year)
        
        if len(df) == 0:
            return jsonify({
                'success': False,
                'message': f'未找到 {year} 年的数据'
            }), 404
        
        # 按指标排序
        if metric in df.columns:
            df = df.sort_values(by=metric, ascending=True)
        else:
            df = df.sort_values(by='region_name')
        
        # 准备数据
        regions = df['region_name'].tolist()
        
        values = []
        if metric in df.columns:
            values = [float(v) if pd.notna(v) else 0 for v in df[metric]]
        
        return jsonify({
            'success': True,
            'data': {
                'year': year,
                'regions': regions,
                'values': values,
                'metric': metric
            }
        })
    
    except Exception as e:
        logger.error(f"获取地区分布数据失败: {e}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@app.route('/api/chart/structure', methods=['GET'])
def get_structure_chart_data():
    """
    获取人口结构数据（饼图）
    
    参数:
    - region: 地区
    - year: 年份
    - type: 结构类型 (age, gender, urban)
    """
    try:
        region = request.args.get('region')
        year = request.args.get('year')
        year = int(year) if year else None
        structure_type = request.args.get('type', 'age')
        
        if not region or not year:
            return jsonify({
                'success': False,
                'message': '缺少必要参数'
            }), 400
        
        df = get_data_for_query([region], year, year)
        
        if len(df) == 0:
            return jsonify({
                'success': False,
                'message': f'未找到 {region} {year} 年的数据'
            }), 404
        
        row = df.iloc[0]
        
        if structure_type == 'age':
            # 年龄结构
            labels = ['0-14岁', '15-64岁', '65岁以上']
            values = [
                row.get('age_0_14', 0) or 0,
                row.get('age_15_64', 0) or 0,
                row.get('age_65_plus', 0) or 0
            ]
            colors = ['#98df8a', '#ff9896', '#c5b0d5']
            
        elif structure_type == 'gender':
            # 性别结构
            labels = ['男性', '女性']
            values = [
                row.get('male_population', 0) or 0,
                row.get('female_population', 0) or 0
            ]
            colors = ['#1f77b4', '#ff7f0e']
            
        elif structure_type == 'urban':
            # 城乡结构
            labels = ['城镇人口', '乡村人口']
            values = [
                row.get('urban_population', 0) or 0,
                row.get('rural_population', 0) or 0
            ]
            colors = ['#2ca02c', '#ff7f0e']
            
        else:
            return jsonify({
                'success': False,
                'message': f'不支持的结构类型: {structure_type}'
            }), 400
        
        # 过滤掉0值
        filtered = [(l, v, c) for l, v, c in zip(labels, values, colors) if v > 0]
        if filtered:
            labels, values, colors = zip(*filtered)
        
        return jsonify({
            'success': True,
            'data': {
                'region': region,
                'year': year,
                'type': structure_type,
                'labels': list(labels),
                'values': [int(v) for v in values],
                'colors': list(colors)
            }
        })
    
    except Exception as e:
        logger.error(f"获取结构数据失败: {e}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


# ========== API路由 - 数据导入导出 ==========

@app.route('/api/data/import/mock', methods=['POST'])
def import_mock_data():
    """导入模拟数据"""
    try:
        data = request.get_json() or {}
        
        start_year = data.get('start_year', 2010)
        end_year = data.get('end_year', 2023)
        regions = data.get('regions')
        
        # 生成模拟数据
        generator = MockPopulationDataGenerator(seed=42)
        mock_data = generator.generate_all_regions_data(
            start_year=start_year,
            end_year=end_year,
            regions=regions
        )
        
        df = pd.DataFrame(mock_data)
        
        # 数据清洗
        cleaner = DataCleaner()
        cleaned_df, stats = cleaner.clean(df)
        
        # 尝试存入数据库
        storage = get_data_storage()
        db_stats = None
        
        if storage and storage.test_connection():
            db_stats = storage.insert_population_data(cleaned_df)
        
        return jsonify({
            'success': True,
            'message': f'成功导入 {len(cleaned_df)} 条数据',
            'data': {
                'generated': len(df),
                'cleaned': len(cleaned_df),
                'cleaning_stats': stats,
                'db_stats': db_stats
            }
        })
    
    except Exception as e:
        logger.error(f"导入模拟数据失败: {e}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@app.route('/api/data/export', methods=['POST'])
def export_data():
    """
    导出数据
    
    参数:
    - format: 导出格式 (csv, excel, json)
    - regions: 地区列表
    - start_year: 起始年份
    - end_year: 结束年份
    """
    try:
        data = request.get_json() or {}
        
        export_format = data.get('format', 'csv')
        regions_str = data.get('regions')
        regions = [r.strip() for r in regions_str.split(',')] if regions_str else None
        
        start_year = data.get('start_year')
        start_year = int(start_year) if start_year else None
        
        end_year = data.get('end_year')
        end_year = int(end_year) if end_year else None
        
        df = get_data_for_query(regions, start_year, end_year)
        
        if len(df) == 0:
            return jsonify({
                'success': False,
                'message': '没有可导出的数据'
            }), 404
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'population_export_{timestamp}'
        
        # 确保导出目录存在
        os.makedirs(Config.EXPORT_DIR, exist_ok=True)
        
        if export_format == 'csv':
            filepath = os.path.join(Config.EXPORT_DIR, f'{filename}.csv')
            df.to_csv(filepath, index=False, encoding='utf-8-sig')
            
        elif export_format == 'excel':
            filepath = os.path.join(Config.EXPORT_DIR, f'{filename}.xlsx')
            df.to_excel(filepath, index=False, engine='openpyxl')
            
        elif export_format == 'json':
            filepath = os.path.join(Config.EXPORT_DIR, f'{filename}.json')
            df.to_json(filepath, orient='records', force_ascii=False, indent=2, default_handler=str)
            
        else:
            return jsonify({
                'success': False,
                'message': f'不支持的导出格式: {export_format}'
            }), 400
        
        return jsonify({
            'success': True,
            'message': f'数据已导出到 {filepath}',
            'data': {
                'filepath': filepath,
                'filename': os.path.basename(filepath),
                'record_count': len(df),
                'format': export_format
            }
        })
    
    except Exception as e:
        logger.error(f"导出数据失败: {e}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


# ========== API路由 - 系统信息 ==========

@app.route('/api/health', methods=['GET'])
def health_check():
    """健康检查"""
    storage = get_data_storage()
    db_status = 'connected' if (storage and storage.test_connection()) else 'disconnected'
    
    return jsonify({
        'success': True,
        'status': 'healthy',
        'database': db_status,
        'timestamp': datetime.now().isoformat()
    })


@app.route('/api/config', methods=['GET'])
def get_config():
    """获取系统配置"""
    return jsonify({
        'success': True,
        'config': {
            'app_name': '人口普查数据可视化分析系统',
            'version': '1.0.0',
            'database': {
                'host': Config.DatabaseConfig.HOST,
                'port': Config.DatabaseConfig.PORT,
                'database': Config.DatabaseConfig.DATABASE
            }
        }
    })


# ========== 错误处理 ==========

@app.errorhandler(404)
def not_found_error(error):
    if request.path.startswith('/api/'):
        return jsonify({
            'success': False,
            'message': 'API不存在'
        }), 404
    return render_template('404.html'), 404


@app.errorhandler(500)
def internal_error(error):
    logger.error(f"服务器错误: {error}")
    if request.path.startswith('/api/'):
        return jsonify({
            'success': False,
            'message': '服务器内部错误'
        }), 500
    return render_template('500.html'), 500


# ========== 启动应用 ==========

if __name__ == '__main__':
    print("=" * 60)
    print("人口普查数据可视化分析系统")
    print("=" * 60)
    print(f"服务地址: http://{Config.FlaskConfig.HOST}:{Config.FlaskConfig.PORT}")
    print(f"调试模式: {Config.FlaskConfig.DEBUG}")
    print("=" * 60)
    
    # 预初始化
    get_data_storage()
    get_visualizer()
    
    # 启动Flask应用
    app.run(
        host=Config.FlaskConfig.HOST,
        port=Config.FlaskConfig.PORT,
        debug=Config.FlaskConfig.DEBUG,
        threaded=True
    )
