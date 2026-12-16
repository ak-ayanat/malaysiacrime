from datetime import date
from django.test import TestCase

from crime.models import Crime


def update_inputs(**kwargs):
    inputs = {
        'headline': "Terrible Crime Updated",
        'date': date(2009,12,31),
        'location': "Ipoh, Perak",
        'icon': "G_DEFAULT_ICON",
        'lat': 80,
        'lng': 60,
        'zoom': 18,
        'details': "Stealing of power.",
        'author': "Nizar",
        'password': "123456",
    }
    inputs.update(kwargs)
    return inputs


class UpdateTestCase(TestCase):
    """
    Test updating a crime report.
    """
    fixtures = ['crime/fixtures/crimes']

    def test_get_update(self):
        """
        Test accessing update page.
        """
        response = self.client.get('/crime/update/1/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'crime/update.html')
        self.assertTemplateUsed(response, 'base.html')

        self.assertEqual(response.context['crime'].id, 1)
        self.assertEqual(response.context['crime'].headline, "Terrible Crime")
        self.assertContains(response, '<title>Update Crime Report</title>')

    def test_get_update_prefills_form_without_password(self):
        response = self.client.get('/crime/update/1/')
        self.assertContains(response, 'value="Terrible Crime"')
        self.assertContains(response, 'value="Ipoh, Perak"')
        self.assertContains(response, 'value="G_DEFAULT_ICON"')
        self.assertContains(response, 'id="id_password"')
        self.assertTrue(response.context['form']['icon'].is_hidden)
        self.assertEqual(response.context['form'].fields['password'].widget.input_type, 'password')
        self.assertNotContains(response, '123456')
        self.assertEqual(response.context['crime'].password, "")
        # the stored password is untouched
        self.assertEqual(Crime.objects.get(pk=1).password, "123456")

    def test_get_update_not_found(self):
        response = self.client.get('/crime/update/999/')
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, '404.html')

    def test_post_update(self):
        """
        Test post update page.
        """
        inputs = update_inputs()
        response = self.client.post('/crime/update/1/', inputs)
        self.assertRedirects(response, '/crime/title/terrible-crime-updated/')

        crime = Crime.objects.get(pk=1)
        self.assertEqual(crime.headline, inputs['headline'])
        self.assertEqual(crime.slug, 'terrible-crime-updated')
        self.assertEqual(crime.date, inputs['date'])
        self.assertAlmostEqual(crime.lat, inputs['lat'])
        self.assertAlmostEqual(crime.lng, inputs['lng'])
        self.assertEqual(crime.zoom, inputs['zoom'])
        self.assertTrue(crime.check_password("123456"))
        self.assertEqual(Crime.objects.count(), 1)

    def test_post_update_moves_slug(self):
        """
        After a headline change the old slug no longer resolves.
        """
        self.client.post('/crime/update/1/', update_inputs())
        self.assertEqual(self.client.get('/crime/title/terrible-crime/').status_code, 404)
        response = self.client.get('/crime/title/terrible-crime-updated/')
        self.assertContains(response, '<h1>Terrible Crime Updated</h1>')
        self.assertRedirects(self.client.get('/crime/show/1/'), '/crime/title/terrible-crime-updated/', status_code=301)

    def test_post_update_password_unmatch(self):
        """
        Test post update with unmatch password.
        """
        response = self.client.post('/crime/update/1/', update_inputs(password="aaaaaa"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'crime/update.html')
        self.assertFormError(response, 'form', 'password', "The password is incorrect.")
        self.assertEqual(Crime.objects.get(pk=1).headline, "Terrible Crime")

    def test_post_update_icon_invalid(self):
        """
        Test post update with invalid icon.
        """
        response = self.client.post('/crime/update/1/', update_inputs(icon="XXX", password="aaaaaa"))
        self.assertTemplateUsed(response, 'crime/update.html')
        self.assertFormError(response, 'form', 'icon', "Invalid icon.")
        self.assertEqual(Crime.objects.get(pk=1).icon, "G_DEFAULT_ICON")

    def test_post_update_missing_fields(self):
        response = self.client.post('/crime/update/1/', {})
        for field in ('headline', 'date', 'location', 'details', 'author', 'password'):
            self.assertFormError(response, 'form', field, "This field is required.")
        self.assertEqual(Crime.objects.get(pk=1).headline, "Terrible Crime")

    def test_post_update_not_found(self):
        response = self.client.post('/crime/update/999/', update_inputs())
        self.assertEqual(response.status_code, 404)
