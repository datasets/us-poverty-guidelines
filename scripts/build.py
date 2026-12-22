"""Build the US poverty guidelines dataset from HHS (ASPE) and the US Department of Labor.

Standard library only. Run: python3 scripts/build.py
Writes data/*.csv and the "current guidelines" table in README.md.
"""
import csv
import datetime as dt
import html
import io
import pathlib
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
UA = {"User-Agent": "DataHub (+https://datahub.io)"}
ASPE = "https://aspe.hhs.gov/topics/poverty-economic-mobility/poverty-guidelines"
DOL_HISTORY = "https://www.dol.gov/agencies/whd/minimum-wage/history/chart"
DOL_CURRENT = "https://www.dol.gov/agencies/whd/minimum-wage"
FULL_TIME_HOURS = 2080  # 40 hours x 52 weeks

SHEETS = {  # sheet name -> (area, farm status, first year)
    "48 Contiguous States--Nonfarm": ("48 states and DC", "nonfarm", 1965),
    "48 Contiguous States--Farm": ("48 states and DC", "farm", 1965),
    "Alaska--Nonfarm": ("Alaska", "nonfarm", 1970),
    "Alaska--Farm": ("Alaska", "farm", 1970),
    "Hawaii--Nonfarm": ("Hawaii", "nonfarm", 1970),
    "Hawaii--Farm": ("Hawaii", "farm", 1970),
}
HEADER = ["Date of Publication", "Year", "1 Person"] + [f"{n} Persons" for n in range(2, 9)] + ["$ For Each Additional Person (9+)"]

# Three slips in the workbook, checked against the Federal Register notice the figure comes from.
# (area, farm status, year, column): (workbook value, Federal Register value, note)
FIXES = {
    ("Hawaii", "nonfarm", 1975, 1): (2900, 2990, "HHS workbook has 2900; corrected to 2990 from the Federal Register of 9 July 1975 (page 28794)"),
    ("Hawaii", "nonfarm", 1985, "extra"): (2250, 2070, "Extra-person amount: HHS workbook and the Federal Register table have 2250; corrected to 2070 from the note in the same notice of 8 March 1985 (page 9518)"),
    ("Hawaii", "nonfarm", 2016, "extra"): (4760, 4780, "Extra-person amount: HHS workbook has 4760; corrected to 4780 from the Federal Register of 25 January 2016 (page 4037)"),
}
# Oddities kept as published. (area, farm status, year): note
NOTES = {
    ("Hawaii", "nonfarm", 1972): "HHS workbook dates this row January 1972, but the Federal Register of 12 January 1972 prints the 1971 figures; other areas' 1972 guidelines are dated October 1972",
    ("48 states and DC", "farm", 1970): "Same figures as 1969: the workbook lists the January 1970 issue, not the December 1970 revision",
    **{(a, "nonfarm", 2010): "Congress kept the 2009 guidelines in force to 31 May 2010 after prices fell; HHS recalculated them in the Federal Register of 3 August 2010, with no change after rounding" for a in ("48 states and DC", "Alaska", "Hawaii")},
}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return r.read()


