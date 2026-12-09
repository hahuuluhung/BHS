from django.contrib import admin
from .models import KetQuaKham
from .models import PhienKham
from .models import PhieuTuKhai
from .models import SinhHieu
# Register your models here.
admin.site.register(KetQuaKham)
admin.site.register(PhienKham)
admin.site.register(PhieuTuKhai)
admin.site.register(SinhHieu)