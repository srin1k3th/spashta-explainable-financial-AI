"""Audience-specific output projections for the case API."""
from collections import defaultdict


def describe_inputs(record,sources,shares,reasons,ranges,*,applicant,uncollected,unused):
    groups=defaultdict(list)
    visible=set(reasons) if applicant else set(shares)
    values=ranges if applicant else record
    for name,source in sources.items():
        item={"field":name,"value":values[name]}
        if name in visible and name in shares:
            item["share"]=shares[name]
        groups[source].append(item)
    return {"sources":dict(groups),"uncollected":list(uncollected),"unused":list(unused)}


def fraud_reasons(reason_ranges,confirmed,authenticated):
    if confirmed is not True or authenticated is not True:
        return []
    return [{"reason":name,"band":band} for name,band in reason_ranges]


def applicant_case(result):
    keys=("id","outcome","reasons","errors","offers","inputs","options","flag")
    return {k:result[k] for k in keys}
