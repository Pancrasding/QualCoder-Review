import unittest
from qualcoder import research as review
from qualcoder.review_selftest import verify


class ReviewChecks(unittest.TestCase):
    def test_release_numbers(self):
        from qualcoder.review_version import release_number, TAG, TITLE
        self.assertIsNotNone(release_number(TAG))
        self.assertTrue(TITLE.endswith(TAG[1:]))
        self.assertIsNone(release_number('v4.0-review.18'))
        self.assertGreater(release_number('v1.10'), release_number('v1.9.1'))
        self.assertEqual(release_number('v1.1'), release_number('v1.1.0'))

    def test_bundle(self):
        verify()

    def test_excerpt_filters(self):
        self.assertEqual([review.count_pass((op, 2), 2) for op in range(4)],
                         [True, True, True, False])

    def test_draft_identity(self):
        graph = type('Diagram', (), {})()
        graph.review_catalog = {('cat', 1): {'name': 'A'}}
        before = review.draft_base(graph)
        graph.review_catalog[('cat', 1)]['name'] = 'B'
        self.assertNotEqual(review.draft_base(graph), before)
        self.assertNotIn('seltext', review.draft_fields({'seltext': 'private'}))
