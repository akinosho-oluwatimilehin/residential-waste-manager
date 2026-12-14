from django.contrib import admin

from .models import DispatchRun, DispatchStop

admin.site.register(DispatchRun)
admin.site.register(DispatchStop)
