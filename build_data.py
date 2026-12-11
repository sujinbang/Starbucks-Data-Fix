# The Starbucks Data Fix: build one clean quarterly table from Starbucks' own earnings releases.
# Source: SEC EDGAR, Starbucks Corp (CIK 829224), Form 8-K, Exhibit 99.1 (the earnings release) for each quarter.
# Output: data/starbucks_quarterly_comps.csv, one row per fiscal quarter:
#   comparable store sales %, comparable transactions % and average ticket %, each vs the same quarter a year earlier,
#   for the US (main series), North America and Global.
#
# NEW QUARTER (FY2026 Q4 is due Thu 29 Oct 2026, after US market close): add ONE line at the end of RELEASES with the
# exhibit 99.1 URL from the new 8-K on EDGAR, then run again. The file is downloaded into data/raw/ the first time.
#
# Run: python3 -I build_data.py   (standard library only)
import csv, os, re, sys, time, urllib.request
from html.parser import HTMLParser

RELEASES = [
    # fiscal_quarter, quarter_end, release_date, exhibit 99.1 URL on sec.gov
    ("FY2023 Q1", "2023-01-01", "2023-02-02", "https://www.sec.gov/Archives/edgar/data/829224/000082922423000015/sbux-112023xexhibit991.htm"),
    ("FY2023 Q2", "2023-04-02", "2023-05-02", "https://www.sec.gov/Archives/edgar/data/829224/000082922423000035/sbux-422023xexhibit991.htm"),
    ("FY2023 Q3", "2023-07-02", "2023-08-01", "https://www.sec.gov/Archives/edgar/data/829224/000082922423000042/sbux-722023xexhibit991.htm"),
    ("FY2023 Q4", "2023-10-01", "2023-11-02", "https://www.sec.gov/Archives/edgar/data/829224/000082922423000051/sbux-1012023xexhibit991.htm"),
    ("FY2024 Q1", "2023-12-31", "2024-01-30", "https://www.sec.gov/Archives/edgar/data/829224/000082922424000011/sbux-12312023xexhibit991.htm"),
    ("FY2024 Q2", "2024-03-31", "2024-04-30", "https://www.sec.gov/Archives/edgar/data/829224/000082922424000023/sbux-3312024xexhibit991.htm"),
    ("FY2024 Q3", "2024-06-30", "2024-07-30", "https://www.sec.gov/Archives/edgar/data/829224/000082922424000041/sbux-6302024xexhibit991.htm"),
    ("FY2024 Q4", "2024-09-29", "2024-10-30", "https://www.sec.gov/Archives/edgar/data/829224/000082922424000051/sbux-9292024xexhibit991.htm"),
    ("FY2025 Q1", "2024-12-29", "2025-01-28", "https://www.sec.gov/Archives/edgar/data/829224/000082922425000013/sbux-12292024xexhibit991.htm"),
    ("FY2025 Q2", "2025-03-30", "2025-04-29", "https://www.sec.gov/Archives/edgar/data/829224/000082922425000033/sbux-03302025xexhibit991.htm"),
    ("FY2025 Q3", "2025-06-29", "2025-07-29", "https://www.sec.gov/Archives/edgar/data/829224/000082922425000057/sbux-06292025xexhibit991.htm"),
    ("FY2025 Q4", "2025-09-28", "2025-10-29", "https://www.sec.gov/Archives/edgar/data/829224/000082922425000074/sbux-09282025xexhibit991.htm"),
    ("FY2026 Q1", "2025-12-28", "2026-01-28", "https://www.sec.gov/Archives/edgar/data/829224/000082922426000010/sbux-12282025xearningsrele.htm"),
    ("FY2026 Q2", "2026-03-29", "2026-04-28", "https://www.sec.gov/Archives/edgar/data/829224/000082922426000078/sbux-03292026xearningsrele.htm"),
    ("FY2026 Q3", "2026-06-28", "2026-07-29", "https://www.sec.gov/Archives/edgar/data/829224/000082922426000129/sbux-06282026xearningsrele.htm"),
    # ("FY2026 Q4", "2026-09-27", "2026-10-29", "<paste the exhibit 99.1 URL from the new 8-K here>"),
]

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "data", "raw")
OUT = os.path.join(HERE, "data", "starbucks_quarterly_comps.csv")
UA = {"User-Agent": "Lorenzo Rosa research lorenzo@example.com"}  # SEC asks for a name and email in the User-Agent


