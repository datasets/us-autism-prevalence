# Fact sheet (excluded from DataHub sync)

Run in this folder; it prints every figure quoted in README.md, datapackage.json and the promotion pack.

```
python3 - <<'PY'
import csv
N={int(r['year']):r for r in csv.DictReader(open('data/network.csv'))}
S={(int(r['year']),r['site']):r for r in csv.DictReader(open('data/sites.csv'))}
G=list(csv.DictReader(open('data/race-ethnicity.csv')))
f=lambda r,k='per_1000':float(r[k])
for y,r in N.items(): print(y,'sites',r['sites'],'| 1 in',r['one_in'],'| per 1,000',r['per_1000'],r['ci_low'],r['ci_high'],'| boys',r['boys_per_1000'],'girls',r['girls_per_1000'],'ratio',r['boys_to_girls'],'gap',round(f(r,'boys_per_1000')-f(r,'girls_per_1000'),1) if r['boys_to_girls'] else '','|',r['method'])
print('2022 against 2000:',round(f(N[2022])/f(N[2000]),2),'times | 1 in N, 2022: boys',round(1000/f(N[2022],'boys_per_1000'),1),'girls',round(1000/f(N[2022],'girls_per_1000'),1))
print('2022 communities:',sorted(((f(r),s,'1 in '+r['one_in']) for (y,s),r in S.items() if y==2022),reverse=True)); v=[f(r) for (y,s),r in S.items() if y==2022]; print('highest / lowest',round(max(v)/min(v),1))
both=[s for (y,s) in S if y==2020 and (2022,s) in S]; print(len(both),'in 2020 and 2022; higher in 2022:',sum(f(S[2022,s])>f(S[2020,s]) for s in both),[(s,f(S[2020,s]),f(S[2022,s])) for s in both])
st={}
for (y,s),r in S.items(): st.setdefault(r['state'],set()).add(y)
al=[s for s in st if len(st[s])==len(N)]; print('in every report:',[(s,f(S[2000,s]),f(S[2022,s]),round(f(S[2022,s])/f(S[2000,s]),1)) for s in al])
for y in (2010,2022): print(y,[(r['group'],r['per_1000'],r['ci_low'],r['ci_high']) for r in sorted(G,key=lambda r:-f(r)) if int(r['year'])==y])
PY
```

What the CDC's reports say, and where the README uses it:
- Not national: "not nationally representative and do not generate nationally representative ASD prevalence estimates" (2022 report, Limitations). Same point in the 2008, 2010, 2014 and 2016 reports.
- Areas change: "surveillance areas and participating sites change over time, which can complicate comparisons" (2022, Limitations).
- Places: "Research has not demonstrated that living in certain communities puts children at greater risk for developing ASD. Differences [...] might be due to differences in availability of services for early detection and evaluation and diagnostic practices" (2022, Discussion).
- Boys and girls: "the decreasing prevalence ratio could be deceiving if interpreted as improvement in identification of girls with ASD"; the gap went from 27.7 in 2018 to 31.7 in 2020 to 34.9 in 2022 (2022, Discussion). The CDC compares 2018 to 2022 only; the 2008 ratio is from its 2008 report.
- Race and ethnicity: "consistent with increased access to and provision of identification services among previously underserved groups"; low figures at the two Texas sites "could reflect this finding and suggest lack of access or barriers" (2022, Discussion). Reversal "first observed" at age 8 in 2020.
- Why it has risen: "differing practices in ASD evaluation and identification and availability and requirements that affect accessibility of services" (2022, Conclusion); "improved screening, awareness, and access to services among historically underserved groups", said of the change by race and ethnicity (2020, Discussion); "differences in community practices for identifying ASD, changes in the data available to the surveillance system, or other unknown factors" (2016, Discussion); extent due to "increases in awareness and access to services or true increases in prevalence of ASD symptoms is not known" (2008, Interpretation); "improved ascertainment accounts for some of the prevalence increases [...] a true increase in the risk [...] cannot be ruled out" (2006, Interpretation); "changes in clinical definitions over time" (2008, Problem/condition).
- New method: "approximately the same for 2014 and 7% lower for 2016" (2018, Discussion).
- 2012: corrected on 16 November 2018 (PMC6237390, notice PMC6290808), from 5,063 children and 14.6 to 5,021 and 14.5. data.cdc.gov still has 14.6.

Checks, 23 December 2026:
- Totals: in every year the communities add up to the CDC's own totals of children and children identified. In 2008 six Colorado counties with health records only are left out, as the CDC did. 2004's total (1,376 of 172,335) is our sum, as that report prints none; its 8.0 (7.6 to 8.4) is the CDC's.
- 2000, 2002, 2006, 2008, 2010, 2014 and 2016 agree with data.cdc.gov (9mw4-6adp) on children, children identified, rate and range.
- Every rate is identified / children to one decimal, and every overall range is within 0.25 of a recalculated Wilson range.
- 2002, typed from pictures: overall, boys' and girls' rates agree with the ten communities repeated in Table 5 of the 2006 report, except Pennsylvania's boys, 8.7 in the 2002 report and 8.6 in the later one. We keep 8.7.
- A report on 2024: Europe PMC lists no ADDM report newer than 17 April 2025.
- 2006 is 1 in 112 by division; the CDC says "one child in every 110".
