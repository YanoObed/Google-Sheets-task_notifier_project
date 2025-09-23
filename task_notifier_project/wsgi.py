import os
from django.core.wsgi import get_wsgi_application
from dotenv import load_dotenv # <--- ADD/CONFIRM THIS LINE

# Find the .env file in the project root and load it
load_dotenv() # <--- ADD/CONFIRM THIS LINE

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'task_notifier_project.settings')

application = get_wsgi_application()