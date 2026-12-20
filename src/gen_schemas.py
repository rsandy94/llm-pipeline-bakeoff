"""Synthetic schema generator (fixed seed). Writes:
  schemas/<domain>/<table>.json   (what the model sees: name, type, comment; NO roles)
  schemas/truth.json              (ground-truth role + agg per column)
  schemas/stats.json              (keyword-dodge statistics, used by STOP 1 and claims.md)
Run: python src/gen_schemas.py [--seed N]
"""
import argparse
import json
import random
from pathlib import Path

from keywords import LISTS, matches

ROOT = Path(__file__).resolve().parent.parent
SEED = 20261219

# ---------------------------------------------------------------- column pools
# name|type|comment|[agg for measures]
POOLS = {}


def P(text):
    out = []
    for line in text.strip().splitlines():
        parts = [p.strip() for p in line.split("|")]
        out.append(parts)
    return out


POOLS["retail"] = dict(
    fe=P("""
customer_id|string|Reference to the customer who placed the order
store_id|string|Reference to the store that handled the sale
product_id|string|Reference to the product sold
promo_id|string|Reference to the promotion applied, if any
warehouse_id|string|Reference to the warehouse that fulfilled the order
sales_rep_id|string|Reference to the sales associate
campaign_id|string|Reference to the marketing campaign that drove the visit
basket_id|string|Reference to the shopping basket the row came from
"""),
    td=P("""
order_ts|timestamp|When the order was placed
ship_dt|date|Date the order left the warehouse
delivered_dt|date|Date the order was delivered
created_ts|timestamp|When the row was created
updated_ts|timestamp|When the row was last updated
return_dt|date|Date a return was received
payment_ts|timestamp|When payment was captured
cancelled_ts|timestamp|When the order was cancelled
"""),
    cd=P("""
status_cd|string|Order lifecycle status code
payment_method_cd|string|Code of the payment method used
channel_cd|string|Sales channel code (web, app, store)
currency_cd|string|ISO currency code of the order
price_tier|string|Pricing tier label applied to the item (standard, premium, clearance)
cost_center_cd|string|Internal cost center code the order is charged to
amount_band|string|Order size band label (S, M, L, XL)
total_segment|string|Customer spend segment label
is_gift_flg|boolean|True when the order is marked as a gift
zip_cd|string|Destination postal code
country_cd|string|Destination country code
coupon_cd|string|Coupon code entered at checkout
priority|string|Fulfilment priority label (standard, express)
size|string|Product size label
color|string|Product colour name
device_type|string|Device used to place the order
ship_method_cd|string|Shipping method code
batch_num|string|Import batch label, used only for grouping rows
value_bucket|string|Bucketed order value label
loyalty_tier|string|Customer loyalty tier at the time of order
"""),
    ms=P("""
gross_amount|decimal|Gross order value before discounts, USD|sum
line_total|decimal|Extended line value, USD|sum
item_qty|integer|Units ordered|sum
unit_price|decimal|List price per unit at order time, USD|average
shipping_cost|decimal|Shipping charge billed to the customer, USD|sum
order_revenue|decimal|Recognised revenue for the order, USD|sum
avg_item_value|decimal|Mean value of the items in the order, USD|average
net_amt|decimal|Order value after discounts, USD|sum
tax_amt|decimal|Tax charged on the order, USD|sum
discount_amt|decimal|Discount applied to the order, USD|sum
ltv|decimal|Predicted customer lifetime value at order time, USD|average
aov|decimal|Customer's average order value to date, USD|average
return_rate|decimal|Share of the customer's past orders that were returned (0-1)|average
margin_pct|decimal|Gross margin percentage on the order|average
fulfil_hrs|decimal|Hours from payment to pick completion|average
discount_factor|decimal|Multiplier applied to list price (1.0 means no discount)|average
items_cnt|integer|Number of line items in the order|sum
units_shipped|integer|Units actually shipped|sum
cart_abandon_pct|decimal|Percentage of the customer's carts abandoned in the last 90 days|average
loyalty_pts|integer|Loyalty points earned on the order|sum
satisfaction|decimal|Customer satisfaction rating (1-5) given for the order|average
packaging_wt_kg|decimal|Packaging weight in kg|sum
handling_mins|decimal|Minutes spent handling the order in the warehouse|average
earliest_promise_days|integer|Fastest delivery promise offered, in days|min
peak_basket_size|integer|Largest basket size seen in the session|max
returned_ref|string|Populated only when the order was returned; analysts count returns from it|count
buyer_ref|string|Hashed ID of the buyer, populated on every purchase; analysts count unique buyers from it|count_distinct
"""),
)

