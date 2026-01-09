import json
import pandas as pd
import numpy as np
from datetime import datetime, timezone, timedelta
from dateutil import parser
from collections import Counter

IST = timezone(timedelta(hours=5, minutes=30))


def parse_timestamp(ts):
    if ts is None:
        return None
    if isinstance(ts, dict) and "$numberLong" in ts:
        return datetime.fromtimestamp(int(ts["$numberLong"]) / 1000, tz=timezone.utc).astimezone(IST)
    if isinstance(ts, str):
        return parser.parse(ts).astimezone(IST)
    return None


def is_express(service_type):
    if not service_type:
        return False
    return "EXPRESS" in service_type.upper() or "PRIORITY" in service_type.upper()


# -------------------- Load Data --------------------
with open("data/tracking_data.json") as f:
    raw = json.load(f)

shipments = raw[0].get("trackDetails", [])

detailed_rows = []
all_transit_hours = []
all_facilities = []
all_hours_per_facility = []
ofd_attempts = []

service_type_groups = {}

# -------------------- Process Shipments --------------------
for s in shipments:
    tracking = s.get("trackingNumber")
    service = s.get("service", {})
    service_type = service.get("type")
    carrier = s.get("carrierCode")

    weight = s.get("packageWeight", {}).get("value")
    weight_unit = s.get("packageWeight", {}).get("units")
    weight_kg = weight if weight_unit == "KG" else None

    packaging = s.get("packaging", {}).get("type")

    origin = s.get("shipperAddress", {})
    dest = s.get("destinationAddress", {})

    events = s.get("events", [])
    if not events:
        continue

    parsed_events = []
    for e in events:
        ts = parse_timestamp(e.get("timestamp"))
        parsed_events.append({
            "ts": ts,
            "type": e.get("eventType"),
            "desc": e.get("eventDescription", ""),
            "arrival": e.get("arrivalLocation", ""),
            "city": e.get("address", {}).get("city"),
            "state": e.get("address", {}).get("stateOrProvinceCode"),
            "postal": e.get("address", {}).get("postalCode"),
        })

    parsed_events = [e for e in parsed_events if e["ts"]]
    parsed_events.sort(key=lambda x: x["ts"])

    pickup_events = [e for e in parsed_events if e["type"] == "PU" or "picked" in e["desc"].lower()]
    delivery_events = [e for e in parsed_events if e["type"] == "DL" or "delivered" in e["desc"].lower()]

    pickup_time = pickup_events[0]["ts"] if pickup_events else None
    delivery_time = delivery_events[-1]["ts"] if delivery_events else None

    total_transit_hours = None
    if pickup_time and delivery_time:
        total_transit_hours = (delivery_time - pickup_time).total_seconds() / 3600
        all_transit_hours.append(total_transit_hours)

    facilities = {
        (e["city"], e["state"], e["postal"])
        for e in parsed_events
        if "FACILITY" in (e["arrival"] or "")
    }

    num_facilities = len(facilities)
    all_facilities.append(num_facilities)

    inter_facility_hours = 0
    for i in range(1, len(parsed_events)):
        if (
            "FACILITY" in parsed_events[i]["arrival"]
            and "FACILITY" in parsed_events[i - 1]["arrival"]
        ):
            delta = (parsed_events[i]["ts"] - parsed_events[i - 1]["ts"]).total_seconds() / 3600
            inter_facility_hours += max(delta, 0)

    avg_hours_per_facility = (
        total_transit_hours / num_facilities if total_transit_hours and num_facilities else None
    )
    if avg_hours_per_facility:
        all_hours_per_facility.append(avg_hours_per_facility)

    ofd_count = len([e for e in parsed_events if e["type"] == "OD"])
    ofd_attempts.append(ofd_count)

    detailed_rows.append({
        "tracking_number": tracking,
        "service_type": service_type,
        "carrier_code": carrier,
        "package_weight_kg": weight_kg,
        "packaging_type": packaging,
        "origin_city": origin.get("city"),
        "origin_state": origin.get("stateOrProvinceCode"),
        "origin_pincode": origin.get("postalCode"),
        "destination_city": dest.get("city"),
        "destination_state": dest.get("stateOrProvinceCode"),
        "destination_pincode": dest.get("postalCode"),
        "pickup_datetime_ist": pickup_time,
        "delivery_datetime_ist": delivery_time,
        "total_transit_hours": total_transit_hours,
        "num_facilities_visited": num_facilities,
        "num_in_transit_events": sum(1 for e in parsed_events if e["type"] == "IT"),
        "time_in_inter_facility_transit_hours": inter_facility_hours,
        "avg_hours_per_facility": avg_hours_per_facility,
        "is_express_service": is_express(service_type),
        "delivery_location_type": s.get("deliveryLocationType"),
        "num_out_for_delivery_attempts": ofd_count,
        "first_attempt_delivery": ofd_count == 1,
        "total_events_count": len(parsed_events),
    })

    service_type_groups.setdefault(service_type, []).append(total_transit_hours)

# -------------------- Output Detailed CSV --------------------
df_detailed = pd.DataFrame(detailed_rows)
df_detailed.to_csv("output/transit_performance_detailed.csv", index=False)

# -------------------- Summary CSV --------------------
summary = {
    "total_shipments_analyzed": len(df_detailed),
    "avg_transit_hours": np.mean(all_transit_hours),
    "median_transit_hours": np.median(all_transit_hours),
    "std_dev_transit_hours": np.std(all_transit_hours),
    "min_transit_hours": np.min(all_transit_hours),
    "max_transit_hours": np.max(all_transit_hours),
    "avg_facilities_per_shipment": np.mean(all_facilities),
    "median_facilities_per_shipment": np.median(all_facilities),
    "mode_facilities_per_shipment": Counter(all_facilities).most_common(1)[0][0],
    "avg_hours_per_facility": np.mean(all_hours_per_facility),
    "median_hours_per_facility": np.median(all_hours_per_facility),
    "pct_first_attempt_delivery": (
        df_detailed["first_attempt_delivery"].sum() / len(df_detailed)
    ) * 100,
    "avg_out_for_delivery_attempts": np.mean(ofd_attempts),
}

summary_rows = []
for k, v in summary.items():
    summary_rows.append({"metric": k, "value": v})

for svc, vals in service_type_groups.items():
    vals = [v for v in vals if v is not None]
    summary_rows.append({
        "metric": f"avg_transit_hours_{svc}",
        "value": np.mean(vals) if vals else None,
    })
    summary_rows.append({
        "metric": f"count_shipments_{svc}",
        "value": len(vals),
    })

df_summary = pd.DataFrame(summary_rows)
df_summary.to_csv("output/transit_performance_summary.csv", index=False)