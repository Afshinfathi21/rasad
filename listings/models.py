from django.db import models

class Category(models.Model):
    name = models.CharField(max_length=200)
    slug = models.CharField(max_length=200, unique=True)

    def __str__(self):
        return self.name

class Location(models.Model):
    loc_id = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=200, unique=True)
    slug = models.CharField(max_length=200, unique=True)
    loc_type = models.CharField(max_length=2,default='2')

    def __str__(self):
        return self.name

class AdArchive(models.Model):
    token = models.CharField(max_length=100, unique=True, db_index=True)
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    location = models.ForeignKey(Location, on_delete=models.CASCADE)
    data = models.JSONField()
    scraped_at = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return f"{self.token} - {self.category.name}/{self.location.name}"
    
class AdImageEmbedding(models.Model):
    ad = models.ForeignKey(AdArchive, on_delete=models.CASCADE, related_name='embeddings')
    image_index = models.PositiveSmallIntegerField()          # which image in the ad.images list
    embedding = models.JSONField()                            # list of floats (e.g., 512 dimensions)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('ad', 'image_index')

    def __str__(self):
        return f"{self.ad.token} - img {self.image_index}"