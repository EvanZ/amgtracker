"""Search behavior against an isolated database; never uses the user's albums."""
from datetime import date
import unittest
from src.db.database import Database


class AlbumSearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = Database(records={
            'albums':[
                dict(id=1, band_name='Silver Mountain', album_name='First Light', release_date=date(2024,1,1), apple_music_id='one'),
                dict(id=2, band_name='SILVER Mountain', album_name='After Midnight', release_date=date(2025,1,1)),
                dict(id=3, band_name='Other Band', album_name='Silver Horizon', release_date=date(2026,1,1), apple_music_id='three'),
                dict(id=4, band_name='100%_Heavy/Metal', album_name="A Singer's Dream", release_date=date(2026,2,1)),
            ],
            'reviews':[
                dict(id=1,album_id=1,source='Test',rating=4.5),
                dict(id=2,album_id=2,source='Test',rating=2.0),
                dict(id=3,album_id=3,source='Test',rating=4.0),
            ]
        })

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def assert_matches(self, expected, **filters):
        rows = self.db.get_albums(**filters)
        self.assertEqual({row['id'] for row in rows}, set(expected))
        self.assertEqual(self.db.count_albums(**filters), len(expected))

    def test_partial_case_insensitive_matches_both_fields(self):
        self.assert_matches([1, 2, 3], search='  sILVer  ')
        self.assert_matches([2], search='midNIGHT')

    def test_blank_search_and_no_match(self):
        self.assert_matches([1, 2, 3, 4], search='   ')
        self.assert_matches([], search='not an existing album')

    def test_special_characters_are_literal(self):
        for term in ['%', '_', '/', '%_Heavy/', "Singer's"]:
            with self.subTest(term=term):
                self.assert_matches([4], search=term)
        self.assert_matches([], search="' OR 1=1 --")

    def test_search_combines_with_existing_filters(self):
        self.assert_matches([2], search='silver', year=2025)
        self.assert_matches([1, 3], search='silver', has_apple_music=True)
        self.assert_matches([1], search='silver', min_rating=4.5, review_source='Test')

    def test_pagination_and_count_agree(self):
        pages = [self.db.get_albums(search='silver', limit=1, offset=i) for i in range(3)]
        self.assertEqual([page[0]['id'] for page in pages], [3, 2, 1])
        self.assertEqual(self.db.count_albums(search='silver'), 3)
        self.assertEqual(self.db.get_albums(search='silver', limit=1, offset=3), [])


if __name__ == '__main__':
    unittest.main()
