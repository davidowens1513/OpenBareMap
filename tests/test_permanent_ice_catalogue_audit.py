import unittest

from audit_catalogue_permanent_ice import audit_region


class PermanentIceCatalogueAuditTest(unittest.TestCase):
    def test_cleaned_source_uses_checksum_matched_reviewed_audit(self):
        record = audit_region('zagori-vikos-gorge')
        self.assertEqual(record['status'], 'reviewed-accepted-audit')
        self.assertEqual(record['deliveredCounts'], {
            'glacier': 0, 'permanent_snow': 0,
        })
        self.assertEqual(
            record['source']['sha256'],
            'c45f9616dbbc75d45b4108a4dd89a7638190514430335c23e8a7517d763dcfa3',
        )
        self.assertTrue(record['acceptedAudit'].startswith('maintenance/'))


if __name__ == '__main__':
    unittest.main()
