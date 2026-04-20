#!/usr/bin/env python3
import csv
import json
import math
import random
from dataclasses import dataclass, asdict
from typing import List, Dict, Any


@dataclass
class FinancialData:
    month: str
    revenue: float
    cost: float
    gross_margin: float
    avg_price: float
    units_sold: float
    product_mix_high_margin: float
    raw_material_cost: float
    labor_cost: float
    other_cost: float
    anomaly_type: str = "normal"
    anomaly_description: str = ""


class DemoDataGenerator:
    def __init__(self, base_year: int = 2024, seed: int = 42):
        self.base_year = base_year
        random.seed(seed)
        
        self.base_revenue = 1000000.0
        self.base_avg_price = 100.0
        self.base_units_sold = 10000.0
        self.base_gross_margin = 0.35
        self.base_high_margin_mix = 0.40
        self.base_raw_material_ratio = 0.45
        self.base_labor_ratio = 0.20
        self.base_other_ratio = 1.0 - self.base_gross_margin - self.base_raw_material_ratio - self.base_labor_ratio
        
        self.seasonal_pattern = {
            1: 0.95,
            2: 0.90,
            3: 1.00,
            4: 1.05,
            5: 1.10,
            6: 1.15,
            7: 1.20,
            8: 1.25,
            9: 1.10,
            10: 1.05,
            11: 1.00,
            12: 0.95,
        }
        
        self.anomaly_months = {
            13: "revenue_decline",
            18: "cost_increase",
            22: "product_mix_shift"
        }

    def _generate_month_name(self, month_num: int) -> str:
        year = self.base_year + (month_num - 1) // 12
        month = ((month_num - 1) % 12) + 1
        return f"{year}-{month:02d}"

    def _get_month_of_year(self, month_num: int) -> int:
        return ((month_num - 1) % 12) + 1

    def _generate_normal_month(self, month_num: int, previous_data: Dict[int, FinancialData]) -> FinancialData:
        month_name = self._generate_month_name(month_num)
        month_of_year = self._get_month_of_year(month_num)
        
        seasonal_factor = self.seasonal_pattern[month_of_year]
        
        revenue = self.base_revenue * seasonal_factor * (1 + random.uniform(-0.03, 0.03))
        avg_price = self.base_avg_price * (1 + random.uniform(-0.015, 0.015))
        units_sold = revenue / avg_price
        
        high_margin_mix = self.base_high_margin_mix + random.uniform(-0.02, 0.02)
        
        gross_margin = self.base_gross_margin * (1 + random.uniform(-0.08, 0.08))
        gross_margin = max(0.25, min(0.45, gross_margin))
        
        total_cost = revenue * (1 - gross_margin)
        
        raw_material_ratio = self.base_raw_material_ratio / (1 - self.base_gross_margin)
        labor_ratio = self.base_labor_ratio / (1 - self.base_gross_margin)
        
        raw_material_ratio *= (1 + random.uniform(-0.02, 0.02))
        labor_ratio *= (1 + random.uniform(-0.015, 0.015))
        
        raw_material_cost = total_cost * raw_material_ratio
        labor_cost = total_cost * labor_ratio
        other_cost = total_cost - raw_material_cost - labor_cost
        
        return FinancialData(
            month=month_name,
            revenue=revenue,
            cost=total_cost,
            gross_margin=gross_margin,
            avg_price=avg_price,
            units_sold=units_sold,
            product_mix_high_margin=high_margin_mix,
            raw_material_cost=raw_material_cost,
            labor_cost=labor_cost,
            other_cost=other_cost,
            anomaly_type="normal",
            anomaly_description=""
        )

    def _generate_revenue_decline_anomaly(self, month_num: int, previous_data: Dict[int, FinancialData]) -> FinancialData:
        month_name = self._generate_month_name(month_num)
        
        baseline = self._generate_normal_month(month_num, previous_data)
        
        avg_price = baseline.avg_price * 0.75
        units_sold = baseline.units_sold * 1.05
        revenue = avg_price * units_sold
        
        high_margin_mix = baseline.product_mix_high_margin
        
        gross_margin = 0.18
        total_cost = revenue * (1 - gross_margin)
        
        cost_ratio_raw = self.base_raw_material_ratio / (1 - self.base_gross_margin)
        cost_ratio_labor = self.base_labor_ratio / (1 - self.base_gross_margin)
        
        raw_material_cost = total_cost * cost_ratio_raw
        labor_cost = total_cost * cost_ratio_labor
        other_cost = total_cost - raw_material_cost - labor_cost
        
        return FinancialData(
            month=month_name,
            revenue=revenue,
            cost=total_cost,
            gross_margin=gross_margin,
            avg_price=avg_price,
            units_sold=units_sold,
            product_mix_high_margin=high_margin_mix,
            raw_material_cost=raw_material_cost,
            labor_cost=labor_cost,
            other_cost=other_cost,
            anomaly_type="revenue_decline",
            anomaly_description="收入下降导致毛利率异常：平均单价下跌25%，对毛利率产生负面影响"
        )

    def _generate_cost_increase_anomaly(self, month_num: int, previous_data: Dict[int, FinancialData]) -> FinancialData:
        month_name = self._generate_month_name(month_num)
        
        baseline = self._generate_normal_month(month_num, previous_data)
        
        revenue = baseline.revenue
        avg_price = baseline.avg_price
        units_sold = baseline.units_sold
        high_margin_mix = baseline.product_mix_high_margin
        
        gross_margin = 0.16
        total_cost = revenue * (1 - gross_margin)
        
        base_cost_ratio_raw = self.base_raw_material_ratio / (1 - self.base_gross_margin)
        base_cost_ratio_labor = self.base_labor_ratio / (1 - self.base_gross_margin)
        
        raw_material_cost = total_cost * base_cost_ratio_raw * 1.50
        labor_cost = total_cost * base_cost_ratio_labor * 1.20
        
        if raw_material_cost + labor_cost > total_cost:
            total_ratio = 1.50 * base_cost_ratio_raw + 1.20 * base_cost_ratio_labor
            scale_factor = 1.0 / total_ratio
            raw_material_cost = total_cost * base_cost_ratio_raw * 1.50 * scale_factor
            labor_cost = total_cost * base_cost_ratio_labor * 1.20 * scale_factor
        
        other_cost = total_cost - raw_material_cost - labor_cost
        
        return FinancialData(
            month=month_name,
            revenue=revenue,
            cost=total_cost,
            gross_margin=gross_margin,
            avg_price=avg_price,
            units_sold=units_sold,
            product_mix_high_margin=high_margin_mix,
            raw_material_cost=raw_material_cost,
            labor_cost=labor_cost,
            other_cost=other_cost,
            anomaly_type="cost_increase",
            anomaly_description="成本上升导致毛利率异常：原材料成本上涨50%，是主要影响因素"
        )

    def _generate_product_mix_shift_anomaly(self, month_num: int, previous_data: Dict[int, FinancialData]) -> FinancialData:
        month_name = self._generate_month_name(month_num)
        
        baseline = self._generate_normal_month(month_num, previous_data)
        
        revenue = baseline.revenue * (1 + random.uniform(-0.01, 0.01))
        avg_price = baseline.avg_price * (1 + random.uniform(-0.01, 0.01))
        units_sold = revenue / avg_price
        
        high_margin_mix = 0.12
        
        gross_margin = 0.17
        total_cost = revenue * (1 - gross_margin)
        
        raw_material_cost = baseline.raw_material_cost * (1 + random.uniform(-0.02, 0.02))
        labor_cost = baseline.labor_cost * (1 + random.uniform(-0.02, 0.02))
        other_cost = total_cost - raw_material_cost - labor_cost
        
        if other_cost < 0:
            adjustment = -other_cost + 1000
            raw_material_cost -= adjustment * 0.6
            labor_cost -= adjustment * 0.4
            other_cost = 1000
            total_cost = raw_material_cost + labor_cost + other_cost
            gross_margin = (revenue - total_cost) / revenue
        
        return FinancialData(
            month=month_name,
            revenue=revenue,
            cost=total_cost,
            gross_margin=gross_margin,
            avg_price=avg_price,
            units_sold=units_sold,
            product_mix_high_margin=high_margin_mix,
            raw_material_cost=raw_material_cost,
            labor_cost=labor_cost,
            other_cost=other_cost,
            anomaly_type="product_mix_shift",
            anomaly_description="产品结构变化导致毛利率异常：高毛利产品占比从40%降至12%，整体毛利率被拉低"
        )

    def generate_24_months_data(self) -> List[FinancialData]:
        data = {}
        
        for month_num in range(1, 25):
            if month_num in self.anomaly_months:
                anomaly_type = self.anomaly_months[month_num]
                if anomaly_type == "revenue_decline":
                    data[month_num] = self._generate_revenue_decline_anomaly(month_num, data)
                elif anomaly_type == "cost_increase":
                    data[month_num] = self._generate_cost_increase_anomaly(month_num, data)
                elif anomaly_type == "product_mix_shift":
                    data[month_num] = self._generate_product_mix_shift_anomaly(month_num, data)
            else:
                data[month_num] = self._generate_normal_month(month_num, data)
        
        for month_num in data:
            d = data[month_num]
            calculated_cost = d.raw_material_cost + d.labor_cost + d.other_cost
            if abs(calculated_cost - d.cost) > 1:
                print(f"警告: 月份 {d.month} 成本不匹配!")
                print(f"  总成本: {d.cost:.2f}")
                print(f"  原材料+人工+其他: {calculated_cost:.2f}")
                print(f"  差值: {calculated_cost - d.cost:.2f}")
        
        return [data[month_num] for month_num in range(1, 25)]

    def save_to_csv(self, data: List[FinancialData], filepath: str, include_anomaly_info: bool = False):
        fieldnames = [
            'month', 'revenue', 'cost', 'gross_margin',
            'avg_price', 'units_sold', 'product_mix_high_margin',
            'raw_material_cost', 'labor_cost', 'other_cost'
        ]
        
        if include_anomaly_info:
            fieldnames.extend(['anomaly_type', 'anomaly_description'])
        
        try:
            with open(filepath, 'w', encoding='utf-8', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                
                for row in data:
                    row_dict = asdict(row)
                    if not include_anomaly_info:
                        row_dict.pop('anomaly_type', None)
                        row_dict.pop('anomaly_description', None)
                    writer.writerow(row_dict)
        except IOError as e:
            print(f"错误: 无法写入文件 '{filepath}': {e}")
            raise

    def save_to_json(self, data: List[FinancialData], filepath: str, include_anomaly_info: bool = False):
        json_data = []
        for row in data:
            row_dict = asdict(row)
            if not include_anomaly_info:
                row_dict.pop('anomaly_type', None)
                row_dict.pop('anomaly_description', None)
            json_data.append(row_dict)
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, ensure_ascii=False, indent=2)
        except IOError as e:
            print(f"错误: 无法写入文件 '{filepath}': {e}")
            raise

    def get_anomaly_info(self) -> Dict[int, Dict[str, str]]:
        anomaly_info = {}
        for month_num, anomaly_type in self.anomaly_months.items():
            month_name = self._generate_month_name(month_num)
            descriptions = {
                "revenue_decline": "收入下降导致毛利率异常：平均单价下跌",
                "cost_increase": "成本上升导致毛利率异常：原材料成本上涨",
                "product_mix_shift": "产品结构变化导致毛利率异常：高毛利产品占比下降"
            }
            expected_attribution = {
                "revenue_decline": "收入端变化",
                "cost_increase": "成本端变化",
                "product_mix_shift": "产品结构变化"
            }
            anomaly_info[month_num] = {
                "month": month_name,
                "anomaly_type": anomaly_type,
                "description": descriptions[anomaly_type],
                "expected_attribution": expected_attribution[anomaly_type]
            }
        return anomaly_info


