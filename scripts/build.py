"""Build data/*.csv from the CDC tables kept in archive/ (see scripts/fetch.py).
    python3 scripts/build.py        (standard library only)

network.csv: all communities together, one row per surveillance year. sites.csv: each community.
race-ethnicity.csv: all communities together, by race and ethnicity, from 2008.
Rates and ranges are the CDC's own, as printed; only one_in is worked out here (children / identified).
Stops if a table is missing or changes shape, a site repeats, a rate is not identified / children, a printed
range does not surround its rate or is far from a recalculated one, the sites do not add up to the CDC's
totals, or the CDC's separate summary table (data.cdc.gov, 2000 to 2016) disagrees with the reports.
"""
import csv, math, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
ARCHIVE = ROOT / "archive"
YEARS = {2000: 6, 2002: 14, 2004: 8, 2006: 11, 2008: 14, 2010: 11, 2012: 11, 2014: 11, 2016: 11, 2018: 11, 2020: 11, 2022: 16}
REPORT = {2000: "https://www.cdc.gov/mmwr/preview/mmwrhtml/ss5601a1.htm", 2002: "https://www.cdc.gov/mmwr/preview/mmwrhtml/ss5601a2.htm",
          2004: "https://www.cdc.gov/mmwr/preview/mmwrhtml/ss5810a2.htm", 2006: "https://www.cdc.gov/mmwr/preview/mmwrhtml/ss5810a1.htm",
          2008: "https://www.cdc.gov/mmwr/preview/mmwrhtml/ss6103a1.htm", 2010: "https://www.cdc.gov/mmwr/preview/mmwrhtml/ss6302a1.htm",
          2012: "https://pmc.ncbi.nlm.nih.gov/articles/PMC6237390/", 2014: "https://pmc.ncbi.nlm.nih.gov/articles/PMC5919599/",
          2016: "https://pmc.ncbi.nlm.nih.gov/articles/PMC7119644/", 2018: "https://pmc.ncbi.nlm.nih.gov/articles/PMC8639024/",
          2020: "https://pmc.ncbi.nlm.nih.gov/articles/PMC10042614/", 2022: "https://pmc.ncbi.nlm.nih.gov/articles/PMC12011386/"}
# Before 2018 trained clinicians judged each child's records; from 2018 a child counts when autism is already on record.
METHOD = {y: "autism already on record" if y >= 2018 else "records judged by clinicians" for y in YEARS}
# Two states had two separate areas in one year. The marks are the reports' footnote signs.
SPLIT = {(2008, "Colorado¶"): "Colorado (Arapahoe County)", (2008, "Colorado**"): "Colorado (six other Denver counties)",
         (2012, "Maryland§"): "Maryland (one county)", (2012, "Maryland¶"): "Maryland (five counties)"}
# The 2008 report leaves this area out of its totals.
NOT_COUNTED = {(2008, "Colorado (six other Denver counties)")}
# The same two areas are marked differently in Table 1 of each report.
SPLIT_AREA = {(2008, "Colorado§"): "Colorado (Arapahoe County)", (2008, "Colorado¶"): "Colorado (six other Denver counties)",
              (2012, "Maryland†"): "Maryland (one county)", (2012, "Maryland§"): "Maryland (five counties)"}
GROUPS = {"White": "White", "Black": "Black", "Hispanic": "Hispanic", "API": "Asian or Pacific Islander", "AIAN": "American Indian or Alaska Native",
          "Multi": "Two or more races"}
# Table and column order of the network-wide figures by race and ethnicity
RACE = {2008: (2, "White Black Hispanic API"), 2010: (2, "White Black Hispanic API"), 2012: (3, "White Black Hispanic API"),
        2014: (3, "White Black Hispanic API"), 2016: (2, "White Black Hispanic API"), 2018: (3, "White Black Hispanic API"),
        2020: (3, "API Black Hispanic White Multi"), 2022: (2, "API Black Hispanic Multi White")}
HEAD = {"White": r"White", "Black": r"Black", "Hispanic": r"^Hispanic", "API": r"API|A/PI|Asian", "Multi": r"Multiracial|Two or more"}
TRIPLE = re.compile(r"(\d+(?:\.\d+)?) \(+(\d+(?:\.\d+)?) ?[–,] ?(\d+(?:\.\d+)?)\)")


def stop(msg):
    raise SystemExit(f"build: {msg}")


def table(year, n):
    path = ARCHIVE / "tables" / f"{year}-table-{n}.csv"
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    if rows[0][0] != "TITLE" or str(year) not in rows[0][1] or not re.search("aged 8 years|Surveillance sites", rows[0][1]):
        stop(f"{path.name}: not the table expected: {rows[0]}")
    return rows


def triples(cells):
    """Every 'rate (low–high)' in a row, whether the range sits in the same cell or the next."""
    text = re.sub(r"\s+", " ", " ".join(cells).replace("--", "–"))
    return [tuple(f"{float(x):.1f}" for x in m.groups()) for m in TRIPLE.finditer(text)], text


def whole(text):
    return int(re.sub(r"[^\d]", "", text)) if re.match(r"\d[\d,]*\W*$", text) else None


