import sys
import os

# Add the project root to sys.path so 'app' modules can be imported
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import streamlit as st
import asyncio
import uuid
import requests
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorClient

# Create a single persistent event loop and reuse it for every async call.
# asyncio.run() creates a NEW loop each time and closes it afterwards, which
# breaks Motor because its client caches the first loop it touches.
# Using one loop that never closes avoids the "Event loop is closed" crash.
_loop = asyncio.new_event_loop()


def run_async(coro):
    """Run an async coroutine on the persistent event loop."""
    return _loop.run_until_complete(coro)


# Make sure to run this script from the project root or adjust MONGO_URI
MONGO_URI = os.getenv("MONGO_URI", "mongodb+srv://serendpt:w3.f0ll0w.bl1ndly@cluster0.7furj2o.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0")
client = AsyncIOMotorClient(MONGO_URI, io_loop=_loop)
db = client["SwiftAgentsDB"]

st.set_page_config(page_title="SwiftAgent Admin", layout="wide")
st.title("SwiftAgent Admin Dashboard")

tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8 = st.tabs(["Add & Approve User", "Delete User Data", "Upgrade User", "Billing Reconciliation", "Send Discount", "Live Email Testing", "Stroll Configs", "Bachs Custom Discounts"])

with tab1:
    st.header("Add & Approve User")
    st.write("Submit this form to instantly add a user and approve their registration without email verification loops.")
    
    with st.form("add_user_form"):
        company_name = st.text_input("Company Name")
        company_email = st.text_input("Company Email")
        description = st.text_area("Company Description")
        size = st.selectbox("Customer Size", ["1-10", "11-50", "51-200", "200+"])
        submitted = st.form_submit_button("Add & Approve")
        
        if submitted:
            if company_email and company_name:
                async def add_and_approve():
                    now = datetime.now(tz=timezone.utc)
                    token = str(uuid.uuid4())
                    
                    # 1. Add to pending_registrations as already approved
                    doc = {
                        "company_name": company_name,
                        "company_email": company_email.lower(),
                        "company_description": description,
                        "customer_size": size,
                        "status": "approved", # Skip pending state
                        "token": token,
                        "created_at": now,
                        "updated_at": now
                    }
                    
                    await db.pending_registrations.update_one(
                        {"company_email": company_email.lower()},
                        {"$set": doc},
                        upsert=True
                    )
                    
                    # 2. Add to users collection so they can immediately login
                    user = await db.users.find_one({"email": company_email.lower()})
                    if not user:
                        user_id = str(uuid.uuid4())
                        await db.users.insert_one({
                            "user_id": user_id,
                            "email": company_email.lower(),
                            "name": company_name,
                            "picture": None,
                            "google_id": None,
                            "is_verified": True,
                            "otp_code": None,
                            "otp_expires": None,
                            "last_otp_login_at": None,
                            "created_at": now,
                            "updated_at": now,
                        })
                    return True
                    
                run_async(add_and_approve())
                st.success(f"User {company_email} has been successfully added and approved!")
            else:
                st.error("Company Name and Email are required.")

