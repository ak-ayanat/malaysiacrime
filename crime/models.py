from django.db import models
from django.utils.translation import ugettext as _
from django.template.defaultfilters import slugify

try:
    from django.contrib.auth.hashers import check_password, make_password
except ImportError:
    # Django 1.3.1 fallback (hashers module was added in Django 1.4)
    import hashlib
    import random
    from django.contrib.auth.models import check_password, get_hexdigest

    def make_password(raw_password, salt=None, hasher='sha1'):
        if raw_password is None:
            return '!'
        if salt is None:
            salt = hashlib.sha1(str(random.random()).encode('utf-8')).hexdigest()[:5]
        hsh = get_hexdigest(hasher, salt, raw_password)
        return '%s$%s$%s' % (hasher, salt, hsh)


HASH_PREFIXES = ('pbkdf2_sha256$', 'pbkdf2_sha1$', 'sha1$', 'md5$', 'bcrypt$', 'bcrypt_sha256$', 'argon2')


def _is_hashed_password(value):
    return bool(value) and value.startswith(HASH_PREFIXES)


class Crime(models.Model):
    """
    Represents a crime report.
    """
    headline       = models.CharField(max_length=100, unique=True)
    slug           = models.SlugField(max_length=100, unique=True, db_index=True)
    date           = models.DateField()
    location       = models.CharField(max_length=300)
    icon           = models.CharField(max_length=50)
    lat            = models.FloatField()
    lng            = models.FloatField()
    zoom           = models.IntegerField()
    details        = models.TextField()
    author         = models.CharField(max_length=50)
    remote_address = models.IPAddressField(null=True)
    password       = models.CharField(max_length=128)
    is_removed     = models.BooleanField(default=False)
    created_at     = models.DateTimeField(auto_now_add=True)
    updated_at     = models.DateTimeField(auto_now=True)

    def set_password(self, raw_password):
        self.password = make_password(raw_password)

    def check_password(self, raw_password):
        if not self.password:
            return False
        if not _is_hashed_password(self.password):
            return raw_password == self.password
        return check_password(raw_password, self.password)

    def save(self, *args, **kwargs):
        self.slug = slugify(self.headline)
        if self.password and not _is_hashed_password(self.password):
            self.set_password(self.password)
        super(Crime, self).save(*args, **kwargs)

    def __unicode__(self):
        return self.headline

    @models.permalink
    def get_absolute_url(self):
        return ('crime-title', (), {'slug': self.slug})