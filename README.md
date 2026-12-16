# Malaysia Crime

Django 1.3 map of crowd-reported crime in Malaysia. CSS, images, and map icons are loaded with `{{ MEDIA_URL }}`. The development server only exposes the `static/` directory at `/static/` when `DEBUG` is on, so a fresh checkout needs a local `settings.py` with `MEDIA_URL = '/static/'` before the pages look right.

`settings.py` is listed in `.gitignore` and is not in the repository. `manage.py` exits immediately if that file is missing.

## Requirements

- Python 2.7 (Django 1.3 does not run on Python 3)
- `pip` for that interpreter

The project package must be importable as `malaysiacrime` (`ROOT_URLCONF` and the forwarded-for middleware both use that name). Keep the checkout directory named `malaysiacrime`. If the folder is named something else, rename it or add a directory link with that name before you start the server.

## Setup

1. Install the pinned dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Create `settings.py` from the template that ships with the repo:

   ```bash
   cp settings_default.py settings.py
   ```

   On Windows:

   ```powershell
   Copy-Item settings_default.py settings.py
   ```

3. Edit `settings.py` and turn on local debugging, point Django at a SQLite file, and set the media URL the templates expect:

   ```python
   DEBUG = True
   TEMPLATE_DEBUG = True

   DATABASE_ENGINE = 'sqlite3'
   DATABASE_NAME = os.path.join(PROJECT_DIR, 'dev.db')

   MEDIA_URL = '/static/'
   ```

   `PROJECT_DIR` is already defined at the top of `settings_default.py`. `dev.db` is gitignored. Replace `SECRET_KEY` before you use this settings file anywhere other than your own machine.

4. Create the database tables. `crime` is managed by South; the other apps are created by `syncdb`:

   ```bash
   python manage.py syncdb
   python manage.py migrate
   ```

   Answer yes when `syncdb` asks you to create an admin user if you want `/admin/`.

5. Start the development server from the project directory:

   ```bash
   python manage.py runserver
   ```

   Open http://127.0.0.1:8000/. Stylesheets and icons are requested from `/static/`, which `urls.py` serves from the `static/` folder while `DEBUG` is `True`.

## Checks

```bash
python manage.py test crime main monitor
```
