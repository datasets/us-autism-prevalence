In 2022, about 1 in 31 eight-year-olds living in the US communities the CDC tracks had been identified with autism, up from 1 in 150 in 2000. This dataset has the figures for every second year from 2000, for all the communities together and for each one.

Updated every two years or so, when the CDC publishes a new report. The newest, on 2022, came out in April 2025; we found none yet on 2024.

These figures cover a set of communities, not the whole country. For the US as a whole, a [CDC survey of parents](https://pmc.ncbi.nlm.nih.gov/articles/PMC11037434/) put diagnosed autism at 3.4% of children aged 3 to 17 in 2020–2022, about 1 in 29. They count children who had been identified, so they depend on who gets assessed and how.

## What stands out

- **Places differ fivefold.** In 2022 about 1 in 19 children were identified in the San Diego area, and about 1 in 100 in Laredo, Texas. The CDC says research has not shown that living in certain communities puts children at greater risk. It points to differences in services and assessment.
- **Most places tracked twice in a row went up.** Of the 11 communities in both the 2020 and 2022 reports, the CDC says nine had a higher figure in 2022 and two a similar one. Arizona, Georgia and Maryland are the only states in every report, and the figure in each is more than four times what it was in 2000, though the areas have been redrawn.
- **More boys than girls are identified:** about 1 in 20 boys and 1 in 70 girls in 2022. Boys were 3.4 times as likely as girls to be identified, down from 4.6 times in 2008. The CDC warns against reading this as better identification of girls, because the gap between the two rates has widened.
- **The pattern by race and ethnicity has reversed.** In 2010 White children were identified most often. In 2022 it was least often: 28 in 1,000, against 33 of Hispanic children, 37 of Black children and 38 of Asian or Pacific Islander children. The CDC says this is consistent with better access to assessment among groups that were underserved, and that barriers may remain.

## Why the figure has risen

The CDC's reports give no single cause and don't say how much each factor counts. They point to more awareness, better access to assessment and services, changes in local practice and in the records available, and factors not yet known. They also note that clinical definitions have changed. The reports on 2006 and 2008 said better identification explained some of the increase, but that they could not tell how much, or rule out a true rise.

## Data

- `data/network.csv`: all communities together, one row per year, with boys and girls separately from 2008.
- `data/sites.csv`: each community, with the area covered, the number of children, and boys and girls.
- `data/race-ethnicity.csv`: all communities together, by race and ethnicity, from 2008.

Rates are per 1,000 children aged 8, with 95% ranges that cover chance only.

## Caveats

- **Not a national figure.** The CDC says the communities "are not nationally representative". Most cover a few counties, so a state's row does not describe the state.
- **The communities change.** There were 6 in 2000, 14 in 2002 and 16 in 2022, and areas were often redrawn.
- **The method changed in 2018.** Until 2016, clinicians judged each child's records. Since then a child counts if a diagnosis, a special education category or a medical code for autism is already on record. Tried on earlier years, the new method gave about the same figure for 2014 and one 7% lower for 2016.
- **Some communities had fewer records to look at.** Before 2018 many sites could see few or no school records, which lowers their figure. In 2002, sites with health records only found 5.1 per 1,000, and those with school records too found 7.2. So a low figure may say more about the records than about the place.
- **2012 is the corrected figure.** The CDC revised that report in 2018, from 14.6 to 14.5 per 1,000. The table on data.cdc.gov still has the old one.

## Source and licence

Source: CDC, Autism and Developmental Disabilities Monitoring (ADDM) Network. The figures come from its reports in MMWR Surveillance Summaries, linked for each year in `data/network.csv`, and are checked against its [table of autism studies](https://data.cdc.gov/Public-Health-Surveillance/autism-prevalence-studies/9mw4-6adp) for 2000 to 2016, which has no row for all communities in 2004 and the uncorrected figure for 2012. The number of children in 2004 is our own sum of the communities; the rate is the CDC's. The 2000 and 2002 tables are pictures, so we typed them out and checked them twice. Retrieved 23 December 2026.

Licence: US public domain. The [reports](https://pmc.ncbi.nlm.nih.gov/articles/PMC12011386/) say: "All material in the MMWR Series is in the public domain and may be used and reprinted without permission; citation as to source, however, is appreciated." This copy is not endorsed by the CDC, HHS or the US government.

## Upkeep

No machine-readable source covers the years after 2016, so new years are added by hand. A [GitHub Actions workflow](https://github.com/datasets/us-autism-prevalence/blob/main/.github/workflows/update.yml) looks for a new report every three months and opens an issue when there is one. To add it, list it in `scripts/fetch.py` and `scripts/build.py` and run both (Python 3). The build stops if the communities don't add up to the CDC's totals.
