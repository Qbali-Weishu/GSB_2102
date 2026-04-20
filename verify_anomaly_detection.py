#!/usr/bin/env python3
import sys
from dataclasses import dataclass, asdict
from typing import List, Dict, Any, Tuple

from gross_margin_analyzer import GrossMarginAnalyzer, MonthlyData, AnomalyResult
from generate_demo_data import DemoDataGenerator, FinancialData


@dataclass
class VerificationResult:
    test_name: str
    passed: bool
    expected: Any
    actual: Any
    message: str = ""


class AnomalyDetectionVerifier:
    def __init__(self):
        self.generator = DemoDataGenerator(base_year=2024, seed=42)
        self.analyzer = GrossMarginAnalyzer(std_multiplier=1.5)
        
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
                labor_cost=d.labor_cost
            )
            for d in demo_data
        ]
    
    def test_anomaly_detection_accuracy(self) -> VerificationResult:
        demo_data = self.generator.generate_24_months_data()
        monthly_data = self.convert_to_monthly_data(demo_data)
        self.analyzer.data = monthly_data
        
        results = self.analyzer.detect_anomalies()
        detected_anomalies = {r.month: r for r in results if r.is_anomaly}
        
        anomaly_info = self.generator.get_anomaly_info()
        expected_anomaly_months = {info['month'] for info in anomaly_info.values()}
        detected_anomaly_months = set(detected_anomalies.keys())
        
        missing_anomalies = expected_anomaly_months - detected_anomaly_months
        false_positives = detected_anomaly_months - expected_anomaly_months
        
        all_correct = len(missing_anomalies) == 0 and len(false_positives) == 0
        
        message_parts = []
        if missing_anomalies:
            message_parts.append(f"未检测到的异常月份: {missing_anomalies}")
        if false_positives:
            message_parts.append(f"误报的异常月份: {false_positives}")
        
        return VerificationResult(
            test_name="异常检测准确性测试",
            passed=all_correct,
            expected=len(expected_anomaly_months),
            actual=len(detected_anomaly_months),
            message="; ".join(message_parts) if message_parts else "所有预设异常月份均被正确检测"
        )
    
    def test_attribution_revenue_decline(self) -> VerificationResult:
        demo_data = self.generator.generate_24_months_data()
        monthly_data = self.convert_to_monthly_data(demo_data)
        self.analyzer.data = monthly_data
        
        anomaly_info = self.generator.get_anomaly_info()
        
        for month_num, info in anomaly_info.items():
            if info['anomaly_type'] == 'revenue_decline':
                target_month = info['month']
                expected_attribution = info['expected_attribution']
                
                results = self.analyzer.detect_anomalies()
                anomaly_result = next((r for r in results if r.month == target_month), None)
                
                if not anomaly_result:
                    return VerificationResult(
                        test_name="收入下降归因测试",
                        passed=False,
                        expected="收入端变化",
                        actual="未检测到异常",
                        message=f"月份 {target_month} 未被检测为异常"
                    )
                
                actual_attribution = anomaly_result.attribution.get('primary_cause', '')
                
                is_correct = actual_attribution == expected_attribution
                
                return VerificationResult(
                    test_name="收入下降归因测试",
                    passed=is_correct,
                    expected=expected_attribution,
                    actual=actual_attribution,
                    message=f"月份: {target_month}, 详细说明: {anomaly_result.attribution.get('cause_detail', '')}"
                )
        
        return VerificationResult(
            test_name="收入下降归因测试",
            passed=False,
            expected="存在收入下降异常",
            actual="未找到",
            message="数据中未找到收入下降类型的异常"
        )
    
    def test_attribution_cost_increase(self) -> VerificationResult:
        demo_data = self.generator.generate_24_months_data()
        monthly_data = self.convert_to_monthly_data(demo_data)
        self.analyzer.data = monthly_data
        
        anomaly_info = self.generator.get_anomaly_info()
        
        for month_num, info in anomaly_info.items():
            if info['anomaly_type'] == 'cost_increase':
                target_month = info['month']
                expected_attribution = info['expected_attribution']
                
                results = self.analyzer.detect_anomalies()
                anomaly_result = next((r for r in results if r.month == target_month), None)
                
                if not anomaly_result:
                    return VerificationResult(
                        test_name="成本上升归因测试",
                        passed=False,
                        expected="成本端变化",
                        actual="未检测到异常",
                        message=f"月份 {target_month} 未被检测为异常"
                    )
                
                actual_attribution = anomaly_result.attribution.get('primary_cause', '')
                
                is_correct = actual_attribution == expected_attribution
                
                return VerificationResult(
                    test_name="成本上升归因测试",
                    passed=is_correct,
                    expected=expected_attribution,
                    actual=actual_attribution,
                    message=f"月份: {target_month}, 详细说明: {anomaly_result.attribution.get('cause_detail', '')}"
                )
        
        return VerificationResult(
            test_name="成本上升归因测试",
            passed=False,
            expected="存在成本上升异常",
            actual="未找到",
            message="数据中未找到成本上升类型的异常"
        )
    
    def test_attribution_product_mix_shift(self) -> VerificationResult:
        demo_data = self.generator.generate_24_months_data()
        monthly_data = self.convert_to_monthly_data(demo_data)
        self.analyzer.data = monthly_data
        
        anomaly_info = self.generator.get_anomaly_info()
        
        for month_num, info in anomaly_info.items():
            if info['anomaly_type'] == 'product_mix_shift':
                target_month = info['month']
                expected_attribution = info['expected_attribution']
                
                results = self.analyzer.detect_anomalies()
                anomaly_result = next((r for r in results if r.month == target_month), None)
                
                if not anomaly_result:
                    return VerificationResult(
                        test_name="产品结构变化归因测试",
                        passed=False,
                        expected="产品结构变化",
                        actual="未检测到异常",
                        message=f"月份 {target_month} 未被检测为异常"
                    )
                
                actual_attribution = anomaly_result.attribution.get('primary_cause', '')
                
                is_correct = actual_attribution == expected_attribution
                
                return VerificationResult(
                    test_name="产品结构变化归因测试",
                    passed=is_correct,
                    expected=expected_attribution,
                    actual=actual_attribution,
                    message=f"月份: {target_month}, 详细说明: {anomaly_result.attribution.get('cause_detail', '')}"
                )
        
        return VerificationResult(
            test_name="产品结构变化归因测试",
            passed=False,
            expected="存在产品结构变化异常",
            actual="未找到",
            message="数据中未找到产品结构变化类型的异常"
        )
    
    def test_statistical_calculations(self) -> VerificationResult:
        demo_data = self.generator.generate_24_months_data()
        monthly_data = self.convert_to_monthly_data(demo_data)
        self.analyzer.data = monthly_data
        
        results = self.analyzer.detect_anomalies()
        
        if not results:
            return VerificationResult(
                test_name="统计计算测试",
                passed=False,
                expected="有效统计结果",
                actual="无结果",
                message="分析器未返回任何结果"
            )
        
        mean = results[0].mean
        std = results[0].std
        
        mean_valid = 0.25 < mean < 0.45
        std_valid = 0 < std < 0.1
        
        all_valid = mean_valid and std_valid
        
        message_parts = []
        if not mean_valid:
            message_parts.append(f"均值 {mean:.4%} 超出预期范围 (25%-45%)")
        if not std_valid:
            message_parts.append(f"标准差 {std:.4%} 超出预期范围 (0%-10%)")
        
        return VerificationResult(
            test_name="统计计算测试",
            passed=all_valid,
            expected="均值在合理范围内，标准差为正",
            actual=f"均值: {mean:.4%}, 标准差: {std:.4%}",
            message="; ".join(message_parts) if message_parts else "统计计算结果在合理范围内"
        )
    
    def run_all_tests(self) -> Tuple[List[VerificationResult], int, int]:
        tests = [
            self.test_anomaly_detection_accuracy,
            self.test_attribution_revenue_decline,
            self.test_attribution_cost_increase,
            self.test_attribution_product_mix_shift,
            self.test_statistical_calculations
        ]
        
        results = []
        passed_count = 0
        failed_count = 0
        
        for test in tests:
            result = test()
            results.append(result)
            if result.passed:
                passed_count += 1
            else:
                failed_count += 1
        
        return results, passed_count, failed_count


def print_verification_report(results: List[VerificationResult], passed: int, failed: int):
    total = passed + failed
    
    print("=" * 80)
    print("异常检测与归因分析验证报告")
    print("=" * 80)
    print(f"\n测试结果汇总:")
    print(f"  总测试数: {total}")
    print(f"  通过: {passed}")
    print(f"  失败: {failed}")
    print(f"  通过率: {passed/total*100:.1f}%")
    
    print("\n" + "-" * 80)
    print("详细测试结果:")
    print("-" * 80)
    
    for i, result in enumerate(results, 1):
        status = "✓ 通过" if result.passed else "✗ 失败"
        print(f"\n【测试 #{i}】{result.test_name}")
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
