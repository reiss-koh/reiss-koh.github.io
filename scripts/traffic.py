"""Write yesterday's public page-view totals for Hugo during the Pages build."""
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen

QUERY = """
query Traffic($account: String!, $filter: AccountRumPageloadEventsAdaptiveGroupsFilter_InputObject!) {
  viewer {
    accounts(filter: { accountTag: $account }) {
      rumPageloadEventsAdaptiveGroups(limit: 300, filter: $filter, orderBy: [count_DESC]) {
        count
        dimensions { countryName }
      }
    }
  }
}
"""


def main():
    account = os.environ.get("CLOUDFLARE_ACCOUNT_ID")
    token = os.environ.get("CLOUDFLARE_ANALYTICS_TOKEN")
    if not account or not token:
        print("Traffic report unavailable: Cloudflare repository secrets are missing.")
        return

    end = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    start = end - timedelta(days=1)
    filters = {
        "requestHost": "reiss-koh.github.io",
        "datetime_geq": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "datetime_lt": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    payload = {"query": QUERY, "variables": {"account": account, "filter": filters}}
    request = Request(
        "https://api.cloudflare.com/client/v4/graphql",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    with urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get("errors"):
        raise RuntimeError(result["errors"][0]["message"])
    account_result, = result["data"]["viewer"]["accounts"]
    countries = [
        {"country": row["dimensions"]["countryName"] or "Unknown", "views": row["count"]}
        for row in account_result["rumPageloadEventsAdaptiveGroups"]
    ]
    report = {
        "date": start.date().isoformat(),
        "views": sum(row["views"] for row in countries),
        "countries": countries,
    }
    Path("data/traffic.json").write_text(json.dumps(report) + "\n")


if __name__ == "__main__":
    main()
