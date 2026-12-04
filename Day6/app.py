import os
import logging
import requests
from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

app = App(token=os.environ["SLACK_BOT_TOKEN"])

WORLD_BANK_URL = "https://api.worldbank.org/v2/country"


def fetch_country_details(country_name: str, api_url: str = WORLD_BANK_URL) -> dict:
    """
    Fetches live country capital and region from the World Bank API (no local JSON).
    Raises ValueError or requests exceptions on failure.
    """
    cleaned_name = (country_name or "").strip()
    if not cleaned_name:
        raise ValueError("Please provide a country name (e.g., `/country india`).")

    response = requests.get(
        api_url,
        params={"format": "json", "per_page": 300},
        timeout=10,
    )
    response.raise_for_status()

    result = response.json()
    countries = result[1]

    country = next(
        (
            item for item in countries
            if item["name"].casefold() == cleaned_name.casefold()
            and item["region"]["value"] != "Aggregates"
        ),
        None,
    )

    if country is None:
        raise ValueError(f"Country '{cleaned_name}' was not found.")

    capital = country.get("capitalCity") or "Not available"
    region = country["region"]["value"]

    return {
        "name": country["name"],
        "capital": capital,
        "region": region,
    }


@app.command("/country")
def handle_country_command(ack, command, respond):
    """Handles `/country <country_name>` and posts live API details to Slack."""
    ack()
    country_name = (command.get("text") or "").strip()

    try:
        details = fetch_country_details(country_name)
        logger.info("Retrieved country info for %s", details["name"])

        respond(
            response_type="in_channel",
            text=(
                f":earth_asia: *{details['name']}*\n"
                f"• *Capital:* {details['capital']}\n"
                f"• *Region:* {details['region']}"
            ),
        )

    except ValueError as e:
        logger.warning("Validation/Lookup issue: %s", e)
        respond(f":warning: {e}")

    except requests.exceptions.Timeout:
        logger.exception("API request timed out")
        respond(":x: The country API did not respond within 10 seconds.")

    except requests.exceptions.HTTPError:
        logger.exception("API returned an HTTP error")
        respond(":x: The country API returned an HTTP error.")

    except requests.exceptions.RequestException:
        logger.exception("API connection failed")
        respond(":x: Unable to connect to the country API.")

    except (KeyError, IndexError, TypeError):
        logger.exception("Invalid API response format")
        respond(":x: Unable to read country information from the API.")

    except Exception:
        logger.exception("Unexpected error")
        respond(":x: An unexpected error occurred while retrieving country information.")


if __name__ == "__main__":
    logger.info("Starting Country API Slack app in Socket Mode...")
    handler = SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"])
    handler.start()