with tab2:
    st.header("Delete User Data")
    
    st.subheader("Delete Specific User")
    email_to_delete = st.text_input("Enter Email to completely wipe across all collections:")
    
    if st.button("Delete User", type="primary"):
        if email_to_delete:
            async def delete_user(email):
                email = email.lower()
                user = await db.users.find_one({"email": email})
                
                # Delete from pending registrations
                await db.pending_registrations.delete_many({"company_email": email})
                
                if user:
                    user_id = user["user_id"]
                    
                    # Find companies owned by user
                    companies = await db.companies.find({"user_id": user_id}).to_list(100)
                    company_ids = [c["id"] for c in companies]
                    
                    # Delete all associated company data
                    for cid in company_ids:
                        await db.stroll_configs.delete_many({"company_id": cid})
                        await db.stroll_versions.delete_many({"company_id": cid})
                        await db.widget_conversations.delete_many({"company_id": cid})
                        await db.calls.delete_many({"company_id": cid})
                        await db.knowledge_sources.delete_many({"company_id": cid})
                        await db.episodic_episodes.delete_many({"company_id": cid})
                        await db.otp_challenges.delete_many({"company_id": cid})
                        await db.email_tickets.delete_many({"company_id": cid})
                        await db.visitors.delete_many({"company_id": cid})
                        
                    # Delete companies
                    await db.companies.delete_many({"user_id": user_id})
                    
                    # Remove user from any other company's members array
                    await db.companies.update_many(
                        {"members.user_id": user_id},
                        {"$pull": {"members": {"user_id": user_id}}}
                    )
                    
                    # Delete from users
                    await db.users.delete_one({"user_id": user_id})
                    
                    # Delete from personal memory/conversations
                    await db.conversations.delete_many({"user_id": user_id})
                    await db.documents.delete_many({"user_id": user_id})
                    await db.device_tokens.delete_many({"user_id": user_id})
                    
                return True
                
            with st.spinner("Deleting user data..."):
                run_async(delete_user(email_to_delete))
            st.success(f"All data for {email_to_delete} has been completely wiped from the system.")
        else:
            st.error("Please enter an email address")
            
    st.divider()
    
    st.subheader("DANGER ZONE: Wipe Entire Database")
    st.error("This will delete ALL USERS and ALL DATA across ALL COLLECTIONS. Use with extreme caution.")
    confirm = st.checkbox("I understand this will irrevocably delete EVERYTHING in the database.")
    if st.button("WIPE ALL USERS & DATA", type="primary"):
        if confirm:
            async def wipe_all():
                collections = [
                    "users", "companies", "stroll_configs", "stroll_versions",
                    "widget_conversations", "calls", "knowledge_sources",
                    "episodic_episodes", "episodic_events", "otp_challenges",
                    "email_tickets", "conversations", "documents", "device_tokens",
                    "pending_registrations", "visitors"
                ]
                for c in collections:
                    await db[c].delete_many({})
            
            with st.spinner("Wiping entire database..."):
                run_async(wipe_all())
            st.success("All collections have been successfully wiped clean!")
        else:
            st.warning("You must check the confirmation box first.")

with tab3:
    st.header("Upgrade User")
    st.write("Upgrade a user's subscription tier for all companies they own.")
    
    with st.form("upgrade_user_form"):
        upgrade_email = st.text_input("User Email")
        tier = st.selectbox("Tier", ["none", "basic", "pro", "business", "startup", "enterprise", "enterprise_payg"])
        upgrade_submitted = st.form_submit_button("Upgrade")
        
        if upgrade_submitted:
            if upgrade_email:
                async def upgrade_user_tier(email, target_tier):
                    email = email.lower()
                    user = await db.users.find_one({"email": email})
                    if not user:
                        return False, "User not found"
                        
                    user_id = user["user_id"]
                    companies = await db.companies.find({"user_id": user_id}).to_list(100)
                    if not companies:
                        return False, "User does not own any companies"
                        
                    for company in companies:
                        await db.companies.update_one(
                            {"_id": company["_id"]},
                            {
                                "$set": {
                                    "subscription_tier": target_tier,
                                    "subscription_status": "active",
                                    "subscription_started_at": datetime.now(timezone.utc)
                                }
                            }
                        )
                    return True, f"Upgraded {len(companies)} companies to {target_tier}"
                    
                with st.spinner("Upgrading..."):
                    success, message = run_async(upgrade_user_tier(upgrade_email, tier))
                if success:
                    st.success(message)
                else:
                    st.error(message)
            else:
                st.error("Please enter an email address")

