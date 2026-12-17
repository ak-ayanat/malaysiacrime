from datetime import datetime

from django.contrib.comments.models import Comment
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase

from crime.models import Crime


class ShowTestCase(TestCase):
    """
    Test reading a crime report.
    """
    fixtures = ['crime/fixtures/crimes']

    def add_comment(self, crime, text, name="Ali", is_public=True, is_removed=False):
        return Comment.objects.create(
            content_type=ContentType.objects.get_for_model(Crime),
            object_pk=str(crime.pk),
            site_id=1,
            user_name=name,
            user_email="ali@example.com",
            comment=text,
            submit_date=datetime(2009, 4, 5),
            is_public=is_public,
            is_removed=is_removed,
        )

    def test_get_show_id(self):
        """
        Test accessing show id page which redirect to show title.
        """
        response = self.client.get('/crime/show/1/')
        self.assertRedirects(response, '/crime/title/terrible-crime/', status_code=301)

    def test_get_show_id_not_found(self):
        response = self.client.get('/crime/show/999/')
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, '404.html')

    def test_post_show_id_redirects(self):
        response = self.client.post('/crime/show/1/')
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response['Location'].endswith('/crime/show/1/'))

    def test_get_show_title(self):
        """
        Test accessing show page via slug.
        """
        response = self.client.get('/crime/title/terrible-crime/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'crime/show.html')
        self.assertTemplateUsed(response, 'base.html')

        self.assertEqual(response.context['crime'].id, 1)
        self.assertEqual(response.context['crime'].headline, "Terrible Crime")

    def test_show_title_renders_report(self):
        """
        The real show template renders every part of the report.
        """
        response = self.client.get('/crime/title/terrible-crime/')
        self.assertContains(response, '<title>Terrible Crime - Malaysia Crime</title>')
        self.assertContains(response, '<h1>Terrible Crime</h1>')
        self.assertContains(response, '<span class="location">Ipoh, Perak</span> on 30 Mar 2009')
        self.assertContains(response, 'reported by <span>Nizar</span>')
        # details go through the markdown filter
        self.assertContains(response, '<p>Stealing of power by force.</p>')
        self.assertContains(response, '<a href="/crime/update/1/">Update this Crime Report</a>')
        # map script
        self.assertContains(response, "CrimeMaps.create('map_show',")
        self.assertContains(response, "CrimeMaps.number('3.1', 3)")
        self.assertContains(response, "CrimeMaps.number('101.1', 102.2)")
        self.assertContains(response, "CrimeMaps.number('13', 9)")
        self.assertContains(response, "crimeIcon('G_DEFAULT_ICON')")

    def test_show_title_markdown_safe_mode(self):
        """
        markdown:"safe" strips raw HTML from details.
        """
        crime = Crime.objects.get(pk=1)
        crime.details = "__Bold__ text <script>alert('x')</script>"
        crime.save()
        response = self.client.get('/crime/title/terrible-crime/')
        self.assertContains(response, '<strong>Bold</strong> text')
        self.assertNotContains(response, "<script>alert('x')</script>")

    def test_show_title_with_comments(self):
        crime = Crime.objects.get(pk=1)
        self.add_comment(crime, "_Shocking_ news", name="Ali")
        self.add_comment(crime, "Hidden", name="Hidden", is_public=False)
        self.add_comment(crime, "Removed", name="Removed", is_removed=True)

        response = self.client.get('/crime/title/terrible-crime/')
        self.assertContains(response, '// 1 comment')
        self.assertContains(response, '<strong>Ali</strong>')
        self.assertContains(response, '<em>Shocking</em> news')
        self.assertNotContains(response, '<strong>Hidden</strong>')

    def test_show_title_comment_count_plural(self):
        crime = Crime.objects.get(pk=1)
        self.add_comment(crime, "One")
        self.add_comment(crime, "Two")
        response = self.client.get('/crime/title/terrible-crime/')
        self.assertContains(response, '// 2 comments')

    def test_show_title_without_comments(self):
        response = self.client.get('/crime/title/terrible-crime/')
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'written about')
        self.assertNotContains(response, ' comment\n')

    def test_get_show_title_not_found(self):
        response = self.client.get('/crime/title/no-such-crime/')
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, '404.html')

    def test_get_show_title_removed(self):
        """
        Removed crimes are not reachable by slug.
        """
        Crime.objects.filter(pk=1).update(is_removed=True)
        response = self.client.get('/crime/title/terrible-crime/')
        self.assertEqual(response.status_code, 404)

    def test_post_show_title_redirects(self):
        response = self.client.post('/crime/title/terrible-crime/')
        self.assertRedirects(response, '/crime/title/terrible-crime/')
