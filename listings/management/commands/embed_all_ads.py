# core/management/commands/embed_all_ads.py
from django.core.management.base import BaseCommand
from listings.models import AdArchive

class Command(BaseCommand):
    help = 'Trigger embedding for all existing ads'

    def handle(self, *args, **options):
        tokens = AdArchive.objects.values_list('token', flat=True)
        for token in tokens:
            from listings.tasks import embed_ad_images
            embed_ad_images.delay(token)
        self.stdout.write(f"Scheduled embedding for {len(tokens)} ads.")