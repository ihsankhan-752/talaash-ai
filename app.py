import os
import re
from typing import List, Optional
import streamlit as st
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from tavily import TavilyClient
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()


def get_secret(key: str) -> Optional[str]:
    val = os.getenv(key)
    if val:
        return val
    try:
        return st.secrets.get(key)
    except Exception:
        return None


# --- Page Config ---
st.set_page_config(
    page_title="TalaashAI — Smart PKR Deal & Product Finder",
    page_icon="🏷️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Commerce-Focused Dark UI Styling ---
st.markdown(
    """
    <style>
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        [data-testid="stToolbar"] {display: none !important;}
        [data-testid="stDecoration"] {display: none !important;}
        [data-testid="stStatusWidget"] {display: none !important;}
        header[data-testid="stHeader"] {background: transparent !important;}

        .stApp {
            background-color: #0A0C10;
            color: #F8FAFC;
        }
        [data-testid="stSidebar"] {
            background-color: #0F131A;
            border-right: 1px solid #1E2533;
        }
        .main .block-container {
            max-width: 1080px;
            padding-top: 1.75rem;
            padding-bottom: 4rem;
        }

        .hero-banner {
            background: linear-gradient(120deg, #131824 0%, #1C1917 55%, #271E12 100%);
            border: 1px solid #2E2A24;
            border-radius: 16px;
            padding: 1.75rem 2rem;
            margin-bottom: 1.5rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 1.5rem;
        }
        .pkr-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
            background: rgba(245, 158, 11, 0.14);
            border: 1px solid rgba(245, 158, 11, 0.4);
            color: #FBBF24;
            font-size: 0.76rem;
            font-weight: 700;
            letter-spacing: 0.05em;
            padding: 0.25rem 0.75rem;
            border-radius: 999px;
            margin-bottom: 0.65rem;
        }
        .hero-title {
            font-size: 2rem;
            font-weight: 800;
            color: #FFFFFF;
            margin: 0 0 0.35rem 0;
            letter-spacing: -0.02em;
        }
        .hero-desc {
            font-size: 0.96rem;
            color: #94A3B8;
            margin: 0;
        }
        .hero-stat-box {
            background: rgba(10, 12, 16, 0.65);
            border: 1px solid #2D3548;
            border-radius: 12px;
            padding: 0.9rem 1.2rem;
            min-width: 215px;
            text-align: left;
        }
        .hero-stat-label {
            font-size: 0.75rem;
            color: #94A3B8;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }
        .hero-stat-val {
            font-size: 1.15rem;
            font-weight: 700;
            color: #34D399;
            margin-top: 0.15rem;
        }

        .deal-card {
            background-color: #12161F;
            border: 1px solid #1F2737;
            border-radius: 14px;
            padding: 1.35rem;
            height: 100%;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            transition: border-color 0.2s ease;
        }
        .deal-card:hover {
            border-color: #F59E0B;
        }
        .deal-tag {
            display: inline-block;
            background: rgba(16, 185, 129, 0.14);
            color: #34D399;
            border: 1px solid rgba(16, 185, 129, 0.35);
            font-size: 0.72rem;
            font-weight: 700;
            padding: 0.2rem 0.6rem;
            border-radius: 6px;
            margin-bottom: 0.65rem;
        }
        .deal-title {
            font-size: 1.02rem;
            font-weight: 700;
            color: #F8FAFC;
            margin: 0 0 0.4rem 0;
            line-height: 1.35;
        }
        .deal-price {
            font-size: 1.32rem;
            font-weight: 800;
            color: #FBBF24;
            margin: 0.25rem 0;
        }
        .deal-store {
            font-size: 0.82rem;
            color: #94A3B8;
            margin-bottom: 0.75rem;
        }
        .deal-highlights {
            font-size: 0.86rem;
            color: #CBD5E1;
            line-height: 1.5;
            margin-bottom: 1rem;
        }
        .deal-link {
            display: block;
            text-align: center;
            background-color: #1E2636;
            border: 1px solid #334155;
            color: #F8FAFC !important;
            text-decoration: none;
            font-weight: 600;
            font-size: 0.85rem;
            padding: 0.55rem 0.75rem;
            border-radius: 8px;
        }
        .deal-link:hover {
            background-color: #F59E0B;
            color: #0A0C10 !important;
            border-color: #F59E0B;
        }

        .verdict-box {
            background-color: #12161F;
            border-left: 4px solid #F59E0B;
            border-top: 1px solid #1F2737;
            border-right: 1px solid #1F2737;
            border-bottom: 1px solid #1F2737;
            border-radius: 10px;
            padding: 1.25rem 1.5rem;
            margin-top: 1.25rem;
            line-height: 1.65;
        }

        .stTextInput > div > div > input {
            background-color: #12161F;
            border: 1px solid #2A3447;
            color: #F8FAFC;
            border-radius: 10px;
            padding: 0.75rem 1rem;
            font-size: 0.98rem;
        }
        .stTextInput > div > div > input:focus {
            border-color: #F59E0B;
            box-shadow: 0 0 0 1px #F59E0B;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def format_pkr(amount: int | float) -> str:
    return f"Rs. {int(amount):,}"


def parse_pkr_from_query(text: str) -> Optional[int]:
    """Extract Pakistani budget phrases like '4 lac', '2.5 lakh', '85k', or 'under 350000'."""
    lowered = text.lower().replace(",", "")

    lac_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:lac|lacs|lakh|lakhs)\b", lowered)
    if lac_match:
        return int(float(lac_match.group(1)) * 100_000)

    crore_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:crore|crores)\b", lowered)
    if crore_match:
        return int(float(crore_match.group(1)) * 10_000_000)

    k_match = re.search(r"(\d+(?:\.\d+)?)\s*k\b", lowered)
    if k_match:
        return int(float(k_match.group(1)) * 1_000)

    num_match = re.search(r"(?:under|below|max|budget|rs\.?|pkr)\s*(\d{4,7})\b", lowered)
    if num_match:
        return int(num_match.group(1))

    return None


# --- Structured Output Models ---
class DealItem(BaseModel):
    badge: str = Field(description="Short tag like '🏆 BEST VALUE', '⚡ TOP LISTING', or '💎 SPEC MATCH'")
    title: str = Field(description="Exact product model & specs found in search results")
    price_pkr: int = Field(description="Price in Pakistani Rupees (integer). Estimate from snippet if needed, 0 if unknown")
    store: str = Field(description="Pakistani store or marketplace name (e.g., PakLap, CZone, PriceOye, Daraz, OLX)")
    payment_note: str = Field(description="Short availability/condition note (e.g., 'Brand New • Warranty' or 'Used • Verified')")
    highlights: str = Field(description="Key specs (RAM, SSD, chip, condition) in 1-2 crisp sentences")
    url: str = Field(description="Exact direct URL from the provided search results — never invent a URL")


class DealSearchResponse(BaseModel):
    deals: List[DealItem] = Field(description="Up to 3 relevant real product listings matching the query and budget")
    verdict: str = Field(description="Practical Pakistani buyer advice summarizing market prices and what to check")


# --- Live PKR Deal Search Engine ---
def find_pkr_deals(query: str, max_budget_pkr: int, city: str, category: str) -> dict:
    google_key = get_secret("GOOGLE_API_KEY")
    tavily_key = get_secret("TAVILY_API_KEY")

    if not google_key or not tavily_key:
        raise ValueError("Missing GOOGLE_API_KEY or TAVILY_API_KEY in .env or Streamlit Secrets.")

    tavily = TavilyClient(api_key=tavily_key)

    city_filter = "" if city == "All Pakistan" else f" {city}"
    search_query = f"{query} price in Pakistan PKR under {max_budget_pkr}{city_filter} buy online"

    search_resp = tavily.search(
        query=search_query,
        search_depth="advanced",
        max_results=8,
        include_domains=[
            "paklap.pk",
            "czone.com.pk",
            "priceoye.pk",
            "daraz.pk",
            "telemart.pk",
            "mega.pk",
            "shophive.com",
            "galaxy.pk",
            "apple.com",
            "olx.com.pk",
            "whatmobile.com.pk",
        ],
    )

    results = search_resp.get("results", [])
    # Fallback broader Pakistan search if domain-restricted search returns too few hits
    if len(results) < 3:
        broad_resp = tavily.search(
            query=f"{query} price in Pakistan PKR{city_filter}",
            search_depth="advanced",
            max_results=8,
        )
        results.extend(broad_resp.get("results", []))

    formatted_sources = "\n\n".join(
        f"Title: {r.get('title')}\nURL: {r.get('url')}\nSnippet: {r.get('content')}"
        for r in results
    )

    llm = ChatGoogleGenerativeAI(
        api_key=google_key,
        model="gemini-3.5-flash-lite",
        temperature=0,
    )
    structured_llm = llm.with_structured_output(DealSearchResponse)

    prompt = f"""You are TalaashAI, Pakistan's smart product and deal discovery assistant.
User Query: "{query}"
Maximum Budget: Rs. {max_budget_pkr:,} PKR
Preferred City: {city}
Category: {category}

Analyze ONLY the live Pakistani search results below and extract up to 3 real, relevant product listings that match "{query}" within or closest to Rs. {max_budget_pkr:,} PKR.
Rules:
1. ONLY include products that actually match the requested item (e.g., if user asks for MacBook M3 Pro, ONLY return MacBook M3 Pro listings — never unrelated accessories).
2. Use the EXACT `URL` provided in the search results for each item. Never fabricate or guess URLs.
3. Convert prices accurately into integer PKR (remember: 1 lac / lakh = 100,000 PKR). If a listing shows a price above budget because the item typically costs more in Pakistan, still show its real market price and explain honestly in `verdict`.

Live Search Results:
{formatted_sources}
"""

    parsed: DealSearchResponse = structured_llm.invoke(prompt)
    return {
        "deals": [d.model_dump() for d in parsed.deals],
        "verdict": parsed.verdict,
    }


# --- Session State ---
if "deal_results" not in st.session_state:
    st.session_state.deal_results = None
if "active_query" not in st.session_state:
    st.session_state.active_query = ""
if "search_box" not in st.session_state:
    st.session_state.search_box = ""
if "budget_pkr" not in st.session_state:
    st.session_state.budget_pkr = 150000
if "recent_searches" not in st.session_state:
    st.session_state.recent_searches = []


def apply_preset(query_text: str, budget_val: int):
    st.session_state.search_box = query_text
    st.session_state.budget_pkr = budget_val


# --- Sidebar: PKR Budget & Local Filters ---
with st.sidebar:
    st.markdown("## 🏷️ TalaashAI")
    st.caption("Pakistan's AI Deal & Price Comparison Engine")

    st.divider()
    st.markdown("#### 💰 Max Budget (PKR)")
    budget_pkr = st.number_input(
        "Maximum Budget in Rs.",
        min_value=500,
        max_value=5000000,
        step=5000,
        key="budget_pkr",
        label_visibility="collapsed",
    )
    st.caption(f"Selected ceiling: **{format_pkr(budget_pkr)}**")

    st.markdown("#### 📍 Delivery City")
    city = st.selectbox(
        "City",
        ["All Pakistan", "Islamabad / Rawalpindi", "Lahore", "Karachi", "Peshawar", "Faisalabad"],
        label_visibility="collapsed",
    )

    st.markdown("#### 🗂️ Category")
    category = st.selectbox(
        "Category",
        ["All Categories", "Laptops & MacBooks", "Smartphones & Tech", "Home Appliances", "Fashion & Lifestyle"],
        label_visibility="collapsed",
    )

    st.divider()
    st.markdown("#### 🔥 Popular PKR Searches")
    quick_deals = [
        ("💻", "MacBook Pro M3 under 4 Lac", "MacBook Pro M3", 400000),
        ("📱", "iPhone 15 Pro PTA / Non-PTA", "iPhone 15 Pro", 320000),
        ("🎧", "ANC Earbuds under Rs. 10,000", "Wireless ANC earbuds", 10000),
        ("🖥️", "27-inch IPS Monitor under 65k", "27 inch IPS monitor", 65000),
    ]
    for icon, btn_label, q_str, b_amt in quick_deals:
        st.button(
            f"{icon}  {btn_label}",
            on_click=apply_preset,
            args=(q_str, b_amt),
            use_container_width=True,
        )

    if st.session_state.recent_searches:
        st.divider()
        st.markdown("#### 🕘 Recent Lookups")
        for idx, past in enumerate(reversed(st.session_state.recent_searches[-5:])):
            if st.button(
                f"🏷️ {past['query'][:22]} ({format_pkr(past['budget'])})",
                key=f"rec_{idx}",
                use_container_width=True,
            ):
                st.session_state.active_query = past["query"]
                st.session_state.search_box = past["query"]
                st.session_state.deal_results = past["data"]
                st.rerun()

# --- Hero Banner ---
st.markdown(
    f"""
    <div class="hero-banner">
        <div>
            <div class="pkr-pill">🇵🇰 LIVE PKR PRICE INTELLIGENCE</div>
            <h1 class="hero-title">Find the Best Deals Across Pakistan.</h1>
            <p class="hero-desc">Search naturally (e.g., “MacBook M3 Pro under 4 lac”) to compare live Pakistani store prices and direct product links.</p>
        </div>
        <div class="hero-stat-box">
            <div class="hero-stat-label">Active Budget Cap</div>
            <div class="hero-stat-val">{format_pkr(budget_pkr)}</div>
            <div style="font-size:0.78rem; color:#94A3B8; margin-top:0.2rem;">📍 {city}</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- Search Bar + Budget Quick Chips ---
col_search, col_btn = st.columns([4.4, 1.2])
with col_search:
    query = st.text_input(
        "Product or deal query",
        key="search_box",
        placeholder="🔍  Try: MacBook M3 Pro under 4 lac, Samsung S24 Ultra, RTX 4060 Laptop...",
        label_visibility="collapsed",
    )
with col_btn:
    find_btn = st.button("🏷️ Find Deals", type="primary", use_container_width=True)

tier = st.pills(
    "Quick Budget Tier",
    options=["Under Rs. 15,000", "Under Rs. 50,000", "Under 1.5 Lac", "Under 4 Lac"],
    label_visibility="collapsed",
)
if tier:
    tier_map = {
        "Under Rs. 15,000": 15000,
        "Under Rs. 50,000": 50000,
        "Under 1.5 Lac": 150000,
        "Under 4 Lac": 400000,
    }
    if st.session_state.budget_pkr != tier_map[tier]:
        st.session_state.budget_pkr = tier_map[tier]
        st.rerun()

# --- Run Live Deal Search ---
if find_btn:
    if not query.strip():
        st.warning("⚠️ Enter a product name or category to compare PKR prices.")
    else:
        detected_budget = parse_pkr_from_query(query)
        effective_budget = detected_budget if detected_budget else budget_pkr
        if detected_budget and detected_budget != st.session_state.budget_pkr:
            st.session_state.budget_pkr = detected_budget

        with st.spinner(f"🏷️ Scanning live Pakistani stores for '{query.strip()}' (Budget: {format_pkr(effective_budget)})..."):
            res = find_pkr_deals(query.strip(), effective_budget, city, category)
            st.session_state.deal_results = res
            st.session_state.active_query = query.strip()
            st.session_state.recent_searches.append({
                "query": query.strip(),
                "budget": effective_budget,
                "data": res,
            })
            st.rerun()

# --- Render 3-Column Deal Comparison Cards ---
if st.session_state.deal_results:
    res = st.session_state.deal_results
    st.divider()

    hdr_l, hdr_r = st.columns([4.5, 1])
    with hdr_l:
        st.subheader(f"Live PKR Matches for “{st.session_state.active_query}”")
    with hdr_r:
        if st.button("🔄 Reset", use_container_width=True):
            st.session_state.deal_results = None
            st.session_state.active_query = ""
            st.session_state.search_box = ""
            st.rerun()

    deals = res.get("deals", [])
    if deals:
        cols = st.columns(len(deals))
        for idx, deal in enumerate(deals):
            with cols[idx]:
                price_display = (
                    format_pkr(deal["price_pkr"])
                    if deal.get("price_pkr") and deal["price_pkr"] > 0
                    else "Check Store Price"
                )
                st.markdown(
                    f"""
                    <div class="deal-card">
                        <div>
                            <span class="deal-tag">{deal['badge']}</span>
                            <div class="deal-title">{deal['title']}</div>
                            <div class="deal-price">{price_display}</div>
                            <div class="deal-store">🏪 {deal['store']} • {deal['payment_note']}</div>
                            <div class="deal-highlights">{deal['highlights']}</div>
                        </div>
                        <a class="deal-link" href="{deal['url']}" target="_blank">Open Listing →</a>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    if res.get("verdict"):
        st.markdown(
            f'<div class="verdict-box">{res["verdict"]}</div>',
            unsafe_allow_html=True,
        )