class Text(HTMLParser):
    def __init__(self):
        super().__init__(); self.out = []
    def handle_starttag(self, tag, attrs):
        if tag in ("tr", "p", "div", "br"): self.out.append("\n")
        if tag in ("td", "th"): self.out.append(" | ")
    def handle_data(self, d): self.out.append(d)


def to_text(path):
    p = Text(); p.feed(open(path, encoding="utf-8", errors="replace").read())
    t = "".join(p.out).replace("\xa0", " ")
    t = re.sub(r"[ \t]+", " ", t); t = re.sub(r"(\s*\|\s*)+", " | ", t)
    return re.sub(r"\n\s*\n+", "\n", t)


def pct(s):  # "(2)%" -> -2.0, "7.9%" -> 7.9
    s = s.strip().rstrip("%").strip()
    neg = s.startswith("(")
    v = float(s.strip("()"))
    return -v if neg else v


def table(text, title):
    """Current-quarter comps, transactions and ticket from a release table (first value column)."""
    m = re.search(re.escape(title) + r".{0,250}?Change in Comparable Store Sales \(1\) \| ([^|]+)\|.*?"
                  r"Change in Transactions \| ([^|]+)\|.*?Change in Ticket \| ([^|]+)\|", text, re.S)
    if not m: raise ValueError(f"table not found: {title}")
    return [pct(x) for x in m.groups()]


def global_bullet(text):
    """Global comps from the first highlight bullet (the quarter; Q4 releases repeat it for the full year further down)."""
    line = next(l for l in text.splitlines() if l.startswith("•Global comparable store sales"))
    def grab(pattern):
        m = re.search(pattern, line)
        if not m: return None
        v = float(m.group(1)); return -v if m.group(2) in ("decline", "declined") else v
    comp_m = re.search(r"comparable store sales (increased|declined) ([\d.]+)%", line)
    comp = 0.0 if comp_m is None else float(comp_m.group(2)) * (-1 if comp_m.group(1) == "declined" else 1)
    return [comp,
            grab(r"([\d.]+)% (increase|decline) in comparable transactions"),
            grab(r"([\d.]+)% (increase|decline) in average ticket")], line.strip()


def main():
    os.makedirs(RAW, exist_ok=True)
    rows = []
    for fq, q_end, rel_date, url in RELEASES:
        path = os.path.join(RAW, url.rsplit("/", 1)[1])
        if not os.path.exists(path):
            req = urllib.request.Request(url, headers=UA)
            open(path, "wb").write(urllib.request.urlopen(req, timeout=60).read()); time.sleep(0.5)
        t = to_text(path)
        us = table(t, "U.S. Supplemental Data")
        na = table(t, "North America Segment Results")
        gl, _ = global_bullet(t)
        fy, q = fq.split()
        rows.append([fq, int(fy[2:]), int(q[1:]), q_end, rel_date, *us, *na,
                     *["" if v is None else v for v in gl], url])
    cols = ["fiscal_quarter", "fiscal_year", "quarter", "quarter_end", "release_date",
            "us_comp_pct", "us_transactions_pct", "us_ticket_pct",
            "na_comp_pct", "na_transactions_pct", "na_ticket_pct",
            "global_comp_pct", "global_transactions_pct", "global_ticket_pct", "source_url"]
    with open(OUT, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(cols); w.writerows(rows)
    for r in rows: print(r[0], "US comps", r[5], "transactions", r[6], "ticket", r[7], "| global", r[11:14])
    print(len(rows), "quarters ->", OUT)


if __name__ == "__main__":
    sys.exit(main())
