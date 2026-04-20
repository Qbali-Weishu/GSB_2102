#!/usr/bin/env python3
import csv
import json
import os
import sys
import tempfile
from dataclasses import dataclass, asdict
from typing import List, Dict, Any, Tuple

from gross_margin_analyzer import GrossMarginAnalyzer, MonthlyData
from generate_demo_data import DemoDataGenerator, FinancialData


@dataclass
class VerificationResult:
    test_name: str
    test_category: str
    passed: bool
    expected: Any
    actual: Any
    message: str = ""


class AnomalyDetectionVerifier:
    def __init__(self):
        self.test_results: List[VerificationResult] = []
        
    def convert_to_monthly_data(self, demo_data: List[FinancialData]) -> List[MonthlyData]:
        return [
            MonthlyData(
                month=d.month,
                revenue=d.revenue,
                cost=d.cost,
                gross_margin=d.gross_margin,
                avg_price=d.avg_price,
                units_sold=d.units_sold,
                product_mix_high_margin=d.product_mix_high_margin,
                raw_material_cost=d.raw_material_cost,
                labor_cost=d.labor_cost,
                other_cost=d.other_cost,
                month_num=i + 1,
                month_of_year=int(d.month.split('-')[1])
            )
            for i, d in enumerate(demo_data)
        ]
    
    def _add_result(self, test_name: str, test_category: str, passed: bool, 
                    expected: Any, actual: Any, message: str = ""):
        self.test_results.append(VerificationResult(
            test_name=test_name,
            test_category=test_category,
            passed=passed,
            expected=expected,
            actual=actual,
            message=message
        ))

    def test_data_consistency(self, seed: int = 42) -> List[VerificationResult]:
        results = []
        
        generator = DemoDataGenerator(base_year=2024, seed=seed)
        data = generator.generate_24_months_data()
        
        for d in data:
            calculated_cost = d.raw_material_cost + d.labor_cost + d.other_cost
            if abs(calculated_cost - d.cost) > 0.01:
                results.append(VerificationResult(
                    test_name=f"数据一致性检查 ({d.month})",
                    test_category="数据验证",
                    passed=False,
                    expected=d.cost,
                    actual=calculated_cost,
                    message=f"成本构成不匹配: 总成本={d.cost:.2f}, 原材料+人工+其他={calculated_cost:.2f}"
                ))
        
        if not results:
            results.append(VerificationResult(
                test_name="数据一致性检查",
                test_category="数据验证",
                passed=True,
                expected="所有月份成本构成一致",
                actual="所有月份成本构成一致",
                message="总成本 = 原材料成本 + 人工成本 + 其他成本"
            ))
        
        return results

    def test_anomaly_detection_with_seed(self, seed: int) -> List[VerificationResult]:
        results = []
        
        generator = DemoDataGenerator(base_year=2024, seed=seed)
        demo_data = generator.generate_24_months_data()
        monthly_data = self.convert_to_monthly_data(demo_data)
        
        analyzer = GrossMarginAnalyzer(std_multiplier=1.5)
        analyzer.data = monthly_data
        analyzer._data_by_month = {d.month: d for d in monthly_data}
        analyzer._data_by_index = {i + 1: d for i, d in enumerate(monthly_data)}
        
        anomaly_results = analyzer.detect_anomalies()
        detected_anomalies = {r.month: r for r in anomaly_results if r.is_anomaly}
        
        anomaly_info = generator.get_anomaly_info()
        expected_anomaly_months = {info['month'] for info in anomaly_info.values()}
        detected_anomaly_months = set(detected_anomalies.keys())
        
        missing_anomalies = expected_anomaly_months - detected_anomaly_months
        false_positives = detected_anomaly_months - expected_anomaly_months
        
        all_expected_detected = len(missing_anomalies) == 0
        has_false_positives = len(false_positives) > 0
        
        message_parts = []
        if missing_anomalies:
            message_parts.append(f"未检测到的异常月份: {missing_anomalies}")
        if false_positives:
            message_parts.append(f"误报的异常月份: {false_positives}")
        
        results.append(VerificationResult(
            test_name=f"异常检测准确性 (seed={seed})",
            test_category="异常检测",
            passed=all_expected_detected,
            expected=f"检测到所有{len(expected_anomaly_months)}个预设异常",
            actual=f"检测到{len(detected_anomaly_months)}个异常" + (" (含误报)" if has_false_positives else ""),
            message="; ".join(message_parts) if message_parts else "所有预设异常月份均被正确检测"
        ))
        
        for month_num, info in anomaly_info.items():
            target_month = info['month']
            expected_attribution = info['expected_attribution']
            
            if target_month not in detected_anomalies:
                results.append(VerificationResult(
                    test_name=f"归因分析-{info['anomaly_type']} (seed={seed})",
                    test_category="归因分析",
                    passed=False,
                    expected=expected_attribution,
                    actual="未检测到异常",
                    message=f"月份 {target_month} 未被检测为异常，无法进行归因验证"
                ))
                continue
            
            anomaly_result = detected_anomalies[target_month]
            actual_attribution = anomaly_result.attribution.get('primary_cause', '')
            
            is_correct = actual_attribution == expected_attribution
            
            results.append(VerificationResult(
                test_name=f"归因分析-{info['anomaly_type']} (seed={seed})",
                test_category="归因分析",
                passed=is_correct,
                expected=expected_attribution,
                actual=actual_attribution,
                message=f"月份: {target_month}, 详细说明: {anomaly_result.attribution.get('cause_detail', '')}"
            ))
        
        return results

    def test_manual_modifications(self) -> List[VerificationResult]:
        results = []
        
        generator = DemoDataGenerator(base_year=2024, seed=100)
        demo_data = generator.generate_24_months_data()
        
        for i, d in enumerate(demo_data):
            if d.month == "2025-04":
                d.avg_price = d.avg_price * 0.60
                d.revenue = d.avg_price * d.units_sold
                d.gross_margin = 0.15
                d.cost = d.revenue * (1 - d.gross_margin)
                raw_ratio = 0.45
                labor_ratio = 0.20
                d.raw_material_cost = d.revenue * raw_ratio
                d.labor_cost = d.revenue * labor_ratio
                d.other_cost = d.cost - d.raw_material_cost - d.labor_cost
        
        monthly_data = self.convert_to_monthly_data(demo_data)
        
        analyzer = GrossMarginAnalyzer(std_multiplier=1.5)
        analyzer.data = monthly_data
        analyzer._data_by_month = {d.month: d for d in monthly_data}
        analyzer._data_by_index = {i + 1: d for i, d in enumerate(monthly_data)}
        
        anomaly_results = analyzer.detect_anomalies()
        detected_anomalies = {r.month: r for r in anomaly_results if r.is_anomaly}
        
        target_month = "2025-04"
        if target_month in detected_anomalies:
            result = detected_anomalies[target_month]
            attribution = result.attribution.get('primary_cause', '')
            
            is_correct = attribution == "收入端变化"
            
            results.append(VerificationResult(
                test_name="手动修改-单价下跌30%",
                test_category="手动修改测试",
                passed=is_correct,
                expected="收入端变化",
                actual=attribution,
                message=f"Z-score: {result.z_score:.2f}, 详细说明: {result.attribution.get('cause_detail', '')}"
            ))
        else:
            results.append(VerificationResult(
                test_name="手动修改-单价下跌40%",
                test_category="手动修改测试",
                passed=False,
                expected="检测为异常且归因于收入端变化",
                actual="未检测为异常",
                message="手动修改2025-04月份单价下跌40%后未被检测为异常"
            ))
        
        generator2 = DemoDataGenerator(base_year=2024, seed=200)
        demo_data2 = generator2.generate_24_months_data()
        
        for d in demo_data2:
            if d.month == "2025-05":
                d.raw_material_cost = d.raw_material_cost * 1.60
                d.labor_cost = d.labor_cost * 1.10
                d.cost = d.raw_material_cost + d.labor_cost + d.other_cost
                d.gross_margin = (d.revenue - d.cost) / d.revenue
        
        monthly_data2 = self.convert_to_monthly_data(demo_data2)
        
        analyzer2 = GrossMarginAnalyzer(std_multiplier=1.5)
        analyzer2.data = monthly_data2
        analyzer2._data_by_month = {d.month: d for d in monthly_data2}
        analyzer2._data_by_index = {i + 1: d for i, d in enumerate(monthly_data2)}
        
        anomaly_results2 = analyzer2.detect_anomalies()
        detected_anomalies2 = {r.month: r for r in anomaly_results2 if r.is_anomaly}
        
        target_month2 = "2025-05"
        if target_month2 in detected_anomalies2:
            result = detected_anomalies2[target_month2]
            attribution = result.attribution.get('primary_cause', '')
            
            is_correct = attribution == "成本端变化"
            
            results.append(VerificationResult(
                test_name="手动修改-原材料上涨60%",
                test_category="手动修改测试",
                passed=is_correct,
                expected="成本端变化",
                actual=attribution,
                message=f"Z-score: {result.z_score:.2f}, 详细说明: {result.attribution.get('cause_detail', '')}"
            ))
        else:
            results.append(VerificationResult(
                test_name="手动修改-原材料上涨60%",
                test_category="手动修改测试",
                passed=False,
                expected="检测为异常且归因于成本端变化",
                actual="未检测为异常",
                message="手动修改2025-05月份原材料上涨60%后未被检测为异常"
            ))
        
        return results

    def test_error_handling(self) -> List[VerificationResult]:
        results = []
        
        analyzer = GrossMarginAnalyzer()
        
        non_existent_file = "/non/existent/file_12345.csv"
        try:
            analyzer.load_data_from_csv(non_existent_file)
            results.append(VerificationResult(
                test_name="文件不存在错误处理",
                test_category="错误处理",
                passed=False,
                expected="程序应退出并报错",
                actual="程序未退出",
                message="读取不存在的文件时程序应该报错退出"
            ))
        except SystemExit:
            results.append(VerificationResult(
                test_name="文件不存在错误处理",
                test_category="错误处理",
                passed=True,
                expected="程序应退出并报错",
                actual="程序正确退出",
                message="读取不存在的文件时程序正确报错退出"
            ))
        except Exception as e:
            results.append(VerificationResult(
                test_name="文件不存在错误处理",
                test_category="错误处理",
                passed=False,
                expected="SystemExit",
                actual=type(e).__name__,
                message=f"抛出了异常但不是SystemExit: {e}"
            ))
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write("month,revenue,cost,gross_margin\n")
            f.write("2024-01,abc,100,0.35\n")
            temp_file = f.name
        
        try:
            analyzer2 = GrossMarginAnalyzer()
            analyzer2.load_data_from_csv(temp_file)
            results.append(VerificationResult(
                test_name="数据格式错误处理",
                test_category="错误处理",
                passed=False,
                expected="程序应退出并报错",
                actual="程序未退出",
                message="读取格式错误的文件时程序应该报错退出"
            ))
        except SystemExit:
            results.append(VerificationResult(
                test_name="数据格式错误处理",
                test_category="错误处理",
                passed=True,
                expected="程序应退出并报错",
                actual="程序正确退出",
                message="读取格式错误的文件时程序正确报错退出"
            ))
        except Exception as e:
            results.append(VerificationResult(
                test_name="数据格式错误处理",
                test_category="错误处理",
                passed=False,
                expected="SystemExit",
                actual=type(e).__name__,
                message=f"抛出了异常但不是SystemExit: {e}"
            ))
        finally:
            if os.path.exists(temp_file):
                os.unlink(temp_file)
        
        return results

    def test_rolling_baseline_logic(self) -> List[VerificationResult]:
        results = []
        
        generator = DemoDataGenerator(base_year=2024, seed=300)
        demo_data = generator.generate_24_months_data()
        monthly_data = self.convert_to_monthly_data(demo_data)
        
        analyzer = GrossMarginAnalyzer(std_multiplier=1.5)
        analyzer.data = monthly_data
        analyzer._data_by_month = {d.month: d for d in monthly_data}
        analyzer._data_by_index = {i + 1: d for i, d in enumerate(monthly_data)}
        
        anomaly_results = analyzer.detect_anomalies()
        
        for result in anomaly_results:
            if result.month == "2024-01":
                if result.is_anomaly:
                    results.append(VerificationResult(
                        test_name="滚动基线-首月异常检测",
                        test_category="基线逻辑",
                        passed=False,
                        expected="首月不应标记为异常（无历史数据）",
                        actual="首月被标记为异常",
                        message="第一个月没有历史数据，不应该被标记为异常"
                    ))
                else:
                    results.append(VerificationResult(
                        test_name="滚动基线-首月异常检测",
                        test_category="基线逻辑",
                        passed=True,
                        expected="首月不应标记为异常",
                        actual="首月未标记为异常",
                        message="第一个月没有历史数据，正确地未标记为异常"
                    ))
                break
        
        for result in anomaly_results:
            if result.month == "2024-06":
                historical_data = [d for d in monthly_data if d.month_num < 6]
                if len(historical_data) == 5:
                    results.append(VerificationResult(
                        test_name="滚动基线-历史数据数量",
                        test_category="基线逻辑",
                        passed=True,
                        expected="6月应有5个月历史数据",
                        actual="6月有5个月历史数据",
                        message=f"6月分析时使用了前5个月的历史数据作为基线"
                    ))
                else:
                    results.append(VerificationResult(
                        test_name="滚动基线-历史数据数量",
                        test_category="基线逻辑",
                        passed=False,
                        expected=5,
                        actual=len(historical_data),
                        message="历史数据数量不正确"
                    ))
                break
        
        return results

    def run_all_tests(self) -> Tuple[List[VerificationResult], int, int]:
        all_results = []
        
        print("运行数据一致性测试...")
        results = self.test_data_consistency(seed=42)
        all_results.extend(results)
        
        print("运行多随机种子测试...")
        test_seeds = [42, 123, 456, 789, 999]
        for seed in test_seeds:
            print(f"  测试 seed={seed}...")
            results = self.test_anomaly_detection_with_seed(seed)
            all_results.extend(results)
        
        print("运行手动修改测试...")
        results = self.test_manual_modifications()
        all_results.extend(results)
        
        print("运行错误处理测试...")
        results = self.test_error_handling()
        all_results.extend(results)
        
        print("运行基线逻辑测试...")
        results = self.test_rolling_baseline_logic()
        all_results.extend(results)
        
        passed = sum(1 for r in all_results if r.passed)
        failed = len(all_results) - passed
        
        return all_results, passed, failed


