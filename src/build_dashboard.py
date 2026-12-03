"""Render an offline churn report from the tested, aggregated mart exports."""

import csv
from decimal import Decimal
from html import escape
from pathlib import Path
from string import Template


DIMENSIONS = {
    "contract": "Contract",
    "tenure_bucket": "Tenure",
    "payment_method": "Payment method",
    "internet_service": "Internet service",
}


def money(value):
    return f"${Decimal(value):,.2f}"


def count(value):
    return f"{int(value):,}"


def pct(value):
    return f"{Decimal(value):.2f}%"


def track(percentage):
    return f'<div class="track" aria-hidden="true"><span style="width:{percentage:.2f}%"></span></div>'


def stat(label, value, detail, accent=False):
    return (
        f'<div class="stat"><span class="label">{label}</span>'
        f'<strong class="figure{" accent" if accent else ""}">{value}</strong>'
        f'<small>{detail}</small></div>'
    )


def table(headers, rows):
    headings = "".join(f'<th scope="col">{label}</th>' for label in headers)
    body = "".join(f"<tr>{cells}</tr>" for cells in rows)
    return f"<table><thead><tr>{headings}</tr></thead><tbody>{body}</tbody></table>"


def driver_panel(dimension, rows):
    body = []
    for row in rows:
        label = row[dimension]
        if dimension == "internet_service" and label == "No":
            label = "No internet service"
        rate = Decimal(row["churn_rate_pct"])
        body.append(
            f'<td class="group">{escape(label)}</td>'
            f'<td>{count(row["churned_customers"])} / {count(row["customers"])}</td>'
            f'<td class="rate">{pct(rate)}{track(rate)}</td>'
            f'<td>{money(row["monthly_revenue_lost"])}</td>'
        )
    title = DIMENSIONS[dimension]
    content = table(("Segment", "Lost / total", "Churn", "Monthly loss"), body)
    return (
        f'<article class="panel"><h2>{title}</h2>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="{title} breakdown">'
        f'{content}</div></article>'
    )


def read_mart(directory, name):
    with (directory / f"{name}.csv").open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def recommendation(ranked_groups, overall_rate, exposure):
    candidates = [row for row in ranked_groups if Decimal(row["churn_rate_pct"]) > overall_rate]
    if candidates:
        target = candidates[0]
        name = escape(target["risk_driver"])
        charges = Decimal(target["total_monthly_charges"])
        lede = f"Start with month-to-month customers in the <strong>{name}</strong> group."
        finding = (
            f"Among outreach groups with above-average churn, this group has the largest retained "
            f"monthly billings. Its {count(target['customer_count'])} active customers pay "
            f"{money(charges)} per month, or {pct(100 * charges / exposure)} of the outreach pool."
        )
        evidence = (
            f"Of {count(target['customers'])} customers with this profile, "
            f"{count(target['churned_customers'])} left. Their observed churn rate was "
            f"<strong>{pct(target['churn_rate_pct'])}</strong> versus {pct(overall_rate)} overall. "
            f"Those departures accounted for {money(target['monthly_revenue_lost'])} in monthly charges."
        )
        action = (
            "Pilot a voluntary one-year contract offer. Randomly assign eligible customers to the "
            "offer or standard outreach. After 90 days, compare churn and monthly billings per "
            "assigned customer. Expand the offer only if the extra revenue covers incentive costs."
        )
    else:
        lede = "Review the outreach criteria before launching an offer."
        finding = "No retained outreach group has observed churn above the portfolio rate in this snapshot."
        evidence = f"The portfolio churn rate is {pct(overall_rate)}. The at-risk table shows each eligible group."
        action = "Review other segments on the Drivers page and check their rates in the next snapshot."
    decision = "".join(
        f"<article><h2>{label}</h2><p>{content}</p></article>"
        for label, content in (("Finding", finding), ("Evidence", evidence), ("Action", action))
    )
    return lede, decision