with tab4:
    st.header("Billing Reconciliation")
    st.write(
        "Find companies that paid via Polar but were never upgraded "
        "due to the webhook metadata bug (checkout metadata not propagating "
        "to subscription events)."
    )

    # ── Product ID → Tier mapping (mirrors billing_service.py) ──
    PRODUCT_TIER_MAP = {
        "76c6aab0-e9df-4528-b418-e16aa70abba5": "basic",       # AF
        "9e6e7deb-a5e4-40b0-ad8e-1106a3d3a76c": "pro",         # AF
        "bb76d48f-e41e-4a16-9a33-1ee1c0f4786f": "enterprise",  # AF
        "52c04072-a8a6-4ad7-a999-374079acbfd1": "basic",       # INTL
        "8ff00348-f76a-4b5a-afd0-207e39ba910e": "pro",         # INTL
        "5d3eca44-241f-43cd-a4c7-bc2a00f0ffd4": "enterprise",  # INTL
    }

    # ── Section 1: Scan for orphaned payments ──
    st.subheader("🔍 Scan for Orphaned Payments")
    st.caption(
        "Companies that have a Polar `customer_id` or `subscription_id` "
        "but are still on tier=none or status=inactive."
    )

    if st.button("Run Scan", key="scan_orphaned"):
        async def scan_orphaned():
            cursor = db.companies.find({
                "$and": [
                    {"$or": [
                        {"customer_id": {"$ne": None}},
                        {"subscription_id": {"$ne": None}},
                    ]},
                    {"$or": [
                        {"subscription_tier": {"$in": [None, "none"]}},
                        {"subscription_status": {"$in": [None, "inactive"]}},
                    ]},
                ]
            })
            return await cursor.to_list(length=200)

        with st.spinner("Scanning..."):
            orphaned = run_async(scan_orphaned())

        if not orphaned:
            st.success("No orphaned payments found — all looks good!")
        else:
            st.warning(f"Found {len(orphaned)} orphaned payment(s):")
            for c in orphaned:
                with st.expander(
                    f"🏢 {c.get('name', 'Unknown')} — {c.get('contact_email', 'no email')}"
                ):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.write("**Company ID:**", c.get("id"))
                        st.write("**Owner:**", c.get("contact_email"))
                        st.write("**Current Tier:**", c.get("subscription_tier", "none"))
                        st.write("**Status:**", c.get("subscription_status", "inactive"))
                    with col2:
                        st.write("**Polar Customer ID:**", c.get("customer_id"))
                        st.write("**Polar Subscription ID:**", c.get("subscription_id"))
                        st.write("**Billing Provider:**", c.get("billing_provider"))

    st.divider()

    # ── Section 2: Lookup by email ──
    st.subheader("🔎 Lookup by Email")
    lookup_email = st.text_input(
        "Enter customer email to find their company and billing state:",
        key="lookup_email",
    )

    if st.button("Lookup", key="btn_lookup"):
        if lookup_email:
            async def lookup_by_email(email):
                email = email.lower().strip()
                user = await db.users.find_one({"email": email})
                if not user:
                    return None, []
                user_id = user["user_id"]
                companies = await db.companies.find(
                    {"user_id": user_id}
                ).to_list(length=50)
                return user, companies

            with st.spinner("Looking up..."):
                user, companies = run_async(lookup_by_email(lookup_email))

            if not user:
                st.error(f"No user found for {lookup_email}")
            elif not companies:
                st.warning(f"User exists but owns no companies.")
            else:
                for c in companies:
                    st.write("---")
                    st.write(f"**{c.get('name')}** (`{c.get('id')}`)")
                    cols = st.columns(4)
                    cols[0].metric("Tier", c.get("subscription_tier", "none"))
                    cols[1].metric("Status", c.get("subscription_status", "inactive"))
                    cols[2].metric("Provider", c.get("billing_provider") or "—")
                    cols[3].metric("Customer ID", (c.get("customer_id") or "—")[:12] + "…" if c.get("customer_id") else "—")
        else:
            st.error("Enter an email address.")

    st.divider()

    # ── Section 3: Manual fix ──
    st.subheader("🔧 Fix Orphaned Payment")
    st.write("Manually activate a subscription for a company that paid but wasn't upgraded.")

    with st.form("fix_orphaned_form"):
        fix_email = st.text_input("Customer Email")
        fix_tier = st.selectbox("Tier to activate", ["basic", "pro", "enterprise"], key="fix_tier")
        fix_submitted = st.form_submit_button("Fix & Activate")

        if fix_submitted:
            if fix_email:
                async def fix_orphaned(email, tier):
                    email = email.lower().strip()
                    user = await db.users.find_one({"email": email})
                    if not user:
                        return False, "User not found"

                    user_id = user["user_id"]
                    companies = await db.companies.find({"user_id": user_id}).to_list(50)
                    if not companies:
                        return False, "User owns no companies"

                    now = datetime.now(tz=timezone.utc)
                    fixed = 0
                    for company in companies:
                        current_tier = company.get("subscription_tier", "none")
                        current_status = company.get("subscription_status", "inactive")

                        if current_tier in (None, "none") or current_status in (None, "inactive"):
                            await db.companies.update_one(
                                {"_id": company["_id"]},
                                {"$set": {
                                    "subscription_tier": tier,
                                    "subscription_status": "active",
                                    "subscription_started_at": now,
                                }}
                            )
                            fixed += 1

                    if fixed == 0:
                        return False, "No companies needed fixing (all already active)"
                    return True, f"Fixed {fixed} company/companies → {tier} (active)"

                with st.spinner("Fixing..."):
                    success, message = run_async(fix_orphaned(fix_email, fix_tier))
                if success:
                    st.success(message)
                else:
                    st.warning(message)
            else:
                st.error("Please enter an email address")