def main():
    print("=" * 80)
    print("Demo数据生成器")
    print("=" * 80)
    
    generator = DemoDataGenerator(base_year=2024, seed=42)
    
    print("\n生成24个月的模拟财务数据...")
    data = generator.generate_24_months_data()
    
    print("\n验证数据一致性...")
    for d in data:
        calculated_cost = d.raw_material_cost + d.labor_cost + d.other_cost
        if abs(calculated_cost - d.cost) > 0.01:
            print(f"  警告: {d.month} 成本不匹配!")
        else:
            print(f"  {d.month}: 成本验证通过 (原材料+人工+其他 = 总成本)")
    
    print("\n保存数据到文件...")
    generator.save_to_csv(data, 'financial_data.csv', include_anomaly_info=False)
    generator.save_to_csv(data, 'financial_data_with_anomalies.csv', include_anomaly_info=True)
    generator.save_to_json(data, 'financial_data.json', include_anomaly_info=False)
    generator.save_to_json(data, 'financial_data_with_anomalies.json', include_anomaly_info=True)
    
    print("  - financial_data.csv (不含异常标注)")
    print("  - financial_data_with_anomalies.csv (含异常标注)")
    print("  - financial_data.json (不含异常标注)")
    print("  - financial_data_with_anomalies.json (含异常标注)")
    
    anomaly_info = generator.get_anomaly_info()
    
    print("\n" + "-" * 80)
    print("预埋异常信息:")
    print("-" * 80)
    
    for month_num, info in anomaly_info.items():
        print(f"\n月份 #{month_num} ({info['month']}):")
        print(f"  异常类型: {info['anomaly_type']}")
        print(f"  描述: {info['description']}")
        print(f"  预期归因: {info['expected_attribution']}")
    
    print("\n" + "=" * 80)
    print("数据生成完成!")
    print("=" * 80)


if __name__ == '__main__':
    main()