def build_dashboard(exports_dir: Path, output_path: Path):
    kpi, = read_mart(exports_dir, "fct_churn_kpis")
    segments = {}
    for dimension in DIMENSIONS:
        rows = read_mart(exports_dir, f"mart_churn_by_{dimension}")
        if dimension == "tenure_bucket":
            rows.sort(key=lambda row: int(row["tenure_bucket_order"]))
        else:
            rows.sort(key=lambda row: (-Decimal(row["churn_rate_pct"]), row[dimension]))
        segments[dimension] = rows

    lost = Decimal(kpi["monthly_revenue_lost"])
    population = count(kpi["total_customers"])
    revenue = read_mart(exports_dir, "mart_revenue_lost_vs_retained")
    churned = next((row for row in revenue if row["churn_status"] == "Churned"), {})
    mix = []
    for title, share_column in (
        ("Customers", "customer_share_pct"),
        ("Monthly charges", "monthly_revenue_share_pct"),
    ):
        share = Decimal(churned.get(share_column, "0"))
        mix.append(
            f'<div class="mix"><div class="mix-head"><strong>{title}</strong>'
            f'<span>{pct(share)} churned</span></div>{track(share)}</div>'
        )

    contracts = sorted(
        segments["contract"], key=lambda row: (-Decimal(row["monthly_revenue_lost"]), row["contract"])
    )
    bars = []
    for row in contracts:
        amount = Decimal(row["monthly_revenue_lost"])
        # The whole bar is the entire portfolio's observed monthly loss.
        share = 100 * amount / lost if lost else Decimal(0)
        bars.append(
            f'<div class="bar-line"><span>{escape(row["contract"])}</span>'
            f'<strong>{money(amount)}</strong></div>{track(share)}'
        )
    overview_lede = (
        f'{escape(contracts[0]["contract"])} contracts accounted for '
        f'{pct(100 * Decimal(contracts[0]["monthly_revenue_lost"]) / lost)} of the monthly revenue lost.'
        if lost else "All customers in this snapshot were retained."
    )
    overview_stats = (
        stat("Customer churn rate", pct(kpi["churn_rate_pct"]), f"Across {population} customers", True)
        + stat("Customers lost", count(kpi["churned_customers"]), f'{count(kpi["retained_customers"])} retained')
        + stat("Monthly revenue lost", money(lost), f'Of {money(kpi["total_monthly_revenue"])} in monthly charges')
    )
    highest_dimension, highest = max(
        ((dim, row) for dim, rows in segments.items() for row in rows),
        key=lambda pair: Decimal(pair[1]["churn_rate_pct"]),
    )
    drivers_lede = (
        f'The highest observed churn rate is <strong>{pct(highest["churn_rate_pct"])}</strong> in the '
        f'<strong>{escape(highest[highest_dimension])}</strong> {DIMENSIONS[highest_dimension].lower()} segment.'
    )

    risk = sorted(
        read_mart(exports_dir, "mart_at_risk_customers"),
        key=lambda row: (-Decimal(row["total_monthly_charges"]), row["risk_driver"]),
    )
    pool_count = sum(int(row["customer_count"]) for row in risk)
    exposure = sum(Decimal(row["total_monthly_charges"]) for row in risk)
    retained_revenue = Decimal(kpi["total_monthly_revenue"]) - lost
    exposure_share = pct(100 * exposure / retained_revenue) if retained_revenue else "N/A"
    risk_stats = (
        stat("Retained monthly exposure", money(exposure), "Across the selected outreach pool", True)
        + stat("Customers in the pool", count(pool_count), f'Of {count(kpi["retained_customers"])} retained customers')
        + stat("Share of retained revenue", exposure_share, "Based on current monthly charges")
    )
    risk_rows = [
        f'<td class="group">{escape(row["risk_driver"])}</td><td>{count(row["customer_count"])}</td>'
        f'<td><strong>{money(row["total_monthly_charges"])}</strong></td>'
        f'<td>{count(row["churned_customers"])} / {count(row["customers"])}</td>'
        f'<td>{pct(row["churn_rate_pct"])}</td><td>{money(row["monthly_revenue_lost"])}</td>'
        for row in risk
    ]
    risk_table = table(
        ("Group", "Retained customers", "Monthly exposure", "Lost / total", "Observed churn", "Monthly loss"),
        risk_rows,
    ) if risk else '<p class="note">No retained customers meet the outreach criteria in this snapshot.</p>'
    rec_lede, decision = recommendation(risk, Decimal(kpi["churn_rate_pct"]), exposure)

    template = Template(Path(__file__).with_name("dashboard_template.html").read_text(encoding="utf-8"))
    report = template.substitute(
        overview_lede=overview_lede,
        overview_stats=overview_stats,
        contracts="".join(bars),
        mix="".join(mix),
        population=population,
        drivers_lede=drivers_lede,
        drivers="".join(driver_panel(dim, rows) for dim, rows in segments.items()),
        risk_stats=risk_stats,
        risk_table=risk_table,
        rec_lede=rec_lede,
        decision=decision,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report, encoding="utf-8")


if __name__ == "__main__":
    destination = Path("dashboard/index.html")
    build_dashboard(Path("exports"), destination)
    print(f"Built {destination}")