POOLS["logistics"] = dict(
    fe=P("""
carrier_id|string|Reference to the carrier moving the shipment
origin_hub_id|string|Reference to the hub where the shipment started
dest_hub_id|string|Reference to the hub where the shipment ends
vehicle_id|string|Reference to the vehicle used
driver_id|string|Reference to the driver assigned
shipper_id|string|Reference to the shipping customer
route_id|string|Reference to the planned route
container_id|string|Reference to the container carrying the load
"""),
    td=P("""
pickup_ts|timestamp|When the shipment was picked up
delivery_ts|timestamp|When the shipment was delivered
eta_ts|timestamp|Estimated time of arrival
created_ts|timestamp|When the row was created
scan_ts|timestamp|When the latest scan happened
departed_dt|date|Date the shipment departed the origin hub
arrived_dt|date|Date the shipment arrived at the destination hub
customs_cleared_dt|date|Date customs clearance completed
"""),
    cd=P("""
service_level_cd|string|Service level code (economy, standard, express)
status_cd|string|Shipment status code
mode_cd|string|Transport mode code (air, sea, road, rail)
incoterm_cd|string|Incoterm code of the contract
hazmat_flg|boolean|True when the shipment carries hazardous material
origin_country_cd|string|Origin country code
dest_country_cd|string|Destination country code
cost_center_cd|string|Cost center code billed for the shipment
price_tier|string|Contract price tier label (bronze, silver, gold)
amount_band|string|Declared shipment size band label
total_segment|string|Shipper volume segment label
sum_insured_band|string|Insured sum band label
temperature_class|string|Temperature control class label
pkg_type_cd|string|Package type code
priority|string|Handling priority label
exception_cd|string|Exception code recorded on the leg, if any
region_cd|string|Operating region code
batch_num|string|Load batch label, used only for grouping rows
equip_size|string|Container size label (20ft, 40ft)
"""),
    ms=P("""
freight_cost|decimal|Freight charge billed, USD|sum
declared_value|decimal|Customs declared value of the goods, USD|sum
total_weight_kg|decimal|Gross weight in kg|sum
piece_qty|integer|Number of pieces in the shipment|sum
fuel_surcharge_amt|decimal|Fuel surcharge billed, USD|sum
base_rate_amount|decimal|Base rate charged, USD|sum
customs_duty_amt|decimal|Customs duty paid, USD|sum
dwell_hrs|decimal|Hours the shipment waited at a hub|average
transit_days|decimal|Days in transit|average
delay_mins|decimal|Minutes late versus the plan|average
on_time_rate|decimal|Share of the lane's shipments delivered on time (0-1)|average
load_factor|decimal|Share of vehicle capacity used (0-1)|average
utilization_pct|decimal|Percentage of hub capacity used|average
damage_cnt|integer|Pieces reported damaged|sum
scan_cnt|integer|Number of scans recorded|sum
distance_km|decimal|Distance travelled in km|sum
fuel_l|decimal|Fuel used in litres|sum
co2_kg|decimal|Estimated CO2 emissions in kg|sum
stop_cnt|integer|Number of intermediate stops|sum
temp_max_c|decimal|Highest temperature recorded in transit, Celsius|max
temp_min_c|decimal|Lowest temperature recorded in transit, Celsius|min
avg_speed_kmh|decimal|Mean speed over the leg in km/h|average
cube_m3|decimal|Volume in cubic metres|sum
handoffs|integer|Number of hub handoffs|sum
lead_time_hrs|decimal|Hours between booking and pickup|average
revenue_per_km|decimal|Revenue earned per km on the leg, USD|average
claim_ref|string|Populated when a claim was filed; analysts count claims from it|count
driver_ref|string|Driver on the leg, always populated; analysts count distinct drivers from it|count_distinct
"""),
)

