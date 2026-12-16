from datetime import date

from django.db import IntegrityError
from django.test import TestCase

from crime.models import Crime


def make_crime(**kwargs):
    fields = {
        'headline': "Terrible Crime",
        'date': date(2009, 12, 31),
        'location': "Ipoh, Perak",
        'icon': "G_DEFAULT_ICON",
        'lat': 4.6,
        'lng': 101.1,
        'zoom': 13,
        'details': "Stealing of power.",
        'author': "Nizar",
        'password': "123456",
    }
    fields.update(kwargs)
    crime = Crime(**fields)
    crime.save()
    return crime


class CrimeModelTestCase(TestCase):
    """
    Test the Crime model.
    """

    def test_save_generates_slug(self):
        crime = make_crime(headline="Snatch Theft at Jalan Ampang!")
        self.assertEqual(crime.slug, "snatch-theft-at-jalan-ampang")

    def test_save_regenerates_slug_when_headline_changes(self):
        crime = make_crime()
        crime.headline = "Another Headline"
        crime.save()
        self.assertEqual(Crime.objects.get(pk=crime.pk).slug, "another-headline")

    def test_slug_ignores_given_value(self):
        crime = make_crime(slug="something-else")
        self.assertEqual(crime.slug, "terrible-crime")

    def test_get_absolute_url(self):
        crime = make_crime()
        self.assertEqual(crime.get_absolute_url(), '/crime/title/terrible-crime/')

    def test_unicode(self):
        crime = make_crime(headline=u"Rompakan di Kedai Mamak")
        self.assertEqual(u"%s" % crime, u"Rompakan di Kedai Mamak")

    def test_defaults_and_timestamps(self):
        crime = make_crime()
        self.assertFalse(crime.is_removed)
        self.assertTrue(crime.created_at is not None)
        self.assertTrue(crime.updated_at is not None)
        self.assertEqual(crime.remote_address, None)

    def test_headline_is_unique(self):
        make_crime()
        self.assertRaises(IntegrityError, make_crime, slug="x")

    def test_password_is_hashed_on_save(self):
        crime = make_crime(password="secret")
        self.assertNotEqual(crime.password, "secret")
        self.assertTrue(crime.check_password("secret"))
        self.assertFalse(crime.check_password("other"))

    def test_password_not_rehashed_on_resave(self):
        crime = make_crime(password="secret")
        hashed = crime.password
        crime.save()
        self.assertEqual(Crime.objects.get(pk=crime.pk).password, hashed)

    def test_legacy_plaintext_password_still_checks(self):
        """
        Rows saved before hashing (e.g. old fixtures loaded raw) still verify.
        """
        crime = make_crime()
        Crime.objects.filter(pk=crime.pk).update(password="plain")
        self.assertTrue(Crime.objects.get(pk=crime.pk).check_password("plain"))
