import os
import requests
from urllib.parse import quote


class SalesforceConfigError(RuntimeError):
    pass


def _sf_settings():
    token = os.getenv("SF_ACCESS_TOKEN")
    instance = os.getenv("SF_INSTANCE_URL", "").rstrip("/")
    version = os.getenv("SF_API_VERSION", "v66.0")
    if not token or not instance:
        raise SalesforceConfigError(
            "Salesforce is not configured. Set SF_ACCESS_TOKEN and SF_INSTANCE_URL in .env."
        )
    return token, instance, version


def find_accounts(account_name: str, limit: int = 5):
    """Search Accounts by name. Returns a list of Salesforce Account records."""
    token, instance, version = _sf_settings()

    # Escape SOQL string delimiters and LIKE wildcard characters.
    safe_name = account_name.replace("\\", "\\\\").replace("'", "\\'")
    safe_name = safe_name.replace("%", "\\%").replace("_", "\\_")
    soql = (
        "SELECT Id, Name, Industry, Type, Phone, Website, BillingCity, "
        "Owner.Name, LastActivityDate, "
        "(SELECT Id, Name, StageName, Amount, CloseDate "
        " FROM Opportunities ORDER BY LastModifiedDate DESC LIMIT 5) "
        f"FROM Account WHERE Name LIKE '%{safe_name}%' ORDER BY Name LIMIT {int(limit)}"
    )

    url = f"{instance}/services/data/{version}/query"
    response = requests.get(
        url,
        headers={"Authorization": f"Bearer {token}"},
        params={"q": soql},
        timeout=(3.05, 15),
    )
    response.raise_for_status()
    return response.json().get("records", [])


def account_record_url(account_id: str) -> str:
    _, instance, _ = _sf_settings()
    return f"{instance}/{quote(account_id)}"
