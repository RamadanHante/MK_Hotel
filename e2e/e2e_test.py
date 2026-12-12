"""End-to-end browser test. Needs the app running with the built frontend, on a TEST database
(it creates, approves and deletes real orders). See README, "Tests".

    BASE_URL=http://localhost:8000 python e2e/e2e_test.py
"""
import os
import re
import sys
import time

from playwright.sync_api import expect, sync_playwright

BASE = os.environ.get("BASE_URL", "http://localhost:8000")
SHOTS = os.environ.get("SHOTS_DIR", "")
PASSWORDS = {"MKHotelA": "MKHotel2250", "MKHotelB": "12345678u1",
             "MKHotelC": "12345678u2", "MKHotelD": "12345678u3"}
passed, errors = [], []
expect.set_options(timeout=20000)


def ok(name):
    passed.append(name)
    print("PASS", name, flush=True)


def login(browser, username, **context_args):
    context = browser.new_context(base_url=BASE, **context_args)
    page = context.new_page()
    page.on("pageerror", lambda e: errors.append(f"{username}: {e}"))
    page.goto("/")
    page.get_by_label("Username").fill(username)
    page.get_by_label("Password").fill(PASSWORDS[username])
    page.get_by_role("button", name="Log in").click()
    expect(page.get_by_text("Online · live")).to_be_visible()
    return context, page


def shot(page, name, full=False):
    if SHOTS:
        page.screenshot(path=f"{SHOTS}/{name}.png", full_page=full)


def add_food(page, combo, foods):
    page.get_by_role("region", name=f"Combination {combo}").get_by_role("button", name="Add Food").click()
    dialog = page.get_by_role("dialog")
    for name, quantity in foods:
        tile = dialog.locator("button.food-tile").filter(has=page.get_by_text(name, exact=True))
        for _ in range(quantity):
            tile.click()
    dialog.get_by_role("button", name="Done").click()


def review_and_create(page):
    page.get_by_role("button", name="Review Order").click()
    page.get_by_role("dialog").get_by_role("button", name="Create Order").click()
    expect(page.get_by_role("dialog")).to_have_count(0)


def numbers(page):
    return [int(t.split()[1]) for t in page.locator("article.order:not(.unconfirmed) .order-label").all_inner_texts()]


def newest(page, after):
    deadline = time.time() + 20
    while time.time() < deadline:
        found = [n for n in numbers(page) if n > after]
        if found:
            return max(found), len(found)
        page.wait_for_timeout(200)
    raise AssertionError("new order did not appear")


