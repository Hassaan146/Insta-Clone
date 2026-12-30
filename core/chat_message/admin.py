from django.contrib import admin

from .models import Group

# Messages are private, so they are left out of the admin on purpose.
admin.site.register(Group)
