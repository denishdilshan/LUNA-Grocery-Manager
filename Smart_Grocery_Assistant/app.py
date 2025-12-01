import streamlit as st
import datetime
from datetime import date, timedelta
import pandas as pd
import json
import os
import base64  


# --- 1. Knowledge Base & Config ---
DATA_FILE = "grocery_store_data.json"

DEFAULT_SHELF_LIFE_DB = {
    "milk": 7,
    "eggs": 14,
    "bread": 5,
    "spinach": 4,
    "chicken": 3,
    "rice": 60,
    "chips": 90,
    "soda": 180
}
#Recommendations for healthier alternatives
HEALTHY_SUBS_DB = {
    # Rice & Flour
    "white rice": "red rice or brown rice",
    "white flour": "kurakkan (finger millet) flour or atta flour",
    "string hopper flour": "red rice flour",
    "white bread": "whole wheat bread or kade paan (brown bread)",

    # Drinks
    "soda": "fresh fruit juice (woodapple, lime, mango)",
    "energy drink": "king coconut water or plain tea",
    "milkshake": "fruit smoothie without added sugar",
    "bottled iced tea": "homemade plain tea with lime",

    # Snacks
    "chips": "roasted kadala (chickpeas) or murukku baked",
    "fried snacks": "baked helapa or roasted peanuts",
    "potato chips": "fried manioc → roasted manioc chips",
    "chocolate biscuits": "oat biscuits or kurakkan biscuits",
    "ice cream": "curd with kithul treacle",

    # Oils & Fats
    "butter": "coconut oil or olive oil",
    "margarine": "avocado spread",
    "ghee": "small amount of coconut oil",

    # Spreads & Sauces
    "mayonnaise": "curd + lime dressing",
    "ketchup": "homemade tomato chutney",
    "cream cheese": "hung curd",
    "sour cream": "plain curd",

    # Meat & Protein
    "fried chicken": "grilled chicken or kukul mas stir-fry",
    "pork sausage": "chicken sausage",
    "bacon": "lean chicken ham",
    "luncheon meat": "boiled egg or grilled fish",
    "fish fingers": "baked fish",

    # Breakfast Items
    "sugar": "kithul treacle or honey",
    "milk chocolate": "dark chocolate",
    "cereal": "oats with banana or kurakkan porridge",
    "pancake syrup": "kithul treacle",

    # Sri Lankan Foods
    "pol roti": "kurakkan roti",
    "parippu wade (fried)": "baked parippu patties",
    "kottu": "vegetable kottu with less oil",
    "hoppers": "kurakkan hoppers",
    "pittu": "red rice pittu",
    "paratha": "godamba roti with less oil → atta roti",

    # Sweets
    "candy": "fresh fruit",
    "milk toffee": "small portion of dates",
    "aluwa": "boiled sweet potatoes",
}


UNITS = ["pcs", "kg", "g", "L", "ml", "pkt", "box", "dozen"]

# 2. Data Functions
def save_data():
    """Saves pantry and logs to a JSON file."""
    data = {
        "pantry": [],
        "purchase_logs": {},
        "dismissed_suggestions": st.session_state.dismissed_suggestions
    }
    
    # Serialize Pantry (Convert dates to strings)
    for p in st.session_state.pantry:
        data["pantry"].append({
            "item": p["item"],
            "quantity": p["quantity"],
            "unit": p["unit"],
            "expiry": p["expiry"].isoformat(),
            "purchase_date": p["purchase_date"].isoformat()
        })
        
    # Serialize Logs
    for k, v in st.session_state.purchase_logs.items():
        data["purchase_logs"][k] = [d.isoformat() for d in v]

    try:
        with open(DATA_FILE, "w") as f:
            json.dump(data, f, indent=4)
    except Exception as e:
        st.error(f"Error saving data: {e}")

def load_data():
    """Loads pantry, logs, and dismissed suggestions from JSON file."""
    if not os.path.exists(DATA_FILE):
        return [], {}, []
    
    try:
        with open(DATA_FILE, "r") as f:
            data = json.load(f)
            
        # Deserialize Pantry
        pantry = []
        for p in data.get("pantry", []):
            pantry.append({
                "item": p["item"],
                "quantity": p["quantity"],
                "unit": p["unit"],
                "expiry": date.fromisoformat(p["expiry"]),
                "purchase_date": date.fromisoformat(p["purchase_date"])
            })
            
        # Deserialize Logs
        logs = {}
        for k, v in data.get("purchase_logs", {}).items():
            logs[k] = [date.fromisoformat(d) for d in v]
            
        # Load dismissed suggestions
        dismissed = data.get("dismissed_suggestions", [])
            
        return pantry, logs, dismissed
    except Exception as e:
        st.error(f"Error loading data: {e}")
        return [], {}, []