with sync_playwright() as p:
    browser = p.chromium.launch()

    bad = browser.new_page(base_url=BASE)
    bad.goto("/")
    bad.get_by_label("Username").fill("MKHotelB")
    bad.get_by_label("Password").fill("wrong")
    bad.get_by_role("button", name="Log in").click()
    expect(bad.get_by_role("alert")).to_have_text("Incorrect username or password.")
    shot(bad, "login-desktop")
    bad.close()
    ok("wrong password is refused with a clear message")

    ctx_b, b = login(browser, "MKHotelB", viewport={"width": 1366, "height": 850})
    ctx_c, c = login(browser, "MKHotelC", viewport={"width": 1366, "height": 850})
    ctx_d, d = login(browser, "MKHotelD", viewport={"width": 820, "height": 1180})
    ctx_a, a = login(browser, "MKHotelA", viewport={"width": 1366, "height": 850})
    ok("all four accounts log in")
    expect(b.get_by_role("link", name="Reports")).to_have_count(0)
    expect(a.get_by_role("link", name="Reports")).to_be_visible()
    b.goto("/admin/reports")
    expect(b).to_have_url(f"{BASE}/")
    ok("admin pages are hidden from and closed to staff")

    c.wait_for_timeout(1000)
    before = max(numbers(c), default=0)
    add_food(b, 1, [("Pasta b Ataklt", 2), ("Pasta b Sugo", 1)])
    b.get_by_role("button", name="Add Another Combination").click()
    add_food(b, 2, [("Fool", 3), ("Aynet", 1)])
    b.get_by_role("button", name="Add Another Combination").click()
    add_food(b, 3, [("Aynet", 2), ("Fool", 1)])
    expect(b.get_by_test_id("draft-total")).to_have_text("1,190 ETB")
    b.get_by_role("button", name="Add Another Combination").click()
    b.get_by_role("button", name="Review Order").click()
    expect(b.get_by_role("alert")).to_contain_text("empty")
    b.get_by_role("region", name="Combination 4").get_by_role("button", name="Remove Combination").click()
    qty = b.get_by_role("region", name="Combination 3").get_by_label("Quantity of Fool")
    qty.fill("-2")
    b.get_by_role("button", name="Review Order").click()
    expect(b.get_by_role("alert")).to_contain_text("whole number")
    qty.fill("1")
    ok("combination builder totals and validation")

    b.reload()
    expect(b.get_by_test_id("draft-total")).to_have_text("1,190 ETB")
    ok("unsent draft survives a page refresh")
    b.get_by_role("button", name="Review Order").click()
    shot(b, "review-desktop")
    b.get_by_role("button", name="Back").click()
    review_and_create(b)
    number, count = newest(c, before)
    assert count == 1
    card = lambda page: page.get_by_test_id(f"order-{number}")
    for page in (b, c, d, a):
        expect(card(page)).to_contain_text("1,190 ETB")
    expect(card(c)).to_contain_text("● 2 Pasta b Ataklt + 1 Pasta b Sugo")
    expect(card(c)).to_contain_text("Created by: MKHotelB")
    ok(f"one order AJAJA {number} with 3 combinations appears live for all users")

    first = card(c).locator(".timer").inner_text()
    c.wait_for_timeout(2500)
    later = card(c).locator(".timer").inner_text()
    c.reload()
    after_reload = card(c).locator(".timer").inner_text()
    assert first < later <= after_reload, (first, later, after_reload)
    ok("timer runs and is not reset by refresh")

    expect(card(d).get_by_role("button", name="Edit")).to_be_disabled()
    expect(card(d).get_by_role("button", name="Delete")).to_be_disabled()
    expect(card(d)).to_contain_text("Only MKHotelB or the administrator")
    ok("another staff member cannot edit or delete, with explanation")

    card(c).get_by_role("button", name="Approve").click()
    expect(card(b)).to_contain_text("Approved by: MKHotelC")
    ok("approval reaches other users live")
    shot(a, "orders-desktop")

    card(b).get_by_role("button", name="Edit").click()
    b.get_by_role("region", name="Combination 1").get_by_label("Quantity of Pasta b Ataklt").fill("3")
    b.get_by_role("button", name="Review Order").click()
    b.get_by_role("button", name="Save Changes").click()
    for page in (c, d, a):
        expect(card(page)).to_contain_text("1,310 ETB")
        expect(card(page)).to_contain_text("Pending")
    ok("edit keeps the number, reaches other users and resets approval")

    card(a).get_by_role("button", name="Delete").click()
    a.get_by_role("dialog").get_by_label("Reason").fill("test")
    a.get_by_role("dialog").get_by_role("button", name="Delete order").click()
    for page in (a, b, c, d):
        expect(card(page)).to_have_count(0)
    ok("admin delete removes the order for everyone")

    # ---- offline, including a refresh while offline ----
    b.evaluate("() => navigator.serviceWorker.ready.then(() => true)")
    before = max(numbers(c), default=number)
    before = max(before, number)
    ctx_b.set_offline(True)
    expect(b.get_by_role("alert").filter(has_text="You are offline")).to_be_visible()
    add_food(b, 1, [("Buna", 2)])
    review_and_create(b)
    expect(b.get_by_test_id("pending-op")).to_contain_text("Pending submission")
    b.reload()
    expect(b.get_by_test_id("pending-op")).to_contain_text("2 Buna")
    shot(b, "offline-desktop")
    ok("offline order is shown as pending, not created, and survives refresh")
    ctx_b.set_offline(False)
    expect(b.get_by_test_id("pending-op")).to_have_count(0, timeout=40000)
    offline_number, count = newest(c, before)
    c.wait_for_timeout(3000)
    assert len([n for n in numbers(c) if n > before]) == 1
    ok(f"reconnecting submits it exactly once (AJAJA {offline_number})")

    # ---- server saves the order but the reply is lost ----
    ctx_x, x = login(browser, "MKHotelB", service_workers="block")
    before = max(numbers(c))
    lost = {"done": False}

    def lose_first_reply(route):
        if route.request.method == "POST" and not lost["done"]:
            lost["done"] = True
            route.fetch()
            route.abort()
        else:
            route.continue_()

    x.route(re.compile(r".*/api/orders$"), lose_first_reply)
    add_food(x, 1, [("Shaayii", 1)])
    review_and_create(x)
    expect(x.get_by_test_id("pending-op")).to_have_count(0, timeout=40000)
    c.wait_for_timeout(2000)
    assert lost["done"] and len([n for n in numbers(c) if n > before]) == 1, numbers(c)
    ok("a lost reply followed by a retry does not create a duplicate")

    # ---- admin ----
    a.goto("/admin")
    expect(a.get_by_role("heading", name="Administrator dashboard")).to_be_visible()
    shot(a, "admin-dashboard", full=True)
    a.goto("/admin/foods")
    a.get_by_role("button", name="Add food").click()
    food_name = f"Test Tea {int(time.time())}"
    a.get_by_role("dialog").get_by_label("Name").fill(food_name)
    a.get_by_role("dialog").get_by_label("Price").fill("25")
    a.get_by_role("dialog").get_by_role("button", name="Save food").click()
    expect(a.get_by_role("row").filter(has_text=food_name)).to_be_visible()
    c.goto("/menu")
    expect(c.get_by_text(food_name)).to_be_visible()
    a.get_by_role("row").filter(has_text=food_name).get_by_role("button", name="Deactivate").click()
    a.get_by_role("dialog").get_by_role("button", name="Deactivate").click()
    expect(c.get_by_text(food_name)).to_have_count(0)
    ok("menu changes reach staff live")
    for path, heading in (("/admin/reports", "Sales reports"), ("/admin/activity", "Activity and audit history"),
                          ("/admin/users", "Accounts"), ("/history", "All orders")):
        a.goto(path)
        expect(a.get_by_role("heading", name=heading)).to_be_visible()
        a.wait_for_timeout(800)
        shot(a, "admin-" + path.split("/")[-1])
    ok("reports, activity, accounts and history pages load")

    # ---- phone and tablet layouts ----
    for label, args in (("phone", p.devices["iPhone 13"]), ("small-phone", {"viewport": {"width": 320, "height": 640}}),
                        ("tablet", {"viewport": {"width": 768, "height": 1024}})):
        args = {k: v for k, v in args.items() if k != "default_browser_type"}
        ctx, page = login(browser, "MKHotelA", **args)
        for path in ("/", "/menu", "/history", "/admin", "/admin/foods", "/admin/reports",
                     "/admin/activity", "/admin/users", "/account"):
            page.goto(path)
            page.wait_for_timeout(600)
            overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            assert overflow <= 0, f"{label} {path} scrolls sideways by {overflow}px"
            if path in ("/", "/admin/foods"):
                shot(page, f"{label}{path.replace('/', '-') or '-home'}")
        page.goto("/")
        if label != "tablet":
            page.get_by_role("tab", name="New order").click()
            add_food(page, 1, [("Fool", 1)])
            shot(page, f"{label}-new-order")
        ctx.close()
    ok("no sideways scrolling on phone, small phone or tablet")

    b.get_by_role("button", name="Logout").click()
    expect(b.get_by_role("button", name="Log in")).to_be_visible()
    b.reload()
    expect(b.get_by_role("button", name="Log in")).to_be_visible()
    ok("logout ends the session")
    browser.close()

if errors:
    print("Page errors:", errors)
    sys.exit(1)
print(f"\n{len(passed)} end-to-end checks passed, no page errors.")