def clean_site(year, name, split):
    if (year, name) in split:
        return split[year, name]
    name = re.sub(r"[†‡§¶*]+", "", name).strip()
    return name if re.fullmatch(r"[A-Z][a-z]+( [A-Z][a-z]+)?( \((Austin|Laredo)\))?", name) else None


def report(year):
    """{site: row} and the 'Total' row (or None) from a report's tables."""
    sites, total, areas = {}, None, {}
    first = table(year, 1)
    header = next(r for r in first if r[0] == "Site")
    place = [i for i, h in enumerate(header) if re.search(r"area", h, re.I) and not re.search(r"population", h, re.I)]
    for r in first:
        site = clean_site(year, r[0], SPLIT_AREA) if len(r) > 3 else None
        if site and site not in ("Site", "Total"):
            col = place[0] if place else 1  # 2016 names the column one row lower
            areas[site] = re.sub(r"[†§¶*]+$", "", r[col]).strip()
    source = first if year == 2022 else table(year, 1 if year == 2016 else 2)
    head = " | ".join(" | ".join(r) for r in source[:6])
    if year != 2022 and not re.search(r"\bMales?\b.*\bFemales?\b", head):
        stop(f"{year}: sex columns not found: {head}")
    for r in source[1:]:
        name = "Total" if r[0] in ("Total", "All sites combined") else clean_site(year, r[0], SPLIT)
        found, text = triples(r[1:])
        if not name or len(found) < (1 if year == 2022 else 3):
            continue
        if name in sites or (name == "Total" and total):
            if year in (2004, 2006, 2008, 2010):
                continue  # second half of Table 2, by race and ethnicity
            stop(f"{year}: {name} appears twice")
        numbers = [n for n in map(whole, r[1:]) if n is not None]
        if len(numbers) != 2 and not (year == 2022 and len(numbers) >= 2):
            stop(f"{year} {name}: two counts expected: {numbers}")
        numbers = numbers[-2:]  # 2022 has a percentage of records before the counts
        row = {"children": max(numbers), "identified": min(numbers), "overall": found[0]}
        if year != 2022:
            row |= {"boys": found[1], "girls": found[2]}
            tail = text[text.rindex("("):]
            row["ratio"] = found[3][0] if len(found) > 3 else re.search(r"\) (\d+\.\d)\W*$", tail)[1]
        if name == "Total":
            total = row
        else:
            sites[name] = row
    if year == 2022:
        second = table(year, 2)
        if second[2][:3] != ["Male", "Female", "Male to female¶"]:
            stop(f"2022: Table 2 columns changed: {second[2]}")
        for r in second[3:]:
            name = "Total" if r[0] == "Total" else clean_site(year, r[0], SPLIT)
            if name:
                found, _ = triples(r[1:4])
                (total if name == "Total" else sites[name]).update(boys=found[0], girls=found[1], ratio=found[2][0])
    for site in sites:
        if site not in areas:
            stop(f"{year}: no area described for {site}: {sorted(areas)}")
        sites[site]["area"] = areas[site]
    return sites, total


def typed(year):
    """The 2000 and 2002 reports, typed out from pictures."""
    with open(ARCHIVE / "transcribed" / f"{year}.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    cut = lambda r, k: (r[k + "per_1000"], *r[k + "ci"].split("-"))
    return {r["site"]: {"children": int(r["children"]), "identified": int(r["identified"]), "overall": cut(r, ""), "boys": cut(r, "boys_"),
                        "girls": cut(r, "girls_"), "ratio": r["boys_to_girls"], "area": r["area"]} for r in rows}


def check(where, row):
    rate, low, high = map(float, row["overall"])
    p, n, z = row["identified"] / row["children"], row["children"], 1.96
    if abs(p * 1000 - rate) > 0.06:
        stop(f"{where}: {row['identified']} of {n} is {p * 1000:.2f} per 1,000, not {rate}")
    mid, half = (p + z * z / 2 / n) / (1 + z * z / n), z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n)
    if abs((mid - half) * 1000 - low) > 0.25 or abs((mid + half) * 1000 - high) > 0.25:
        stop(f"{where}: range {low} to {high}, recalculated {(mid - half) * 1000:.2f} to {(mid + half) * 1000:.2f}")
    for k in ("overall", "boys", "girls"):
        if k in row and not float(row[k][1]) < float(row[k][0]) < float(row[k][2]):
            stop(f"{where}: {k} outside its range: {row[k]}")
    if "boys" in row:
        if not float(row["girls"][0]) < rate < float(row["boys"][0]):
            stop(f"{where}: overall not between girls and boys")
        # both are rounded to one decimal, so allow for that
        b, g = float(row["boys"][0]), float(row["girls"][0])
        if not (b - 0.06) / (g + 0.06) - 0.06 <= float(row["ratio"]) <= (b + 0.06) / (g - 0.06) + 0.06:
            stop(f"{where}: boys-to-girls ratio {row['ratio']}, but {b} against {g}")


