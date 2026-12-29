import unittest
from datetime import datetime, timezone
from build_seo import coupon_report_date

class CouponReportDateTests(unittest.TestCase):
    def test_uses_latest_actual_report_not_rebuild_date(self):
        rows=[{"promo":{"observedAt":"2026-12-28T10:00:00Z"}},{"promo":{"observedAt":"2026-12-29T01:00:00+02:00"}},{"promo":{"observedAt":"2027-01-02T00:00:00Z"}}]
        for day in (29,30,31):
            self.assertEqual(coupon_report_date(rows,datetime(2026,12,day,12,tzinfo=timezone.utc)), "2026-12-28")

    def test_missing_or_invalid_is_not_today(self):
        rows=[{},{"promo":{"observedAt":"not a date"}},{"promo":{"observedAt":"2026-12-29T10:00:00"}}]
        self.assertIsNone(coupon_report_date(rows,datetime(2026,12,29,12,tzinfo=timezone.utc)))
