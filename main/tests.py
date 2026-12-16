"""
Baseline integration tests for the ``main`` app.

These tests go through the full project URLconf and render the real project
templates (``templates/``), so they catch regressions in views, URL routing,
template tags/filters and the base layout during the Python 3 / Django upgrade.
"""
from datetime import datetime

from django.contrib.comments.models import Comment
from django.test import TestCase
from django.test.client import RequestFactory

from crime.models import Crime
from malaysiacrime import SetRemoteAddrFromForwardedFor


class MainTestCase(TestCase):
    """
    Test accessing and browsing crime reports.
    """
    fixtures = ['main/fixtures/crimes', 'main/fixtures/comments']

    def remove_crime(self, pk):
        Crime.objects.filter(pk=pk).update(is_removed=True)

    # ----- index

    def test_get_index(self):
        """
        Test accessing index page.
        """
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'main/index.html')
        self.assertTemplateUsed(response, 'base.html')

        self.assertEqual(len(response.context['crimes']), 3)
        self.assertEqual(response.context['crimes'][0].id, 1)
        self.assertEqual(response.context['crimes'][1].id, 2)
        self.assertEqual(response.context['crimes'][2].id, 3)
        self.assertEqual(response.context['crime_total'], 3)

    def test_index_renders_crimes(self):
        """
        Index page lists every crime with a link to its detail page.
        """
        response = self.client.get('/')
        self.assertContains(response, '<title>Malaysia Crime</title>')
        self.assertContains(response, 'Showing <strong>3</strong> of <strong>3</strong> Crime Reports')
        for crime in Crime.objects.all():
            self.assertContains(response, '<a href="%s">%s</a>' % (crime.get_absolute_url(), crime.headline))
            self.assertContains(response, crime.location)
            self.assertContains(response, crime.author)

    def test_index_excludes_removed_crimes(self):
        """
        Removed crimes are hidden from the index, but still counted in the total.
        """
        self.remove_crime(2)
        response = self.client.get('/')
        self.assertEqual([c.id for c in response.context['crimes']], [1, 3])
        self.assertEqual(response.context['crime_total'], 3)
        self.assertNotContains(response, 'Kidnap of DPM')

    def test_index_empty(self):
        """
        Index page renders when there is no crime at all.
        """
        Crime.objects.all().delete()
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['crimes']), 0)
        self.assertContains(response, 'Showing <strong>0</strong> of <strong>0</strong> Crime Reports')

    def test_post_index_redirects(self):
        """
        Non-GET requests to the index are redirected back to it.
        """
        response = self.client.post('/')
        self.assertRedirects(response, '/')

    def test_base_layout_navigation(self):
        """
        Navigation links in base.html resolve through the full URLconf.
        """
        response = self.client.get('/')
        for path in ('/recent/commented/', '/monitor/subscribe/', '/search/',
                     '/about/', '/crime/create/'):
            self.assertContains(response, 'href="%s"' % path)
        self.assertContains(response, 'src="/icons.js"')

    # ----- recent updated

    def test_get_recent_updated(self):
        """
        Test accessing most updated page.
        """
        response = self.client.get('/recent/updated/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'main/recent_updated.html')
        self.assertTemplateUsed(response, 'base.html')

        self.assertEqual(len(response.context['crimes']), 3)
        self.assertEqual(response.context['crimes'][0].id, 3)
        self.assertEqual(response.context['crimes'][1].id, 2)
        self.assertEqual(response.context['crimes'][2].id, 1)
        self.assertContains(response, '<title>Recent Updated - Malaysia Crime</title>')
        self.assertContains(response, 'Daylight Extortion')

    def test_recent_updated_excludes_removed_crimes(self):
        self.remove_crime(3)
        response = self.client.get('/recent/updated/')
        self.assertEqual([c.id for c in response.context['crimes']], [2, 1])
        self.assertNotContains(response, 'Daylight Extortion')

    def test_post_recent_updated_redirects(self):
        response = self.client.post('/recent/updated/')
        self.assertRedirects(response, '/recent/updated/')

    # ----- recent commented

    def test_get_recent_commented(self):
        """
        Test accessing most commented page.
        """
        response = self.client.get('/recent/commented/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'main/recent_commented.html')
        self.assertTemplateUsed(response, 'base.html')

        self.assertEqual(len(response.context['crimes']), 2)
        self.assertEqual(response.context['crimes'][0].id, 2)
        self.assertEqual(response.context['crimes'][1].id, 1)
        self.assertContains(response, '<title>Recent Commented - Malaysia Crime</title>')
        self.assertContains(response, 'Kidnap of DPM')
        # Crime 3 has no comment.
        self.assertNotContains(response, 'Daylight Extortion')

    def test_recent_commented_excludes_removed_crimes(self):
        self.remove_crime(2)
        response = self.client.get('/recent/commented/')
        self.assertEqual([c.id for c in response.context['crimes']], [1])

    def test_recent_commented_ordering_follows_latest_comment(self):
        """
        A new comment moves its crime to the top, without duplicates.
        """
        comment = Comment.objects.get(pk=1)
        comment.pk = None
        comment.submit_date = datetime(2009, 6, 1)
        comment.save()

        response = self.client.get('/recent/commented/')
        self.assertEqual([c.id for c in response.context['crimes']], [1, 2])

    def test_recent_commented_without_comments(self):
        Comment.objects.all().delete()
        response = self.client.get('/recent/commented/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['crimes']), 0)

    def test_post_recent_commented_redirects(self):
        response = self.client.post('/recent/commented/')
        self.assertRedirects(response, '/recent/commented/')

    # ----- static pages

    def test_get_search(self):
        response = self.client.get('/search/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'main/search.html')
        self.assertContains(response, '<title>Search - Malaysia Crime</title>')

    def test_get_about(self):
        response = self.client.get('/about/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'main/about.html')
        self.assertTemplateUsed(response, 'base.html')

    def test_get_icons_js(self):
        response = self.client.get('/icons.js')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response['Content-Type'].startswith('application/javascript'))
        for icon in ('REMPIT_ICON', 'GUN_ICON', 'PARANG_ICON', 'RAPE_ICON', 'SKULL_ICON'):
            self.assertContains(response, 'var %s' % icon)

    def test_get_robots_txt(self):
        response = self.client.get('/robots.txt')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response['Content-Type'].startswith('text/plain'))
        self.assertContains(response, 'Disallow: /crime/create/')
        self.assertContains(response, 'Disallow: /crime/update/')

    def test_get_unknown_page_returns_404(self):
        response = self.client.get('/this/page/does/not/exist/')
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, '404.html')
        self.assertContains(response, 'it is not here', status_code=404)

    # ----- sitemap

    def test_get_sitemap(self):
        """
        Test accessing sitemap.xml.
        """
        response = self.client.get('/sitemap.xml')
        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.context['urlset'][0]['location'], "http://example.com/crime/title/terrible-crime-2/")
        self.assertEqual(response.context['urlset'][1]['location'], "http://example.com/crime/title/kidnap-of-dpm/")
        self.assertEqual(response.context['urlset'][2]['location'], "http://example.com/crime/title/daylight-extortion/")

        self.assertEqual(response.context['urlset'][0]['lastmod'], datetime(2009,4,1))
        self.assertEqual(response.context['urlset'][1]['lastmod'], datetime(2009,4,30))
        self.assertEqual(response.context['urlset'][2]['lastmod'], datetime(2009,5,1))

        self.assertContains(response, '<loc>http://example.com/crime/title/kidnap-of-dpm/</loc>')

    def test_sitemap_excludes_removed_crimes(self):
        self.remove_crime(2)
        response = self.client.get('/sitemap.xml')
        locations = [u['location'] for u in response.context['urlset']]
        self.assertEqual(len(locations), 2)
        self.assertFalse("http://example.com/crime/title/kidnap-of-dpm/" in locations)


class SetRemoteAddrFromForwardedForTestCase(TestCase):
    """
    Test the reverse-proxy middleware in malaysiacrime/__init__.py.
    """
    def setUp(self):
        self.factory = RequestFactory()
        self.middleware = SetRemoteAddrFromForwardedFor()

    def test_without_header_keeps_remote_addr(self):
        request = self.factory.get('/', REMOTE_ADDR='10.0.0.1')
        self.assertEqual(self.middleware.process_request(request), None)
        self.assertEqual(request.META['REMOTE_ADDR'], '10.0.0.1')

    def test_single_forwarded_ip(self):
        request = self.factory.get('/', REMOTE_ADDR='127.0.0.1', HTTP_X_FORWARDED_FOR='203.0.113.7')
        self.middleware.process_request(request)
        self.assertEqual(request.META['REMOTE_ADDR'], '203.0.113.7')

    def test_multiple_forwarded_ips_uses_first(self):
        request = self.factory.get('/', REMOTE_ADDR='127.0.0.1',
                                   HTTP_X_FORWARDED_FOR=' 203.0.113.7 , 10.0.0.2, 10.0.0.3')
        self.middleware.process_request(request)
        self.assertEqual(request.META['REMOTE_ADDR'], '203.0.113.7')
