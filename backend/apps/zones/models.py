from django.db import models


class LGA(models.Model):
    """Lagos State Local Government Area (e.g., Eti-Osa, Ikeja, Surulere)."""

    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=20, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "LGA"
        verbose_name_plural = "LGAs"

    def __str__(self):
        return self.name


class Zone(models.Model):
    """Collection zone within an LGA assigned to PSP operators."""

    lga = models.ForeignKey(LGA, on_delete=models.PROTECT, related_name="zones")
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=30, unique=True)
    boundary_geojson = models.JSONField(null=True, blank=True)

    class Meta:
        ordering = ["lga__name", "name"]
        unique_together = [("lga", "name")]

    def __str__(self):
        return f"{self.name} ({self.lga.name})"


class Estate(models.Model):
    """Residential estate or street cluster inside a collection zone."""

    zone = models.ForeignKey(Zone, on_delete=models.PROTECT, related_name="estates")
    name = models.CharField(max_length=150)
    address = models.CharField(max_length=255)
    center_lat = models.DecimalField(max_digits=9, decimal_places=6)
    center_lng = models.DecimalField(max_digits=9, decimal_places=6)
    is_gated = models.BooleanField(default=True)
    access_notes = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]
        unique_together = [("zone", "name")]

    def __str__(self):
        return f"{self.name} - {self.zone.name}"
