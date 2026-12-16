"""
Baseline integration tests for the GeoRSS feeds (feeds/feeders.py).

Replaces the original ``1 + 1 == 2`` placeholder. Requires 'feeds' in
INSTALLED_APPS so that ``manage.py test feeds`` picks this module up.
"""
from datetime import datetime
from xml.dom import minidom

from django.contrib.comments.models import Comment
from django.test import TestCase

from crime.models import Crime


class FeedTestCase(TestCase):
    fixtures = ['main/fixtures/crimes', 'main/fixtures/comments']

    def get_feed(self, name):
        response = self.client.get('/feeds/%s.xml' % name)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response['Content-Type'].startswith('application/rss+xml'))
        return response, minidom.parseString(response.content)

    def channel_text(self, doc, tag):
        channel = doc.getElementsByTagName('channel')[0]
        for node in channel.childNodes:
            if node.nodeName == tag:
                return node.firstChild.data
        return None

    def items(self, doc):
        result = []
        for item in doc.getElementsByTagName('item'):
            entry = {}
            for node in item.childNodes:
                entry[node.nodeName] = node.firstChild.data if node.firstChild else ''
            result.append(entry)
        return result

    def titles(self, doc):
        return [i['title'] for i in self.items(doc)]

    # ----- latest

    def test_latest_feed_channel(self):
        response, doc = self.get_feed('latest')
        self.assertTemplateUsed(response, 'feeds/latest_title.html')
        self.assertTemplateUsed(response, 'feeds/latest_description.html')
        self.assertEqual(doc.documentElement.getAttribute('xmlns:georss'), 'http://www.georss.org/georss')
        self.assertEqual(self.channel_text(doc, 'title'), 'Malaysia Crime Latest Reports')
        self.assertEqual(self.channel_text(doc, 'link'), 'http://example.com/')
        self.assertEqual(self.channel_text(doc, 'description'),
                         'Updates on latest entries in www.malaysiacrime.com.')

    def test_latest_feed_items(self):
        response, doc = self.get_feed('latest')
        # ordered by -created_at
        self.assertEqual(self.titles(doc), ['Terrible Crime 2', 'Kidnap of DPM', 'Daylight Extortion'])

        item = self.items(doc)[0]
        self.assertEqual(item['link'], 'http://example.com/crime/title/terrible-crime-2/')
        self.assertEqual(item['guid'], 'http://example.com/crime/title/terrible-crime-2/')
        self.assertEqual(item['dc:creator'], 'Nizar')
        self.assertEqual(item['georss:point'], '3.100000 101.100000')
        self.assertTrue(item['pubDate'].startswith('Wed, 01 Apr 2009 00:00:00'))
        # description template: location + markdown details
        self.assertTrue('LOCATION: Ipoh, Perak' in item['description'])
        self.assertTrue('<p>Stealing of power by force.</p>' in item['description'])

    def test_latest_feed_georss_point_is_lat_lng(self):
        """
        item_geometry returns (lng, lat); GeoRSS renders it as "lat lng".
        """
        crime = Crime.objects.get(pk=1)
        crime.lat, crime.lng = 4.5, 100.25
        crime.save()
        response, doc = self.get_feed('latest')
        points = dict((i['title'], i['georss:point']) for i in self.items(doc))
        self.assertEqual(points['Terrible Crime 2'], '4.500000 100.250000')

    def test_latest_feed_category_is_icon(self):
        Crime.objects.filter(pk=1).update(icon='GUN_ICON')
        response, doc = self.get_feed('latest')
        self.assertTrue('<category>GUN_ICON</category>' in response.content)

    def test_latest_feed_excludes_removed(self):
        Crime.objects.filter(pk=2).update(is_removed=True)
        response, doc = self.get_feed('latest')
        self.assertEqual(self.titles(doc), ['Terrible Crime 2', 'Daylight Extortion'])

    def test_latest_feed_limit(self):
        for i in range(55):
            Crime(headline="Bulk %d" % i, date=datetime(2009, 1, 1), location="KL",
                  icon="G_DEFAULT_ICON", lat=3, lng=101, zoom=10, details="x",
                  author="bot", password="x").save()
        response, doc = self.get_feed('latest')
        self.assertEqual(len(self.items(doc)), 50)

    # ----- updated

    def test_updated_feed(self):
        response, doc = self.get_feed('updated')
        self.assertTemplateUsed(response, 'feeds/updated_title.html')
        self.assertEqual(self.channel_text(doc, 'title'), 'Malaysia Crime Recent Updated Reports')
        self.assertEqual(self.channel_text(doc, 'link'), 'http://example.com/recent/updated/')
        # ordered by -updated_at
        self.assertEqual(self.titles(doc), ['Daylight Extortion', 'Kidnap of DPM', 'Terrible Crime 2'])

    def test_updated_feed_excludes_removed(self):
        Crime.objects.filter(pk=3).update(is_removed=True)
        response, doc = self.get_feed('updated')
        self.assertEqual(self.titles(doc), ['Kidnap of DPM', 'Terrible Crime 2'])

    # ----- commented

    def test_commented_feed(self):
        response, doc = self.get_feed('commented')
        self.assertTemplateUsed(response, 'feeds/commented_title.html')
        self.assertEqual(self.channel_text(doc, 'title'), 'Malaysia Crime Recent Commented Reports')
        self.assertEqual(self.channel_text(doc, 'link'), 'http://example.com/recent/commented/')
        # most recently commented first, no duplicates, uncommented crime 3 absent
        self.assertEqual(self.titles(doc), ['Kidnap of DPM', 'Terrible Crime 2'])

    def test_commented_feed_excludes_removed(self):
        Crime.objects.filter(pk=2).update(is_removed=True)
        response, doc = self.get_feed('commented')
        self.assertEqual(self.titles(doc), ['Terrible Crime 2'])

    def test_commented_feed_empty(self):
        Comment.objects.all().delete()
        response, doc = self.get_feed('commented')
        self.assertEqual(self.items(doc), [])

    # ----- routing

    def test_unknown_feed_returns_404(self):
        response = self.client.get('/feeds/bogus.xml')
        self.assertEqual(response.status_code, 404)
