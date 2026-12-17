"""
Baseline integration tests for the ``monitor`` app.

Requests go through the full project URLconf (/monitor/...) and render the
real project templates, including the e-mail templates.
"""
import smtplib
from datetime import date, datetime

from django.core import mail
from django.core.exceptions import ObjectDoesNotExist
from django.core.management import call_command
from django.test import TestCase
from django.utils import unittest

from crime.models import Crime
from monitor import views as monitor_views
from monitor.models import Moniton


SUBSCRIBE_INPUTS = {
    'email': 'kegan@kegan.info',
    'lat': 1.1234,
    'lng': 1.1234,
    'top': 1.1234,
    'right': 1.1234,
    'bottom': 1.1234,
    'left': 1.1234,
    'zoom': 9,
}


class MonitonTestCase(TestCase):
    """
    Test operations for crime areas monitoring.
    """
    fixtures = ['monitor/fixtures/monitons.json', 'monitor/fixtures/crimes.json']

    # ----- subscribe

    def test_get_subscribe(self):
        """
        Test accessing subscribe page.
        """
        response = self.client.get('/monitor/subscribe/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'monitor/subscribe.html')
        self.assertTemplateUsed(response, 'base.html')
        self.assertContains(response, '<h1>Subscribe to Monitor Service</h1>')
        for name in ('email', 'lat', 'lng', 'top', 'right', 'bottom', 'left', 'zoom'):
            self.assertContains(response, 'id="id_%s"' % name)
        self.assertContains(response, '<a href="/">Cancel</a>')

    def test_post_subscribe(self):
        """
        Test subscribing to monitor.
        """
        response = self.client.post('/monitor/subscribe/', SUBSCRIBE_INPUTS)
        self.assertRedirects(response, '/monitor/subscribe/done/')

        moniton = Moniton.objects.get(email=SUBSCRIBE_INPUTS['email'])
        self.assertEqual(len(moniton.uuid), 32)
        self.assertAlmostEqual(moniton.top, SUBSCRIBE_INPUTS['top'])
        self.assertEqual(moniton.zoom, SUBSCRIBE_INPUTS['zoom'])

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [SUBSCRIBE_INPUTS['email']])
        self.assertEqual(mail.outbox[0].from_email, 'noreply@malaysiacrime.com')
        self.assertEqual(mail.outbox[0].subject, 'Malaysia Crime Monitor subscription')
        self.assertTrue('http://www.malaysiacrime.com/monitor/info/%s/' % moniton.uuid in mail.outbox[0].body)
        self.assertTrue('http://www.malaysiacrime.com/monitor/unsubscribe/%s/' % moniton.uuid in mail.outbox[0].body)

    def test_post_subscribe_follow(self):
        response = self.client.post('/monitor/subscribe/', SUBSCRIBE_INPUTS, follow=True)
        self.assertTemplateUsed(response, 'monitor/subscribe_done.html')
        self.assertContains(response, 'Monitor Service')

    def test_post_subscribe_email_invalid(self):
        """
        Test subscribing to monitor.
        """
        inputs = {
            'email': 'xxx',
            'top': 1.1234,
            'right': 1.1234,
            'bottom': 1.1234,
            'left': 1.1234,
            'zoom': 9,
        }
        response = self.client.post('/monitor/subscribe/', inputs, follow=True)
        self.assertTemplateUsed(response, 'monitor/subscribe.html')
        self.assertFormError(response, 'form', 'email', 'Enter a valid e-mail address.')
        self.assertFormError(response, 'form', 'lat', 'This field is required.')
        self.assertContains(response, '<span class="errors">')
        self.assertEqual(Moniton.objects.count(), 3)
        self.assertFalse(mail.outbox)

    @unittest.expectedFailure
    def test_post_subscribe_smtp_error_still_succeeds(self):
        """
        KNOWN BUG: monitor/views.py catches smtplib.SMTPException without
        importing smtplib, so an SMTP failure raises NameError (500) instead of
        being ignored. Remove @expectedFailure once fixed.
        """
        def failing_send_mail(*args, **kwargs):
            raise smtplib.SMTPException("SMTP down")
        original = monitor_views.send_mail
        monitor_views.send_mail = failing_send_mail
        try:
            response = self.client.post('/monitor/subscribe/', SUBSCRIBE_INPUTS)
        finally:
            monitor_views.send_mail = original
        self.assertRedirects(response, '/monitor/subscribe/done/')

    @unittest.expectedFailure
    def test_put_subscribe_redirects(self):
        """
        KNOWN BUG: monitor/views.py uses HttpResponseRedirect without importing
        it, so any method other than GET/POST raises NameError.
        """
        response = self.client.put('/monitor/subscribe/')
        self.assertEqual(response.status_code, 302)

    # ----- unsubscribe

    def test_get_unsubscribe_uuid_invalid(self):
        """
        Test getting unsubscription with invalid uuid.
        """
        response = self.client.get('/monitor/unsubscribe/%s/' % 'xxx')
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, '404.html')

    def test_get_unsubscribe_uuid_unknown(self):
        response = self.client.get('/monitor/unsubscribe/%s/' % ('0' * 32))
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, '404.html')

    def test_get_unsubscribe(self):
        """
        Test getting an unsubscription.
        """
        response = self.client.get('/monitor/unsubscribe/%s/' % '4ad2302c454311de8b3387c74347e6f7')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'monitor/unsubscribe.html')
        self.assertEqual(response.context['moniton'].email, 'zul@example.com')
        self.assertContains(response, 'Are you sure you want to unsubscribe <strong>zul@example.com</strong>')
        # GET does not delete anything
        self.assertEqual(Moniton.objects.filter(email='zul@example.com').count(), 1)

    def test_post_unsubscribe_uuid_invalid(self):
        """
        Test unsubscription with invalid uuid.
        """
        response = self.client.post('/monitor/unsubscribe/%s/' % 'xxx')
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, '404.html')

    def test_post_unsubscribe(self):
        """
        Test unsubscription.
        """
        response = self.client.post('/monitor/unsubscribe/%s/' % '5432a3fc49ff11de854c1730b0756f01', follow=True)
        self.assertRedirects(response, '/monitor/unsubscribe/done/')
        self.assertTemplateUsed(response, 'monitor/unsubscribe_done.html')
        self.assertRaises(ObjectDoesNotExist, Moniton.objects.get, email='leremy@example.com')
        self.assertEqual(Moniton.objects.count(), 2)

    def test_subscribe_then_unsubscribe_with_emailed_link(self):
        """
        End to end: the unsubscribe link sent by e-mail works.
        """
        self.client.post('/monitor/subscribe/', SUBSCRIBE_INPUTS)
        moniton = Moniton.objects.get(email=SUBSCRIBE_INPUTS['email'])
        link = '/monitor/unsubscribe/%s/' % moniton.uuid
        self.assertTrue(link in mail.outbox[0].body)

        self.assertEqual(self.client.get(link).status_code, 200)
        self.assertRedirects(self.client.post(link), '/monitor/unsubscribe/done/')
        self.assertFalse(Moniton.objects.filter(email=SUBSCRIBE_INPUTS['email']).exists())

    # ----- information

    def test_get_information(self):
        """
        Test showing the area of subscription.
        """
        response = self.client.get('/monitor/info/%s/' % '03619ac2453211de8c651fabc0151a16')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'monitor/information.html')
        self.assertEqual(response.context['moniton'], Moniton.objects.get(pk=1))
        self.assertContains(response, 'kegan@example.com')
        self.assertContains(response, "CrimeMaps.create('map_create',")
        self.assertContains(response, "CrimeMaps.number('0.0', 3)")
        self.assertContains(response, "CrimeMaps.number('0.0', 102.2)")
        self.assertContains(response, "CrimeMaps.number('9', 9)")

    def test_get_information_uuid_unknown(self):
        response = self.client.get('/monitor/info/%s/' % ('0' * 32))
        self.assertEqual(response.status_code, 404)

    # ----- notifications (send_all management command)

    def test_notification(self):
        """
        Test the correctness of notifications.
        """
        call_command("send_all", 2009, 1, 3, 0, 0, 0) # 2009-01-03 midnight

        self.assertEqual(len(mail.outbox), 3)

        self.assertEqual(mail.outbox[0].to, ['kegan@example.com'])
        self.assertNotEqual(mail.outbox[0].body.rfind('Terrible Crime Middle In Date'), -1)
        self.assertNotEqual(mail.outbox[0].body.rfind('Terrible Crime East'), -1)
        self.assertNotEqual(mail.outbox[0].body.rfind('Terrible Crime West'), -1)

        self.assertEqual(mail.outbox[1].to, ['zul@example.com'])
        self.assertNotEqual(mail.outbox[1].body.rfind('Terrible Crime Middle In Date'), -1)
        self.assertNotEqual(mail.outbox[1].body.rfind('Terrible Crime East'), -1)

        self.assertEqual(mail.outbox[2].to, ['leremy@example.com'])
        self.assertNotEqual(mail.outbox[2].body.rfind('Terrible Crime Middle In Date'), -1)
        self.assertNotEqual(mail.outbox[2].body.rfind('Terrible Crime West'), -1)

    def test_notification_email_content(self):
        """
        The notification e-mail template renders crimes and links.
        """
        call_command("send_all", 2009, 1, 3, 0, 0, 0)
        message = mail.outbox[1]
        self.assertEqual(message.subject, '[Malaysia Crime] Notification of Crimes')
        self.assertEqual(message.from_email, 'noreply@malaysiacrime.com')
        # crimes outside the area or older than 24 hours are not listed
        self.assertFalse('Terrible Crime West' in message.body)
        self.assertFalse('Terrible Crime Middle Out Date' in message.body)
        east = Crime.objects.get(headline='Terrible Crime East')
        self.assertTrue('http://www.malaysiacrime.com%s' % east.get_absolute_url() in message.body)
        self.assertTrue(east.date.strftime('%d %b %Y') in message.body)
        uuid = '4ad2302c454311de8b3387c74347e6f7'
        self.assertTrue('http://www.malaysiacrime.com/monitor/info/%s/' % uuid in message.body)
        self.assertTrue('http://www.malaysiacrime.com/monitor/unsubscribe/%s/' % uuid in message.body)

    def test_notification_skips_removed_crimes(self):
        Crime.objects.exclude(headline='Terrible Crime East').update(is_removed=True)
        call_command("send_all", 2009, 1, 3, 0, 0, 0)
        # Only kegan (whole world) and zul (east) cover the remaining crime.
        self.assertEqual([m.to for m in mail.outbox], [['kegan@example.com'], ['zul@example.com']])

    def test_notification_none(self):
        """
        Test the correctness of notifications with no crimes in last 24 hours.
        """
        call_command("send_all", 2009, 1, 20, 0, 0, 0) # 2009-01-20 midnight
        self.assertFalse(mail.outbox)

    @unittest.expectedFailure
    def test_notification_respects_bottom_boundary(self):
        """
        KNOWN BUG: send_all.py checks `m.bottom <= m.right >= x.lng` instead of
        `m.bottom <= x.lat and m.right >= x.lng`, so the southern edge of the
        monitored area is ignored. Remove @expectedFailure once fixed.
        """
        Moniton.objects.all().delete()
        Moniton.objects.create(email='north@example.com', lat=15, lng=0, zoom=9,
                               top=20, bottom=10, right=180, left=-180, uuid='a' * 32)
        # every fixture crime is at lat 0, i.e. south of the area
        call_command("send_all", 2009, 1, 3, 0, 0, 0)
        self.assertFalse(mail.outbox)