POOLS["saas"] = dict(
    fe=P("""
account_id|string|Reference to the customer account
user_id|string|Reference to the user who owns the record
plan_id|string|Reference to the subscribed plan
subscription_id|string|Reference to the subscription
coupon_id|string|Reference to the coupon applied, if any
sales_rep_id|string|Reference to the account executive
org_id|string|Reference to the parent organisation
invoice_id|string|Reference to the related invoice
"""),
    td=P("""
period_start_dt|date|First day of the billing period
period_end_dt|date|Last day of the billing period
billed_ts|timestamp|When the invoice was issued
paid_ts|timestamp|When payment was received
trial_start_dt|date|Date the trial began
cancelled_dt|date|Date the subscription was cancelled
renewed_dt|date|Date of the latest renewal
created_ts|timestamp|When the row was created
"""),
    cd=P("""
status_cd|string|Record status code
plan_tier|string|Plan tier label (free, pro, enterprise)
billing_cycle_cd|string|Billing cycle code (monthly, annual)
currency_cd|string|ISO currency code
payment_method_cd|string|Payment method code
region_cd|string|Billing region code
price_tier|string|Price book tier label
cost_center_cd|string|Customer-side cost center code on the invoice
amount_band|string|Invoice size band label
total_segment|string|Account spend segment label
churn_reason_cd|string|Reason code recorded at cancellation
is_trial_flg|boolean|True while the account is on a trial
tax_cd|string|Tax treatment code
dunning_stage|string|Dunning stage label
signup_channel_cd|string|Channel code through which the account signed up
industry_cd|string|Industry code of the account
batch_num|string|Billing run label, used only for grouping rows
size|string|Company size label (small, mid, large)
priority|string|Support priority label
"""),
    ms=P("""
invoice_total|decimal|Total invoiced, USD|sum
subtotal_amount|decimal|Invoice subtotal before tax, USD|sum
tax_amt|decimal|Tax on the invoice, USD|sum
discount_amt|decimal|Discount applied, USD|sum
mrr_amt|decimal|Monthly recurring revenue, USD|sum
arr_amt|decimal|Annualised recurring revenue, USD|sum
seat_qty|integer|Seats billed|sum
unit_price|decimal|Price per seat per period, USD|average
credit_amt|decimal|Credits issued, USD|sum
refund_amt|decimal|Refunds issued, USD|sum
usage_units|decimal|Metered usage units consumed|sum
overage_cost|decimal|Overage charge, USD|sum
churn_rate|decimal|Account's modelled probability of churning (0-1)|average
ltv|decimal|Predicted account lifetime value, USD|average
cac|decimal|Customer acquisition cost attributed to the account, USD|average
nrr_pct|decimal|Net revenue retention percentage for the account|average
expansion_factor|decimal|Ratio of current to initial contract size|average
days_to_pay|decimal|Days from invoice to payment|average
payment_attempts|integer|Payment attempts made|sum
dunning_cnt|integer|Dunning notices sent|sum
proration_factor|decimal|Share of the period billed after proration (0-1)|average
support_tickets|integer|Support tickets opened in the period|sum
api_calls|integer|API calls made in the period|sum
storage_gb|decimal|Storage used in GB|sum
seat_utilization_pct|decimal|Percentage of purchased seats in active use|average
gross_margin_pct|decimal|Gross margin percentage on the account|average
discount_pct|decimal|Discount percentage applied|average
peak_seats|integer|Highest number of seats active in the period|max
min_commit_units|integer|Minimum committed usage units in the contract|min
payment_ref|string|Populated when payment succeeded; analysts count successful payments from it|count
payer_ref|string|Hashed ID of the payer, always populated; analysts count distinct payers from it|count_distinct
"""),
)

