#!/usr/bin/env python3
import argparse
import csv
import json
import math
import sys
from dataclasses import dataclass
from datetime import datetime
from typing import List, Dict, Optional, Tuple, Any


@dataclass
class MonthlyData:
    month: str
    revenue: float
    cost: float
    gross_margin: float
    avg_price: Optional[float] = None
    units_sold: Optional[float] = None
    product_mix_high_margin: Optional[float] = None
    raw_material_cost: Optional[float] = None
    labor_cost: Optional[float] = None
    other_cost: Optional[float] = None
    month_num: int = 0
    month_of_year: int = 0


@dataclass
class AnomalyResult:
    month: str
    gross_margin: float
    historical_mean: float
    historical_std: float
    seasonal_mean: Optional[float]
    z_score: float
    deviation: float
    is_anomaly: bool
    anomaly_type: str
    attribution: Dict[str, Any]


class GrossMarginAnalyzer:
    def __init__(self, std_multiplier: float = 2.0):
        self.std_multiplier = std_multiplier
        self.data: List[MonthlyData] = []
        self._data_by_month: Dict[str, MonthlyData] = {}
        self._data_by_index: Dict[int, MonthlyData] = {}

    def _parse_month(self, month_str: str) -> Tuple[int, int]:
        try:
            if '-' in month_str:
                year, month = month_str.split('-')
                return int(year), int(month)
            else:
                return 2024, int(month_str)
        except ValueError:
            print(f"错误: 无法解析月份格式 '{month_str}'", file=sys.stderr)
            sys.exit(1)

    def _validate_data(self, data: MonthlyData):
        if data.cost <= 0:
            print(f"错误: 月份 {data.month} 的成本必须大于0", file=sys.stderr)
            sys.exit(1)
        
        if data.revenue <= 0:
            print(f"错误: 月份 {data.month} 的收入必须大于0", file=sys.stderr)
            sys.exit(1)
        
        calculated_gm = (data.revenue - data.cost) / data.revenue
        if abs(calculated_gm - data.gross_margin) > 0.001:
            print(f"警告: 月份 {data.month} 的毛利率计算不一致", file=sys.stderr)
            print(f"  数据中: {data.gross_margin:.4%}", file=sys.stderr)
            print(f"  计算值: {calculated_gm:.4%}", file=sys.stderr)
        
        if data.raw_material_cost is not None and data.labor_cost is not None:
            total_components = data.raw_material_cost + data.labor_cost
            if data.other_cost is not None:
                total_components += data.other_cost
            if abs(total_components - data.cost) > 1.0:
                print(f"警告: 月份 {data.month} 的成本构成不匹配", file=sys.stderr)
                print(f"  总成本: {data.cost:.2f}", file=sys.stderr)
                print(f"  原材料+人工+其他: {total_components:.2f}", file=sys.stderr)
                print(f"  差值: {abs(total_components - data.cost):.2f}", file=sys.stderr)

    def load_data_from_csv(self, filepath: str):
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for i, row in enumerate(reader):
                    try:
                        month = row['month']
                        revenue = float(row['revenue'])
                        cost = float(row['cost'])
                        gross_margin = float(row['gross_margin'])
                        
                        avg_price = float(row['avg_price']) if row.get('avg_price') and row['avg_price'] else None
                        units_sold = float(row['units_sold']) if row.get('units_sold') and row['units_sold'] else None
                        product_mix_high_margin = float(row['product_mix_high_margin']) if row.get('product_mix_high_margin') and row['product_mix_high_margin'] else None
                        raw_material_cost = float(row['raw_material_cost']) if row.get('raw_material_cost') and row['raw_material_cost'] else None
                        labor_cost = float(row['labor_cost']) if row.get('labor_cost') and row['labor_cost'] else None
                        other_cost = float(row['other_cost']) if row.get('other_cost') and row['other_cost'] else None
                        
                        year, month_of_year = self._parse_month(month)
                        
                        data = MonthlyData(
                            month=month,
                            revenue=revenue,
                            cost=cost,
                            gross_margin=gross_margin,
                            avg_price=avg_price,
                            units_sold=units_sold,
                            product_mix_high_margin=product_mix_high_margin,
                            raw_material_cost=raw_material_cost,
                            labor_cost=labor_cost,
                            other_cost=other_cost,
                            month_num=i + 1,
                            month_of_year=month_of_year
                        )
                        
                        self._validate_data(data)
                        self.data.append(data)
                        self._data_by_month[month] = data
                        self._data_by_index[i + 1] = data
                        
                    except (ValueError, KeyError) as e:
                        print(f"错误: 解析CSV文件第 {i+2} 行时出错: {e}", file=sys.stderr)
                        sys.exit(1)
                        
        except FileNotFoundError:
            print(f"错误: 文件 '{filepath}' 不存在", file=sys.stderr)
            sys.exit(1)
        except IOError as e:
            print(f"错误: 无法读取文件 '{filepath}': {e}", file=sys.stderr)
            sys.exit(1)
        except csv.Error as e:
            print(f"错误: CSV文件格式错误 '{filepath}': {e}", file=sys.stderr)
            sys.exit(1)

    def load_data_from_json(self, filepath: str):
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                json_data = json.load(f)
                
                for i, row in enumerate(json_data):
                    try:
                        month = row['month']
                        revenue = float(row['revenue'])
                        cost = float(row['cost'])
                        gross_margin = float(row['gross_margin'])
                        
                        avg_price = float(row['avg_price']) if row.get('avg_price') else None
                        units_sold = float(row['units_sold']) if row.get('units_sold') else None
                        product_mix_high_margin = float(row['product_mix_high_margin']) if row.get('product_mix_high_margin') else None
                        raw_material_cost = float(row['raw_material_cost']) if row.get('raw_material_cost') else None
                        labor_cost = float(row['labor_cost']) if row.get('labor_cost') else None
                        other_cost = float(row['other_cost']) if row.get('other_cost') else None
                        
                        year, month_of_year = self._parse_month(month)
                        
                        data = MonthlyData(
                            month=month,
                            revenue=revenue,
                            cost=cost,
                            gross_margin=gross_margin,
                            avg_price=avg_price,
                            units_sold=units_sold,
                            product_mix_high_margin=product_mix_high_margin,
                            raw_material_cost=raw_material_cost,
                            labor_cost=labor_cost,
                            other_cost=other_cost,
                            month_num=i + 1,
                            month_of_year=month_of_year
                        )
                        
                        self._validate_data(data)
                        self.data.append(data)
                        self._data_by_month[month] = data
                        self._data_by_index[i + 1] = data
                        
                    except (ValueError, KeyError) as e:
                        print(f"错误: 解析JSON数据第 {i+1} 项时出错: {e}", file=sys.stderr)
                        sys.exit(1)
                        
        except FileNotFoundError:
            print(f"错误: 文件 '{filepath}' 不存在", file=sys.stderr)
            sys.exit(1)
        except IOError as e:
            print(f"错误: 无法读取文件 '{filepath}': {e}", file=sys.stderr)
            sys.exit(1)
        except json.JSONDecodeError as e:
            print(f"错误: JSON文件格式错误 '{filepath}': {e}", file=sys.stderr)
            sys.exit(1)

    def _calculate_statistics(self, values: List[float]) -> Tuple[float, float]:
        n = len(values)
        if n == 0:
            return 0.0, 0.0
        if n == 1:
            return values[0], 0.0
        
        mean = sum(values) / n
        variance = sum((x - mean) ** 2 for x in values) / (n - 1)
        std = math.sqrt(variance)
        return mean, std

    def _get_historical_baseline(self, current_month_num: int) -> List[MonthlyData]:
        baseline = []
        for d in self.data:
            if d.month_num < current_month_num:
                baseline.append(d)
        return baseline

    def _get_seasonal_baseline(self, current_month_of_year: int, current_month_num: int) -> List[MonthlyData]:
        baseline = []
        for d in self.data:
            if d.month_of_year == current_month_of_year and d.month_num < current_month_num:
                baseline.append(d)
        return baseline

    def _is_outlier(self, value: float, values: List[float]) -> bool:
        if len(values) < 4:
            return False
        
        sorted_values = sorted(values)
        n = len(sorted_values)
        
        q1 = sorted_values[n // 4]
        q3 = sorted_values[3 * n // 4]
        iqr = q3 - q1
        
        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr
        
        return value < lower_bound or value > upper_bound

    def _filter_outliers(self, values: List[float]) -> List[float]:
        if len(values) < 4:
            return values
        
        sorted_values = sorted(values)
        n = len(sorted_values)
        
        q1 = sorted_values[n // 4]
        q3 = sorted_values[3 * n // 4]
        iqr = q3 - q1
        
        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr
        
        return [v for v in values if lower_bound <= v <= upper_bound]

    def _analyze_attribute(self, current_data: MonthlyData) -> Dict[str, Any]:
        historical_baseline = self._get_historical_baseline(current_data.month_num)
        
        if not historical_baseline:
            return {"error": "没有足够的历史数据进行归因分析"}
        
        recent_baseline = historical_baseline[-min(6, len(historical_baseline)):]
        
        avg_revenue_baseline = sum(d.revenue for d in recent_baseline) / len(recent_baseline)
        avg_cost_baseline = sum(d.cost for d in recent_baseline) / len(recent_baseline)
        avg_gm_baseline = sum(d.gross_margin for d in recent_baseline) / len(recent_baseline)
        
        revenue_change_pct = (current_data.revenue - avg_revenue_baseline) / avg_revenue_baseline * 100 if avg_revenue_baseline > 0 else 0
        cost_change_pct = (current_data.cost - avg_cost_baseline) / avg_cost_baseline * 100 if avg_cost_baseline > 0 else 0
        gm_deviation = current_data.gross_margin - avg_gm_baseline
        
        attribution = {
            "baseline_period": f"{recent_baseline[0].month if recent_baseline else 'N/A'} to {recent_baseline[-1].month if recent_baseline else 'N/A'}",
            "baseline_months_count": len(recent_baseline),
            "baseline_avg_gross_margin": round(avg_gm_baseline, 4),
            "current_gross_margin": round(current_data.gross_margin, 4),
            "gross_margin_deviation": round(gm_deviation, 4),
            "revenue_change_pct": round(revenue_change_pct, 2),
            "cost_change_pct": round(cost_change_pct, 2),
            "details": {}
        }
        
        is_decline = gm_deviation < 0
        revenue_driver_score = 0
        cost_driver_score = 0
        product_mix_score = 0
        
        if is_decline:
            if revenue_change_pct < -5:
                revenue_driver_score += 2
                attribution["details"]["revenue_decline"] = f"收入下降 {abs(revenue_change_pct):.2f}%"
            
            if current_data.avg_price is not None:
                avg_price_baseline = sum(d.avg_price for d in recent_baseline if d.avg_price) / len([d for d in recent_baseline if d.avg_price]) if [d for d in recent_baseline if d.avg_price] else 0
                if avg_price_baseline > 0:
                    price_change_pct = (current_data.avg_price - avg_price_baseline) / avg_price_baseline * 100
                    attribution["details"]["price_change"] = f"平均单价变化 {price_change_pct:.2f}%"
                    if price_change_pct < -5:
                        revenue_driver_score += 3
                        attribution["details"]["price_decline"] = f"平均单价下跌 {abs(price_change_pct):.2f}%"

            if current_data.product_mix_high_margin is not None:
                mix_baseline = sum(d.product_mix_high_margin for d in recent_baseline if d.product_mix_high_margin) / len([d for d in recent_baseline if d.product_mix_high_margin]) if [d for d in recent_baseline if d.product_mix_high_margin] else 0
                if mix_baseline > 0:
                    mix_change = current_data.product_mix_high_margin - mix_baseline
                    mix_change_pct = mix_change * 100
                    attribution["details"]["product_mix_change"] = f"高毛利产品占比变化 {mix_change_pct:.2f} 个百分点"
                    if mix_change < -0.05:
                        product_mix_score += 3
                        attribution["details"]["product_mix_shift"] = f"高毛利产品占比下降 {abs(mix_change_pct):.2f} 个百分点"

            if cost_change_pct > 5:
                cost_driver_score += 2
                attribution["details"]["cost_increase"] = f"成本上升 {cost_change_pct:.2f}%"
            
            if current_data.raw_material_cost is not None:
                rm_baseline = sum(d.raw_material_cost for d in recent_baseline if d.raw_material_cost) / len([d for d in recent_baseline if d.raw_material_cost]) if [d for d in recent_baseline if d.raw_material_cost] else 0
                if rm_baseline > 0:
                    rm_change_pct = (current_data.raw_material_cost - rm_baseline) / rm_baseline * 100
                    attribution["details"]["raw_material_change"] = f"原材料成本变化 {rm_change_pct:.2f}%"
                    if rm_change_pct > 5:
                        cost_driver_score += 3
                        attribution["details"]["raw_material_increase"] = f"原材料成本上升 {rm_change_pct:.2f}%"

            if current_data.labor_cost is not None:
                labor_baseline = sum(d.labor_cost for d in recent_baseline if d.labor_cost) / len([d for d in recent_baseline if d.labor_cost]) if [d for d in recent_baseline if d.labor_cost] else 0
                if labor_baseline > 0:
                    labor_change_pct = (current_data.labor_cost - labor_baseline) / labor_baseline * 100
                    attribution["details"]["labor_cost_change"] = f"人工成本变化 {labor_change_pct:.2f}%"
                    if labor_change_pct > 5:
                        cost_driver_score += 2
                        attribution["details"]["labor_increase"] = f"人工成本上升 {labor_change_pct:.2f}%"
        else:
            if revenue_change_pct > 5:
                revenue_driver_score += 2
                attribution["details"]["revenue_increase"] = f"收入增长 {revenue_change_pct:.2f}%"
            
            if cost_change_pct < -5:
                cost_driver_score += 2
                attribution["details"]["cost_decline"] = f"成本下降 {abs(cost_change_pct):.2f}%"

        attribution["scores"] = {
            "revenue_driver": revenue_driver_score,
            "cost_driver": cost_driver_score,
            "product_mix": product_mix_score
        }

        max_score = max(revenue_driver_score, cost_driver_score, product_mix_score)
        
        if is_decline:
            if max_score == 0:
                if abs(revenue_change_pct) > abs(cost_change_pct):
                    attribution["primary_cause"] = "收入端变化"
                    attribution["cause_detail"] = "收入变化幅度大于成本变化幅度"
                else:
                    attribution["primary_cause"] = "成本端变化"
                    attribution["cause_detail"] = "成本变化幅度大于收入变化幅度"
            elif product_mix_score == max_score and product_mix_score >= revenue_driver_score and product_mix_score >= cost_driver_score:
                attribution["primary_cause"] = "产品结构变化"
                attribution["cause_detail"] = "高毛利产品占比显著变化"
            elif revenue_driver_score == max_score and revenue_driver_score >= cost_driver_score:
                attribution["primary_cause"] = "收入端变化"
                if "price_decline" in attribution["details"]:
                    attribution["cause_detail"] = "单价下跌是主要因素"
                else:
                    attribution["cause_detail"] = "收入显著下降"
            elif cost_driver_score == max_score:
                attribution["primary_cause"] = "成本端变化"
                if "raw_material_increase" in attribution["details"]:
                    attribution["cause_detail"] = "原材料涨价是主要因素"
                elif "labor_increase" in attribution["details"]:
                    attribution["cause_detail"] = "人工成本上升是主要因素"
                else:
                    attribution["cause_detail"] = "成本显著上升"
            else:
                attribution["primary_cause"] = "多因素共同影响"
                attribution["cause_detail"] = "收入和成本端均有显著变化"
        else:
            if max_score == 0:
                if abs(revenue_change_pct) > abs(cost_change_pct):
                    attribution["primary_cause"] = "收入端变化"
                    attribution["cause_detail"] = "收入变化幅度大于成本变化幅度"
                else:
                    attribution["primary_cause"] = "成本端变化"
                    attribution["cause_detail"] = "成本变化幅度大于收入变化幅度"
            elif product_mix_score == max_score and product_mix_score >= revenue_driver_score and product_mix_score >= cost_driver_score:
                attribution["primary_cause"] = "产品结构变化"
                attribution["cause_detail"] = "高毛利产品占比显著变化"
            elif revenue_driver_score == max_score and revenue_driver_score >= cost_driver_score:
                attribution["primary_cause"] = "收入端变化"
                if "revenue_increase" in attribution["details"]:
                    attribution["cause_detail"] = "收入增长是主要因素"
                else:
                    attribution["cause_detail"] = "收入显著增长"
            elif cost_driver_score == max_score:
                attribution["primary_cause"] = "成本端变化"
                if "cost_decline" in attribution["details"]:
                    attribution["cause_detail"] = "成本下降是主要因素"
                else:
                    attribution["cause_detail"] = "成本显著下降"
            else:
                attribution["primary_cause"] = "多因素共同影响"
                attribution["cause_detail"] = "收入和成本端均有显著变化"

        return attribution

    def _calculate_iqr_bounds(self, values: List[float]) -> Tuple[float, float, float, float]:
        if len(values) < 4:
            return 0.0, 0.0, 0.0, 0.0
        
        sorted_values = sorted(values)
        n = len(sorted_values)
        
        q1_idx = n // 4
        q3_idx = 3 * n // 4
        
        q1 = sorted_values[q1_idx]
        q3 = sorted_values[q3_idx]
        iqr = q3 - q1
        
        lower_bound = q1 - self.std_multiplier * iqr
        upper_bound = q3 + self.std_multiplier * iqr
        
        return q1, q3, lower_bound, upper_bound

    def detect_anomalies(self) -> List[AnomalyResult]:
        if not self.data:
            return []

        MIN_HISTORICAL_DATA = 4
        
        results = []
        
        for current_data in self.data:
            historical_baseline = self._get_historical_baseline(current_data.month_num)
            seasonal_baseline = self._get_seasonal_baseline(current_data.month_of_year, current_data.month_num)
            
            if len(historical_baseline) < MIN_HISTORICAL_DATA:
                results.append(AnomalyResult(
                    month=current_data.month,
                    gross_margin=current_data.gross_margin,
                    historical_mean=0,
                    historical_std=0,
                    seasonal_mean=None,
                    z_score=0,
                    deviation=0,
                    is_anomaly=False,
                    anomaly_type="insufficient_data",
                    attribution={"error": f"需要至少{MIN_HISTORICAL_DATA}个月历史数据才能进行异常检测"}
                ))
                continue
            
            historical_gms = [d.gross_margin for d in historical_baseline]
            filtered_historical_gms = self._filter_outliers(historical_gms)
            
            if len(filtered_historical_gms) < 2:
                filtered_historical_gms = historical_gms
            
            historical_mean, historical_std = self._calculate_statistics(filtered_historical_gms)
            q1, q3, lower_bound, upper_bound = self._calculate_iqr_bounds(filtered_historical_gms)
            
            seasonal_mean = None
            seasonal_factor = 1.0
            
            if seasonal_baseline and len(seasonal_baseline) >= 1:
                seasonal_gms = [d.gross_margin for d in seasonal_baseline]
                seasonal_mean, _ = self._calculate_statistics(seasonal_gms)
                if historical_mean > 0:
                    seasonal_factor = seasonal_mean / historical_mean
            
            adjusted_historical_mean = historical_mean * seasonal_factor
            
            deviation_from_historical = abs(current_data.gross_margin - adjusted_historical_mean)
            
            z_score = (current_data.gross_margin - adjusted_historical_mean) / historical_std if historical_std > 0 else 0
            
            is_anomaly = False
            min_absolute_deviation = 0.05
            
            if historical_std > 0.002:
                is_z_anomaly = abs(z_score) > self.std_multiplier
                is_iqr_anomaly = False
                if q1 != q3:
                    is_iqr_anomaly = current_data.gross_margin < lower_bound * seasonal_factor or current_data.gross_margin > upper_bound * seasonal_factor
                
                is_absolute_anomaly = deviation_from_historical > min_absolute_deviation
                
                is_anomaly = is_z_anomaly and is_iqr_anomaly and is_absolute_anomaly
            
            anomaly_type = "normal"
            if is_anomaly:
                if current_data.gross_margin < adjusted_historical_mean:
                    anomaly_type = "gross_margin_decline"
                else:
                    anomaly_type = "gross_margin_increase"
            
            attribution = {}
            if is_anomaly:
                attribution = self._analyze_attribute(current_data)
            
            results.append(AnomalyResult(
                month=current_data.month,
                gross_margin=current_data.gross_margin,
                historical_mean=historical_mean,
                historical_std=historical_std,
                seasonal_mean=seasonal_mean,
                z_score=z_score,
                deviation=deviation_from_historical,
                is_anomaly=is_anomaly,
                anomaly_type=anomaly_type,
                attribution=attribution
            ))

        return results

    def generate_report(self, results: List[AnomalyResult], output_format: str = 'text') -> str:
        anomalies = [r for r in results if r.is_anomaly]
        
        if output_format == 'json':
            report = {
                "analysis_date": datetime.now().isoformat(),
                "total_months": len(self.data),
                "statistics": {
                    "anomaly_threshold": f"±{self.std_multiplier} 个标准差",
                    "note": "使用滚动历史基线（仅历史数据），排除历史异常值"
                },
                "anomaly_count": len(anomalies),
                "anomalies": [
                    {
                        "month": a.month,
                        "gross_margin": round(a.gross_margin, 4),
                        "historical_mean": round(a.historical_mean, 4),
                        "historical_std": round(a.historical_std, 4),
                        "seasonal_mean": round(a.seasonal_mean, 4) if a.seasonal_mean else None,
                        "deviation_from_historical": round(a.deviation, 4),
                        "z_score": round(a.z_score, 2),
                        "anomaly_type": a.anomaly_type,
                        "attribution": a.attribution
                    }
                    for a in anomalies
                ]
            }
            return json.dumps(report, ensure_ascii=False, indent=2)
        
        lines = []
        lines.append("=" * 80)
        lines.append("毛利率异常检测与归因分析报告")
        lines.append("=" * 80)
        lines.append(f"分析日期: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"数据月份: {len(self.data)} 个月")
        lines.append("-" * 80)
        
        lines.append("分析方法说明:")
        lines.append("  1. 滚动历史基线: 仅使用当前月份之前的历史数据")
        lines.append("  2. 异常值过滤: 使用IQR方法过滤历史数据中的异常值")
        lines.append("  3. 季节性参考: 与往年同期数据进行比较（如有）")
        lines.append(f"  4. 异常阈值: 历史均值 ± {self.std_multiplier} 个标准差")
        
        lines.append("-" * 80)
        lines.append(f"异常检测结果:")
        lines.append(f"  异常月份数量: {len(anomalies)}")
        lines.append("")
        
        if anomalies:
            for i, a in enumerate(anomalies, 1):
                lines.append(f"【异常月份 #{i}】{a.month}")
                lines.append(f"  当前毛利率: {a.gross_margin:.4%}")
                lines.append(f"  历史均值: {a.historical_mean:.4%}")
                lines.append(f"  历史标准差: {a.historical_std:.4%}")
                if a.seasonal_mean is not None:
                    lines.append(f"  往年同期均值: {a.seasonal_mean:.4%}")
                lines.append(f"  偏离历史均值: {a.deviation:.4%} (Z-score: {a.z_score:.2f})")
                lines.append(f"  异常类型: {a.anomaly_type}")
                
                if a.attribution and 'error' not in a.attribution:
                    lines.append(f"  归因分析:")
                    lines.append(f"    主要原因: {a.attribution.get('primary_cause', '未知')}")
                    lines.append(f"    详细说明: {a.attribution.get('cause_detail', '')}")
                    lines.append(f"    基线月份数: {a.attribution.get('baseline_months_count', 0)}")
                    
                    if a.attribution.get('details'):
                        lines.append(f"    具体指标变化:")
                        for key, value in a.attribution['details'].items():
                            if not key.endswith('_decline') and not key.endswith('_increase') and not key.endswith('_shift'):
                                lines.append(f"      - {value}")
                
                lines.append("")
        else:
            lines.append("  未检测到异常月份。")
        
        lines.append("=" * 80)
        
        return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description='毛利率异常检测与归因分析工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例用法:
  python gross_margin_analyzer.py --input data.csv
  python gross_margin_analyzer.py --input data.json --output report.json
  python gross_margin_analyzer.py --input data.csv --std 2.0
  python gross_margin_analyzer.py --csv data.csv (旧用法, 仍支持)
  python gross_margin_analyzer.py --json data.json (旧用法, 仍支持)

分析方法:
  1. 滚动历史基线: 仅使用当前月份之前的历史数据（不包含当前月和未来数据）
  2. 异常值过滤: 使用IQR方法自动过滤历史数据中的异常值
  3. 季节性参考: 与往年同期数据进行比较（如有）
  4. 异常检测: 超出历史均值 ± N个标准差 标记为异常
  5. 归因分析: 分析收入端、成本端、产品结构变化的影响

数据格式要求 (CSV/JSON):
  - month: 月份 (如 "2024-01")
  - revenue: 收入
  - cost: 总成本
  - gross_margin: 毛利率 (0-1之间的小数)
  - avg_price (可选): 平均单价
  - units_sold (可选): 销量
  - product_mix_high_margin (可选): 高毛利产品占比 (0-1)
  - raw_material_cost (可选): 原材料成本
  - labor_cost (可选): 人工成本
  - other_cost (可选): 其他成本

成本构成验证:
  如提供 raw_material_cost, labor_cost, other_cost，将自动验证:
  总成本 = 原材料成本 + 人工成本 + 其他成本
        '''
    )
    
    parser.add_argument('--input', type=str, help='数据文件路径 (支持.csv或.json格式)')
    parser.add_argument('--csv', type=str, help='CSV格式数据文件路径')
    parser.add_argument('--json', type=str, help='JSON格式数据文件路径')
    parser.add_argument('--std', type=float, default=1.5, help='异常检测标准差倍数 (默认: 1.5)')
    parser.add_argument('--output', type=str, help='输出报告文件路径')
    parser.add_argument('--format', type=str, choices=['text', 'json'], default='text', help='输出格式 (text 或 json)')
    
    args = parser.parse_args()
    
    if not args.input and not args.csv and not args.json:
        parser.error('必须提供 --input, --csv 或 --json 参数指定数据文件')
    
    analyzer = GrossMarginAnalyzer(std_multiplier=args.std)
    
    if args.input:
        if args.input.lower().endswith('.csv'):
            analyzer.load_data_from_csv(args.input)
        elif args.input.lower().endswith('.json'):
            analyzer.load_data_from_json(args.input)
        else:
            print(f"错误: 无法识别的文件格式 '{args.input}'", file=sys.stderr)
            print("请使用 .csv 或 .json 扩展名的文件", file=sys.stderr)
            sys.exit(1)
    elif args.csv:
        analyzer.load_data_from_csv(args.csv)
    else:
        analyzer.load_data_from_json(args.json)
    
    results = analyzer.detect_anomalies()
    report = analyzer.generate_report(results, output_format=args.format)
    
    if args.output:
        try:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(report)
            print(f"报告已保存到: {args.output}")
        except IOError as e:
            print(f"错误: 无法写入文件 '{args.output}': {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(report)
    
    anomalies = [r for r in results if r.is_anomaly]
    return len(anomalies)


if __name__ == '__main__':
    sys.exit(main())
