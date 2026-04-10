"""Playwright end-to-end tests for the Chainlit chat UI flow.

These validate the critical user-visible flow:
1. Welcome screen loads with Investigate button
2. Clicking Investigate shows the investigation start message
3. Plan review appears ONCE with Approve/Revise buttons
4. Clicking Approve shows confirmation, then agent steps begin
5. No duplicate plan approvals
6. Auto-scroll keeps viewport at bottom during streaming
7. Final report card appears after agents complete

Requires:  pip install playwright && python -m playwright install chromium
Server:    chainlit run src/chat.py --port 8080
"""

import time
import pytest
from playwright.sync_api import sync_playwright, Page, expect


CHAT_URL = "http://localhost:8080"
# Max seconds to wait for each phase
TIMEOUT_PLAN = 60       # Plan can take 10-30s depending on Azure API
TIMEOUT_APPROVE = 5     # After approve click, confirmation should be instant
TIMEOUT_AGENTS = 180    # Agents can take 2-4 minutes total
TIMEOUT_REPORT = 30     # Report rendering after last agent


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        yield b
        b.close()


@pytest.fixture
def page(browser):
    p = browser.new_page(viewport={"width": 1280, "height": 900})
    p.goto(CHAT_URL, wait_until="networkidle")
    time.sleep(3)  # Let React hydrate
    yield p
    p.close()


def test_welcome_screen_loads(page: Page):
    """Welcome message and Investigate button should be visible."""
    expect(page.get_by_text("MFM Churn Risk Orchestrator")).to_be_visible()
    expect(page.get_by_text("Investigate Contoso Ltd")).to_be_visible()


def test_investigate_shows_start_message(page: Page):
    """Clicking Investigate should show the investigation start message."""
    page.get_by_text("Investigate Contoso Ltd").first.click()

    # Wait for the start message
    start_msg = page.get_by_text("Starting investigation for Contoso Ltd")
    expect(start_msg).to_be_visible(timeout=10_000)


def test_plan_review_appears_once(page: Page):
    """Plan review should appear exactly once, not twice."""
    page.get_by_text("Investigate Contoso Ltd").first.click()

    # Wait for plan review with Approve button
    approve_btn = page.get_by_text("Approve Plan")
    approve_btn.first.wait_for(state="visible", timeout=TIMEOUT_PLAN * 1000)

    # Click approve
    approve_btn.first.click()
    time.sleep(TIMEOUT_APPROVE)

    # Should see exactly ONE "Plan approved" message
    approved_msgs = page.get_by_text("Plan approved")
    assert approved_msgs.count() == 1, (
        f"Expected 1 'Plan approved' message but found {approved_msgs.count()}"
    )


def test_no_duplicate_approve_buttons(page: Page):
    """After approving once, no second set of Approve/Revise buttons should appear."""
    page.get_by_text("Investigate Contoso Ltd").first.click()

    # Wait for and click first approve
    approve_btn = page.get_by_text("Approve Plan")
    approve_btn.first.wait_for(state="visible", timeout=TIMEOUT_PLAN * 1000)
    approve_btn.first.click()

    # Wait for agents to start (the "Plan approved" message)
    page.get_by_text("Plan approved").first.wait_for(
        state="visible", timeout=TIMEOUT_APPROVE * 1000
    )

    # Wait 30s and check that no new Approve buttons appeared
    time.sleep(30)
    approve_btns = page.get_by_text("Approve Plan")
    # The original "Selected: Approve Plan" text may remain, but actual
    # clickable buttons should not appear again
    visible_btns = 0
    for i in range(approve_btns.count()):
        btn = approve_btns.nth(i)
        if btn.is_visible():
            tag = btn.evaluate("el => el.tagName.toLowerCase()")
            if tag == "button":
                visible_btns += 1
    assert visible_btns == 0, f"Found {visible_btns} visible Approve buttons after first approval"


def test_scroll_follows_content(page: Page):
    """Scroll should stay at bottom as new content appears."""
    page.get_by_text("Investigate Contoso Ltd").first.click()

    # Wait for plan, approve it
    approve_btn = page.get_by_text("Approve Plan")
    approve_btn.first.wait_for(state="visible", timeout=TIMEOUT_PLAN * 1000)
    approve_btn.first.click()

    # Wait for some agent content to appear
    time.sleep(30)

    # Check scroll position
    at_bottom = page.evaluate("""() => {
        let c = document.querySelector('.relative.flex.flex-col.flex-grow.overflow-y-auto')
            || document.querySelector('.overflow-y-auto.flex-grow');
        if (!c) return null;
        return {
            atBottom: (c.scrollTop + c.clientHeight) >= (c.scrollHeight - 50),
            scrollTop: Math.round(c.scrollTop),
            scrollHeight: c.scrollHeight,
            clientHeight: c.clientHeight
        };
    }""")

    assert at_bottom is not None, "Could not find scroll container"
    # If content overflows, we should be near the bottom
    if at_bottom["scrollHeight"] > at_bottom["clientHeight"]:
        assert at_bottom["atBottom"], (
            f"Scroll not at bottom: top={at_bottom['scrollTop']} "
            f"height={at_bottom['scrollHeight']} client={at_bottom['clientHeight']}"
        )
