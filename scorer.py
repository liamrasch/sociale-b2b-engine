import csv
import os


def load_dotenv() -> None:
  """Load simple KEY=value entries from .env without overriding existing variables."""
  env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
  if not os.path.isfile(env_path):
    return
  
  with open(env_path, mode="r", encoding="utf-8") as env_file:
    for line in env_file:
      line = line.strip()
      if not line or line.startswith("#") or "=" not in line:
        continue
      key, value = line.split("=", 1)
      key = key.strip()
      value = value.strip().strip('"').strip("'")
      if key:
        os.environ.setdefault(key, value)


load_dotenv()

database_url = os.getenv("DATABASE_URL")
if not database_url:
    raise RuntimeError("DATABASE_URL is not set")

# Computes a 0-100 score and assigns a priority tier
def score_lead(row: dict) -> tuple[int, str]:
  score = 0
  
  # Target market
  state = row.get("state", "").strip().upper()
  match state:
    case "AZ" | "TX" | "TN":
      score += 30
    case _:
      pass

  # Project fit
  project_type = row.get("project_type", "").strip().title()
  match project_type:
    case "Multifamily" | "Apartments" | "Student Housing":
      score += 30
    case "Mixed-Use" | "Senior Living":
      score += 20
    case _:
      pass

  # Project scale
  raw_units = row.get("unit_count", "").strip()
  unit_count = int(float(raw_units)) if raw_units else 0
  match unit_count:
    case n if n >= 200:
      score += 25
    case n if n >= 100 and n <= 199:
      score += 15
    case n if n >= 50 and n <= 99:
      score += 5
    case _:
      pass

  # Decision-maker
  contact_role = row["contact_role"].lower()
  higher_list = ["vp", "vice president", "director", "principal", "procurement", "purchasing"]
  lower_list = ["project manager", "estimator", "development"]
  if any(higher in contact_role for higher in higher_list):
    score += 15
  elif any(lower in contact_role for lower in lower_list):
    score += 10

  # Tier label
  if score >= 80:
    return score, "TIER 1 - PRIORITY"
  elif score >= 55 and score <= 79:
    return score, "TIER 2 - QUALIFIED"
  else:
    return score, "TIER 3 - LOW FIT"

# Reads sample_leads.csv, attaches lead_score and tier to each row, and sorts the list from highest score to lowest score
def load_and_score(input_path: str) -> list[dict]:
  leads = []
  with open(input_path, mode="r", newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
      score, tier = score_lead(row)
      row["lead_score"] = score
      row["tier"] = tier
      leads.append(row)
  return sorted(leads, key=lambda r: r["lead_score"], reverse=True)

# Writes all scored, ranked leads to qualified_leads.csv
def export_qualified(leads: list[dict], output_path: str):
  if not leads: return
  fieldnames = list(leads[0].keys())
  with open(output_path, mode="w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(leads)
    

# Prints a clean terminal breakdown showing total leads processed, count per tier, and the Top 3 leads to contact first
def print_summary(leads: list[dict]):
  print("Total leads processed:", len(leads))
  print("Tier 1 (Priority):", sum(1 for l in leads if l["tier"] == "TIER 1 - PRIORITY"))
  print("Tier 2 (Qualified):", sum(1 for l in leads if l["tier"] == "TIER 2 - QUALIFIED"))
  print("Tier 3 (Low Fit):", sum(1 for l in leads if l["tier"] == "TIER 3 - LOW FIT"))
  print("\nTop 3 Priority Leads:")
  for i, lead in enumerate(leads[:3], start=1):
    print(f"{i}. {lead['company_name']} ({lead['city']}, {lead['state']}) - Score: {lead['lead_score']} [{lead['tier']}]")


if __name__ == "__main__":
  leads = load_and_score("leads_schema.csv")
  export_qualified(leads, "qualified_leads.csv")
  print_summary(leads)