with tab5:
    st.header("Send Discount Email")
    st.write("Lookup a user/company by email and send them a dynamic discount code email.")

    from app.services.email_utils import add_html_with_inline_images
    from app.core.config import settings
    import smtplib
    from email.message import EmailMessage
    import os
    
    send_method = st.radio("Send Method", ["Lookup Existing Company", "Direct to Email"], horizontal=True)
    st.divider()

    if send_method == "Lookup Existing Company":
        st.subheader("1. Lookup by Email")
        discount_email = st.text_input("Enter customer email:", key="discount_email_input")
        
        if "discount_user" not in st.session_state:
            st.session_state["discount_user"] = None
            st.session_state["discount_companies"] = []

        if st.button("Lookup User", key="discount_lookup_btn"):
            if discount_email:
                async def lookup(email):
                    email = email.lower().strip()
                    user = await db.users.find_one({"email": email})
                    if not user:
                        return None, []
                    companies = await db.companies.find({"user_id": user["user_id"]}).to_list(50)
                    return user, companies
                    
                with st.spinner("Looking up..."):
                    u, c = run_async(lookup(discount_email))
                    st.session_state["discount_user"] = u
                    st.session_state["discount_companies"] = c
                    
                if not u:
                    st.error("No user found with that email.")
                elif not c:
                    st.warning("User found, but owns no companies.")
                else:
                    st.success(f"Found user: {u.get('name')} with {len(c)} companies.")
            else:
                st.error("Please enter an email.")

        if st.session_state["discount_user"] and st.session_state["discount_companies"]:
            st.divider()
            st.subheader("2. Send Discount")
            
            with st.form("send_discount_form"):
                user = st.session_state["discount_user"]
                companies = st.session_state["discount_companies"]
                
                company_options = {c["id"]: f"{c.get('name')} ({c.get('id')})" for c in companies}
                selected_company_id = st.selectbox("Select Company", options=list(company_options.keys()), format_func=lambda x: company_options[x])
                discount_code = st.text_input("Discount Code (e.g. L4V1OSIR)")
                discount_description = st.text_input("Discount Description", value="Save 20% on any monthly plan")
                
                send_btn = st.form_submit_button("Send Email")
                
                if send_btn:
                    if not discount_code:
                        st.error("Discount code is required.")
                    else:
                        async def send_discount_email(company_id, code, description):
                            # Find company
                            company = await db.companies.find_one({"id": company_id})
                            if not company:
                                return False, "Company not found"
                                
                            # Load template
                            template_path = os.path.join("app", "email_templates", "discount.html")
                            with open(template_path, "r", encoding="utf-8") as f:
                                html = f.read()
                                
                            # Replace placeholders
                            html = html.replace("{{base_url}}", settings.API_BASE_URL)
                            html = html.replace("{{discount_code}}", code)
                            html = html.replace("{{discount_description}}", description)
                            
                            to_email = user["email"]
                            
                            msg = EmailMessage()
                            msg["Subject"] = "Swift Agents — Exclusive Discount for You"
                            msg["From"] = settings.active_sender_email
                            msg["To"] = to_email
                            
                            msg.set_content(f"You have an exclusive discount! Use code {code} to {description.lower()}.")
                            add_html_with_inline_images(msg, html)
                            
                            def _send_smtp():
                                with smtplib.SMTP_SSL(settings.active_smtp_server, settings.active_smtp_port) as smtp:
                                    smtp.login(settings.active_smtp_username, settings.active_smtp_password)
                                    smtp.send_message(msg)
                            
                            import asyncio
                            await asyncio.to_thread(_send_smtp)
                            
                            return True, f"Sent discount code {code} to {to_email}"

                        with st.spinner("Sending email..."):
                            try:
                                success, msg = run_async(send_discount_email(selected_company_id, discount_code, discount_description))
                                if success:
                                    st.success(msg)
                                else:
                                    st.error(msg)
                            except Exception as e:
                                st.error(f"Critical Failure: {e}")

    else:
        st.subheader("Send Directly to Email")
        with st.form("direct_discount_form"):
            target_email = st.text_input("Recipient Email")
            discount_code = st.text_input("Discount Code (e.g. L4V1OSIR)")
            discount_description = st.text_input("Discount Description", value="Save 20% on any monthly plan")
            
            send_btn = st.form_submit_button("Send Email")
            
            if send_btn:
                if not target_email or not discount_code:
                    st.error("Email and discount code are required.")
                else:
                    async def send_direct_discount(email, code, description):
                        template_path = os.path.join("app", "email_templates", "discount.html")
                        with open(template_path, "r", encoding="utf-8") as f:
                            html = f.read()
                            
                        html = html.replace("{{base_url}}", settings.API_BASE_URL)
                        html = html.replace("{{discount_code}}", code)
                        html = html.replace("{{discount_description}}", description)
                        
                        msg = EmailMessage()
                        msg["Subject"] = "Swift Agents — Exclusive Discount for You"
                        msg["From"] = settings.active_sender_email
                        msg["To"] = email.strip()
                        
                        msg.set_content(f"You have an exclusive discount! Use code {code} to {description.lower()}.")
                        add_html_with_inline_images(msg, html)
                        
                        def _send_smtp():
                            with smtplib.SMTP_SSL(settings.active_smtp_server, settings.active_smtp_port) as smtp:
                                smtp.login(settings.active_smtp_username, settings.active_smtp_password)
                                smtp.send_message(msg)
                        
                        import asyncio
                        await asyncio.to_thread(_send_smtp)
                        return True, f"Sent discount code {code} to {email}"

                    with st.spinner("Sending email..."):
                        try:
                            success, msg_text = run_async(send_direct_discount(target_email, discount_code, discount_description))
                            if success:
                                st.success(msg_text)
                            else:
                                st.error(msg_text)
                        except Exception as e:
                            st.error(f"Critical Failure: {e}")