# 3. Helper Functions
def init_state():
    """Initialize session state variables."""
    if 'data_loaded' not in st.session_state:
        loaded_pantry, loaded_logs, loaded_dismissed = load_data()
        st.session_state.pantry = loaded_pantry
        st.session_state.purchase_logs = loaded_logs
        st.session_state.dismissed_suggestions = loaded_dismissed
        st.session_state.data_loaded = True

    # Store active health notifications
    if 'health_notifications' not in st.session_state:
        st.session_state.health_notifications = []
        
    # Store prefill value for the form (from AI suggestions)
    if 'form_prefill' not in st.session_state:
        st.session_state.form_prefill = ""

    # State for handling the "Continue/Switch" decision
    if 'pending_decision' not in st.session_state:
        st.session_state.pending_decision = None

    # State for dismissed AI suggestions (Ensure initialized)
    if 'dismissed_suggestions' not in st.session_state:
        st.session_state.dismissed_suggestions = []

def calculate_frequency(dates):
    """Calculates avg days between purchases."""
    if len(dates) < 2:
        return None
    sorted_dates = sorted(dates)
    intervals = [(sorted_dates[i] - sorted_dates[i-1]).days for i in range(1, len(sorted_dates))]
    return sum(intervals) / len(intervals)

def img_to_base64(file_path):
    """Reads a local image file and converts it to base64 for HTML."""
    try:
        with open(file_path, "rb") as f:
            data = f.read()
        return base64.b64encode(data).decode()
    except FileNotFoundError:
        return None

def remove_pantry_item(index):
    """Removes an item from the pantry list."""
    if 0 <= index < len(st.session_state.pantry):
        removed = st.session_state.pantry.pop(index)
        save_data() # Save changes
        st.toast(f"Removed {removed['item']}")
        st.rerun()

def dismiss_notification(index):
    """Removes a health notification."""
    if 0 <= index < len(st.session_state.health_notifications):
        st.session_state.health_notifications.pop(index)
        st.rerun()

def dismiss_ai_suggestion(item_name):
    """Adds item to dismissed list so it doesn't show in suggestions."""
    if item_name not in st.session_state.dismissed_suggestions:
        st.session_state.dismissed_suggestions.append(item_name)
        save_data() # Save change immediately
    st.rerun()

def prefill_form(item_name):
    """Sets the form input to the selected item."""
    st.session_state.form_prefill = item_name

def process_add_request(item, qty, unit, expiry):
    """Checks for health status before committing."""
    clean_name = item.lower().strip()
    
    if clean_name in HEALTHY_SUBS_DB:
        # Trigger the decision UI
        st.session_state.pending_decision = {
            "item": item,
            "qty": qty,
            "unit": unit,
            "expiry": expiry,
            "alt": HEALTHY_SUBS_DB[clean_name]
        }
        st.rerun()
    else:
        # Safe to add directly
        commit_to_pantry(item, qty, unit, expiry)

def commit_to_pantry(item, qty, unit, expiry, is_unhealthy_choice=False):
    today = date.today()
    
    # Add to main Unified Inventory
    st.session_state.pantry.append({
        "item": item,
        "quantity": qty,
        "unit": unit,
        "expiry": expiry,
        "purchase_date": today
    })
    
    # Log for AI
    key = item.lower()
    if key in st.session_state.purchase_logs:
        st.session_state.purchase_logs[key].append(today)
        st.session_state.purchase_logs[key].sort()
    else:
        st.session_state.purchase_logs[key] = [today]
    
    # If user buys the item, remove it from dismissed list (reset suggestions)
    if key in st.session_state.dismissed_suggestions:
        st.session_state.dismissed_suggestions.remove(key)

    # If user insisted on unhealthy choice, add to notification list
    if is_unhealthy_choice:
        better_option = HEALTHY_SUBS_DB.get(item.lower(), "healthier option")
        st.session_state.health_notifications.append({
            "item": item,
            "alt": better_option
        })

    # Save Data
    save_data()
    
    # Reset States
    st.session_state.pending_decision = None
    st.session_state.form_prefill = "" 
    st.success(f"Successfully added {item}")
    st.rerun()

