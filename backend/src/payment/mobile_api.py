from rest_framework.response import Response
from rest_framework.views import APIView

from src.accounts.permissions import IsPatientSession
from src.patients.services import get_patient_for_account
from .models import HoaDon


def _invoice_payload(invoice):
    return {
        "id": invoice.MaHoaDon,
        "sessionId": invoice.MaPhienKham_id,
        "amount": str(invoice.TongTien) if invoice.TongTien is not None else None,
        "status": invoice.TrangThai,
    }


class MobilePatientInvoicesAPIView(APIView):
    permission_classes = [IsPatientSession]

    def get(self, request):
        patient = get_patient_for_account(request.user.account)
        invoices = (
            HoaDon.objects
            .filter(MaPhienKham__MaBenhNhan=patient)
            .select_related("MaPhienKham")
            .order_by("MaHoaDon")
        )
        return Response([_invoice_payload(item) for item in invoices])