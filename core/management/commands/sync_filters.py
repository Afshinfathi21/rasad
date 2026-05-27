# core/management/commands/sync_filters.py
from django.core.management.base import BaseCommand
from core.tasks import fetch_and_update_filters

class Command(BaseCommand):
    help = "Immediately fetch and update categories & locations (one‑off)"

    def handle(self, *args, **options):
        self.stdout.write("Triggering filter sync task...")
        result = fetch_and_update_filters.delay()   # async, Celery will execute
        self.stdout.write(self.style.SUCCESS(
            f"Task dispatched. ID: {result.id}"
        ))