def write(name, header, rows):
    (ROOT / "data").mkdir(exist_ok=True)
    with open(ROOT / "data" / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def main():
    with open(ARCHIVE / "cdc-table-addm-age-8.csv", newline="", encoding="utf-8") as f:
        cdc = {int(r["study_years"]): r for r in csv.DictReader(f)}
    if set(cdc) != {2000, 2002, 2006, 2008, 2010, 2012, 2014, 2016}:
        stop(f"CDC summary table: years changed: {sorted(cdc)}")
    network, site_rows, race_rows = [], [], []
    for year, count in YEARS.items():
        sites, total = (typed(year), None) if year in (2000, 2002) else report(year)
        areas = {(2008): count + 1, (2012): count + 1}.get(year, count)  # Colorado and Maryland had two areas each
        if len(sites) != areas:
            stop(f"{year}: {len(sites)} sites, {areas} expected: {sorted(sites)}")
        children, identified = (sum(s[k] for n, s in sites.items() if (year, n) not in NOT_COUNTED) for k in ("children", "identified"))
        if total is None:  # reports before 2008 print no total row
            if year == 2004:
                with open(ARCHIVE / "transcribed" / "2004.csv", newline="") as f:
                    r = next(csv.DictReader(f))
                overall = (r["per_1000"], *r["ci"].split("-"))
            else:
                low, high = (f"{float(x):.1f}" for x in cdc[year]["confidence_interval_ci"].split(" - "))
                overall = (cdc[year]["asd_prevalence_estimate_per"], low, high)
            total = {"children": children, "identified": identified, "overall": overall}
        if (total["children"], total["identified"]) != (children, identified):
            stop(f"{year}: sites add up to {identified} of {children}, report says {total['identified']} of {total['children']}")
        if year in cdc and year != 2012:  # the CDC's table still has 2012 as it was before the correction of 2018
            r = cdc[year]
            theirs = (int(r["sample_size"]), int(r["number_of_cases"]), float(r["asd_prevalence_estimate_per"]),
                      *(round(float(x), 1) for x in r["confidence_interval_ci"].split(" - ")))
            ours = (children, identified, *map(float, total["overall"]))
            if theirs != ours:
                stop(f"{year}: the CDC's summary table has {theirs}, its report {ours}")
        check(f"{year} all sites", total)
        blank = ("", "", "")
        rates = [float(s["overall"][0]) for s in sites.values()]
        network.append([year, count, children, identified, *total["overall"], round(children / identified), min(rates), max(rates),
                        *total.get("boys", blank), *total.get("girls", blank), total.get("ratio", ""), METHOD[year], REPORT[year]])
        for name in sorted(sites):
            s = sites[name]
            check(f"{year} {name}", s)
            site_rows.append([year, re.sub(r" \(.*", "", name), name, s["area"], s["children"], s["identified"], *s["overall"],
                              round(s["children"] / s["identified"]), *s["boys"], *s["girls"], s["ratio"],
                              "no" if (year, name) in NOT_COUNTED else "yes"])
        if year in RACE:
            n, order = RACE[year]
            rows, order = table(year, n), order.split()
            head = next(r for r in rows if any(re.search(r"White", c, re.I) for c in r[:8]) and any(re.search("Hispanic", c) for c in r) and r[0] != "TITLE")
            where = [next(i for i, c in enumerate(head) if re.search(HEAD[k], c, re.I)) for k in order]
            if where != sorted(where):
                stop(f"{year}: race and ethnicity columns not in the order expected: {head}")
            last = [r for r in rows if r[0] in ("Total", "All sites combined")][-1]
            found, _ = triples(last[1:])
            found = found[3:] if year == 2022 else found  # boys, girls and their ratio come first
            for k, t in zip(order, found):
                race_rows.append([year, GROUPS[k], *t])
            if year >= 2018:  # given in a footnote
                m = re.search(r"(?:AI/AN|American Indian/Alaska Native) autism spectrum disorder prevalence per 1,000 was (\d+\.\d) [\[(](?:95% CI[:=\s]*)?(\d+\.\d)–(\d+\.\d)", rows[-1][1])
                if not m:
                    stop(f"{year}: American Indian or Alaska Native figure not found")
                race_rows.append([year, GROUPS["AIAN"], *m.groups()])
    race_rows.sort(key=lambda r: (r[0], list(GROUPS.values()).index(r[1])))
    for r in race_rows:
        if not float(r[3]) < float(r[2]) < float(r[4]):
            stop(f"race and ethnicity: {r}")
    band = lambda k: [f"{k}per_1000", f"{k}ci_low", f"{k}ci_high"]
    write("network.csv", ["year", "sites", "children", "identified", *band(""), "one_in", "lowest_site_per_1000", "highest_site_per_1000",
                          *band("boys_"), *band("girls_"), "boys_to_girls", "method", "report"], network)
    write("sites.csv", ["year", "state", "site", "area", "children", "identified", *band(""), "one_in", *band("boys_"), *band("girls_"),
                        "boys_to_girls", "in_network_total"], site_rows)
    write("race-ethnicity.csv", ["year", "group", *band("")], race_rows)
    print(f"build: {len(network)} years, {len(site_rows)} site rows, {len(race_rows)} race and ethnicity rows")


main()
