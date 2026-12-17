"""Seeded H3 synthetic credit fixture. All amounts are in INR."""
import numpy as np
from scipy.special import expit
from scipy.optimize import brentq

FIELDS="credit_vintage_months max_dpd_12m active_loans card_utilisation_pct enquiries_6m occupation monthly_income income_proof work_tenure_months avg_monthly_balance emi_bounces_6m income_regularity months_with_lender loan_amount loan_tenure_months foir_after_loan age city_tier region_cluster".split()


def ratio(income,active,amount,tenure):
    return (active*1800 + amount*.012/(1-(1+.012)**-tenure))/income


def generate(seed=17):
    r=np.random.default_rng(seed)
    n=60000
    region=r.integers(1,7,n)
    tier=r.integers(1,4,n)
    woman=r.random(n)<.5
    occ=r.choice([0,1,3,4],n)
    occ[r.random(n)<np.where(woman,.30,.06)]=2
    income=np.clip(r.lognormal(np.log(35000)+.1*(occ==0),.55,n),8000,300000)
    proof=np.where(occ==0,0,r.choice([1,2,3],n))
    age=r.integers(21,68,n)
    work=np.minimum((age-18)*12,r.integers(1,200,n))
    vintage=r.integers(13,241,n)
    thin=r.random(n)<.15
    vintage[thin]=r.integers(0,13,thin.sum())
    dpd=r.choice([0,15,45,75,95],n,p=[.82,.10,.048,.025,.007])
    active=r.integers(0,6,n)
    util=r.beta(2,3,n)*100
    enquiries=np.minimum(12,r.poisson(2,n))
    bounces=r.binomial(6,.035,n)
    bounces[dpd>=61]=r.choice([0,1,2,3],sum(dpd>=61),p=[.3,.4,.2,.1])
    regular=r.beta(5,2,n)
    amount=np.clip(income*r.uniform(1,12,n),25000,1e6)
    tenure=r.choice([12.,24.,36.,48.,60.],n)
    burden=ratio(income,active,amount,tenure)
    signal=1.2*r.normal(size=n)+(dpd>=61)+.5*((dpd>=31)&(dpd<=60))+.35*bounces+1.8*np.maximum(util/100-.5,0)+2*np.maximum(burden-.5,0)+.08*enquiries-.4*np.log(income/30000)-.5*regular+.3*(proof==3)+.4*(thin&(proof==3))+r.normal(0,.15,n)
    intercept=brentq(lambda b: expit(b+signal).mean()-.08,-20,20)
    target=r.binomial(1,expit(intercept+signal))
    stale=(r.random(n)<.004/.82)&(dpd==0)
    bad_income=r.random(n)<.02
    duplicate=r.random(n)<.01
    balance=income*r.beta(2,4,n)
    observed_income=np.where(bad_income,income/10,income)
    X=np.column_stack((vintage,np.where(stale,75,dpd),active,util,enquiries+duplicate,occ,observed_income,proof,work,balance,bounces,regular,r.integers(0,100,n),amount,tenure,ratio(observed_income,active,amount,tenure),age,tier,region)).astype('float32')
    return X,target,dict(stale=stale,bad_income=bad_income,duplicate=duplicate,matched=stale&(r.random(n)<.7),woman=woman)


def persona(name):
    # Unspecified fixture values fixed before the first H3 run.
    row={"meena":[72,75,1,32,1,2,36000,2,60,17000,0,.85,40,150000,36,0,41,1,2],
         "arjun":[4,0,1,48,2,3,28000,3,12,6000,0,.65,6,150000,24,0,26,1,3],
         "farida":[80,0,3,55,2,0,32000,0,60,15000,0,.9,48,480000,18,0,35,3,1]}[name]
    row[15]=ratio(row[6],row[2],row[13],row[14])
    return np.array(row,dtype='float32')