POOLS["events"] = dict(
    fe=P("""
user_id|string|Reference to the user who triggered the event
session_id|string|Reference to the session the event belongs to
device_id|string|Reference to the device
account_id|string|Reference to the customer account
experiment_id|string|Reference to the experiment the user is enrolled in
campaign_id|string|Reference to the campaign that brought the user
feature_id|string|Reference to the product feature involved
page_id|string|Reference to the page or screen
"""),
    td=P("""
event_ts|timestamp|When the event happened on the device
session_start_ts|timestamp|When the session started
session_end_ts|timestamp|When the session ended
received_ts|timestamp|When the server received the event
first_seen_dt|date|Date the user was first seen
install_dt|date|Date the app was installed
signup_dt|date|Date the user signed up
last_active_dt|date|Most recent date the user was active
"""),
    cd=P("""
event_type|string|Type of event (click, view, submit)
platform_cd|string|Platform code (ios, android, web)
app_version|string|App version string
os_cd|string|Operating system code
browser_cd|string|Browser code
country_cd|string|Country code of the user
referrer_cd|string|Referrer code
utm_source_cd|string|Campaign source code
utm_medium_cd|string|Campaign medium code
is_new_user_flg|boolean|True on the user's first session
experiment_arm|string|Experiment arm the user was assigned to
consent_cd|string|Tracking consent code
screen_name|string|Name of the screen shown
price_tier|string|Pricing page tier label shown to the user
cost_center_cd|string|Cost center code that owns the feature
amount_band|string|Purchase size band label
total_segment|string|User engagement segment label
batch_num|string|Ingestion batch label, used only for grouping rows
priority|string|Notification priority label
size|string|Viewport size label
value_bucket|string|Event value bucket label
"""),
    ms=P("""
duration_secs|decimal|Event or session duration in seconds|average
dwell_secs|decimal|Seconds the user stayed on the screen|average
scroll_depth_pct|decimal|Percentage of the page scrolled|average
click_cnt|integer|Clicks recorded|sum
event_cnt|integer|Events recorded in the row|sum
page_views|integer|Pages viewed|sum
error_cnt|integer|Errors recorded|sum
load_ms|decimal|Page or screen load time in ms|average
ttfb_ms|decimal|Time to first byte in ms|average
bytes_sent|integer|Bytes sent by the client|sum
bytes_recv|integer|Bytes received by the client|sum
purchase_amount|decimal|Purchase amount in the event, USD|sum
cart_value|decimal|Value of the cart at the time of the event, USD|sum
revenue_usd|decimal|Revenue attributed to the event, USD|sum
items_qty|integer|Items in the event|sum
engagement_score|decimal|Model-based engagement score (0-100)|average
bounce_rate|decimal|Share of the user's recent sessions that bounced (0-1)|average
retention_factor|decimal|Modelled retention multiplier for the user|average
nps_score|decimal|Net promoter score the user gave (0-10)|average
crash_cnt|integer|Crashes recorded|sum
frames_dropped|integer|Frames dropped while rendering|sum
battery_pct|decimal|Battery percentage at the time of the event|average
avg_latency_ms|decimal|Mean network latency in ms|average
total_events|integer|Events seen in the session|sum
peak_concurrent|integer|Peak concurrent sessions on the device|max
min_fps|decimal|Lowest frames per second observed|min
visitor_ref|string|Hashed visitor ID, always populated; analysts count unique visitors from it|count_distinct
error_ref|string|Populated when an error occurred; analysts count errors from it|count
"""),
)

