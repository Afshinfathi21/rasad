from django.dispatch import receiver
from django.db.models.signals import post_save
from .models import AdArchive
from .tasks import embed_ad_images

@receiver(post_save, sender=AdArchive)
def ad_saved_trigger_embedding(sender, instance, created, **kwargs):
    if created:
        # Fire a background task to embed all images of this ad
        embed_ad_images.delay(instance.token)