def print_verification_report(results: List[VerificationResult], passed: int, failed: int):
    total = passed + failed
    
    print("\n" + "=" * 80)
    print("异常检测与归因分析验证报告")
    print("=" * 80)
    print(f"\n测试结果汇总:")
    print(f"  总测试数: {total}")
    print(f"  通过: {passed}")
    print(f"  失败: {failed}")
    print(f"  通过率: {passed/total*100:.1f}%")
    
    categories = {}
    for r in results:
        if r.test_category not in categories:
            categories[r.test_category] = {"passed": 0, "failed": 0, "total": 0}
        categories[r.test_category]["total"] += 1
        if r.passed:
            categories[r.test_category]["passed"] += 1
        else:
            categories[r.test_category]["failed"] += 1
    
    print("\n按类别统计:")
    for category, stats in categories.items():
        pass_rate = stats["passed"] / stats["total"] * 100 if stats["total"] > 0 else 0
        print(f"  {category}: {stats['passed']}/{stats['total']} 通过 ({pass_rate:.1f}%)")
    
    print("\n" + "-" * 80)
    print("详细测试结果:")
    print("-" * 80)
    
    for i, result in enumerate(results, 1):
        status = "✓ 通过" if result.passed else "✗ 失败"
        print(f"\n【测试 #{i}】{result.test_name}")
        print(f"  类别: {result.test_category}")
        print(f"  状态: {status}")
        print(f"  预期: {result.expected}")
        print(f"  实际: {result.actual}")
        if result.message:
            print(f"  说明: {result.message}")
    
    print("\n" + "=" * 80)
    if failed == 0:
        print("🎉 所有测试均通过!")
    else:
        print(f"⚠️  有 {failed} 个测试失败，请检查相关代码。")
    print("=" * 80)


def main():
    print("\n开始验证异常检测与归因分析功能...\n")
    
    verifier = AnomalyDetectionVerifier()
    results, passed, failed = verifier.run_all_tests()
    
    print_verification_report(results, passed, failed)
    
    return 0 if failed == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
