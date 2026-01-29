from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .backtest_service import BacktestService
from core.data_service import DataService

from .models import BacktestSession, BacktestTrade

class BacktestView(APIView):
    def post(self, request):
        symbol = request.data.get('symbol')
        timeframe = request.data.get('timeframe')
        days = int(request.data.get('days', 30))
        
        # Risk Parameters
        initial_balance = float(request.data.get('initial_balance', 1000.0))
        risk_per_trade_pct = float(request.data.get('risk_per_trade', 20.0))
        tp_pct = float(request.data.get('tp_pct', 100.0))
        sl_pct = float(request.data.get('sl_pct', 20.0))
        min_confidence = float(request.data.get('min_confidence', 0.7))
        dte = int(request.data.get('dte', 0))
        otm_dist = int(request.data.get('otm_dist', 2))
        
        save_journal = request.data.get('save', False)

        if not symbol or not timeframe:
            return Response({"error": "Symbol and timeframe required"}, status=status.HTTP_400_BAD_REQUEST)

        # Ensure we have data
        DataService.fetch_and_store(symbol, timeframe)

        results = BacktestService.run_backtest(
            symbol, timeframe, days, 
            initial_balance=initial_balance,
            risk_per_trade_pct=risk_per_trade_pct,
            tp_pct=tp_pct,
            sl_pct=sl_pct,
            min_confidence=min_confidence,
            dte=dte,
            otm_dist=otm_dist
        )
        
        # Ensure results is a dict and check for errors
        if not isinstance(results, dict):
            return Response({"error": "Invalid service response"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        if results.get("status") == "error" or "error" in results:
             return Response(results, status=status.HTTP_400_BAD_REQUEST)

        # Save to DB if requested
        if save_journal:
            session = BacktestSession.objects.create(
                symbol=symbol,
                timeframe=timeframe,
                initial_balance=initial_balance,
                final_balance=results['final_balance'],
                risk_per_trade_pct=risk_per_trade_pct,
                tp_pct=tp_pct,
                sl_pct=sl_pct,
                min_confidence=min_confidence
            )
            for t in results['trades']:
                BacktestTrade.objects.create(
                    session=session,
                    direction=t['direction'],
                    entry_time=t['entry_time'],
                    exit_time=t['exit_time'],
                    entry_price=t['entry'],
                    exit_price=t['exit_price'],
                    entry_option_price=t.get('option_price'),
                    exit_option_price=t.get('exit_option_price'),
                    account_balance=t.get('account_balance'),
                    margin=t.get('margin'),
                    pnl_dollar=t['pnl'],
                    result=t['result']
                )

        return Response(results)