with tab6:
    st.header("Live Email Testing Suite")
    st.write("Authenticate with your live account to dispatch test emails using your genuine live company and agent data.")

    LIVE_API_URL = "https://api.swiftagents.org/api/v1"
    import requests

    # Session state vars
    if "auth_token" not in st.session_state:
        st.session_state["auth_token"] = None
        st.session_state["auth_user"] = None
    if "otp_sent_to" not in st.session_state:
        st.session_state["otp_sent_to"] = None

    if not st.session_state["auth_token"]:
        st.subheader("1. Authenticate")
        login_email = st.text_input("Enter your registered email:", key="login_email_input")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Send OTP"):
                if login_email:
                    with st.spinner("Sending OTP..."):
                        try:
                            resp = requests.post(f"{LIVE_API_URL}/auth/otp/send", json={"email": login_email, "full_name": "Test Login"})
                            if resp.status_code == 200:
                                st.session_state["otp_sent_to"] = login_email.lower().strip()
                                st.success(f"OTP requested for {login_email}")
                                st.rerun()
                            else:
                                st.error(f"Failed to send OTP: {resp.text}")
                        except Exception as e:
                            st.error(f"Connection Error: {e}")
                            
        with col2:
            if st.session_state.get("otp_sent_to"):
                otp_input = st.text_input("Enter OTP Code:", type="password")
                if st.button("Verify & Login"):
                    with st.spinner("Verifying..."):
                        try:
                            resp = requests.post(f"{LIVE_API_URL}/auth/otp/verify", json={"email": st.session_state["otp_sent_to"], "otp_code": otp_input})
                            if resp.status_code == 200:
                                data = resp.json()
                                token = data.get("access_token")
                                st.session_state["auth_token"] = token
                                
                                # Fetch user object
                                me_resp = requests.get(f"{LIVE_API_URL}/auth/me", headers={"Authorization": f"Bearer {token}"})
                                if me_resp.status_code == 200:
                                    st.session_state["auth_user"] = me_resp.json()
                                else:
                                    st.session_state["auth_user"] = {"email": st.session_state["otp_sent_to"], "name": "Agent"}
                                    
                                st.success("Login successful!")
                                st.rerun()
                            else:
                                st.error(f"Verification Failed: {resp.text}")
                        except Exception as e:
                            st.error(f"Connection Error: {e}")

    else:
        # LOGGED IN VIEW
        user = st.session_state["auth_user"]
        token = st.session_state["auth_token"]
        st.success(f"✅ Authenticated securely as {user.get('name')} ({user.get('email')})")
        
        if st.button("Logout"):
            st.session_state["auth_token"] = None
            st.session_state["auth_user"] = None
            st.session_state["otp_sent_to"] = None
            st.rerun()

        st.divider()
        st.subheader("2. Setup Test Recipients")
        test_emails_input = st.text_area("Enter test email addresses (comma-separated):", "abdulsomad.me@gmail.com")
        
        # We need the company ID. We can fetch the user's /me profile from live API
        with st.spinner("Fetching live profile..."):
            try:
                me_resp = requests.get(f"{LIVE_API_URL}/auth/me", headers={"Authorization": f"Bearer {token}"})
                me_data = me_resp.json()
                company_id = me_data.get("company_id")
            except Exception:
                company_id = None
                
        if not company_id:
            st.warning("You don't own any completely setup companies to test with on the live server.")
        else:
            st.subheader("3. Dispatch All Templates")
            with st.form("dispatch_emails_form"):
                st.info(f"Targeting Company ID: {company_id}")
                dispatch_btn = st.form_submit_button("🚀 Dispatch Live Emails")
                
                if dispatch_btn:
                    test_recipients = [e.strip() for e in test_emails_input.split(",") if e.strip()]
                    if not test_recipients:
                        st.error("Please provide at least one valid test email address.")
                    else:
                        with st.spinner("Dispatching 10 emails via live server..."):
                            try:
                                dispatch_resp = requests.post(
                                    f"{LIVE_API_URL}/email/test-dispatch",
                                    headers={"Authorization": f"Bearer {token}"},
                                    json={"company_id": company_id, "recipients": test_recipients}
                                )
                                if dispatch_resp.status_code == 200:
                                    st.success(dispatch_resp.json().get("message", "Success!"))
                                    st.balloons()
                                else:
                                    st.error(f"Dispatch Failed: {dispatch_resp.text}")
                            except Exception as e:
                                st.error(f"Critical Failure: {e}")