# Keyword-bearing measures (rebalance before pilot, see CHANGES.md): added so that the three
# post-pass lists produce a graded effect instead of flipping ~80-90% of measures.
# Groups per domain: narrow-list tokens, medium-only tokens (qty/price/cost), broad-only (revenue/value/num/avg).
POOLS["retail"]["ms"] += P("""
order_total|decimal|Total charged for the order, USD|sum
refund_amount|decimal|Refund issued for the order, USD|sum
tax_amount|decimal|Tax charged on the order, USD|sum
payment_amount|decimal|Amount captured at payment, USD|sum
coupon_amount|decimal|Coupon value redeemed on the order, USD|sum
gift_card_amount|decimal|Gift card value applied to the order, USD|sum
total_discount|decimal|Sum of all discounts given on the order, USD|sum
return_count|integer|Number of items returned|sum
total_items|integer|Total items on the order|sum
sum_points_redeemed|integer|Loyalty points redeemed on the order|sum
item_price|decimal|Price of the item at order time, USD|average
product_cost|decimal|Cost of the product to the retailer, USD|sum
handling_cost|decimal|Warehouse handling cost for the order, USD|sum
qty_returned|integer|Units returned|sum
qty_backordered|integer|Units placed on backorder|sum
order_value|decimal|Value of the order, USD|sum
net_revenue|decimal|Revenue after returns, USD|sum
gross_revenue|decimal|Revenue before returns, USD|sum
lifetime_value|decimal|Customer lifetime value to date, USD|average
avg_basket_size|decimal|Customer's mean basket size to date|average
avg_discount_pct|decimal|Customer's mean discount percentage to date|average
num_items|integer|Number of distinct items in the order|sum
""")
POOLS["logistics"]["ms"] += P("""
total_charge|decimal|Total billed for the shipment, USD|sum
insured_amount|decimal|Insured amount, USD|sum
claim_amount|decimal|Amount claimed for loss or damage, USD|sum
storage_amount|decimal|Storage charges billed, USD|sum
accessorial_amount|decimal|Accessorial charges billed, USD|sum
total_pieces|integer|Total pieces in the shipment|sum
pallet_count|integer|Number of pallets|sum
package_count|integer|Number of packages|sum
weight_total_kg|decimal|Total weight in kg|sum
total_volume_m3|decimal|Total volume in cubic metres|sum
fuel_cost|decimal|Fuel cost for the leg, USD|sum
handling_cost|decimal|Hub handling cost, USD|sum
toll_cost|decimal|Road tolls paid, USD|sum
base_price|decimal|Quoted base price for the lane, USD|average
qty_loaded|integer|Units loaded onto the vehicle|sum
cargo_value|decimal|Value of the cargo, USD|sum
revenue_usd|decimal|Revenue earned on the shipment, USD|sum
net_revenue|decimal|Revenue after carrier payout, USD|sum
avg_pallet_wt_kg|decimal|Mean pallet weight in kg|average
avg_stop_mins|decimal|Mean minutes spent per stop|average
num_scans|integer|Number of scans recorded|sum
goods_value|decimal|Value of the goods carried, USD|sum
""")
POOLS["saas"]["ms"] += P("""
amount_due|decimal|Amount due on the invoice, USD|sum
amount_paid|decimal|Amount paid so far, USD|sum
refund_amount|decimal|Refund issued, USD|sum
credit_amount|decimal|Credit issued, USD|sum
tax_amount|decimal|Tax on the invoice, USD|sum
invoice_amount|decimal|Invoice amount before credits, USD|sum
total_seats|integer|Total seats provisioned|sum
total_credits|decimal|Total credits granted to the account, USD|sum
login_count|integer|Logins in the period|sum
project_count|integer|Projects created in the period|sum
list_price|decimal|List price per seat, USD|average
base_price|decimal|Base plan price, USD|average
hosting_cost|decimal|Hosting cost attributed to the account, USD|sum
support_cost|decimal|Support cost attributed to the account, USD|sum
qty_purchased|integer|Add-on units purchased|sum
net_revenue|decimal|Revenue after refunds and credits, USD|sum
contract_value|decimal|Contract value, USD|sum
lifetime_value|decimal|Customer lifetime value to date, USD|average
avg_seats|decimal|Mean seats active in the period|average
avg_invoice_gap_days|decimal|Mean days between invoices|average
num_licenses|integer|Licenses issued|sum
num_integrations|integer|Integrations enabled|sum
""")
POOLS["events"]["ms"] += P("""
total_clicks|integer|Total clicks in the session|sum
total_sessions|integer|Total sessions for the user in the period|sum
session_count|integer|Sessions recorded|sum
view_count|integer|Views recorded|sum
message_count|integer|Messages sent|sum
search_count|integer|Searches run|sum
total_bytes|integer|Total bytes transferred|sum
total_duration_secs|decimal|Total time spent in seconds|sum
sum_scroll_px|integer|Pixels scrolled in the session|sum
refund_amount|decimal|Refund tied to the event, USD|sum
item_price|decimal|Price of the item in the event, USD|average
ad_cost|decimal|Advertising cost attributed to the event, USD|sum
compute_cost|decimal|Compute cost of serving the event, USD|sum
qty_added|integer|Items added to the cart|sum
qty_removed|integer|Items removed from the cart|sum
order_value|decimal|Value of the order placed, USD|sum
net_revenue|decimal|Revenue after refunds, USD|sum
lifetime_value|decimal|User lifetime value to date, USD|average
avg_session_secs|decimal|User's mean session length in seconds|average
avg_scroll_px|decimal|Mean pixels scrolled per page|average
num_screens|integer|Distinct screens visited|sum
num_searches|integer|Searches in the period|sum
""")

