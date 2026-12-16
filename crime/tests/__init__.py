# Django < 1.6 only collects tests from <app>.tests, so re-export every module.
# Absolute imports keep this working under Python 3, and the test_*.py names
# match the default pattern of Django's later DiscoverRunner.
#
# The tests run against the full project URLconf and the real templates in
# templates/ (no more TEMPLATE_DIRS = () override with stub templates).
from crime.tests.test_models import *
from crime.tests.test_show import *
from crime.tests.test_create import *
from crime.tests.test_update import *
