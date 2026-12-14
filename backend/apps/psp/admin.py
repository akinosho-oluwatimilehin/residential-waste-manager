from django.contrib import admin

from .models import PSPCompany, PSPStaffProfile, PSPZoneAssignment

admin.site.register(PSPCompany)
admin.site.register(PSPZoneAssignment)
admin.site.register(PSPStaffProfile)
