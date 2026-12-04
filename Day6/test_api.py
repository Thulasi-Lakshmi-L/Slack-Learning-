
import requests

country_name = "China"

url = "https://api.worldbank.org/v2/country"
params = {
    "format": "json",
    "per_page": 300
}

try:
    response = requests.get(url, params=params, timeout=10)

    print("HTTP Status:", response.status_code)
    response.raise_for_status()

    result = response.json()
    countries = result[1]

    country = next(
        (
            item for item in countries
            if item["name"].casefold() == country_name.casefold()
            and item["region"]["value"] != "Aggregates"
        ),
        None
    )

    if country is None:
        print("Country not found:", country_name)
    else:
        print("API Connection Successful!")
        print("Country:", country["name"])
        print("Capital:", country["capitalCity"])
        print("Region:", country["region"]["value"])

except requests.exceptions.RequestException as e:
    print("API request failed:", e)

except (KeyError, IndexError, TypeError) as e:
    print("Unexpected API response:", e)
