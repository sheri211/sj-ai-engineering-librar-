"""Out-of-sample strategy evaluation and evidence-gated ranking."""
from dataclasses import dataclass
from decimal import Decimal
from .backtest import BacktestConfig
from .dataset import HistoricalDatasetManifest
from .performance import calculate_performance,PerformanceReport
from .walk_forward import evaluate_walk_forward,WalkForwardResult
class ResearchError(ValueError):pass
@dataclass(frozen=True)
class StrategyEvaluation:
    name:str
    walk_forward:WalkForwardResult
    fold_reports:tuple[PerformanceReport,...]
    median_fold_return:Decimal
    mean_fold_return:Decimal
    worst_fold_return:Decimal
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
    benchmark:StrategyEvaluation|None=None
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
    results=[]
    for name,strategy in strategies.items():
        wf=evaluate_walk_forward(candles,strategy,config,training_bars=training_bars,test_bars=test_bars,step_bars=step_bars)
        reports=tuple(calculate_performance(f.result) for f in wf.folds)
        returns=tuple(r.total_return for r in reports);dds=tuple(r.max_drawdown for r in reports)
        fills=sum(len(f.result.fills) for f in wf.folds);rejects=sum(len(f.result.rejections) for f in wf.folds)
        closed=sum(r.closed_sell_events for r in reports);reasons=[]
        if len(wf.folds)<minimum_folds:reasons.append("insufficient_out_of_sample_folds")
        if closed<minimum_closed_trades:reasons.append("insufficient_closed_sell_events")
        if manifest.completeness!="complete":reasons.append("dataset_not_certified_complete")
        if rejects:reasons.append("rejected_signals_present")
        score=_median(returns)-_median(dds)-(max(returns)-min(returns))/2
        results.append(StrategyEvaluation(name,wf,reports,_median(returns),sum(returns,Decimal(0))/len(returns),min(returns),_median(dds),fills,rejects,score,not reasons,tuple(reasons)))
    results.sort(key=lambda x:(x.eligible,x.rank_score,x.median_fold_return),reverse=True)
    return ResearchRanking("nobitex","BTCIRT",manifest.dataset_sha256,manifest.coverage_ratio,manifest.completeness,tuple(results))
