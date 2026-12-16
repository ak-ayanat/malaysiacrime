from datetime import date
from django.test import TestCase

from crime.models import Crime


def create_inputs(**kwargs):
    inputs = {
        'headline': "Terrible Crime",
        'date': date(2009,12,31),
        'location': "Ipoh, Perak",
        'icon': "G_DEFAULT_ICON",
        'lat': 80,
        'lng': 60,
        'zoom': 18,
        'details': "Stealing of power.",
        'author': "Nizar",
        'password': "123456",
        'password2': "123456",
    }
    inputs.update(kwargs)
    return inputs


class CreateTestCase(TestCase):
    """
    Test creating crime report.
    """

    def test_get_create(self):
        """
        Test accessing create page.
        """
        response = self.client.get('/crime/create/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'crime/create.html')
        self.assertTemplateUsed(response, 'base.html')
        self.assertContains(response, '<title>Report a Crime</title>')

    def test_get_create_renders_form(self):
        """
        The real create template renders every form field, the map relies on
        the hidden id_icon / id_lat / id_lng / id_zoom inputs.
        """
        response = self.client.get('/crime/create/')
        form = response.context['form']
        for name in ('headline', 'date', 'location', 'details', 'author',
                     'icon', 'lat', 'lng', 'zoom', 'password', 'password2'):
            self.assertContains(response, 'id="id_%s"' % name)
        for name in ('icon', 'lat', 'lng', 'zoom'):
            self.assertTrue(form[name].is_hidden, name)
        for name in ('password', 'password2'):
            self.assertEqual(form.fields[name].widget.input_type, 'password')
        self.assertContains(response, 'type="password"', count=2)
        self.assertContains(response, 'action="."')

    def test_post_create(self):
        """
        Test posting to create page.
        """
        inputs = create_inputs()
        response = self.client.post('/crime/create/', inputs)
        self.assertRedirects(response, '/crime/title/terrible-crime/')

        crime = Crime.objects.latest('created_at')
        self.assertEqual(crime.headline, inputs['headline'])
        self.assertEqual(crime.slug, 'terrible-crime')
        self.assertEqual(crime.date, inputs['date'])
        self.assertEqual(crime.location, inputs['location'])
        self.assertEqual(crime.icon, inputs['icon'])
        self.assertAlmostEqual(crime.lat, inputs['lat'])
        self.assertAlmostEqual(crime.lng, inputs['lng'])
        self.assertEqual(crime.zoom, inputs['zoom'])
        self.assertEqual(crime.details, inputs['details'])
        self.assertEqual(crime.author, inputs['author'])
        # passwords are stored hashed (security fix, PR #5)
        self.assertNotEqual(crime.password, inputs['password'])
        self.assertTrue(crime.check_password(inputs['password']))
        self.assertFalse(crime.check_password('wrong'))
        self.assertFalse(crime.is_removed)

    def test_post_create_then_show(self):
        """
        Follow the redirect: the new report is shown with the real template.
        """
        response = self.client.post('/crime/create/', create_inputs(), follow=True)
        self.assertTemplateUsed(response, 'crime/show.html')
        self.assertContains(response, '<h1>Terrible Crime</h1>')

    def test_post_create_records_remote_address(self):
        self.client.post('/crime/create/', create_inputs(), REMOTE_ADDR='10.1.2.3')
        self.assertEqual(Crime.objects.get(slug='terrible-crime').remote_address, '10.1.2.3')

    def test_post_create_records_forwarded_address(self):
        """
        SetRemoteAddrFromForwardedFor middleware is wired into the request cycle.
        """
        self.client.post('/crime/create/', create_inputs(),
                         REMOTE_ADDR='127.0.0.1', HTTP_X_FORWARDED_FOR='203.0.113.9, 127.0.0.1')
        self.assertEqual(Crime.objects.get(slug='terrible-crime').remote_address, '203.0.113.9')

    def test_post_create_every_icon(self):
        for i, icon in enumerate(('G_DEFAULT_ICON', 'REMPIT_ICON', 'GUN_ICON',
                                  'SKULL_ICON', 'PARANG_ICON', 'RAPE_ICON')):
            headline = "Crime %d" % i
            response = self.client.post('/crime/create/', create_inputs(headline=headline, icon=icon))
            self.assertRedirects(response, '/crime/title/crime-%d/' % i)
        self.assertEqual(Crime.objects.count(), 6)

    def test_post_create_password_not_match(self):
        """
        Test posting to create with password does not match.
        """
        response = self.client.post('/crime/create/', create_inputs(password2="abcdef"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'crime/create.html')
        self.assertFormError(response, 'form', 'password2', "The passwords do not match.")
        self.assertEqual(Crime.objects.count(), 0)

    def test_post_create_icon_invalid(self):
        """
        Test creating with invalid icon string.
        """
        response = self.client.post('/crime/create/', create_inputs(icon="XXX", password2="abcdef"))
        self.assertTemplateUsed(response, 'crime/create.html')
        self.assertFormError(response, 'form', 'icon', "Invalid icon.")
        self.assertEqual(Crime.objects.count(), 0)

    def test_post_create_missing_fields(self):
        response = self.client.post('/crime/create/', {})
        self.assertTemplateUsed(response, 'crime/create.html')
        for field in ('headline', 'date', 'location', 'details', 'author',
                      'lat', 'lng', 'icon', 'zoom', 'password', 'password2'):
            self.assertFormError(response, 'form', field, "This field is required.")
        self.assertEqual(Crime.objects.count(), 0)

    def test_post_create_invalid_values(self):
        response = self.client.post('/crime/create/', create_inputs(date="not-a-date", lat="north", zoom="1.5"))
        self.assertFormError(response, 'form', 'date', "Enter a valid date.")
        self.assertFormError(response, 'form', 'lat', "Enter a number.")
        self.assertFormError(response, 'form', 'zoom', "Enter a whole number.")

    def test_post_create_duplicate_headline(self):
        self.client.post('/crime/create/', create_inputs())
        response = self.client.post('/crime/create/', create_inputs())
        self.assertTemplateUsed(response, 'crime/create.html')
        self.assertFormError(response, 'form', 'headline', "Crime with this Headline already exists.")
        self.assertEqual(Crime.objects.count(), 1)

    def test_post_create_keeps_input_on_error(self):
        response = self.client.post('/crime/create/', create_inputs(password2="abcdef"))
        self.assertContains(response, 'value="Terrible Crime"')
        self.assertContains(response, 'value="Ipoh, Perak"')
