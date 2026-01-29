from django.urls import path
from .views import OptionsSignalView

urlpatterns = [
    path('generate-signal/', OptionsSignalView.as_view(), name='generate_signal'),
]

