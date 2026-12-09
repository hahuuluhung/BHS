from django.contrib import admin
from .models import TaiKhoanBenhNhan, TaiKhoanNhanSu, TaiKhoanQuanTri


class AccountReadOnlyAdmin(admin.ModelAdmin):
    list_display = ("TenDangNhap", "TrangThai")
    list_filter = ("TrangThai",)
    search_fields = ("TenDangNhap",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


admin.site.register(TaiKhoanNhanSu, AccountReadOnlyAdmin)
admin.site.register(TaiKhoanBenhNhan, AccountReadOnlyAdmin)
admin.site.register(TaiKhoanQuanTri, AccountReadOnlyAdmin)