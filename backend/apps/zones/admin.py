from django.contrib import admin

from .models import Estate, LGA, Zone

admin.site.register(LGA)
admin.site.register(Zone)
admin.site.register(Estate)
