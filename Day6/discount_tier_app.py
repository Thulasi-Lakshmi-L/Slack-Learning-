import logging
import os
from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("day6_lab_6_2")

app = App(token=os.environ.get("SLACK_BOT_TOKEN"))


def evaluate_discount_tier(inputs: dict, complete, fail) -> dict | None:
    """
    Lab 6.2 custom step logic:
    Inputs: amount (float), discount (float)
    Outputs: tier (str), approver (str)
    """
    try:
        amount = float(inputs.get("amount", 0))
        discount = float(inputs.get("discount", 0))
    except (TypeError, ValueError):
        fail(error="Amount and discount must be valid numbers.")
        return None

    if amount <= 0:
        fail(error="Deal amount must be greater than 0.")
        return None

    if discount < 0 or discount > 40:
        fail(error="Discount percentage must be between 0% and 40%.")
        return None

    # Tier & approver routing rules
    if discount <= 15 and amount < 10000:
        tier = "Tier 1 — Auto-Approved"
        approver = "System (Auto-Approved)"
    elif discount <= 25 and amount < 50000:
        tier = "Tier 2 — Sales Manager"
        approver = "Sales Manager"
    else:
        tier = "Tier 3 — VP of Sales"
        approver = "VP of Sales"

    outputs = {
        "tier": tier,
        "approver": approver,
    }
    complete(outputs=outputs)
    return outputs


@app.command("/discount")
def handle_discount_tier_command(ack, command, respond, client):
    """
    Usage: /discount <amount> <discount_percent>
    Example: /discount 25000 20
    """
    ack()
    user_id = command["user_id"]
    parts = (command.get("text") or "").strip().split()

    if len(parts) != 2:
        respond("Usage: `/discount <amount> <discount_percent>` (e.g., `/discount 25000 20`)")
        return

    step_result = {}

    def complete_step(outputs: dict):
        step_result["status"] = "complete"
        step_result["outputs"] = outputs

    def fail_step(error: str):
        step_result["status"] = "failed"
        step_result["error"] = error

    # Step 1: Execute custom step logic
    evaluate_discount_tier(
        inputs={"amount": parts[0], "discount": parts[1]},
        complete=complete_step,
        fail=fail_step,
    )

    if step_result.get("status") == "failed":
        logger.warning(f"Discount tier step failed: {step_result['error']}")
        respond(f":x: *Step Failed:* {step_result['error']}")
        return

    # Step 2 ("Done when: Outputs used by the next step"):
    # Pass tier and approver outputs into the follow-up Slack notification
    tier = step_result["outputs"]["tier"]
    approver = step_result["outputs"]["approver"]
    amount = float(parts[0])
    discount = float(parts[1])

    logger.info(f"Discount tier outputs -> tier='{tier}', approver='{approver}'")

    client.chat_postMessage(
        channel=user_id,
        text=(
            f":white_check_mark: *Discount Tier Evaluated (Lab 6.2)*\n"
            f"• *Inputs:* Deal Amount `${amount:,.2f}` | Discount `{discount}%`\n"
            f"• *Output — Tier:* `{tier}`\n"
            f"• *Output — Assigned Approver:* `{approver}`\n"
            f"• *Next Step Action:* Routed to *{approver}* for sign-off."
        ),
    )


if __name__ == "__main__":
    logger.info("Starting Day 6 Lab 6.2 (Discount Tier) app in Socket Mode...")
    SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"]).start()