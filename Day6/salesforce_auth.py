
import os
import requests
from dotenv import load_dotenv

# Load credentials from .env
load_dotenv()

SF_DOMAIN = os.getenv("SF_DOMAIN")
SF_CLIENT_ID = os.getenv("SF_CLIENT_ID")
SF_CLIENT_SECRET = os.getenv("SF_CLIENT_SECRET")


def get_salesforce_token():

    # Check credentials
    if not all([SF_DOMAIN, SF_CLIENT_ID, SF_CLIENT_SECRET]):
        print("Missing Salesforce credentials in .env")
        return None

    # Salesforce OAuth token endpoint
    token_url = (
        SF_DOMAIN.rstrip("/")
        + "/services/oauth2/token"
    )

    # OAuth request parameters
    payload = {
        "grant_type": "client_credentials",
        "client_id": SF_CLIENT_ID,
        "client_secret": SF_CLIENT_SECRET
    }

    try:
        response = requests.post(
            token_url,
            data=payload,
            timeout=15
        )

        response.raise_for_status()

        result = response.json()

        access_token = result["access_token"]
        instance_url = result["instance_url"]

        print("Salesforce Authentication Successful!")
        print("Instance URL:", instance_url)
        print("Token Type:", result["token_type"])
        print("Access token received successfully.")

        return {
            "access_token": access_token,
            "instance_url": instance_url
        }

    except requests.exceptions.HTTPError:
        print("Salesforce authentication failed.")
        print("HTTP Status:", response.status_code)
        print("Response:", response.text[:1000])

    except requests.exceptions.RequestException as error:
        print("Connection error:", error)

    except (KeyError, ValueError):
        print("Unexpected Salesforce response.")

    return None


if __name__ == "__main__":
    get_salesforce_token()