# 4. Main Application
def main():
    # Page icon
    icon_path = "Grocery.png"
    page_icon = icon_path if os.path.exists(icon_path) else "🛒"

    st.set_page_config(page_title="LUNA Grocery Manager", page_icon=page_icon, layout="wide")
    init_state()

    # --- CUSTOM CSS STYLING ---
    st.markdown("""
        <style>
        /* HIDE STREAMLIT TOP BAR AND DEPLOY BUTTON */
        header[data-testid="stHeader"] {
            display: none;
        }
        /* HIDE FOOTER (Optional) */
        footer {
            display: none;
        }

        /* Main Title Color */
        h1 { color: #2E7D32; font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; text-align: center; } 
        
        /* Main Background Color */
        .stApp {
            background-color: #F0F4C3;
        }

        /* Section Headers */
        h3 { color: #1B5E20; border-bottom: 2px solid #A5D6A7; padding-bottom: 5px; font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;}

        /* AI Suggestion Cards (Sidebar) */
        .ai-card {
            background-color: #F9FBE7;
            padding: 15px;
            border-radius: 8px;
            border-left: 5px solid #8BC34A;
            margin-bottom: 10px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.12);
        }
        
        /* Status Badges */
        .badge-fresh { background-color: #E8F5E9; color: #2E7D32; padding: 4px 10px; border-radius: 4px; font-size: 0.85em; font-weight: 600; border: 1px solid #C8E6C9; }
        .badge-soon { background-color: #FFFDE7; color: #F9A825; padding: 4px 10px; border-radius: 4px; font-size: 0.85em; font-weight: 600; border: 1px solid #FFF59D; }
        .badge-expired { background-color: #FFEBEE; color: #C62828; padding: 4px 10px; border-radius: 4px; font-size: 0.85em; font-weight: 600; border: 1px solid #FFCDD2; }

        /* Table Header */
        .table-header { font-weight: bold; background-color: #ECEFF1; padding: 10px; border-radius: 6px; margin-bottom: 10px; color: #37474F; }

        /* Hover Effect for Remove Buttons */
        button[kind="secondary"]:hover {
            border-color: #D32F2F !important;
            color: #D32F2F !important;
            background-color: #FFEBEE !important;
        }
        </style>
    """, unsafe_allow_html=True)

    # HEADER SECTION WITH LOGO CENTERED 
    # Attempt to load local logo, fallback to URL if missing
    local_logo = img_to_base64("Grocery.png")
    logo_src = f"data:image/png;base64,{local_logo}" if local_logo else "https://cdn-icons-png.flaticon.com/512/2276/2276931.png"

    st.markdown(f"""
        <div style="text-align: center;">
            <img src="{logo_src}" width="80" style="margin-bottom: 10px;">
            <h1 style="margin-top: 0; color: #2E7D32;">LUNA Grocery Manager</h1>
        </div>
    """, unsafe_allow_html=True)

    

    # AI Suggestions
    with st.sidebar:
        st.header("Restock Suggestions")
        st.caption("Generated based on purchase history and shelf life.")
        
        today = date.today()
        suggestions = []

        # 1. Logic for Missing/Out-of-Stock Items
        pantry_items_lower = [p['item'].lower() for p in st.session_state.pantry]
        
        for item_key, dates in st.session_state.purchase_logs.items():
            # Skip if dismissed
            if item_key in st.session_state.dismissed_suggestions:
                continue
            
            # Check if missing from pantry
            if item_key not in pantry_items_lower:
                reason = "Out of Stock" # Default
                
                if dates:
                    # Calculate Frequency & Last Purchase
                    last_bought = sorted(dates)[-1]
                    days_since = (today - last_bought).days
                    freq = calculate_frequency(dates)
                    
                    # Logic A: "Purchased last week" (6-8 days ago)
                    if 6 <= days_since <= 8:
                        reason = "Purchased last week - Add again?"
                    
                    # Logic B: "Frequently added" (Early Suggestion)
                    # If user buys it very often (e.g. cycle < 5 days) suggest early
                    elif freq is not None and freq <= 5:
                        reason = "Frequent Item - Add early?"
                    
                    # Logic C: Routine based on Average Cycle
                    elif freq is not None and days_since >= freq:
                        reason = "Routine Restock Due"

                suggestions.append({"item": item_key, "reason": reason})

        # 2. Logic for Expired Items
        for p in st.session_state.pantry:
            if p['expiry'] < today:
                if not any(s['item'] == p['item'].lower() for s in suggestions):
                    if p['item'].lower() not in st.session_state.dismissed_suggestions:
                        suggestions.append({"item": p['item'].lower(), "reason": "Expired"})

        if suggestions:
            for s in suggestions:
                # Custom HTML Card for Styling
                st.markdown(f"""
                <div class="ai-card">
                    <strong>{s['item'].title()}</strong><br>
                    <span style="font-size:0.85em; color: #555;">Status: {s['reason']}</span>
                </div>
                """, unsafe_allow_html=True)
                
                # Buttons: Add and Dismiss
                col_add, col_dismiss = st.columns([3.5, 3.5]) 
                with col_add:
                    if st.button("Add to List", key=f"ai_add_{s['item']}", help=f"Prefill form with {s['item']}"):
                         prefill_form(s['item'].title())
                with col_dismiss:
                    if st.button("Dismiss", key=f"ai_dismiss_{s['item']}", help="Remove suggestion"):
                        dismiss_ai_suggestion(s['item'])
        else:
            st.info("No restock suggestions available.")

    # --- MAIN LAYOUT ---
    col_form, col_list = st.columns([1, 2], gap="large")

    # LEFT: Add Product / Health Check ===
    with col_form:
        st.subheader("Add New Product")
        
        # CHECK: Is there a pending health decision?
        pending = st.session_state.pending_decision
        
        if pending:
            with st.container(border=True):
                st.warning("**Health Recommendation Alert**")
                st.write(f"The item **{pending['item']}** is categorized as unhealthy.")
                st.info(f"Suggested Alternative: **{pending['alt']}**")
                
                c_switch, c_cont = st.columns(2)
                with c_switch:
                    if st.button("Switch Item", use_container_width=True, type="primary"):
                        # Commit the ALTERNATIVE
                        commit_to_pantry(pending['alt'], pending['qty'], pending['unit'], pending['expiry'], is_unhealthy_choice=False)
                with c_cont:
                    if st.button("Keep Original", use_container_width=True):
                        # Commit the ORIGINAL (Unhealthy)
                        commit_to_pantry(pending['item'], pending['qty'], pending['unit'], pending['expiry'], is_unhealthy_choice=True)

        else:
            # NORMAL FORM
            with st.container(border=True):
                with st.form("inventory_form", border=False):
                    i_name = st.text_input("Product Name", value=st.session_state.form_prefill)
                    i_expiry = st.date_input("Expiry Date", min_value=date.today())
                    
                    c1, c2 = st.columns(2)
                    with c1:
                        i_qty = st.number_input("Quantity", min_value=0.1, value=1.0, step=0.5)
                    with c2:
                        i_unit = st.selectbox("Unit", UNITS)
                    
                    st.write("")
                    submitted = st.form_submit_button("Add to Inventory", use_container_width=True, type="primary")

                    if submitted and i_name:
                        process_add_request(i_name, i_qty, i_unit, i_expiry)

        # Health Tips List
        if st.session_state.health_notifications:
            st.markdown("---")
            st.subheader("Health Recommendations")
            
            for i, note in enumerate(st.session_state.health_notifications):
                with st.container(border=True):
                    st.info(f"Recommendation: Consider substituting **{note['item']}** with **{note['alt']}** in future purchases.")
                    if st.button("Dismiss Tip", key=f"note_{i}", help="Remove this notification"):
                        dismiss_notification(i)

    # RIGHT: Unified Inventory List
    with col_list:
        st.subheader("Current Inventory")
        
        if not st.session_state.pantry:
            st.info("Inventory is currently empty.")
        else:
            # Sort by Expiry Date
            sorted_pantry = sorted(list(enumerate(st.session_state.pantry)), key=lambda x: x[1]['expiry'])

            # Header Row with Background
            with st.container():
                st.markdown('<div class="table-header">', unsafe_allow_html=True)
                # Adjusted column weights for perfect button alignment
                h1, h2, h3, h4 = st.columns([3, 2, 2.5, 1.2])
                h1.markdown("Product")
                h2.markdown("Quantity")
                h3.markdown("Expiry Status")
                h4.markdown("Action")
                st.markdown('</div>', unsafe_allow_html=True)

            today = date.today()

            for original_index, product in sorted_pantry:
                days_left = (product['expiry'] - today).days
                
                # Determine Badge Class
                if days_left < 0:
                    status_text = "Expired"
                    badge_class = "badge-expired"
                elif 0 <= days_left <= 3:
                    status_text = "Expiring Soon"
                    badge_class = "badge-soon"
                else:
                    status_text = "Fresh"
                    badge_class = "badge-fresh"

                # Row Layout
                # Matches header weights: [3, 2, 2.5, 1.2]
                c1, c2, c3, c4 = st.columns([3, 2, 2.5, 1.2])
                
                with c1:
                    st.write(f"**{product['item'].title()}**")
                
                with c2:
                    st.write(f"{product['quantity']} {product['unit']}")
                
                with c3:
                    # Using Custom HTML Badge
                    st.markdown(f"""
                        <span class="{badge_class}">{status_text}</span> 
                        <span style="font-size:0.8em; color:#666; margin-left:5px;">{product['expiry'].strftime('%m-%d')}</span>
                    """, unsafe_allow_html=True)
                
                with c4:
                    # Using "secondary" type for outline style, easy to style with CSS
                    if st.button("Delete", key=f"rm_btn_{original_index}", help="Remove item from inventory", type="secondary"):
                        remove_pantry_item(original_index)
                
                st.markdown("<hr style='margin: 4px 0; opacity: 0.1;'>", unsafe_allow_html=True)

if __name__ == "__main__":
    main()