with tab7:
    st.header("Stroll Configs")
    st.write("View companies with active Stroll configs and manage their raw data/screenshots.")
    
    import re
    from app.services.cloudinary_service import delete_file as delete_cloudinary_file
    
    def extract_public_id(url: str) -> str:
        """Extract public ID from a cloudinary URL."""
        try:
            match = re.search(r'/upload/(?:v\d+/)?(.+)\.[a-zA-Z0-9]+$', url)
            if match:
                return match.group(1)
            return ""
        except Exception:
            return ""

    if st.button("Refresh Stroll Data", key="refresh_strolls"):
        pass # Streamlit reruns on button click anyway
        
    async def fetch_stroll_data():
        companies_map = {}
        async for c in db.companies.find({}, {"id": 1, "name": 1}):
            companies_map[c["id"]] = c.get("name", "Unknown")
            
        configs = await db.stroll_configs.find({}).to_list(1000)
        
        results = []
        for conf in configs:
            cid = conf.get("company_id")
            name = companies_map.get(cid, cid)
            
            versions = await db.stroll_versions.find({"company_id": cid}).sort("timestamp", -1).to_list(100)
            results.append({
                "company_id": cid,
                "company_name": name,
                "config": conf,
                "versions": versions
            })
        return results
        
    with st.spinner("Fetching stroll data..."):
        stroll_data = run_async(fetch_stroll_data())
        
    if not stroll_data:
        st.info("No Stroll configs found in the database.")
    else:
        for data in stroll_data:
            c_name = data["company_name"]
            c_id = data["company_id"]
            conf = data["config"]
            versions = data["versions"]
            
            total_versions = len(versions)
            latest_version = versions[0] if versions else None
            
            exp_title = f"🏃 {c_name} — {total_versions} Versions"
            with st.expander(exp_title):
                st.subheader("Configuration Summary")
                col1, col2, col3 = st.columns(3)
                col1.write(f"**Created At:** {conf.get('created_at', 'N/A')}")
                col2.write(f"**Dashboard URL:** {conf.get('dashboard_url', 'N/A')}")
                col3.write(f"**Schedule:** `{conf.get('schedule', 'N/A')}`")
                
                if latest_version:
                    st.subheader("Latest Run Richness")
                    v_id = latest_version.get("id")
                    status = latest_version.get("status")
                    screenshots = latest_version.get("screenshot_urls", {})
                    pages = latest_version.get("graph", {}).get("nodes", {})
                    
                    sc1, sc2, sc3 = st.columns(3)
                    sc1.metric("Status", status)
                    sc2.metric("Pages Crawled", len(pages))
                    sc3.metric("Screenshots Taken", len(screenshots))
                    
                st.divider()
                st.subheader(f"Raw Versions Data ({total_versions})")
                
                if not versions:
                    st.write("No raw versions executed yet.")
                else:
                    for v in versions:
                        v_id = v.get('id')
                        ts = v.get('timestamp')
                        scr_count = len(v.get('screenshot_urls', {}))
                        cost = v.get('ai_usage', {}).get('total_cost_usd', 0.0) if v.get('ai_usage') else 0.0
                        
                        cols = st.columns([2, 1, 1, 1, 1])
                        cols[0].write(f"**ID:** `{v_id}`")
                        cols[1].write(f"**Time:** {ts}")
                        cols[2].write(f"**Images:** {scr_count}")
                        cols[3].write(f"**Cost:** `${cost:.4f}`")
                        
                        # Add delete button for each version
                        if cols[4].button("Delete Version", key=f"del_{v_id}_{c_id}"):
                            async def delete_version_and_images(ver):
                                # 1. Delete from cloudinary
                                images_to_del = ver.get("screenshot_urls", {}).values()
                                deleted_img = 0
                                for url in images_to_del:
                                    pub_id = extract_public_id(url)
                                    if pub_id:
                                        await delete_cloudinary_file(pub_id)
                                        deleted_img += 1
                                        
                                # 2. Delete from DB
                                await db.stroll_versions.delete_one({"id": ver["id"]})
                                return deleted_img
                                
                            with st.spinner(f"Deleting version {v_id} and its images from Cloudinary..."):
                                deleted_images_count = run_async(delete_version_and_images(v))
                            
                            st.success(f"Deleted version `{v_id}` and {deleted_images_count} images from Cloudinary.")
                            st.rerun()

