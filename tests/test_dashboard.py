import unittest
from decimal import Decimal

from src.build_dashboard import recommendation


class RecommendationTest(unittest.TestCase):
    def test_uses_retained_exposure_and_all_customer_churn(self):
        groups = [
            {"risk_driver": "Largest pool", "total_monthly_charges": "800", "churn_rate_pct": "10"},
            {
                "risk_driver": "Fiber & check", "total_monthly_charges": "200",
                "customer_count": "3", "customers": "5", "churned_customers": "2",
                "churn_rate_pct": "40", "monthly_revenue_lost": "120",
            },
        ]
        lede, detail = recommendation(groups, Decimal("25"), Decimal("1000"))
        self.assertIn("Fiber &amp; check", lede)
        self.assertIn("3 active customers", detail)
        self.assertIn("20.00%", detail)
        self.assertIn("Of 5 customers with this profile, 2 left", detail)
        self.assertIn("$120.00", detail)

    def test_holds_offer_when_no_group_qualifies(self):
        for groups in ([], [{"churn_rate_pct": "25"}]):
            with self.subTest(groups=groups):
                lede, _ = recommendation(groups, Decimal("25"), Decimal(0))
                self.assertIn("Review the outreach criteria", lede)
