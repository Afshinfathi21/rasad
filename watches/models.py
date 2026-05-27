from django.db import models
from django.conf import settings
from listings.models import Category, Location

class Watch(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    location = models.ForeignKey(Location, on_delete=models.CASCADE)

    price = models.CharField(max_length=100, blank=True)       # e.g. "1000000-5000000"
    key_words = models.CharField(max_length=500, blank=True)


    is_active = models.BooleanField(default=True)
    last_checked = models.DateTimeField(null=True, blank=True)
    seen_tokens = models.JSONField(default=list, blank=True)   # tokens already seen
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.category.name} / {self.location.name} (user: {self.user})"