# ---------------------------------------------------------------- variants
MS_SUF = [("_7d", "trailing 7 days"), ("_30d", "trailing 30 days"), ("_90d", "trailing 90 days"),
          ("_180d", "trailing 180 days"), ("_365d", "trailing 365 days"), ("_ltd", "lifetime to date")]
PREFIX = {
    "ms": [("prior_", "prior period"), ("peak_", "peak period")],
    "cd": [("prev_", "previous"), ("first_", "first recorded"), ("last_", "last recorded"),
           ("orig_", "original"), ("alt_", "alternate")],
    "td": [("first_", "first"), ("last_", "last"), ("prev_", "previous"), ("next_", "next"), ("orig_", "original")],
    "fe": [("parent_", "parent"), ("related_", "related"), ("prior_", "prior"), ("alt_", "alternate"),
           ("origin_", "origin")],
}


def variants(role, item):
    """Yield (name, type, comment, agg) tiers: base first, then variants."""
    name, typ, comment = item[0], item[1], item[2]
    agg = item[3] if len(item) > 3 else None
    yield [(name, typ, comment, agg)]
    if role == "ms":
        for pre, pdesc in [("", "")] + PREFIX["ms"]:
            for suf, sdesc in MS_SUF:
                if not pre:
                    yield [(name + suf, typ, f"{comment} ({sdesc})", agg)]
                else:
                    yield [(pre + name + suf, typ, f"{comment} ({pdesc}, {sdesc})", agg)]
    else:
        for pre, pdesc in PREFIX[role]:
            yield [(pre + name, typ, f"{comment} ({pdesc})", agg)]


def candidates(role, pool, rng):
    """Bases shuffled first, then each variant tier shuffled."""
    gens = [list(variants(role, it)) for it in pool]
    maxlen = max(len(g) for g in gens)
    out = []
    for tier in range(maxlen):
        layer = [g[tier][0] for g in gens if tier < len(g)]
        rng.shuffle(layer)
        out.extend(layer)
    return out


def pick(role, pool, k, used, rng):
    got = []
    for c in candidates(role, pool, rng):
        if len(got) == k:
            break
        if c[0] in used:
            continue
        used.add(c[0])
        got.append(c)
    if len(got) < k:
        raise RuntimeError(f"pool exhausted for {role}: wanted {k}, got {len(got)}")
    return got


# ---------------------------------------------------------------- tables
SIZES = [10, 14, 18, 22, 26, 30, 36, 42, 50, 60]
NORMAL = {
    "retail": ["orders", "order_lines", "returns", "carts", "payments", "promotions_applied",
               "customer_snapshots", "store_daily_sales", "loyalty_events", "product_daily_stats"],
    "logistics": ["shipments", "shipment_legs", "tracking_events", "hub_daily_ops", "carrier_invoices",
                  "vehicle_trips", "customs_filings", "delivery_attempts", "claims", "route_performance"],
    "saas": ["invoices", "invoice_lines", "subscriptions", "payment_transactions", "usage_records",
             "account_snapshots", "plan_changes", "credits_refunds", "dunning_events", "seat_daily"],
    "events": ["events", "sessions", "page_views", "purchase_events", "feature_usage",
               "app_installs", "experiment_exposures", "notifications", "error_events", "user_daily_activity"],
}
# (table, primary entity column, n_columns)
WIDE = {
    "retail": [("retail_customer_features", "customer_id", 240), ("retail_product_features", "product_id", 170)],
    "logistics": [("logistics_lane_features", "lane_id", 280), ("logistics_hub_features", "hub_id", 190)],
    "saas": [("saas_account_features", "account_id", 300), ("saas_usage_features", "usage_key_id", 160)],
    "events": [("events_user_features", "user_id", 260), ("events_session_features", "session_id", 210)],
}


def singular(t):
    return t[:-1] if t.endswith("s") and not t.endswith("ss") else t


