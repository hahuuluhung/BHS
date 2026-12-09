from django.contrib import admin, messages

from .models import HoaDon


@admin.register(HoaDon)
class HoaDonAdmin(admin.ModelAdmin):
    list_display = ("MaHoaDon", "MaPhienKham", "TongTien", "TrangThai")
    list_filter = ("TrangThai",)
    search_fields = (
        "MaHoaDon",
        "MaPhienKham__MaPhienKham",
        "MaPhienKham__MaBenhNhan__HoTen",
    )
    actions = ("xac_nhan_da_thanh_toan",)

    @admin.action(description="Xác nhận đã thanh toán")
    def xac_nhan_da_thanh_toan(self, request, queryset):
        updated = queryset.exclude(TrangThai=HoaDon.DA_THANH_TOAN).update(
            TrangThai=HoaDon.DA_THANH_TOAN
        )
        self.message_user(
            request,
            f"Đã xác nhận {updated} hóa đơn đã thanh toán.",
            level=messages.SUCCESS,
        )
