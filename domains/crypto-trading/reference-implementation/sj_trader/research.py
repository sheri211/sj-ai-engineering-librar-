"""Out-of-sample strategy evaluation and evidence-gated BTCIRT ranking."""
from dataclasses import dataclass
from decimal import Decimal
from .backtest import BacktestConfig
from .dataset import HistoricalDatasetManifest
from .indicators import Candle
from .performance import calculate_performance,PerformanceReport
from .walk_forward import evaluate_walk_forward,WalkForwardResult
from .benchmark import run_buy_and_hold
class ResearchError(ValueError):pass
@dataclass(frozen=True)
class StrategyEvaluation:
    name:str
    walk_forward:WalkForwardResult
    fold_reports:tuple[PerformanceReport,...]
    benchmark_reports:tuple[PerformanceReport,...]
    median_fold_return:Decimal
    mean_fold_return:Decimal
    worst_fold_return:Decimal
    median_benchmark_return:Decimal
    median_excess_return:Decimal
    median_fold_drawdown:Decimal
    total_fills:int
    total_rejections:int
    rank_score:Decimal
    eligible:bool
    reasons:tuple[str,...]
@dataclass(frozen=True)
class ResearchRanking:
    venue:str
    symbol:str
    dataset_sha256:str
    coverage_ratio:Decimal
    completeness:str
    evaluations:tuple[StrategyEvaluation,...]
    benchmark:None=None
def _median(v):
    x=sorted(v);n=len(x)
    return x[n//2] if n%2 else (x[n//2-1]+x[n//2])/2
def evaluate_strategy_suite(candles,strategies,config,manifest,*,training_bars,test_bars,step_bars=None,minimum_coverage=Decimal("0.95"),minimum_folds=3,minimum_closed_trades=3):
    if manifest.venue!="nobitex" or manifest.symbol!="BTCIRT":raise ResearchError("Nobitex BTCIRT manifest required")
    if manifest.interval_ms!=config.interval_ms:raise ResearchError("manifest interval mismatch")
    threshold=Decimal(str(minimum_coverage))
    if not threshold.is_finite() or not 0<threshold<=1:raise ResearchError("minimum_coverage must be in (0,1]")
    if minimum_folds<1 or minimum_closed_trades<0 or not strategies:raise ResearchError("invalid evidence thresholds or empty strategies")
    if manifest.gaps:raise ResearchError("dataset has gaps; split into contiguous segments")
    if manifest.coverage_ratio<threshold:raise ResearchError("dataset coverage below threshold")
    index_by_time={c.timestamp_ms:i for i,c in enumerate(candles)}
    results=[]
    for name,strategy in strategies.items():
        wf=evaluate_walk_forward(candles,strategy,config,training_bars=training_bars,test_bars=test_bars,step_bars=step_bars)
        reports=tuple(calculate_performance(f.result) for f in wf.folds)
        baseline_reports=[]
        for fold in wf.folds:
            start=index_by_time[fold.test_start_ms]
            fold_candles=tuple(candles[start:start+fold.test_decisions+1])
            baseline_reports.append(calculate_performance(run_buy_and_hold(fold_candles,config)))
        baseline_reports=tuple(baseline_reports)
        returns=tuple(r.total_return for r in reports);dds=tuple(r.max_drawdown for r in reports)
        benchmark_returns=tuple(r.total_return for r in baseline_reports)
        excess=tuple(a-b for a,b in zip(returns,benchmark_returns))
        fills=sum(len(f.result.fills) for f in wf.folds);rejects=sum(len(f.result.rejections) for f in wf.folds)
        closed=sum(r.closed_sell_events for r in reports);reasons=[]
        if len(wf.folds)<minimum_folds:reasons.append("insufficient_out_of_sample_folds")
        if closed<minimum_closed_trades:reasons.append("insufficient_closed_sell_events")
        if manifest.completeness!="complete":reasons.append("dataset_not_certified_complete")
        if rejects:reasons.append("rejected_signals_present")
        score=_median(excess)-_median(dds)-(max(excess)-min(excess))/2
        results.append(StrategyEvaluation(name,wf,reports,baseline_reports,_median(returns),
            sum(returns,Decimal(0))/len(returns),min(returns),_median(benchmark_returns),
            _median(excess),_median(dds),fills,rejects,score,not reasons,tuple(reasons)))
    results.sort(key=lambda x:(x.eligible,x.rank_score,x.median_excess_return),reverse=True)
    return ResearchRanking("nobitex","BTCIRT",manifest.dataset_sha256,manifest.coverage_ratio,manifest.completeness,tuple(results))

def run_nobitex_btcirt_research(store,*,interval_ms,requested_start_ms,requested_end_ms,
        generated_at_ms,source_endpoint,config,strategies,training_bars,test_bars,
        step_bars=None,minimum_coverage=Decimal("0.95"),minimum_folds=3,minimum_closed_trades=3):
    """Build manifest from the user's local Nobitex SQLite store and rank its observed BTCIRT bars."""
    try:
        manifest=store.build_dataset_manifest_from_store(symbol="BTCIRT",interval_ms=interval_ms,
            requested_start_ms=requested_start_ms,requested_end_ms=requested_end_ms,
            generated_at_ms=generated_at_ms,source_endpoint=source_endpoint)
        rows=store.candle_rows("BTCIRT",interval_ms)
    except Exception as exc:
        raise ResearchError("could not load BTCIRT candles and manifest from market store") from exc
    candles=tuple(Candle.from_values(int(r["start_ms"]),r["open"],r["high"],r["low"],r["close"],r["volume"])
                  for r in rows if requested_start_ms<=int(r["start_ms"])<requested_end_ms and bool(r["is_closed"]))
    return evaluate_strategy_suite(candles,strategies,config,manifest,training_bars=training_bars,
        test_bars=test_bars,step_bars=step_bars,minimum_coverage=minimum_coverage,
        minimum_folds=minimum_folds,minimum_closed_trades=minimum_closed_trades)