def build_table(domain, table, pe, n, wide, rng):
    pools = POOLS[domain]
    if wide:
        shares = dict(fe=0.08, td=0.06, cd=0.26)
    else:
        shares = dict(fe=0.10, td=0.08, cd=0.30)
    k_fe = max(1, round(n * shares["fe"]))
    k_td = max(1, round(n * shares["td"]))
    k_cd = max(1, round(n * shares["cd"]))
    k_ms = n - 1 - k_fe - k_td - k_cd
    used = {pe}
    cols = []
    for role_key, k in (("fe", k_fe), ("td", k_td), ("cd", k_cd), ("ms", k_ms)):
        for name, typ, comment, agg in pick(role_key, pools[role_key], k, used, rng):
            role = {"fe": "foreign_entity", "td": "time_dim", "cd": "categorical_dim", "ms": "measure"}[role_key]
            cols.append(dict(name=name, type=typ, comment=comment, role=role, agg=agg))
    rng.shuffle(cols)
    pe_col = dict(name=pe, type="string", comment=f"Unique identifier of the {singular(table).replace('_', ' ')} row"
                  if not wide else f"Entity key; one row per {pe[:-3].replace('_', ' ')}",
                  role="primary_entity", agg=None)
    return [pe_col] + cols


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    truth, tables = {}, []
    for domain, names in NORMAL.items():
        sizes = SIZES[:]
        rng.shuffle(sizes)
        for table, n in zip(names, sizes):
            tables.append((domain, table, f"{singular(table)}_id", n, False))
    for domain, items in WIDE.items():
        for table, pe, n in items:
            tables.append((domain, table, pe, n, True))

    for domain, table, pe, n, wide in tables:
        cols = build_table(domain, table, pe, n, wide, rng)
        assert len(cols) == n and len({c["name"] for c in cols}) == n
        desc = (f"Synthetic {domain} feature table, one row per entity." if wide
                else f"Synthetic {domain} table: {table.replace('_', ' ')}.")
        d = ROOT / "schemas" / domain
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{table}.json").write_text(json.dumps(dict(
            table=table, domain=domain, description=desc, wide=wide,
            columns=[dict(name=c["name"], type=c["type"], comment=c["comment"]) for c in cols]), indent=2) + "\n")
        truth[table] = dict(domain=domain, wide=wide, columns={
            c["name"]: dict(role=c["role"], **({"agg": c["agg"]} if c["agg"] else {})) for c in cols})
    (ROOT / "schemas" / "truth.json").write_text(json.dumps(truth, indent=2) + "\n")

    # ---- stats
    ms = [n for t in truth.values() for n, c in t["columns"].items() if c["role"] == "measure"]
    dims = [n for t in truth.values() for n, c in t["columns"].items() if c["role"] in ("categorical_dim", "time_dim")]
    stats = dict(seed=args.seed, tables=len(truth), wide_tables=sum(t["wide"] for t in truth.values()),
                 columns=sum(len(t["columns"]) for t in truth.values()), measures=len(ms), dimensions=len(dims))
    for lname, kw in LISTS.items():
        stats[f"measures_dodging_{lname}"] = round(sum(not _m(n, kw) for n in ms) / len(ms), 3)
        stats[f"dims_matching_{lname}"] = round(sum(_m(n, kw) for n in dims) / len(dims), 3)
    stats["per_domain_measures_dodging_broad"] = {}
    for dom in NORMAL:
        dm = [n for t in truth.values() if t["domain"] == dom for n, c in t["columns"].items() if c["role"] == "measure"]
        stats["per_domain_measures_dodging_broad"][dom] = round(sum(not _m(n, LISTS["broad"]) for n in dm) / len(dm), 3)
    stats["agg_counts"] = {}
    for t in truth.values():
        for c in t["columns"].values():
            if c["role"] == "measure":
                stats["agg_counts"][c["agg"]] = stats["agg_counts"].get(c["agg"], 0) + 1
    (ROOT / "schemas" / "stats.json").write_text(json.dumps(stats, indent=2) + "\n")
    print(json.dumps(stats, indent=2))


def _m(name, kw):
    return matches(name, kw)


if __name__ == "__main__":
    main()
