# 可视化分析模块 - 人口普查数据可视化器
import os
import logging
from typing import Dict, List, Any, Optional, Tuple, Union
from datetime import datetime

import pandas as pd
import numpy as np

# Matplotlib 导入和配置
import matplotlib
matplotlib.use('Agg')  # 使用非交互式后端
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib import rcParams

# Plotly 导入
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.io as pio

logger = logging.getLogger(__name__)


class PopulationVisualizer:
    """人口普查数据可视化器"""
    
    # 颜色配置
    COLORS = {
        'primary': '#1f77b4',
        'secondary': '#ff7f0e',
        'success': '#2ca02c',
        'danger': '#d62728',
        'warning': '#9467bd',
        'info': '#8c564b',
        'light': '#e377c2',
        'dark': '#7f7f7f',
    }
    
    # 性别颜色
    GENDER_COLORS = {
        'male': '#1f77b4',
        'female': '#ff7f0e'
    }
    
    # 年龄组颜色
    AGE_COLORS = [
        '#98df8a',  # 0-14岁
        '#ff9896',  # 15-64岁
        '#c5b0d5',  # 65+岁
    ]
    
    def __init__(
        self,
        style: str = 'seaborn-v0_8',
        figsize: Tuple[int, int] = (12, 8),
        dpi: int = 100,
        output_dir: str = 'data/exports'
    ):
        """
        初始化可视化器
        
        Args:
            style: Matplotlib样式
            figsize: 默认图表尺寸
            dpi: 输出DPI
            output_dir: 输出目录
        """
        self.style = style
        self.figsize = figsize
        self.dpi = dpi
        self.output_dir = output_dir
        
        # 配置Matplotlib
        self._configure_matplotlib()
        
        # 创建输出目录
        os.makedirs(output_dir, exist_ok=True)
    
    def _configure_matplotlib(self):
        """配置Matplotlib"""
        # 设置样式
        try:
            plt.style.use(self.style)
        except Exception:
            plt.style.use('default')
        
        # 设置中文支持（Windows系统）
        rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
        rcParams['axes.unicode_minus'] = False  # 解决负号显示问题
        
        # 设置默认参数
        rcParams['figure.figsize'] = self.figsize
        rcParams['figure.dpi'] = self.dpi
        rcParams['font.size'] = 12
        rcParams['axes.titlesize'] = 16
        rcParams['axes.labelsize'] = 12
        rcParams['xtick.labelsize'] = 10
        rcParams['ytick.labelsize'] = 10
        rcParams['legend.fontsize'] = 10
        
        # 配置Plotly
        pio.templates.default = 'plotly_white'
    
    # ========== 人口金字塔图 ==========
    
    def plot_population_pyramid(
        self,
        df: pd.DataFrame,
        region_name: str,
        year: int,
        show: bool = False,
        save_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        绘制人口金字塔图
        
        Args:
            df: 包含人口数据的DataFrame，需要有 age_0_14, age_15_64, age_65_plus, 
                male_population, female_population 等列
            region_name: 地区名称
            year: 年份
            show: 是否显示图表
            save_path: 保存路径
            
        Returns:
            包含图表信息的字典
        """
        logger.info(f"绘制人口金字塔图: {region_name} {year}")
        
        # 筛选数据
        data = df[(df['region_name'] == region_name) & (df['year'] == year)]
        
        if len(data) == 0:
            logger.error(f"未找到 {region_name} {year} 年的数据")
            return {'status': 'error', 'message': f'未找到 {region_name} {year} 年的数据'}
        
        row = data.iloc[0]
        
        # 准备年龄结构数据
        age_groups = ['0-14岁', '15-64岁', '65岁以上']
        age_values = [
            row.get('age_0_14', 0) or 0,
            row.get('age_15_64', 0) or 0,
            row.get('age_65_plus', 0) or 0
        ]
        
        # 计算各年龄段的男女人口（按比例分配）
        total_pop = row.get('population_total', 0) or 0
        male_total = row.get('male_population', 0) or 0
        female_total = row.get('female_population', 0) or 0
        
        male_ratio = male_total / total_pop if total_pop > 0 else 0.5
        female_ratio = female_total / total_pop if total_pop > 0 else 0.5
        
        male_by_age = [int(v * male_ratio) for v in age_values]
        female_by_age = [int(v * female_ratio) for v in age_values]
        
        # 创建图表
        fig, ax = plt.subplots(figsize=(10, 8))
        
        y_pos = np.arange(len(age_groups))
        bar_width = 0.35
        
        # 男性（左侧，负值）
        bars_male = ax.barh(
            y_pos - bar_width/2,
            [-x for x in male_by_age],
            bar_width,
            color=self.GENDER_COLORS['male'],
            label='男性'
        )
        
        # 女性（右侧）
        bars_female = ax.barh(
            y_pos + bar_width/2,
            female_by_age,
            bar_width,
            color=self.GENDER_COLORS['female'],
            label='女性'
        )
        
        # 设置标签
        ax.set_xlabel('人口数量')
        ax.set_ylabel('年龄组')
        ax.set_title(f'{region_name} {year}年人口金字塔')
        ax.set_yticks(y_pos)
        ax.set_yticklabels(age_groups)
        
        # 设置X轴刻度为正值
        max_value = max(max(male_by_age), max(female_by_age))
        ticks = np.linspace(-max_value, max_value, 9)
        ax.set_xticks(ticks)
        ax.set_xticklabels([f'{int(abs(x)/10000)}万' for x in ticks])
        
        # 添加网格线
        ax.xaxis.grid(True, linestyle='--', alpha=0.7)
        
        # 添加图例
        ax.legend()
        
        # 添加数据标签
        for i, (male, female) in enumerate(zip(male_by_age, female_by_age)):
            ax.text(-male, i - bar_width/2, f'{male/10000:.1f}万', 
                    va='center', ha='right', fontsize=10)
            ax.text(female, i + bar_width/2, f'{female/10000:.1f}万', 
                    va='center', ha='left', fontsize=10)
        
        # 调整布局
        plt.tight_layout()
        
        # 保存图表
        if save_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            save_path = os.path.join(
                self.output_dir,
                f'pyramid_{region_name}_{year}_{timestamp}.png'
            )
        
        plt.savefig(save_path, dpi=self.dpi, bbox_inches='tight', facecolor='white')
        
        if show:
            plt.show()
        
        plt.close(fig)
        
        # 准备返回数据
        result = {
            'status': 'success',
            'chart_type': 'population_pyramid',
            'region': region_name,
            'year': year,
            'save_path': save_path,
            'data': {
                'age_groups': age_groups,
                'male_population': male_by_age,
                'female_population': female_by_age,
                'total_population': total_pop,
                'male_total': male_total,
                'female_total': female_total,
                'sex_ratio': row.get('sex_ratio', 0)
            }
        }
        
        return result
    
    def plot_interactive_pyramid(
        self,
        df: pd.DataFrame,
        region_name: str,
        year: int,
        save_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        绘制交互式人口金字塔图（Plotly）
        
        Args:
            df: 数据DataFrame
            region_name: 地区名称
            year: 年份
            save_path: 保存路径（HTML）
            
        Returns:
            图表信息
        """
        logger.info(f"绘制交互式人口金字塔图: {region_name} {year}")
        
        data = df[(df['region_name'] == region_name) & (df['year'] == year)]
        
        if len(data) == 0:
            return {'status': 'error', 'message': f'未找到 {region_name} {year} 年的数据'}
        
        row = data.iloc[0]
        
        age_groups = ['0-14岁', '15-64岁', '65岁以上']
        age_values = [
            row.get('age_0_14', 0) or 0,
            row.get('age_15_64', 0) or 0,
            row.get('age_65_plus', 0) or 0
        ]
        
        total_pop = row.get('population_total', 0) or 0
        male_total = row.get('male_population', 0) or 0
        female_total = row.get('female_population', 0) or 0
        
        male_ratio = male_total / total_pop if total_pop > 0 else 0.5
        female_ratio = female_total / total_pop if total_pop > 0 else 0.5
        
        male_by_age = [int(v * male_ratio) for v in age_values]
        female_by_age = [int(v * female_ratio) for v in age_values]
        
        # 创建Plotly图表
        fig = go.Figure()
        
        # 男性（负值显示在左侧）
        fig.add_trace(go.Bar(
            y=age_groups,
            x=[-x for x in male_by_age],
            name='男性',
            orientation='h',
            marker_color=self.GENDER_COLORS['male'],
            hovertemplate='%{y}<br>男性人口: %{customdata}人<extra></extra>',
            customdata=male_by_age
        ))
        
        # 女性
        fig.add_trace(go.Bar(
            y=age_groups,
            x=female_by_age,
            name='女性',
            orientation='h',
            marker_color=self.GENDER_COLORS['female'],
            hovertemplate='%{y}<br>女性人口: %{x}人<extra></extra>'
        ))
        
        fig.update_layout(
            title=f'{region_name} {year}年人口金字塔',
            xaxis=dict(
                title='人口数量',
                tickvals=[-max(male_by_age), -max(male_by_age)/2, 0, 
                         max(female_by_age)/2, max(female_by_age)],
                ticktext=[f'{max(male_by_age)/10000:.0f}万', 
                         f'{max(male_by_age)/20000:.0f}万', '0',
                         f'{max(female_by_age)/20000:.0f}万', 
                         f'{max(female_by_age)/10000:.0f}万'],
                gridcolor='lightgrey'
            ),
            yaxis=dict(title='年龄组'),
            barmode='overlay',
            bargap=0.1,
            template='plotly_white',
            hovermode='y unified'
        )
        
        if save_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            save_path = os.path.join(
                self.output_dir,
                f'pyramid_interactive_{region_name}_{year}_{timestamp}.html'
            )
        
        pio.write_html(fig, save_path)
        
        return {
            'status': 'success',
            'chart_type': 'interactive_pyramid',
            'region': region_name,
            'year': year,
            'save_path': save_path,
            'figure': fig
        }
    
    # ========== 折线图 - 人口增长趋势 ==========
    
    def plot_population_trend(
        self,
        df: pd.DataFrame,
        regions: List[str],
        start_year: Optional[int] = None,
        end_year: Optional[int] = None,
        metric: str = 'population_total',
        show: bool = False,
        save_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        绘制人口增长趋势折线图
        
        Args:
            df: 数据DataFrame
            regions: 地区列表
            start_year: 起始年份
            end_year: 结束年份
            metric: 指标名称（population_total, urbanization_rate等）
            show: 是否显示
            save_path: 保存路径
            
        Returns:
            图表信息
        """
        logger.info(f"绘制人口趋势图: 地区={regions}, 指标={metric}")
        
        # 筛选数据
        mask = df['region_name'].isin(regions)
        if start_year:
            mask &= df['year'] >= start_year
        if end_year:
            mask &= df['year'] <= end_year
        
        data = df[mask].copy()
        
        if len(data) == 0:
            logger.error("未找到匹配的数据")
            return {'status': 'error', 'message': '未找到匹配的数据'}
        
        # 指标名称映射
        metric_names = {
            'population_total': '总人口',
            'household_registration_pop': '户籍人口',
            'permanent_resident_pop': '常住人口',
            'urbanization_rate': '城镇化率',
            'sex_ratio': '性别比',
            'aging_index': '老龄化指数',
            'dependency_ratio': '抚养比'
        }
        
        metric_name = metric_names.get(metric, metric)
        
        # 创建图表
        fig, ax = plt.subplots(figsize=self.figsize)
        
        colors = plt.cm.tab10(np.linspace(0, 1, len(regions)))
        
        for i, region in enumerate(regions):
            region_data = data[data['region_name'] == region].sort_values('year')
            
            if len(region_data) == 0:
                continue
            
            # 绘制折线
            ax.plot(
                region_data['year'],
                region_data[metric],
                'o-',
                color=colors[i],
                label=region,
                linewidth=2,
                markersize=6
            )
            
            # 标注最后一个数据点的值
            last_value = region_data[metric].iloc[-1]
            last_year = region_data['year'].iloc[-1]
            
            ax.annotate(
                f'{last_value:,.0f}' if metric in ['population_total', 'household_registration_pop', 'permanent_resident_pop'] 
                else f'{last_value:.2f}',
                xy=(last_year, last_value),
                xytext=(5, 5),
                textcoords='offset points',
                fontsize=9,
                color=colors[i]
            )
        
        # 设置标题和标签
        ax.set_title(f'人口指标变化趋势 - {metric_name}', fontsize=16, fontweight='bold')
        ax.set_xlabel('年份', fontsize=12)
        ax.set_ylabel(metric_name, fontsize=12)
        
        # 设置X轴
        ax.set_xticks(sorted(data['year'].unique()))
        ax.set_xticklabels([str(y) for y in sorted(data['year'].unique())], rotation=45)
        
        # 添加网格
        ax.grid(True, linestyle='--', alpha=0.7)
        
        # 添加图例
        if len(regions) > 5:
            ax.legend(loc='upper left', bbox_to_anchor=(1, 1))
        else:
            ax.legend(loc='best')
        
        # 格式化Y轴
        if metric in ['population_total', 'household_registration_pop', 'permanent_resident_pop']:
            ax.yaxis.set_major_formatter(
                plt.FuncFormatter(lambda x, p: f'{x/10000:.0f}万')
            )
        elif metric in ['urbanization_rate', 'aging_index', 'dependency_ratio']:
            ax.yaxis.set_major_formatter(
                plt.FuncFormatter(lambda x, p: f'{x:.1f}%')
            )
        
        plt.tight_layout()
        
        # 保存
        if save_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            save_path = os.path.join(
                self.output_dir,
                f'trend_{metric}_{timestamp}.png'
            )
        
        plt.savefig(save_path, dpi=self.dpi, bbox_inches='tight', facecolor='white')
        
        if show:
            plt.show()
        
        plt.close(fig)
        
        # 准备趋势数据
        trend_data = {}
        for region in regions:
            region_data = data[data['region_name'] == region].sort_values('year')
            if len(region_data) > 0:
                trend_data[region] = {
                    'years': region_data['year'].tolist(),
                    'values': region_data[metric].tolist()
                }
        
        return {
            'status': 'success',
            'chart_type': 'trend_line',
            'metric': metric,
            'metric_name': metric_name,
            'regions': regions,
            'save_path': save_path,
            'trend_data': trend_data
        }
    
    def plot_interactive_trend(
        self,
        df: pd.DataFrame,
        regions: List[str],
        start_year: Optional[int] = None,
        end_year: Optional[int] = None,
        metric: str = 'population_total',
        save_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """绘制交互式趋势图"""
        
        mask = df['region_name'].isin(regions)
        if start_year:
            mask &= df['year'] >= start_year
        if end_year:
            mask &= df['year'] <= end_year
        
        data = df[mask].copy()
        
        if len(data) == 0:
            return {'status': 'error', 'message': '未找到匹配的数据'}
        
        metric_names = {
            'population_total': '总人口',
            'urbanization_rate': '城镇化率',
            'sex_ratio': '性别比',
            'aging_index': '老龄化指数'
        }
        
        metric_name = metric_names.get(metric, metric)
        
        fig = px.line(
            data,
            x='year',
            y=metric,
            color='region_name',
            markers=True,
            title=f'{metric_name}变化趋势',
            labels={
                'year': '年份',
                metric: metric_name,
                'region_name': '地区'
            }
        )
        
        fig.update_layout(
            xaxis=dict(tickmode='linear'),
            hovermode='x unified',
            template='plotly_white'
        )
        
        if save_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            save_path = os.path.join(
                self.output_dir,
                f'trend_interactive_{metric}_{timestamp}.html'
            )
        
        pio.write_html(fig, save_path)
        
        return {
            'status': 'success',
            'chart_type': 'interactive_trend',
            'metric': metric,
            'save_path': save_path,
            'figure': fig
        }
    
    # ========== 热力图 ==========
    
    def plot_heatmap(
        self,
        df: pd.DataFrame,
        metric: str = 'population_total',
        regions: Optional[List[str]] = None,
        start_year: Optional[int] = None,
        end_year: Optional[int] = None,
        show: bool = False,
        save_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        绘制热力图
        
        Args:
            df: 数据DataFrame
            metric: 指标名称
            regions: 地区列表
            start_year: 起始年份
            end_year: 结束年份
            show: 是否显示
            save_path: 保存路径
            
        Returns:
            图表信息
        """
        logger.info(f"绘制热力图: 指标={metric}")
        
        # 筛选数据
        mask = pd.Series(True, index=df.index)
        if regions:
            mask &= df['region_name'].isin(regions)
        if start_year:
            mask &= df['year'] >= start_year
        if end_year:
            mask &= df['year'] <= end_year
        
        data = df[mask].copy()
        
        if len(data) == 0:
            return {'status': 'error', 'message': '未找到匹配的数据'}
        
        # 创建透视表
        pivot_df = data.pivot_table(
            index='region_name',
            columns='year',
            values=metric,
            aggfunc='first'
        )
        
        # 按人口总数排序（取最新年份）
        latest_year = pivot_df.columns.max()
        pivot_df = pivot_df.sort_values(by=latest_year, ascending=False)
        
        # 指标名称
        metric_names = {
            'population_total': '总人口',
            'urbanization_rate': '城镇化率',
            'sex_ratio': '性别比',
            'aging_index': '老龄化指数',
            'dependency_ratio': '抚养比'
        }
        
        metric_name = metric_names.get(metric, metric)
        
        # 创建图表
        fig, ax = plt.subplots(figsize=(14, 10))
        
        # 绘制热力图
        if metric in ['urbanization_rate', 'aging_index', 'dependency_ratio']:
            # 百分比类型，使用更合适的颜色映射
            im = ax.imshow(pivot_df.values, cmap='RdYlBu_r', aspect='auto', vmin=0, vmax=100)
        else:
            # 人口数量类型
            im = ax.imshow(pivot_df.values, cmap='YlOrRd', aspect='auto')
        
        # 设置标签
        ax.set_xticks(np.arange(len(pivot_df.columns)))
        ax.set_yticks(np.arange(len(pivot_df.index)))
        
        ax.set_xticklabels([str(y) for y in pivot_df.columns], rotation=45, ha='right')
        ax.set_yticklabels(pivot_df.index)
        
        # 设置标题
        ax.set_title(f'{metric_name}热力图（按地区×年份）', fontsize=16, fontweight='bold')
        
        # 添加颜色条
        cbar = plt.colorbar(im, ax=ax, shrink=0.85)
        cbar.set_label(metric_name)
        
        # 添加数据标签
        for i in range(len(pivot_df.index)):
            for j in range(len(pivot_df.columns)):
                value = pivot_df.iloc[i, j]
                if pd.notna(value):
                    # 根据值的大小决定文本颜色
                    if metric in ['urbanization_rate', 'aging_index', 'dependency_ratio']:
                        text_color = 'white' if value > 50 else 'black'
                    else:
                        text_color = 'white' if value > pivot_df.values.max() / 2 else 'black'
                    
                    # 格式化显示
                    if metric in ['population_total', 'household_registration_pop', 'permanent_resident_pop']:
                        text = f'{value/10000:.0f}万'
                    else:
                        text = f'{value:.1f}'
                    
                    ax.text(j, i, text,
                            ha='center', va='center',
                            color=text_color, fontsize=8)
        
        plt.tight_layout()
        
        # 保存
        if save_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            save_path = os.path.join(
                self.output_dir,
                f'heatmap_{metric}_{timestamp}.png'
            )
        
        plt.savefig(save_path, dpi=self.dpi, bbox_inches='tight', facecolor='white')
        
        if show:
            plt.show()
        
        plt.close(fig)
        
        return {
            'status': 'success',
            'chart_type': 'heatmap',
            'metric': metric,
            'metric_name': metric_name,
            'save_path': save_path,
            'data': pivot_df.to_dict()
        }
    
    # ========== 地理分布图（简化版） ==========
    
    def plot_regional_distribution(
        self,
        df: pd.DataFrame,
        year: int,
        metric: str = 'population_total',
        show: bool = False,
        save_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        绘制地区分布图（横向柱状图）
        
        Args:
            df: 数据DataFrame
            year: 年份
            metric: 指标
            show: 是否显示
            save_path: 保存路径
            
        Returns:
            图表信息
        """
        logger.info(f"绘制地区分布图: 年份={year}, 指标={metric}")
        
        # 筛选数据
        data = df[df['year'] == year].copy()
        
        if len(data) == 0:
            return {'status': 'error', 'message': f'未找到 {year} 年的数据'}
        
        # 按指标排序
        data = data.sort_values(by=metric, ascending=True)
        
        # 指标名称
        metric_names = {
            'population_total': '总人口',
            'urbanization_rate': '城镇化率',
            'sex_ratio': '性别比',
            'aging_index': '老龄化指数'
        }
        
        metric_name = metric_names.get(metric, metric)
        
        # 创建图表
        fig, ax = plt.subplots(figsize=(12, len(data) * 0.4 + 2))
        
        # 颜色映射
        norm = plt.Normalize(data[metric].min(), data[metric].max())
        cmap = plt.cm.YlOrRd
        
        colors = cmap(norm(data[metric].values))
        
        # 绘制横向柱状图
        bars = ax.barh(data['region_name'], data[metric], color=colors)
        
        # 设置标题和标签
        ax.set_title(f'{year}年各地区{metric_name}分布', fontsize=16, fontweight='bold')
        ax.set_xlabel(metric_name, fontsize=12)
        
        # 添加数据标签
        for i, (bar, value) in enumerate(zip(bars, data[metric])):
            if metric in ['population_total', 'household_registration_pop', 'permanent_resident_pop']:
                label = f'{value/10000:.1f}万'
            else:
                label = f'{value:.2f}'
            
            ax.text(
                value + data[metric].max() * 0.01,
                bar.get_y() + bar.get_height()/2,
                label,
                va='center',
                fontsize=9
            )
        
        # 设置X轴范围
        ax.set_xlim(0, data[metric].max() * 1.15)
        
        # 添加网格线
        ax.xaxis.grid(True, linestyle='--', alpha=0.7)
        
        # 格式化X轴
        if metric in ['population_total', 'household_registration_pop', 'permanent_resident_pop']:
            ax.xaxis.set_major_formatter(
                plt.FuncFormatter(lambda x, p: f'{x/10000:.0f}万')
            )
        
        plt.tight_layout()
        
        # 保存
        if save_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            save_path = os.path.join(
                self.output_dir,
                f'regional_distribution_{metric}_{year}_{timestamp}.png'
            )
        
        plt.savefig(save_path, dpi=self.dpi, bbox_inches='tight', facecolor='white')
        
        if show:
            plt.show()
        
        plt.close(fig)
        
        # 准备分布数据
        distribution_data = data[['region_name', metric]].to_dict('records')
        
        return {
            'status': 'success',
            'chart_type': 'regional_distribution',
            'year': year,
            'metric': metric,
            'metric_name': metric_name,
            'save_path': save_path,
            'distribution_data': distribution_data
        }
    
    # ========== 综合仪表盘 ==========
    
    def create_dashboard(
        self,
        df: pd.DataFrame,
        region_name: str,
        year: int,
        save_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        创建综合数据仪表盘
        
        Args:
            df: 数据DataFrame
            region_name: 地区名称
            year: 年份
            save_path: 保存路径
            
        Returns:
            仪表盘信息
        """
        logger.info(f"创建综合仪表盘: {region_name} {year}")
        
        # 筛选数据
        data = df[(df['region_name'] == region_name) & (df['year'] == year)]
        
        if len(data) == 0:
            return {'status': 'error', 'message': f'未找到 {region_name} {year} 年的数据'}
        
        row = data.iloc[0]
        
        # 创建2x2的子图布局
        fig = plt.figure(figsize=(16, 14))
        fig.suptitle(f'{region_name} {year}年人口数据综合分析', fontsize=20, fontweight='bold', y=0.98)
        
        # 1. 人口基本指标卡片
        ax1 = plt.subplot2grid((3, 2), (0, 0), colspan=2)
        
        # 隐藏坐标轴
        ax1.spines['top'].set_visible(False)
        ax1.spines['right'].set_visible(False)
        ax1.spines['bottom'].set_visible(False)
        ax1.spines['left'].set_visible(False)
        ax1.set_xticks([])
        ax1.set_yticks([])
        
        # 准备指标数据
        metrics = [
            ('总人口', row.get('population_total', 0), '人', '#1f77b4'),
            ('户籍人口', row.get('household_registration_pop', 0), '人', '#ff7f0e'),
            ('常住人口', row.get('permanent_resident_pop', 0), '人', '#2ca02c'),
            ('城镇化率', row.get('urbanization_rate', 0), '%', '#d62728'),
            ('性别比', row.get('sex_ratio', 0), '', '#9467bd'),
            ('老龄化指数', row.get('aging_index', 0), '%', '#8c564b')
        ]
        
        # 绘制指标卡片
        for i, (name, value, unit, color) in enumerate(metrics):
            x_pos = i % 3
            y_pos = i // 3
            
            # 绘制矩形背景
            rect = plt.Rectangle((x_pos * 0.33 + 0.01, 0.6 - y_pos * 0.5), 0.31, 0.45,
                                 facecolor=color, alpha=0.1, edgecolor=color, linewidth=2,
                                 transform=ax1.transAxes)
            ax1.add_patch(rect)
            
            # 格式化数值
            if unit == '人' and value:
                display_value = f'{value/10000:.1f}万'
            elif unit == '%' and value:
                display_value = f'{value:.2f}%'
            else:
                display_value = f'{value:.2f}' if value else '-'
            
            # 添加文本
            ax1.text(x_pos * 0.33 + 0.165, 0.85 - y_pos * 0.5, name,
                    ha='center', va='center', fontsize=12, fontweight='bold',
                    transform=ax1.transAxes)
            ax1.text(x_pos * 0.33 + 0.165, 0.7 - y_pos * 0.5, display_value,
                    ha='center', va='center', fontsize=16, fontweight='bold', color=color,
                    transform=ax1.transAxes)
        
        # 2. 年龄结构饼图
        ax2 = plt.subplot2grid((3, 2), (1, 0))
        
        age_labels = ['0-14岁', '15-64岁', '65岁以上']
        age_values = [
            row.get('age_0_14', 0) or 0,
            row.get('age_15_64', 0) or 0,
            row.get('age_65_plus', 0) or 0
        ]
        
        # 计算百分比
        total_age = sum(age_values)
        if total_age > 0:
            age_percents = [v / total_age * 100 for v in age_values]
            wedges, texts, autotexts = ax2.pie(
                age_percents,
                labels=age_labels,
                autopct='%1.1f%%',
                colors=self.AGE_COLORS,
                startangle=90
            )
            ax2.set_title('年龄结构分布', fontsize=14, fontweight='bold')
        else:
            ax2.text(0.5, 0.5, '无年龄结构数据', ha='center', va='center', transform=ax2.transAxes)
            ax2.set_title('年龄结构分布', fontsize=14, fontweight='bold')
        
        # 3. 性别结构饼图
        ax3 = plt.subplot2grid((3, 2), (1, 1))
        
        male = row.get('male_population', 0) or 0
        female = row.get('female_population', 0) or 0
        
        if male + female > 0:
            gender_labels = ['男性', '女性']
            gender_values = [male, female]
            
            wedges, texts, autotexts = ax3.pie(
                gender_values,
                labels=gender_labels,
                autopct='%1.1f%%',
                colors=[self.GENDER_COLORS['male'], self.GENDER_COLORS['female']],
                startangle=90
            )
            ax3.set_title(f'性别结构 (性别比: {row.get("sex_ratio", "-")})', fontsize=14, fontweight='bold')
        else:
            ax3.text(0.5, 0.5, '无性别结构数据', ha='center', va='center', transform=ax3.transAxes)
            ax3.set_title('性别结构', fontsize=14, fontweight='bold')
        
        # 4. 城乡结构饼图
        ax4 = plt.subplot2grid((3, 2), (2, 0))
        
        urban = row.get('urban_population', 0) or 0
        rural = row.get('rural_population', 0) or 0
        
        if urban + rural > 0:
            urban_labels = ['城镇人口', '乡村人口']
            urban_values = [urban, rural]
            
            wedges, texts, autotexts = ax4.pie(
                urban_values,
                labels=urban_labels,
                autopct='%1.1f%%',
                colors=['#2ca02c', '#ff7f0e'],
                startangle=90
            )
            ax4.set_title(f'城乡结构 (城镇化率: {row.get("urbanization_rate", "-"):.1f}%)', 
                         fontsize=14, fontweight='bold')
        else:
            ax4.text(0.5, 0.5, '无城乡结构数据', ha='center', va='center', transform=ax4.transAxes)
            ax4.set_title('城乡结构', fontsize=14, fontweight='bold')
        
        # 5. 时间趋势图（近5年）
        ax5 = plt.subplot2grid((3, 2), (2, 1))
        
        # 获取该地区近5年的数据
        region_data = df[df['region_name'] == region_name].sort_values('year')
        if len(region_data) >= 2:
            # 取最近5年
            recent_data = region_data.tail(5)
            
            ax5.plot(recent_data['year'], recent_data['population_total'], 'o-', 
                    color='#1f77b4', linewidth=2, markersize=8)
            ax5.set_title(f'近5年总人口变化趋势', fontsize=14, fontweight='bold')
            ax5.set_xlabel('年份')
            ax5.set_ylabel('总人口')
            ax5.grid(True, linestyle='--', alpha=0.7)
            ax5.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'{x/10000:.0f}万'))
            ax5.set_xticks(recent_data['year'])
        else:
            ax5.text(0.5, 0.5, '无足够的历史数据', ha='center', va='center', transform=ax5.transAxes)
            ax5.set_title('近5年总人口变化趋势', fontsize=14, fontweight='bold')
        
        plt.tight_layout(rect=[0, 0, 1, 0.96])
        
        # 保存
        if save_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            save_path = os.path.join(
                self.output_dir,
                f'dashboard_{region_name}_{year}_{timestamp}.png'
            )
        
        plt.savefig(save_path, dpi=self.dpi, bbox_inches='tight', facecolor='white')
        
        plt.close(fig)
        
        return {
            'status': 'success',
            'chart_type': 'dashboard',
            'region': region_name,
            'year': year,
            'save_path': save_path,
            'summary': {
                'region': region_name,
                'year': year,
                'total_population': row.get('population_total'),
                'urbanization_rate': row.get('urbanization_rate'),
                'sex_ratio': row.get('sex_ratio'),
                'aging_index': row.get('aging_index')
            }
        }
    
    # ========== 批量生成图表 ==========
    
    def generate_all_charts(
        self,
        df: pd.DataFrame,
        regions: Optional[List[str]] = None,
        years: Optional[List[int]] = None
    ) -> List[Dict[str, Any]]:
        """
        批量生成所有图表
        
        Args:
            df: 数据DataFrame
            regions: 地区列表
            years: 年份列表
            
        Returns:
            所有图表的结果列表
        """
        results = []
        
        if regions is None:
            regions = df['region_name'].unique().tolist()
        
        if years is None:
            years = sorted(df['year'].unique().tolist())
        
        # 1. 为每个地区每年生成仪表盘
        for region in regions[:3]:  # 限制前3个地区作为示例
            for year in years[-2:]:  # 限制最近2年
                try:
                    result = self.create_dashboard(df, region, year)
                    results.append(result)
                except Exception as e:
                    logger.error(f"生成仪表盘失败 {region} {year}: {e}")
        
        # 2. 生成总人口趋势图
        try:
            result = self.plot_population_trend(
                df, regions=regions[:5], metric='population_total'
            )
            results.append(result)
        except Exception as e:
            logger.error(f"生成趋势图失败: {e}")
        
        # 3. 生成热力图
        try:
            result = self.plot_heatmap(
                df, metric='population_total', regions=regions,
                start_year=min(years) if years else None,
                end_year=max(years) if years else None
            )
            results.append(result)
        except Exception as e:
            logger.error(f"生成热力图失败: {e}")
        
        # 4. 生成地区分布图
        if years:
            try:
                result = self.plot_regional_distribution(
                    df, year=max(years), metric='population_total'
                )
                results.append(result)
            except Exception as e:
                logger.error(f"生成地区分布图失败: {e}")
        
        return results


# 便捷函数
def visualize_population_data(
    df: pd.DataFrame,
    chart_type: str = 'trend',
    **kwargs
) -> Dict[str, Any]:
    """
    便捷函数：生成人口数据可视化图表
    
    Args:
        df: 数据DataFrame
        chart_type: 图表类型
            - 'trend': 趋势图
            - 'pyramid': 人口金字塔
            - 'heatmap': 热力图
            - 'distribution': 地区分布
            - 'dashboard': 综合仪表盘
        **kwargs: 其他参数
        
    Returns:
        图表结果
    """
    visualizer = PopulationVisualizer()
    
    if chart_type == 'trend':
        return visualizer.plot_population_trend(df, **kwargs)
    elif chart_type == 'pyramid':
        return visualizer.plot_population_pyramid(df, **kwargs)
    elif chart_type == 'heatmap':
        return visualizer.plot_heatmap(df, **kwargs)
    elif chart_type == 'distribution':
        return visualizer.plot_regional_distribution(df, **kwargs)
    elif chart_type == 'dashboard':
        return visualizer.create_dashboard(df, **kwargs)
    else:
        return {'status': 'error', 'message': f'不支持的图表类型: {chart_type}'}
