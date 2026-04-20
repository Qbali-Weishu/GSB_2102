#!/usr/bin/env python3
import argparse
import csv
import json
import math
from dataclasses import dataclass
from datetime import datetime
from typing import List, Dict, Optional, Tuple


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


@dataclass
class AnomalyResult:
    month: str
    gross_margin: float
    mean: float
    std: float
    z_score: float
    deviation: float
    is_anomaly: bool
    attribution: Dict[str, any]


class GrossMarginAnalyzer:
    def __init__(self, std_multiplier: float = 1.5):
        self.std_multiplier = std_multiplier
        self.data: List[MonthlyData] = []

    def load_data_from_csv(self, filepath: str):
        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                data = MonthlyData(
                    month=row['month'],
                    revenue=float(row['revenue']),
                    cost=float(row['cost']),
                    gross_margin=float(row['gross_margin']),
                    avg_price=float(row['avg_price']) if row.get('avg_price') else None,
                    units_sold=float(row['units_sold']) if row.get('units_sold') else None,
                    product_mix_high_margin=float(row['product_mix_high_margin']) if row.get('product_mix_high_margin') else None,
                    raw_material_cost=float(row['raw_material_cost']) if row.get('raw_material_cost') else None,
                    labor_cost=float(row['labor_cost']) if row.get('labor_cost') else None
                )
                self.data.append(data)

    def load_data_from_json(self, filepath: str):
        with open(filepath, 'r', encoding='utf-8') as f:
            json_data = json.load(f)
            for row in json_data:
                data = MonthlyData(
                    month=row['month'],
                    revenue=float(row['revenue']),
                    cost=float(row['cost']),
                    gross_margin=float(row['gross_margin']),
                    avg_price=float(row['avg_price']) if row.get('avg_price') else None,
                    units_sold=float(row['units_sold']) if row.get('units_sold') else None,
                    product_mix_high_margin=float(row['product_mix_high_margin']) if row.get('product_mix_high_margin') else None,
                    raw_material_cost=float(row['raw_material_cost']) if row.get('raw_material_cost') else None,
                    labor_cost=float(row['labor_cost']) if row.get('labor_cost') else None
                )
                self.data.append(data)

    def _calculate_statistics(self, values: List[float]) -> Tuple[float, float]:
        n = len(values)
        if n == 0:
            return 0.0, 0.0
        mean = sum(values) / n
        variance = sum((x - mean) ** 2 for x in values) / n
        std = math.sqrt(variance)
        return mean, std

    def _get_month_index(self, month: str) -> int:
        for i, d in enumerate(self.data):
            if d.month == month:
                return i
        return -1

    def _analyze_attribute(self, anomaly_month: str) -> Dict[str, any]:
        idx = self._get_month_index(anomaly_month)
        if idx < 0:
            return {"error": "Month not found"}

        current = self.data[idx]
        
        baseline_start = max(0, idx - 6)
        baseline_end = idx
        baseline_data = self.data[baseline_start:baseline_end]
        
        if len(baseline_data) < 2:
            baseline_data = self.data[:idx] if idx > 0 else self.data[idx+1:idx+7]
        
        if not baseline_data:
            return {"error": "Insufficient baseline data"}

        avg_revenue_baseline = sum(d.revenue for d in baseline_data) / len(baseline_data)
        avg_cost_baseline = sum(d.cost for d in baseline_data) / len(baseline_data)
        avg_gm_baseline = sum(d.gross_margin for d in baseline_data) / len(baseline_data)

        revenue_change_pct = (current.revenue - avg_revenue_baseline) / avg_revenue_baseline * 100 if avg_revenue_baseline > 0 else 0
        cost_change_pct = (current.cost - avg_cost_baseline) / avg_cost_baseline * 100 if avg_cost_baseline > 0 else 0
        gm_deviation = current.gross_margin - avg_gm_baseline

        attribution = {
            "baseline_period": f"{baseline_data[0].month if baseline_data else 'N/A'} to {baseline_data[-1].month if baseline_data else 'N/A'}",
            "baseline_avg_gross_margin": round(avg_gm_baseline, 4),
            "current_gross_margin": round(current.gross_margin, 4),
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
                attribution["details"]["revenue_decline"] = f"收入下降 {abs(revenue_change_pct):.2f}%，可能由单价下跌或销量减少导致"
            
            if current.avg_price is not None:
                avg_price_baseline = sum(d.avg_price for d in baseline_data if d.avg_price) / len([d for d in baseline_data if d.avg_price]) if [d for d in baseline_data if d.avg_price] else 0
                if avg_price_baseline > 0:
                    price_change_pct = (current.avg_price - avg_price_baseline) / avg_price_baseline * 100
                    attribution["details"]["price_change"] = f"平均单价变化 {price_change_pct:.2f}%"
                    if price_change_pct < -5:
                        revenue_driver_score += 3
                        attribution["details"]["price_decline"] = f"平均单价下跌 {abs(price_change_pct):.2f}%，是收入端主要影响因素"

            if current.product_mix_high_margin is not None:
                mix_baseline = sum(d.product_mix_high_margin for d in baseline_data if d.product_mix_high_margin) / len([d for d in baseline_data if d.product_mix_high_margin]) if [d for d in baseline_data if d.product_mix_high_margin] else 0
                if mix_baseline > 0:
                    mix_change = current.product_mix_high_margin - mix_baseline
                    mix_change_pct = mix_change * 100
                    attribution["details"]["product_mix_change"] = f"高毛利产品占比变化 {mix_change_pct:.2f} 个百分点"
                    if mix_change < -0.05:
                        product_mix_score += 3
                        attribution["details"]["product_mix_shift"] = f"高毛利产品占比下降 {abs(mix_change_pct):.2f} 个百分点，产品结构恶化"

            if cost_change_pct > 5:
                cost_driver_score += 2
                attribution["details"]["cost_increase"] = f"成本上升 {cost_change_pct:.2f}%"
            
            if current.raw_material_cost is not None:
                rm_baseline = sum(d.raw_material_cost for d in baseline_data if d.raw_material_cost) / len([d for d in baseline_data if d.raw_material_cost]) if [d for d in baseline_data if d.raw_material_cost] else 0
                if rm_baseline > 0:
                    rm_change_pct = (current.raw_material_cost - rm_baseline) / rm_baseline * 100
                    attribution["details"]["raw_material_change"] = f"原材料成本变化 {rm_change_pct:.2f}%"
                    if rm_change_pct > 5:
                        cost_driver_score += 3
                        attribution["details"]["raw_material_increase"] = f"原材料成本上升 {rm_change_pct:.2f}%，是成本端主要影响因素"

            if current.labor_cost is not None:
                labor_baseline = sum(d.labor_cost for d in baseline_data if d.labor_cost) / len([d for d in baseline_data if d.labor_cost]) if [d for d in baseline_data if d.labor_cost] else 0
                if labor_baseline > 0:
                    labor_change_pct = (current.labor_cost - labor_baseline) / labor_baseline * 100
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

        return attribution

    def detect_anomalies(self) -> List[AnomalyResult]:
        if not self.data:
            return []

        gross_margins = [d.gross_margin for d in self.data]
        mean, std = self._calculate_statistics(gross_margins)
        
        results = []
        for d in self.data:
            z_score = (d.gross_margin - mean) / std if std > 0 else 0
            deviation = abs(d.gross_margin - mean)
            threshold = self.std_multiplier * std
            is_anomaly = deviation > threshold

            attribution = {}
            if is_anomaly:
                attribution = self._analyze_attribute(d.month)

            results.append(AnomalyResult(
                month=d.month,
                gross_margin=d.gross_margin,
                mean=mean,
                std=std,
                z_score=z_score,
                deviation=deviation,
                is_anomaly=is_anomaly,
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
                    "mean_gross_margin": round(results[0].mean, 4) if results else 0,
                    "std_gross_margin": round(results[0].std, 4) if results else 0,
                    "anomaly_threshold": f"±{self.std_multiplier} 个标准差"
                },
                "anomaly_count": len(anomalies),
                "anomalies": [
                    {
                        "month": a.month,
                        "gross_margin": round(a.gross_margin, 4),
                        "deviation_from_mean": round(a.deviation, 4),
                        "z_score": round(a.z_score, 2),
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
        
        if results:
            lines.append(f"统计分析:")
            lines.append(f"  平均毛利率: {results[0].mean:.4%}")
            lines.append(f"  标准差: {results[0].std:.4%}")
            lines.append(f"  异常阈值: 均值 ± {self.std_multiplier} 个标准差")
            lines.append(f"  异常范围: < {results[0].mean - self.std_multiplier * results[0].std:.4%} 或 > {results[0].mean + self.std_multiplier * results[0].std:.4%}")
        
        lines.append("-" * 80)
        lines.append(f"异常检测结果:")
        lines.append(f"  异常月份数量: {len(anomalies)}")
        lines.append("")
        
        if anomalies:
            for i, a in enumerate(anomalies, 1):
                lines.append(f"【异常月份 #{i}】{a.month}")
                lines.append(f"  当前毛利率: {a.gross_margin:.4%}")
                lines.append(f"  偏离均值: {a.deviation:.4%} (Z-score: {a.z_score:.2f})")
                
                if a.attribution:
                    lines.append(f"  归因分析:")
                    lines.append(f"    主要原因: {a.attribution.get('primary_cause', '未知')}")
                    lines.append(f"    详细说明: {a.attribution.get('cause_detail', '')}")
                    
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
  python gross_margin_analyzer.py --csv data.csv
  python gross_margin_analyzer.py --json data.json --output report.json
  python gross_margin_analyzer.py --csv data.csv --std 2.0
        '''
    )
    
    parser.add_argument('--csv', type=str, help='CSV格式数据文件路径')
    parser.add_argument('--json', type=str, help='JSON格式数据文件路径')
    parser.add_argument('--std', type=float, default=1.5, help='异常检测标准差倍数 (默认: 1.5)')
    parser.add_argument('--output', type=str, help='输出报告文件路径')
    parser.add_argument('--format', type=str, choices=['text', 'json'], default='text', help='输出格式 (text 或 json)')
    
    args = parser.parse_args()
    
    if not args.csv and not args.json:
        parser.error('必须提供 --csv 或 --json 参数指定数据文件')
    
    analyzer = GrossMarginAnalyzer(std_multiplier=args.std)
    
    if args.csv:
        analyzer.load_data_from_csv(args.csv)
    else:
        analyzer.load_data_from_json(args.json)
    
    results = analyzer.detect_anomalies()
    report = analyzer.generate_report(results, output_format=args.format)
    
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"报告已保存到: {args.output}")
    else:
        print(report)
    
    anomalies = [r for r in results if r.is_anomaly]
    return len(anomalies)


if __name__ == '__main__':
    main()
