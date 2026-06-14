"""Quick diagnostic script to test Apify tokens and LinkedIn scraper."""
import os
import sys
from pathlib import Path

# Ensure .env is loaded
from dotenv import load_dotenv
ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

from app.toolkit.apify_pool import get_apify_pool
from app.toolkit.linkedin_posts import fetch_linkedin_leads

print("=== Apify Token Check ===")
pool = get_apify_pool()
print(f"Tokens found: {len(pool._tokens)}")
print(f"Pool available: {pool.available}")
print(f"Pool status: {pool.status()}")

if not pool.available:
    print("\n[FAIL] Apify pool NOT available. Reasons:")
    if len(pool._tokens) == 0:
        print("   - No APIFY_TOKEN_1/2/3 found in .env")
    else:
        print("   - apify-client package may not be installed")
    sys.exit(1)

print("\n=== LinkedIn Test Run ===")
print("Searching for 'hiring data analyst India fresher'...")
leads = fetch_linkedin_leads("data analyst", "India", per_query=5, days_back=7)
print(f"Total leads: {len(leads)}")

emails = [l for l in leads if l.get("hr_email")]
print(f"Leads with emails: {len(emails)}")

if leads:
    print("\n=== Sample Leads ===")
    for i, l in enumerate(leads[:3]):
        print(f"{i+1}. {l['company']} — {l['title']}")
        print(f"   Email: {l.get('hr_email') or 'NONE'}")
        print(f"   URL: {l['url'][:60]}...")
        print()

if emails:
    print("✅ SUCCESS! LinkedIn scraper is working and finding emails.")
else:
    print("⚠️  LinkedIn returned leads but no emails found in post text.")
    print("   This may mean the actor is returning posts without contact info.")
