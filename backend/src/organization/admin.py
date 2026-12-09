from django.contrib import admin

from .models import (
    BacSi,
    DieuDuong,
    KhoaChuyenKhoa,
    TiepTan,
    VaiTro,
)

@admin.register(KhoaChuyenKhoa)
class KhoaChuyenKhoaAdmin(admin.ModelAdmin):
    list_display = ("MaKhoa", "TenKhoa", "GiaDichVu", "TrangThai")
    list_editable = ("GiaDichVu", "TrangThai")
    search_fields = ("MaKhoa", "TenKhoa")


admin.site.register(VaiTro)
admin.site.register(BacSi)
admin.site.register(DieuDuong)
admin.site.register(TiepTan)