with tab8:
    st.header("Bachs Custom Discounts")
    st.write("Generate and manage custom discount codes specifically for Bachs checkouts.")

    st.subheader("1. Lookup by Email")
    bachs_discount_email = st.text_input("Enter customer email:", key="bachs_discount_email_input")
    
    if "bachs_discount_user" not in st.session_state:
        st.session_state["bachs_discount_user"] = None
        st.session_state["bachs_discount_companies"] = []

    if st.button("Lookup User", key="bachs_discount_lookup_btn"):
        if bachs_discount_email:
            async def lookup(email):
                email = email.lower().strip()
                user = await db.users.find_one({"email": email})
                if not user:
                    return None, []
                companies = await db.companies.find({"user_id": user["user_id"]}).to_list(50)
                return user, companies
                
            with st.spinner("Looking up..."):
                u, c = run_async(lookup(bachs_discount_email))
                st.session_state["bachs_discount_user"] = u
                st.session_state["bachs_discount_companies"] = c
                
            if not u:
                st.error("No user found with that email.")
            elif not c:
                st.warning("User found, but owns no companies.")
            else:
                st.success(f"Found user: {u.get('name')} with {len(c)} companies.")
        else:
            st.error("Please enter an email.")

    if st.session_state["bachs_discount_user"] and st.session_state["bachs_discount_companies"]:
        st.divider()
        st.subheader("2. Generate & Send Discount")
        
        with st.form("bachs_send_discount_form"):
            user = st.session_state["bachs_discount_user"]
            companies = st.session_state["bachs_discount_companies"]
            
            company_options = {c["id"]: f"{c.get('name')} ({c.get('id')})" for c in companies}
            selected_company_id = st.selectbox("Select Company", options=list(company_options.keys()), format_func=lambda x: company_options[x])
            
            import random, string
            def_code = "B-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
            
            discount_code = st.text_input("Discount Code", value=def_code)
            target_tier = st.selectbox("Target Tier", ["startup", "business", "enterprise", "all"])
            percentage = st.number_input("Discount Percentage (1-100)", min_value=1, max_value=100, value=100)
            duration_months = st.number_input("Duration (Months, 0 for lifetime)", min_value=0, value=3)
            discount_description = st.text_input("Email Description", value=f"Save {percentage}% on the {target_tier} plan")
            
            send_btn = st.form_submit_button("Generate & Send Email")
            
            if send_btn:
                if not discount_code:
                    st.error("Discount code is required.")
                else:
                    async def generate_and_send(company_id, code, tier, pct, duration, description):
                        from app.services.email_utils import add_html_with_inline_images
                        from app.core.config import settings
                        import smtplib
                        from email.message import EmailMessage
                        import os
                        
                        # Save to db
                        now = datetime.now(timezone.utc)
                        await db.bachs_discounts.insert_one({
                            "code": code.upper(),
                            "company_id": company_id,
                            "target_tier": tier,
                            "percentage": pct,
                            "duration_months": duration,
                            "is_used": False,
                            "used_at": None,
                            "created_at": now,
                            "subscription_id": None,
                            "is_reverted": False
                        })
                        
                        # Load template
                        template_path = os.path.join("app", "email_templates", "discount.html")
                        with open(template_path, "r", encoding="utf-8") as f:
                            html = f.read()
                            
                        # Replace placeholders
                        html = html.replace("{{base_url}}", settings.API_BASE_URL)
                        html = html.replace("{{discount_code}}", code)
                        html = html.replace("{{discount_description}}", description)
                        
                        to_email = user["email"]
                        
                        msg = EmailMessage()
                        msg["Subject"] = "Swift Agents — Exclusive Discount for You"
                        msg["From"] = settings.active_sender_email
                        msg["To"] = to_email
                        
                        msg.set_content(f"You have an exclusive discount! Use code {code} to {description.lower()}.")
                        add_html_with_inline_images(msg, html)
                        
                        def _send_smtp():
                            with smtplib.SMTP_SSL(settings.active_smtp_server, settings.active_smtp_port) as smtp:
                                smtp.login(settings.active_smtp_username, settings.active_smtp_password)
                                smtp.send_message(msg)
                        
                        import asyncio
                        await asyncio.to_thread(_send_smtp)
                        
                        return True, f"Generated and sent discount code {code} to {to_email}"

                    with st.spinner("Processing..."):
                        try:
                            success, msg = run_async(generate_and_send(selected_company_id, discount_code, target_tier, percentage, duration_months, discount_description))
                            if success:
                                st.success(msg)
                                st.balloons()
                            else:
                                st.error(msg)
                        except Exception as e:
                            st.error(f"Critical Failure: {e}")
