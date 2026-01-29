from django.urls import path
from .views import BacktestView

urlpatterns = [
    path('auto/', BacktestView.as_view(), name='auto_backtest'),
]

