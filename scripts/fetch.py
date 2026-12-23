"""Download the CDC's published figures on autism identified at age 8 (ADDM Network), and watch for a new report.
    python3 scripts/fetch.py          check for a new report and refresh the CDC's summary table (seconds)
    python3 scripts/fetch.py --all    also download every report's tables again (about a minute)

Standard library only. The CDC reports every two years in MMWR Surveillance Summaries. Published reports don't
change, so their tables are kept in archive/tables/ exactly as printed, cell by cell, with the footnotes last.
The 2000 and 2002 reports print their tables as pictures: those are in archive/images/ and typed out by hand
in archive/transcribed/. If Europe PMC lists an ADDM report newer than the ones here, this script stops
with an error: each report lays its tables out differently, so a new year is added by hand (see README).
Writes archive/sources.json: URL, date, bytes and sha256 of everything read.
"""
import csv, datetime, hashlib, html, io, json, pathlib, re, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
ARCHIVE = ROOT / "archive"
UA = "datahub-commons-refresh/1.0 (+https://github.com/datasets)"
CDC_TABLE = "https://data.cdc.gov/resource/9mw4-6adp.csv?$limit=5000"
PMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/{}/fullTextXML"
SEARCH = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?"
MMWR = "https://www.cdc.gov/mmwr/preview/mmwrhtml/"
NEWEST_REPORT = "2025-04-17"  # the report on 2022. Change this when a newer one is added.
# surveillance year: (Europe PMC id, tables). 2012 is the corrected version of November 2018.
XML = {2012: ("PMC6237390", (1, 2, 3)), 2014: ("PMC5919599", (1, 2, 3)), 2016: ("PMC7119644", (1, 2)),
       2018: ("PMC8639024", (1, 2, 3)), 2020: ("PMC10042614", (1, 2, 3)), 2022: ("PMC12011386", (1, 2))}
PAGES = {2004: "ss5810a2.htm", 2006: "ss5810a1.htm", 2008: "ss6103a1.htm", 2010: "ss6302a1.htm"}
IMAGES = {"2000-table-1.gif": "s601a1t1.gif", "2000-table-2.gif": "s601a1t2.gif", "2002-table-1.gif": "s601a2t1.gif",
          "2002-table-2.gif": "s601a2t2.gif", "2002-table-3.gif": "s601a2t3.gif"}
sources = {}


def stop(msg):
    raise SystemExit(f"fetch: {msg}")


def get(url):
    for attempt in range(1, 6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
                body = r.read()
            break
        except Exception as e:  # noqa: BLE001 - retry network errors, then fail loudly
            if attempt == 5:
                stop(f"{url}: {e}")
            time.sleep(4 * attempt)
    return body


def note(url, body):
    sources[url] = {"bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(),
                    "retrieved": datetime.date.today().isoformat()}


def squash(text):
    return re.sub(r"\s+", " ", text).strip()


def save(year, number, rows):
    with open(ARCHIVE / "tables" / f"{year}-table-{number}.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows(rows)


def xml_tables(year, pmc, wanted):
    body = get(PMC.format(pmc))
    note(PMC.format(pmc), body)
    found = {}
    for wrap in ET.fromstring(body).iter("table-wrap"):
        label = wrap.find("label")
        n = re.fullmatch(r"TABLE (\d+)\.?", squash("".join(label.itertext())) if label is not None else "")
        if n and int(n[1]) in wanted:
            rows = [["TITLE", squash("".join(wrap.find("caption").itertext()))]]
            rows += [[squash("".join(c.itertext())) for c in tr if c.tag in ("td", "th")] for tr in wrap.iter("tr")]
            foot = wrap.find("table-wrap-foot")
            if foot is not None:
                rows.append(["FOOTNOTES", squash("".join(foot.itertext()))])
            found[int(n[1])] = rows
    if sorted(found) != sorted(wanted):
        stop(f"{pmc}: tables {wanted} expected, found {sorted(found)}")
    for n, rows in found.items():
        if str(year) not in rows[0][1]:
            stop(f"{pmc}: table {n} is not about {year}: {rows[0][1]}")
        save(year, n, rows)


def html_tables(year, page):
    """Tables 1 and 2 of an older report. Table 2 may be split in two; its second half is added below the first."""
    body = get(MMWR + page)
    note(MMWR + page, body)
    text = re.sub(r"(?is)<script.*?</script>|<!--.*?-->", "", body.decode("utf-8", "replace"))
    found, current = {}, None
    for tr in re.findall(r"(?is)<tr\b.*?(?=<tr\b|</table)", text):
        cells = [squash(html.unescape(re.sub(r"<[^>]+>", "", c))) for c in re.findall(r"(?is)<t[dh]\b[^>]*>(.*?)</t[dh]>", tr)]
        if not any(cells):
            continue
        title = re.match(r"TABLE (\d+)\.", cells[0])
        if title:
            current = int(title[1])
        if current in (1, 2):
            found.setdefault(current, []).append((["TITLE"] if title else []) + cells)
    for n in (1, 2):
        if n not in found or f"{year}" not in found[n][0][1]:
            stop(f"{page}: table {n} for {year} not found")
        save(year, n, [["FOOTNOTES"] + r if re.match(r"\*|Abbreviation", r[0]) else r for r in found[n]])


def watch():
    query = {"query": '(JOURNAL:"MMWR Surveill Summ" OR JOURNAL:"MMWR Morb Mortal Wkly Rep") AND TITLE:autism',
             "format": "json", "resultType": "lite", "pageSize": "100"}
    hits = json.loads(get(SEARCH + urllib.parse.urlencode(query)))["resultList"]["result"]
    if len(hits) < 15:
        stop(f"Europe PMC lists only {len(hits)} CDC autism reports: has its search changed?")
    new = [h for h in hits if h["firstPublicationDate"] > NEWEST_REPORT and re.search(r"aged .*8 years|Disabilities Monitoring", h["title"])]
    if new:
        stop("NEW CDC REPORT, add it by hand (README, Upkeep): " + "; ".join(
            f"{h['firstPublicationDate']} {h.get('pmcid', h['id'])} {h['title']}" for h in new))


def main():
    for d in ("tables", "images"):
        (ARCHIVE / d).mkdir(parents=True, exist_ok=True)
    record = ARCHIVE / "sources.json"
    if record.exists():
        sources.update(json.loads(record.read_text()))
    if "--all" in sys.argv or not any((ARCHIVE / "tables").iterdir()):
        for year, (pmc, wanted) in XML.items():
            xml_tables(year, pmc, wanted)
        for year, page in PAGES.items():
            html_tables(year, page)
        for name, gif in IMAGES.items():
            body = get(MMWR + "figures/" + gif)
            if body[:3] != b"GIF":
                stop(f"{gif}: not a picture")
            note(MMWR + "figures/" + gif, body)
            (ARCHIVE / "images" / name).write_bytes(body)
    body = get(CDC_TABLE)
    rows = list(csv.DictReader(io.StringIO(body.decode("utf-8"))))
    keep = [r for r in rows if "ADDM" in r["author"] and r["age_range"] == "8"]
    if len(rows) < 200 or len(keep) < 8:
        stop(f"CDC table: {len(rows)} rows, {len(keep)} for the network at age 8")
    if sources.get(CDC_TABLE, {}).get("sha256") != hashlib.sha256(body).hexdigest():
        note(CDC_TABLE, body)
    with open(ARCHIVE / "cdc-table-addm-age-8.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(keep)
    record.write_text(json.dumps(sources, indent=1) + "\n")
    watch()
    print("fetch: no CDC report newer than", NEWEST_REPORT)


main()