def read_xlsx(blob):
    """{sheet name: {row number: {column letter: value}}}, using the saved results of formulas."""
    m = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    rel = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    z = zipfile.ZipFile(io.BytesIO(blob))
    strings = ["".join(t.text or "" for t in si.iter(m + "t")) for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
    targets = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    out = {}
    for s in ET.fromstring(z.read("xl/workbook.xml")).iter(m + "sheet"):
        target = targets[s.get(rel)].lstrip("/")
        rows = {}
        for c in ET.fromstring(z.read(target if target.startswith("xl/") else "xl/" + target)).iter(m + "c"):
            col, row = re.match(r"([A-Z]+)(\d+)", c.get("r")).groups()
            v = c.find(m + "v")
            if v is None or v.text is None:
                continue
            value = strings[int(v.text)] if c.get("t") == "s" else v.text
            rows.setdefault(int(row), {})[col] = " ".join(value.replace("\xa0", " ").split())
        out[s.get("name").strip()] = rows
    return out


def whole(text, where):
    v = float(text)
    assert v == int(v) and v > 0, (where, text)
    return int(v)


def guidelines():
    page = get(ASPE).decode("utf-8")
    links = sorted(set(re.findall(r'href="([^"]*Historical[^"/]*Guidelines[^"/]*\.xlsx)"', page, re.I)))
    assert len(links) == 1, f"expected one historical guidelines workbook on the ASPE page, found {links}"
    book = read_xlsx(get(urllib.parse.urljoin(ASPE, html.unescape(links[0]))))
    assert set(book) == set(SHEETS), f"sheets changed: {sorted(book)}"
    rows, used = [], set()
    for sheet, (area, farm, first) in SHEETS.items():
        cells = book[sheet]
        assert [cells[4].get(c) for c in "ABCDEFGHIJK"] == HEADER, (sheet, cells[4])
        years = []
        for n in sorted(r for r in cells if r > 4 and "B" in cells[r]):
            c = cells[n]
            year = whole(c["B"], (sheet, n))
            years.append(year)
            published = dt.datetime.strptime(c["A"], "%B %Y").strftime("%Y-%m")
            assert int(published[:4]) - year in (0, 1), (sheet, year, published)
            values = {size: whole(c[col], (sheet, n, col)) for size, col in zip(range(1, 9), "CDEFGHIJ")}
            values["extra"] = whole(c["K"], (sheet, n, "K"))
            notes = {size: NOTES.get((area, farm, year), "") for size in values}
            for col in values:
                fix = FIXES.get((area, farm, year, col))
                if not fix:
                    continue
                used.add((area, farm, year, col))
                assert values[col] in fix[:2], (sheet, year, col, values[col])
                if values[col] == fix[0]:
                    values[col] = fix[1]
                    for size in (range(1, 9) if col == "extra" else [col]):
                        notes[size] = fix[2]
            sizes = [values[s] for s in range(1, 9)]
            assert sizes == sorted(set(sizes)), (sheet, year, "guideline must rise with household size")
            for size in range(1, 9):
                rows.append({"year": year, "published": published, "area": area, "farm_status": farm, "household_size": size,
                             "guideline_usd": values[size], "extra_person_usd": values["extra"], "note": notes[size]})
        assert years == sorted(set(years), reverse=True), (sheet, "years must be unique and newest first")
        assert years[-1] == first, (sheet, years[-1])
        assert farm == "nonfarm" or years[0] == 1982, (sheet, years[0])
        gap = {y for y in range(first, years[0] + 1)} - set(years)
        assert gap == {("48 states and DC", "nonfarm"): {1966}, ("48 states and DC", "farm"): {1966, 1972}}.get((area, farm), set()), (sheet, gap)
    assert used == set(FIXES)
    latest = {a: max(r["year"] for r in rows if r["area"] == a) for a in ("48 states and DC", "Alaska", "Hawaii")}
    assert len(set(latest.values())) == 1 and max(latest.values()) >= 2026, latest
    order = list(SHEETS.values())
    rows.sort(key=lambda r: (r["year"], [o[:2] for o in order].index((r["area"], r["farm_status"])), r["household_size"]))
    assert len(rows) >= 1736, len(rows)
    # the page prints the current table in full: the workbook must agree with it
    text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", page)).split())
    year = max(latest.values())
    for area, name in (("48 states and DC", "THE 48 CONTIGUOUS STATES AND THE DISTRICT OF COLUMBIA"), ("Alaska", "ALASKA"), ("Hawaii", "HAWAII")):
        now = [r for r in rows if r["year"] == year and r["area"] == area]
        want = f"{year} POVERTY GUIDELINES FOR {name} Persons in family/household Poverty guideline " + " ".join(f"{r['household_size']} ${r['guideline_usd']:,}" for r in now)
        assert want in text and f"add ${now[0]['extra_person_usd']:,} for each additional person" in text, f"workbook and web page disagree for {area} {year}"
    return rows


def wage_rates():
    """[(effective date, dollars an hour)] for workers covered since the 1938 Act, oldest first."""
    page = get(DOL_HISTORY).decode("utf-8")
    table = re.search(r"<table.*?</table>", page, re.S)[0]
    rows = [[" ".join(html.unescape(re.sub(r"<sup.*?</sup>|<[^>]+>", " ", c, flags=re.S)).split()) for c in re.findall(r"<t[dh][^>]*>.*?</t[dh]>", tr, re.S)]
            for tr in re.findall(r"<tr.*?</tr>", table, re.S)]
    assert rows[0][0] == "Effective Date" and rows[0][1].startswith("1938 Act"), rows[0]
    rates = []
    for r in rows[1:]:
        m = re.match(r"([A-Z][a-z]{2})\.? (\d+), (\d{4})", r[0])
        assert m, r
        rate = re.match(r"\$(\d+\.\d\d)\b", r[1])
        if rate:
            rates.append((dt.datetime.strptime(" ".join(m.groups()), "%b %d %Y").date(), float(rate[1])))
    assert rates[0] == (dt.date(1938, 10, 24), 0.25) and rates == sorted(rates) and len(rates) >= 23, rates
    assert [v for _, v in rates] == sorted({v for _, v in rates}), "rates should only rise"
    current = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", get(DOL_CURRENT).decode("utf-8"))).split())
    m = re.search(r"federal minimum wage is \$(\d+\.\d\d) per hour effective ([A-Z][a-z]+ \d+, \d{4})", current)
    assert m, "current minimum wage sentence not found on the DOL page"
    assert (dt.datetime.strptime(m[2], "%B %d, %Y").date(), float(m[1])) == rates[-1], f"DOL current rate {m.groups()} is not the last row of its history table {rates[-1]}"
    return rates


def comparison(rows, rates):
    """Full-time pay at the federal minimum wage next to the guidelines for one and four people, 48 states."""
    def rate_on(day):
        return [v for d, v in rates if d <= day][-1]
    main = {}
    for r in rows:
        if (r["area"], r["farm_status"]) == ("48 states and DC", "nonfarm"):
            main.setdefault(r["year"], {})[r["household_size"]] = r["guideline_usd"]
    out = []
    for year, g in sorted(main.items()):
        jan1, days = dt.date(year, 1, 1), (dt.date(year + 1, 1, 1) - dt.date(year, 1, 1)).days
        average = sum(rate_on(jan1 + dt.timedelta(d)) for d in range(days)) / days
        pay = average * FULL_TIME_HOURS
        out.append({"year": year, "guideline_1_person_usd": g[1], "guideline_4_person_usd": g[4],
                    "min_wage_1_january_usd": f"{rate_on(jan1):.2f}", "min_wage_31_december_usd": f"{rate_on(dt.date(year, 12, 31)):.2f}",
                    "min_wage_average_usd": f"{average:.4f}", "full_time_pay_usd": round(pay),
                    "pay_pct_of_1_person_guideline": f"{100 * pay / g[1]:.1f}", "pay_pct_of_4_person_guideline": f"{100 * pay / g[4]:.1f}"})
    return out


def write(name, rows):
    with open(ROOT / "data" / f"{name}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def readme_table(rows):
    year = rows[-1]["year"]
    now = {(r["area"], r["household_size"]): r for r in rows if r["year"] == year}
    areas = ["48 states and DC", "Alaska", "Hawaii"]
    lines = [f"## Federal poverty level {year}", "", "| People in household | 48 states and DC | Alaska | Hawaii |", "|---|---|---|---|"]
    lines += [f"| {n} | " + " | ".join(f"${now[a, n]['guideline_usd']:,}" for a in areas) + " |" for n in range(1, 9)]
    lines += ["| Each extra person | " + " | ".join(f"${now[a, 1]['extra_person_usd']:,}" for a in areas) + " |"]
    path = ROOT / "README.md"
    text = path.read_text()
    new, n = re.subn(r"## Federal poverty level \d{4}\n\n(?:\|.*\n)+", lambda _: "\n".join(lines) + "\n", text)
    assert n == 1, "README table not found"
    path.write_text(new)


def main():
    rows = guidelines()
    compared = comparison(rows, wage_rates())
    write("poverty-guidelines", rows)
    write("minimum-wage-comparison", compared)
    readme_table(rows)
    print(f"{len(rows)} guideline rows, {len(compared)} comparison years, {rows[0]['year']}-{rows[-1]['year']}")


if __name__ == "__main__":
    main()
