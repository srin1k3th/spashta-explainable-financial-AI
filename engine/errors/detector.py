"""Evidence checks and ranked, independently rescored corrections."""
from collections import Counter
from dataclasses import dataclass
from math import exp, isfinite
from statistics import median


@dataclass(frozen=True)
class Candidate:
    rule: str
    field: str
    value: object
    suspicion: float


@dataclass(frozen=True)
class RankedError:
    candidate: Candidate
    before: float
    after: float
    impact: float
    matters: bool


def matched_late(days, account, repayments):
    if not account or days < 61:
        return False
    matched = [status for identifier,status in repayments if identifier == account]
    return bool(matched) and all(status is True for status in matched)


def income_conflict(stated, credited):
    if any(v is None or not isfinite(v) or v<0 for v in (stated,credited)):
        return False
    return stated>3*credited or credited>3*stated


def duplicate_dates(dates):
    counts=Counter(d for d in dates if d is not None)
    excess=sum(n-1 for n in counts.values())
    return len(dates)-excess if excess else None


def nearest_values(record,reference,field,scales):
    dims={k:v for k,v in scales.items() if k!=field}
    if not dims or any(v is not None and v<=0 for v in dims.values()):
        raise ValueError("Invalid comparison dimensions")
    def distance(r):
        return sum((r[k]!=record[k]) if scale is None else abs(r[k]-record[k])/scale for k,scale in dims.items())
    eligible=(r for r in reference if r.get(field) is not None and all(r.get(k) is not None and record.get(k) is not None for k in dims))
    return [r[field] for r in sorted(eligible,key=distance)[:40]]


def anomaly(record,reference,field,scales,implausible,suspicion):
    peers=nearest_values(record,reference,field,scales)
    if len(peers)==40 and implausible(record[field],peers):
        return Candidate("neighbour_anomaly",field,median(peers),suspicion)


def batch_scores(score,rows):
    values=[float(v) for v in score(rows)] if len(rows) else []
    if len(values)!=len(rows) or any(not isfinite(v) for v in values):
        raise ValueError("Invalid batch result")
    return values


def rank_errors(record,candidates,baseline,positive_sum,derive,score):
    candidates=list(candidates)
    if len(candidates)>4 or positive_sum<0 or not isfinite(positive_sum+baseline):
        raise ValueError("Invalid correction budget or attribution")
    rows=[]
    for c in candidates:
        if c.field not in record or not 0<=c.suspicion<=1:
            raise ValueError("Invalid candidate")
        rows.append(derive({**record,c.field:c.value}))
    results=[]
    for c,after in zip(candidates,batch_scores(score,rows)):
        impact=c.suspicion*min(1,(baseline-after)/positive_sum) if positive_sum else 0
        results.append(RankedError(c,baseline,after,impact,impact>=.15))
    return sorted(results,key=lambda r:(r.after,r.candidate.field))


def loan_candidates(record,*,days_field,account,repayments,income_field,credited,income_median,enquiries_field,dates,suspicions,neighbour=None):
    found,notes=[],[]
    payments=list(repayments)
    def add(rule,field,value):
        found.append(Candidate(rule,field,value,suspicions[rule]))
    if matched_late(record[days_field],account,payments):
        add("matched_late",days_field,0)
    elif record[days_field]>=61 and not any(account and a==account for a,_ in payments):
        notes.append((days_field,"statement_match_unavailable"))
    if income_conflict(record[income_field],credited) and income_median is not None:
        add("income_ratio",income_field,income_median)
    distinct=duplicate_dates(dates)
    if distinct is not None:
        add("duplicate",enquiries_field,distinct)
    if neighbour and neighbour.field not in {c.field for c in found}:
        found.append(neighbour)
    return found,notes


def error_detail(ranked,*,applicant):
    def probability(x):
        z=exp(-abs(x))
        return (1 if x>=0 else z)/(1+z)
    c=ranked.candidate
    detail={"rule":c.rule,"field":c.field,"matters":ranked.matters}
    if not applicant:
        detail.update(impact=ranked.impact,delta_fix=ranked.before-ranked.after,probability_before=probability(ranked.before),probability_after=probability(ranked.after))
    return detail
