
import logging

from app import country_api_step

logger = logging.getLogger("country_test")


# Simulate Slack's complete() callback
def complete(outputs):
    print("\nSUCCESS!")
    print("Capital:", outputs["capital"])
    print("Region:", outputs["region"])


# Simulate Slack's fail() callback
def fail(error):
    print("\nFAILED!")
    print("Error:", error)


# Test 1: Valid country
print("TEST 1: Valid country - India")

country_api_step(
    inputs={"country_name": "India"},
    complete=complete,
    fail=fail,
    logger=logger
)


# Test 2: Invalid country
print("\nTEST 2: Invalid country")

country_api_step(
    inputs={"country_name": "InvalidCountry123"},
    complete=complete,
    fail=fail,
    logger=logger
)
