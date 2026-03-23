#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Mar 16 21:28:45 2026

@author: muthusankar
"""
from __future__ import annotations
import pandas as pd
import numpy as np
import os
import time
import dotenv
import ast
import base64
from pathlib import Path
from sqlalchemy.sql import text
from datetime import datetime, timedelta
from typing import Dict, Any, Union, Optional, List, Literal
from sqlalchemy import create_engine, Engine
from pydantic_ai import Agent, RunContext
from pydantic_ai.exceptions import ModelRetry
from pydantic_ai.output import PromptedOutput
from pydantic_ai.providers.openai import OpenAIProvider

from dataclasses import dataclass
import re
from pydantic import BaseModel, Field, validator, field_validator
import json
import regex

from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.ollama import OllamaProvider


PROJECT_DIR = Path(__file__).resolve().parent
dotenv.load_dotenv(PROJECT_DIR / ".env")
dotenv.load_dotenv(PROJECT_DIR.parent / ".env")

USE_OLLAMA=False

udacity_openai_api_key = os.getenv("UDACITY_OPENAI_API_KEY")
openai_api_key = udacity_openai_api_key or os.getenv("OPENAI_API_KEY")
if not USE_OLLAMA and not openai_api_key:
    raise ValueError("Set UDACITY_OPENAI_API_KEY or OPENAI_API_KEY before running this script.")
    
if USE_OLLAMA:
    llm_model = OpenAIChatModel(
    #    model_name="phi3-q4",    
        model_name="llama4:scout", 
        # model_name = "qwen-coder-7b",
        provider=OllamaProvider(base_url='http://localhost:11434/v1')
    )
else:
    provider_kwargs = {"api_key": openai_api_key}
    if udacity_openai_api_key:
        provider_kwargs["base_url"] = "https://openai.vocareum.com/v1"

    llm_model = OpenAIChatModel(
        "gpt-5-nano",
        #"gpt-4o-mini"
        provider=OpenAIProvider(**provider_kwargs),
    )


# Create an SQLite database
db_engine = create_engine(f"sqlite:///{PROJECT_DIR / 'munder_difflin.db'}")

# List containing the different kinds of papers 
paper_supplies = [
    # Paper Types (priced per sheet unless specified)
    {"item_name": "A4 paper",                         "category": "paper",        "unit_price": 0.05},
    {"item_name": "Letter-sized paper",              "category": "paper",        "unit_price": 0.06},
    {"item_name": "Cardstock",                        "category": "paper",        "unit_price": 0.15},
    {"item_name": "Colored paper",                    "category": "paper",        "unit_price": 0.10},
    {"item_name": "Glossy paper",                     "category": "paper",        "unit_price": 0.20},
    {"item_name": "Matte paper",                      "category": "paper",        "unit_price": 0.18},
    {"item_name": "Recycled paper",                   "category": "paper",        "unit_price": 0.08},
    {"item_name": "Eco-friendly paper",               "category": "paper",        "unit_price": 0.12},
    {"item_name": "Poster paper",                     "category": "paper",        "unit_price": 0.25},
    {"item_name": "Banner paper",                     "category": "paper",        "unit_price": 0.30},
    {"item_name": "Kraft paper",                      "category": "paper",        "unit_price": 0.10},
    {"item_name": "Construction paper",               "category": "paper",        "unit_price": 0.07},
    {"item_name": "Wrapping paper",                   "category": "paper",        "unit_price": 0.15},
    {"item_name": "Glitter paper",                    "category": "paper",        "unit_price": 0.22},
    {"item_name": "Decorative paper",                 "category": "paper",        "unit_price": 0.18},
    {"item_name": "Letterhead paper",                 "category": "paper",        "unit_price": 0.12},
    {"item_name": "Legal-size paper",                 "category": "paper",        "unit_price": 0.08},
    {"item_name": "Crepe paper",                      "category": "paper",        "unit_price": 0.05},
    {"item_name": "Photo paper",                      "category": "paper",        "unit_price": 0.25},
    {"item_name": "Uncoated paper",                   "category": "paper",        "unit_price": 0.06},
    {"item_name": "Butcher paper",                    "category": "paper",        "unit_price": 0.10},
    {"item_name": "Heavyweight paper",                "category": "paper",        "unit_price": 0.20},
    {"item_name": "Standard copy paper",              "category": "paper",        "unit_price": 0.04},
    {"item_name": "Bright-colored paper",             "category": "paper",        "unit_price": 0.12},
    {"item_name": "Patterned paper",                  "category": "paper",        "unit_price": 0.15},  

    # Product Types (priced per unit)
    {"item_name": "Paper plates",                     "category": "product",      "unit_price": 0.10},  # per plate
    {"item_name": "Paper cups",                       "category": "product",      "unit_price": 0.08},  # per cup
    {"item_name": "Paper napkins",                    "category": "product",      "unit_price": 0.02},  # per napkin
    {"item_name": "Disposable cups",                  "category": "product",      "unit_price": 0.10},  # per cup
    {"item_name": "Table covers",                     "category": "product",      "unit_price": 1.50},  # per cover
    {"item_name": "Envelopes",                        "category": "product",      "unit_price": 0.05},  # per envelope
    {"item_name": "Sticky notes",                     "category": "product",      "unit_price": 0.03},  # per sheet
    {"item_name": "Notepads",                         "category": "product",      "unit_price": 2.00},  # per pad
    {"item_name": "Invitation cards",                 "category": "product",      "unit_price": 0.50},  # per card
    {"item_name": "Flyers",                           "category": "product",      "unit_price": 0.15},  # per flyer
    {"item_name": "Party streamers",                  "category": "product",      "unit_price": 0.05},  # per roll
    {"item_name": "Decorative adhesive tape (washi tape)", "category": "product", "unit_price": 0.20},  # per roll
    {"item_name": "Paper party bags",                 "category": "product",      "unit_price": 0.25},  # per bag
    {"item_name": "Name tags with lanyards",          "category": "product",      "unit_price": 0.75},  # per tag
    {"item_name": "Presentation folders",             "category": "product",      "unit_price": 0.50},  # per folder

    # Large-format items (priced per unit)
    {"item_name": "Large poster paper (24x36 inches)", "category": "large_format", "unit_price": 1.00},
    {"item_name": "Rolls of banner paper (36-inch width)", "category": "large_format", "unit_price": 2.50},

    # Specialty papers
    {"item_name": "100 lb cover stock",               "category": "specialty",    "unit_price": 0.50},
    {"item_name": "80 lb text paper",                 "category": "specialty",    "unit_price": 0.40},
    {"item_name": "250 gsm cardstock",                "category": "specialty",    "unit_price": 0.30},
    {"item_name": "220 gsm poster paper",             "category": "specialty",    "unit_price": 0.35},
]

# Given below are some utility functions you can use to implement your multi-agent system

def generate_sample_inventory(paper_supplies: list, coverage: float = 0.4, seed: int = 137) -> pd.DataFrame:
    """
    Generate inventory for exactly a specified percentage of items from the full paper supply list.

    This function randomly selects exactly `coverage` × N items from the `paper_supplies` list,
    and assigns each selected item:
    - a random stock quantity between 200 and 800,
    - a minimum stock level between 50 and 150.

    The random seed ensures reproducibility of selection and stock levels.

    Args:
        paper_supplies (list): A list of dictionaries, each representing a paper item with
                               keys 'item_name', 'category', and 'unit_price'.
        coverage (float, optional): Fraction of items to include in the inventory (default is 0.4, or 40%).
        seed (int, optional): Random seed for reproducibility (default is 137).

    Returns:
        pd.DataFrame: A DataFrame with the selected items and assigned inventory values, including:
                      - item_name
                      - category
                      - unit_price
                      - current_stock
                      - min_stock_level
    """
    # Ensure reproducible random output
    np.random.seed(seed)

    # Calculate number of items to include based on coverage
    num_items = int(len(paper_supplies) * coverage)

    # Randomly select item indices without replacement
    selected_indices = np.random.choice(
        range(len(paper_supplies)),
        size=num_items,
        replace=False
    )

    # Extract selected items from paper_supplies list
    selected_items = [paper_supplies[i] for i in selected_indices]

    # Construct inventory records
    inventory = []
    for item in selected_items:
        inventory.append({
            "item_name": item["item_name"],
            "category": item["category"],
            "unit_price": item["unit_price"],
            "current_stock": np.random.randint(200, 800),  # Realistic stock range
            "min_stock_level": np.random.randint(50, 150)  # Reasonable threshold for reordering
        })

    # Return inventory as a pandas DataFrame
    return pd.DataFrame(inventory)

def init_database(db_engine: Engine, seed: int = 137) -> Engine:    
    """
    Set up the Munder Difflin database with all required tables and initial records.

    This function performs the following tasks:
    - Creates the 'transactions' table for logging stock orders and sales
    - Loads customer inquiries from 'quote_requests.csv' into a 'quote_requests' table
    - Loads previous quotes from 'quotes.csv' into a 'quotes' table, extracting useful metadata
    - Generates a random subset of paper inventory using `generate_sample_inventory`
    - Inserts initial financial records including available cash and starting stock levels

    Args:
        db_engine (Engine): A SQLAlchemy engine connected to the SQLite database.
        seed (int, optional): A random seed used to control reproducibility of inventory stock levels.
                              Default is 137.

    Returns:
        Engine: The same SQLAlchemy engine, after initializing all necessary tables and records.

    Raises:
        Exception: If an error occurs during setup, the exception is printed and raised.
    """
    try:
        # ----------------------------
        # 1. Create an empty 'transactions' table schema
        # ----------------------------
        transactions_schema = pd.DataFrame({
            "id": [],
            "item_name": [],
            "transaction_type": [],  # 'stock_orders' or 'sales'
            "units": [],             # Quantity involved
            "price": [],             # Total price for the transaction
            "transaction_date": [],  # ISO-formatted date
        })
        transactions_schema.to_sql("transactions", db_engine, if_exists="replace", index=False)

        # Set a consistent starting date
        initial_date = datetime(2025, 1, 1).isoformat()

        # ----------------------------
        # 2. Load and initialize 'quote_requests' table
        # ----------------------------
        quote_requests_df = pd.read_csv("quote_requests.csv")
        quote_requests_df["id"] = range(1, len(quote_requests_df) + 1)
        quote_requests_df.to_sql("quote_requests", db_engine, if_exists="replace", index=False)

        # ----------------------------
        # 3. Load and transform 'quotes' table
        # ----------------------------
        quotes_df = pd.read_csv("quotes.csv")
        quotes_df["request_id"] = range(1, len(quotes_df) + 1)
        quotes_df["order_date"] = initial_date

        # Unpack metadata fields (job_type, order_size, event_type) if present
        if "request_metadata" in quotes_df.columns:
            quotes_df["request_metadata"] = quotes_df["request_metadata"].apply(
                lambda x: ast.literal_eval(x) if isinstance(x, str) else x
            )
            quotes_df["job_type"] = quotes_df["request_metadata"].apply(lambda x: x.get("job_type", ""))
            quotes_df["order_size"] = quotes_df["request_metadata"].apply(lambda x: x.get("order_size", ""))
            quotes_df["event_type"] = quotes_df["request_metadata"].apply(lambda x: x.get("event_type", ""))

        # Retain only relevant columns
        quotes_df = quotes_df[[
            "request_id",
            "total_amount",
            "quote_explanation",    
            "order_date",
            "job_type",
            "order_size",
            "event_type"
        ]]
        quotes_df.to_sql("quotes", db_engine, if_exists="replace", index=False)

        # ----------------------------
        # 4. Generate inventory and seed stock
        # ----------------------------
        inventory_df = generate_sample_inventory(paper_supplies, seed=seed)

        # Seed initial transactions
        initial_transactions = []

        # Add a starting cash balance via a dummy sales transaction
        initial_transactions.append({
            "item_name": None,
            "transaction_type": "sales",
            "units": None,
            "price": 50000.0,
            "transaction_date": initial_date,
        })

        # Add one stock order transaction per inventory item
        for _, item in inventory_df.iterrows():
            initial_transactions.append({
                "item_name": item["item_name"],
                "transaction_type": "stock_orders",
                "units": item["current_stock"],
                "price": item["current_stock"] * item["unit_price"],
                "transaction_date": initial_date,
            })

        # Commit transactions to database
        pd.DataFrame(initial_transactions).to_sql("transactions", db_engine, if_exists="append", index=False)

        # Save the inventory reference table
        inventory_df.to_sql("inventory", db_engine, if_exists="replace", index=False)

        return db_engine

    except Exception as e:
        print(f"Error initializing database: {e}")
        raise

def create_transaction(
    item_name: str,
    transaction_type: str,
    quantity: int,
    price: float,
    date: Union[str, datetime],
) -> int:
    """
    This function records a transaction of type 'stock_orders' or 'sales' with a specified
    item name, quantity, total price, and transaction date into the 'transactions' table of the database.

    Args:
        item_name (str): The name of the item involved in the transaction.
        transaction_type (str): Either 'stock_orders' or 'sales'.
        quantity (int): Number of units involved in the transaction.
        price (float): Total price of the transaction.
        date (str or datetime): Date of the transaction in ISO 8601 format.

    Returns:
        int: The ID of the newly inserted transaction.

    Raises:
        ValueError: If `transaction_type` is not 'stock_orders' or 'sales'.
        Exception: For other database or execution errors.
    """
    try:
        # Convert datetime to ISO string if necessary
        date_str = date.isoformat() if isinstance(date, datetime) else date

        # Validate transaction type
        if transaction_type not in {"stock_orders", "sales"}:
            raise ValueError("Transaction type must be 'stock_orders' or 'sales'")

        # Prepare transaction record as a single-row DataFrame
        transaction = pd.DataFrame([{
            "item_name": item_name,
            "transaction_type": transaction_type,
            "units": quantity,
            "price": price,
            "transaction_date": date_str,
        }])

        # Insert the record into the database
        transaction.to_sql("transactions", db_engine, if_exists="append", index=False)

        # Fetch and return the ID of the inserted row
        result = pd.read_sql("SELECT last_insert_rowid() as id", db_engine)
        return int(result.iloc[0]["id"])

    except Exception as e:
        print(f"Error creating transaction: {e}")
        raise

def get_all_inventory(as_of_date: str) -> Dict[str, int]:
    """
    Retrieve a snapshot of available inventory as of a specific date.

    This function calculates the net quantity of each item by summing 
    all stock orders and subtracting all sales up to and including the given date.

    Only items with positive stock are included in the result.

    Args:
        as_of_date (str): ISO-formatted date string (YYYY-MM-DD) representing the inventory cutoff.

    Returns:
        Dict[str, int]: A dictionary mapping item names to their current stock levels.
    """
    # SQL query to compute stock levels per item as of the given date
    query = """
        SELECT
            item_name,
            SUM(CASE
                WHEN transaction_type = 'stock_orders' THEN units
                WHEN transaction_type = 'sales' THEN -units
                ELSE 0
            END) as stock
        FROM transactions
        WHERE item_name IS NOT NULL
        AND transaction_date <= :as_of_date
        GROUP BY item_name
        HAVING stock > 0
    """

    # Execute the query with the date parameter
    result = pd.read_sql(query, db_engine, params={"as_of_date": as_of_date})

    # Convert the result into a dictionary {item_name: stock}
    return dict(zip(result["item_name"], result["stock"]))

def get_stock_level(item_name: str, as_of_date: Union[str, datetime]) -> pd.DataFrame:
    """
    Retrieve the stock level of a specific item as of a given date.

    This function calculates the net stock by summing all 'stock_orders' and 
    subtracting all 'sales' transactions for the specified item up to the given date.

    Args:
        item_name (str): The name of the item to look up.
        as_of_date (str or datetime): The cutoff date (inclusive) for calculating stock.

    Returns:
        pd.DataFrame: A single-row DataFrame with columns 'item_name' and 'current_stock'.
    """
    # Convert date to ISO string format if it's a datetime object
    if isinstance(as_of_date, datetime):
        as_of_date = as_of_date.isoformat()

    # SQL query to compute net stock level for the item
    stock_query = """
        SELECT
            item_name,
            COALESCE(SUM(CASE
                WHEN transaction_type = 'stock_orders' THEN units
                WHEN transaction_type = 'sales' THEN -units
                ELSE 0
            END), 0) AS current_stock
        FROM transactions
        WHERE item_name = :item_name
        AND transaction_date <= :as_of_date
    """

    # Execute query and return result as a DataFrame
    return pd.read_sql(
        stock_query,
        db_engine,
        params={"item_name": item_name, "as_of_date": as_of_date},
    )

def get_supplier_delivery_date(input_date_str: str, quantity: int) -> str:
    """
    Estimate the supplier delivery date based on the requested order quantity and a starting date.

    Delivery lead time increases with order size:
        - ≤10 units: same day
        - 11–100 units: 1 day
        - 101–1000 units: 4 days
        - >1000 units: 7 days

    Args:
        input_date_str (str): The starting date in ISO format (YYYY-MM-DD).
        quantity (int): The number of units in the order.

    Returns:
        str: Estimated delivery date in ISO format (YYYY-MM-DD).
    """
    # Attempt to parse the input date
    try:
        input_date_dt = datetime.fromisoformat(input_date_str.split("T")[0])
    except (ValueError, TypeError):
        # Fallback to current date on format error
        input_date_dt = datetime.now()

    # Determine delivery delay based on quantity
    if quantity <= 10:
        days = 0
    elif quantity <= 100:
        days = 1
    elif quantity <= 1000:
        days = 4
    else:
        days = 7

    # Add delivery days to the starting date
    delivery_date_dt = input_date_dt + timedelta(days=days)

    # Return formatted delivery date
    return delivery_date_dt.strftime("%Y-%m-%d")

def get_cash_balance(as_of_date: Union[str, datetime]) -> float:
    """
    Calculate the current cash balance as of a specified date.

    The balance is computed by subtracting total stock purchase costs ('stock_orders')
    from total revenue ('sales') recorded in the transactions table up to the given date.

    Args:
        as_of_date (str or datetime): The cutoff date (inclusive) in ISO format or as a datetime object.

    Returns:
        float: Net cash balance as of the given date. Returns 0.0 if no transactions exist or an error occurs.
    """
    try:
        # Convert date to ISO format if it's a datetime object
        if isinstance(as_of_date, datetime):
            as_of_date = as_of_date.isoformat()

        # Query all transactions on or before the specified date
        transactions = pd.read_sql(
            "SELECT * FROM transactions WHERE transaction_date <= :as_of_date",
            db_engine,
            params={"as_of_date": as_of_date},
        )

        # Compute the difference between sales and stock purchases
        if not transactions.empty:
            total_sales = transactions.loc[transactions["transaction_type"] == "sales", "price"].sum()
            total_purchases = transactions.loc[transactions["transaction_type"] == "stock_orders", "price"].sum()
            return float(total_sales - total_purchases)

        return 0.0

    except Exception as e:
        print(f"Error getting cash balance: {e}")
        return 0.0


def generate_financial_report(as_of_date: Union[str, datetime]) -> Dict:
    """
    Generate a complete financial report for the company as of a specific date.

    This includes:
    - Cash balance
    - Inventory valuation
    - Combined asset total
    - Itemized inventory breakdown
    - Top 5 best-selling products

    Args:
        as_of_date (str or datetime): The date (inclusive) for which to generate the report.

    Returns:
        Dict: A dictionary containing the financial report fields:
            - 'as_of_date': The date of the report
            - 'cash_balance': Total cash available
            - 'inventory_value': Total value of inventory
            - 'total_assets': Combined cash and inventory value
            - 'inventory_summary': List of items with stock and valuation details
            - 'top_selling_products': List of top 5 products by revenue
    """
    # Normalize date input
    if isinstance(as_of_date, datetime):
        as_of_date = as_of_date.isoformat()

    # Get current cash balance
    cash = get_cash_balance(as_of_date)

    # Get current inventory snapshot
    inventory_df = pd.read_sql("SELECT * FROM inventory", db_engine)
    inventory_value = 0.0
    inventory_summary = []

    # Compute total inventory value and summary by item
    for _, item in inventory_df.iterrows():
        stock_info = get_stock_level(item["item_name"], as_of_date)
        stock = stock_info["current_stock"].iloc[0]
        item_value = stock * item["unit_price"]
        inventory_value += item_value

        inventory_summary.append({
            "item_name": item["item_name"],
            "stock": stock,
            "unit_price": item["unit_price"],
            "value": item_value,
        })

    # Identify top-selling products by revenue
    top_sales_query = """
        SELECT item_name, SUM(units) as total_units, SUM(price) as total_revenue
        FROM transactions
        WHERE transaction_type = 'sales' AND transaction_date <= :date
        GROUP BY item_name
        ORDER BY total_revenue DESC
        LIMIT 5
    """
    top_sales = pd.read_sql(top_sales_query, db_engine, params={"date": as_of_date})
    top_selling_products = top_sales.to_dict(orient="records")

    return {
        "as_of_date": as_of_date,
        "cash_balance": cash,
        "inventory_value": inventory_value,
        "total_assets": cash + inventory_value,
        "inventory_summary": inventory_summary,
        "top_selling_products": top_selling_products,
    }


def search_quote_history(search_terms: List[str], limit: int = 5) -> List[Dict]:
    """
    Retrieve a list of historical quotes that match any of the provided search terms.

    The function searches both the original customer request (from `quote_requests`) and
    the explanation for the quote (from `quotes`) for each keyword. Results are sorted by
    most recent order date and limited by the `limit` parameter.

    Args:
        search_terms (List[str]): List of terms to match against customer requests and explanations.
        limit (int, optional): Maximum number of quote records to return. Default is 5.

    Returns:
        List[Dict]: A list of matching quotes, each represented as a dictionary with fields:
            - original_request
            - total_amount
            - quote_explanation
            - job_type
            - order_size
            - event_type
            - order_date
    """
    conditions = []
    params = {}

    # Build SQL WHERE clause using LIKE filters for each search term
    for i, term in enumerate(search_terms):
        param_name = f"term_{i}"
        conditions.append(
            f"(LOWER(qr.response) LIKE :{param_name} OR "
            f"LOWER(q.quote_explanation) LIKE :{param_name})"
        )
        params[param_name] = f"%{term.lower()}%"

    # Combine conditions; fallback to always-true if no terms provided
    where_clause = " AND ".join(conditions) if conditions else "1=1"

    # Final SQL query to join quotes with quote_requests
    query = f"""
        SELECT
            qr.response AS original_request,
            q.total_amount,
            q.quote_explanation,
            q.job_type,
            q.order_size,
            q.event_type,
            q.order_date
        FROM quotes q
        JOIN quote_requests qr ON q.request_id = qr.id
        WHERE {where_clause}
        ORDER BY q.order_date DESC
        LIMIT {limit}
    """

    # Execute parameterized query
    with db_engine.connect() as conn:
        result = conn.execute(text(query), params)
        return [dict(row._mapping) for row in result]

########################
########################
########################
# YOUR MULTI AGENT STARTS HERE
########################
########################
########################
# """

class ItemMatch(BaseModel):
    request_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$", description="Request date in YYYY-MM-DD format")
    deliver_by_date: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$", description="Deliver-by date in YYYY-MM-DD, or null if missing")
    match_found: Literal["yes", "no"]
    item_name: str = Field(description='use "NA" if not available')
    quantity: int | None = Field(description="quantity of item ordered")
    category: str = Field(description='use "NA" if not available')
    comment: str | None

    @field_validator("deliver_by_date")
    def validate_deliver_by_date(cls, v):
        if v is None:
            return v
        try:
            datetime.strptime(v, "%Y-%m-%d")
            return v
        except ValueError:
            raise ValueError("Invalid date format")


class InventoryDecisionItem(BaseModel):
    item_name: str
    quantity: int
    unit_price: float
    current_stock: int
    shortfall: int
    estimated_restock_delivery: str | None = None
    can_restock_in_time: bool
    fulfillment_action: Literal["sell_from_stock", "restock_then_sell", "cannot_fulfill", "item_not_offered"]
    comment: str


class InventoryDecision(BaseModel):
    request_date: str
    deliver_by_date: str | None = None
    can_fulfill_order: bool
    needs_restock: bool
    items: list[InventoryDecisionItem]
    summary_comment: str


class QuoteDraft(BaseModel):
    total_amount: float
    quote_explanation: str
    bulk_discount_rate: float = 0.0
    loyalty_discount_rate: float = 0.0
    history_matches: int = 0


class FulfillmentRecord(BaseModel):
    item_name: str
    quantity: int
    transaction_type: Literal["stock_orders", "sales"]
    total_price: float
    transaction_id: int | None = None


class FulfillmentResult(BaseModel):
    status: Literal["fulfilled", "cannot_fulfill"]
    message: str
    records: list[FulfillmentRecord] = []


class RequestOutcome(BaseModel):
    total_amount: float
    quote_explanation: str
    request_metadata: dict[str, str]
    parsed_items: list[ItemMatch] = []
    inventory_decision: InventoryDecision | None = None
    fulfillment: FulfillmentResult | None = None


@dataclass
class InventoryDeps:
    parsed_items: list[ItemMatch]


@dataclass
class QuoteDeps:
    parsed_items: list[ItemMatch]
    inventory_decision: InventoryDecision
    request_text: str
    job: str
    event: str


@dataclass
class FulfillmentDeps:
    inventory_decision: InventoryDecision
    quote_total_amount: float


@dataclass
class OrchestratorDeps:
    request_text: str
    request_date: str
    job: str
    event: str
    need_size: str
    parsed_items: list[ItemMatch] | None = None
    inventory_decision: InventoryDecision | None = None
    quote_draft: QuoteDraft | None = None
    fulfillment: FulfillmentResult | None = None


def _get_unit_price(item_name: str) -> float | None:
    price_df = pd.read_sql(
        "SELECT unit_price FROM inventory WHERE item_name = :item_name",
        db_engine,
        params={"item_name": item_name},
    )
    if not price_df.empty:
        return float(price_df.iloc[0]["unit_price"])

    for item in paper_supplies:
        if item["item_name"] == item_name:
            return float(item["unit_price"])
    return None


def _extract_search_terms(items: list[ItemMatch], request_text: str, job: str, event: str) -> list[str]:
    terms = [item.item_name for item in items if item.match_found == "yes" and item.item_name != "NA"]
    terms.extend([job, event])
    if not terms:
        terms = request_text.split()[:6]
    return [term for term in terms if term]


def _compute_discount_rates(items: list[ItemMatch], history_matches: int) -> tuple[float, float]:
    total_quantity = sum(item.quantity or 0 for item in items if item.match_found == "yes")

    if total_quantity >= 5000:
        bulk_discount = 0.02
    elif total_quantity >= 1000:
        bulk_discount = 0.02
    elif total_quantity >= 500:
        bulk_discount = 0.02
    else:
        bulk_discount = 0.0

    loyalty_discount = 0.02 if history_matches > 0 else 0.0
    return bulk_discount, loyalty_discount


SALES_COMMISSION_RATE = 0.05


def _extract_json_payload(raw_text: str) -> Any:
    """Extract the first complete JSON object or array from a tool argument string."""
    text = raw_text.strip()
    if not text:
        raise ValueError("Empty JSON payload.")

    start_positions = [pos for pos in (text.find("["), text.find("{")) if pos != -1]
    if not start_positions:
        raise ValueError(f"No JSON payload found in: {text[:120]}")

    start = min(start_positions)
    decoder = json.JSONDecoder()
    payload, _ = decoder.raw_decode(text[start:])
    return payload


def _encode_payload(payload: Any) -> str:
    json_bytes = json.dumps(payload).encode("utf-8")
    return base64.b64encode(json_bytes).decode("utf-8")


def _decode_payload(encoded_text: str) -> Any:
    try:
        return json.loads(base64.b64decode(encoded_text.encode("utf-8")).decode("utf-8"))
    except Exception:
        return _extract_json_payload(encoded_text)


# user_request_parsing_prompt = f"""You are an expert in paper products working for a paper company. You are tasked to parse user
# orders that are in text form and extract the name of the products requested and the number of units of each products requested.
# You will also be provided with the date of the order.

# Here are the step by step instructions:
# 1. The list of the products sold by the company is in this dictionary: {paper_supplies}. The name of the products
# is provided by the label item_name. The category label represent if the paper product is a "paper", "product", "specialty" and "large format"
# 2. You will be provided with the date of order and the order request.
# 3. The user order request is in a text form describing order for one or more products and the quantity ordered.
# The products mentioned in the user request may not perfectly match the list of items sold by the company. Your job
# is to find the closest match with a reasonable level of confidence. Do not force a match if it is weak.
# 4. If there is no close match, set match_found to "no", item_name to "NA", category to "NA", and explain the issue in comment.
# 5. Extract the quantity requested for each item.
# 6. Extract deliver by date if present in the user order request. If none is present, use null.

# Return only pydantic structured output in this format: {list[ItemMatch]}
# Do not return anything other than the structured output.
# """

user_request_parsing_prompt = f"""You are an expert in paper products working for a paper company. You are tasked to parse user 
orders that are in text form and extract the name of the products requested and the number of units of each products requested. 
You will also be provided with the date of the order.

Here are the step by step instructions:
1. The list of the products sold by the company is in this dictionary: {paper_supplies}. The name of the products
is provided by the label item_name.  The category label represent if the paper product is a "paper", "product", "specialty" and "large format"
2,  you will be provided with the date of order and the order request
3. The user order request is in a text form describing order for one or more products and the quantity ordered.
The products mentioned in the user request may not perfectly match the list of itemms sold by the company. your job
is to find the product that matches the closest, with reasonable level of confidence to what the user requested. Don't be compelled to find a match.
If there is no close match, say so. That is, if there is no product match found, create a simple comment saying that the particular requested product with the requested quantity is not sold by the company. 

4. Also, extract the quantity requested for each matched products from the user request.
5. extract deliver by date if present in the usere order request. The deliver by date should be same for all products. So, once you extact it, use the same date for all products. If no deliver by date can be extracted, use NA

Reqturn the list of item ordered,
Rules:
- request_date: must be a valid date in YYYY-MM-DD format.
- deliver_by_date: must be either a valid date in YYYY-MM-DD format or null.
- match_found: must be exactly "yes" or "no.
- item_name: must be "NA" if user requested item is not offered by the company.
- quantity: must be an integer or None
- category: must be "NA" if user requested item is not offered by the company and because of it category of the item cannot be determined.
- comment: must always be a string and can be an exmpty string.


Return only pydantic structured output in the format as provided here: {list[ItemMatch]}


DO NOT RETURN ANYTHIN ELSE OTHER THAN THE PYDANTIC STRUCTURED OUTPUT.


"""


request_parser_agent = Agent(
    llm_model,
    system_prompt=user_request_parsing_prompt,
    output_type=PromptedOutput(list[ItemMatch]),
    model_settings={"temperature": 0.2},
)


inventory_agent = Agent(
    llm_model,
    system_prompt=(
        "You are Beaver's Choice inventory agent. Always call the inventory_analysis tool and "
        "return the tool result as structured output. An order can only be fulfilled if every "
        "requested item is either in stock or can be restocked before the requested delivery date."
    ),
    deps_type=InventoryDeps,
    output_type=PromptedOutput(InventoryDecision),
)


@inventory_agent.tool
def inventory_analysis(ctx: RunContext[InventoryDeps]) -> InventoryDecision:
    parsed_items = ctx.deps.parsed_items
    if not parsed_items:
        raise ModelRetry("No parsed items found.")

    request_date = parsed_items[0].request_date
    deliver_by_date = parsed_items[0].deliver_by_date
    inventory_snapshot = get_all_inventory(request_date)
    can_fulfill_order = True
    needs_restock = False
    decision_items: list[InventoryDecisionItem] = []

    for item in parsed_items:
        qty = item.quantity or 0
        if item.match_found != "yes" or item.item_name == "NA":
            can_fulfill_order = False
            decision_items.append(
                InventoryDecisionItem(
                    item_name=item.item_name,
                    quantity=qty,
                    unit_price=0.0,
                    current_stock=0,
                    shortfall=qty,
                    estimated_restock_delivery=None,
                    can_restock_in_time=False,
                    fulfillment_action="item_not_offered",
                    comment=item.comment or "Requested item is not sold by the company.",
                )
            )
            continue

        stock_df = get_stock_level(item.item_name, request_date)
        current_stock = int(inventory_snapshot.get(item.item_name, 0))
        if stock_df.empty:
            current_stock = 0
        unit_price = _get_unit_price(item.item_name) or 0.0
        shortfall = max(qty - current_stock, 0)

        if shortfall == 0:
            decision_items.append(
                InventoryDecisionItem(
                    item_name=item.item_name,
                    quantity=qty,
                    unit_price=unit_price,
                    current_stock=current_stock,
                    shortfall=0,
                    estimated_restock_delivery=None,
                    can_restock_in_time=True,
                    fulfillment_action="sell_from_stock",
                    comment="Current stock is sufficient.",
                )
            )
            continue

        needs_restock = True
        estimated_restock_delivery = get_supplier_delivery_date(request_date, shortfall)
        can_restock_in_time = True if not deliver_by_date else estimated_restock_delivery < deliver_by_date

        if not can_restock_in_time:
            can_fulfill_order = False

        decision_items.append(
            InventoryDecisionItem(
                item_name=item.item_name,
                quantity=qty,
                unit_price=unit_price,
                current_stock=current_stock,
                shortfall=shortfall,
                estimated_restock_delivery=estimated_restock_delivery,
                can_restock_in_time=can_restock_in_time,
                fulfillment_action="restock_then_sell" if can_restock_in_time else "cannot_fulfill",
                comment="Restock required." if can_restock_in_time else "Restock would arrive after the requested delivery date.",
            )
        )

    summary_comment = "Order can be fulfilled." if can_fulfill_order else "Order cannot be fulfilled under the requested timeline."
    return InventoryDecision(
        request_date=request_date,
        deliver_by_date=deliver_by_date,
        can_fulfill_order=can_fulfill_order,
        needs_restock=needs_restock,
        items=decision_items,
        summary_comment=summary_comment,
    )


@inventory_agent.tool_plain
def inventory_snapshot(as_of_date: str) -> Dict[str, int]:
    return get_all_inventory(as_of_date)


@inventory_agent.tool_plain
def cash_balance_tool(as_of_date: str) -> float:
    return get_cash_balance(as_of_date)


quote_agent = Agent(
    llm_model,
    system_prompt=(
        "You are Beaver's Choice quote agent. Always call the build_quote_summary tool and then "
        "return a structured quote. The quote explanation should be customer-friendly and should "
        "mention bulk discounts and loyalty discounts when they are applied."
    ),
    deps_type=QuoteDeps,
    output_type=PromptedOutput(QuoteDraft),
)


@quote_agent.tool
def build_quote_summary(ctx: RunContext[QuoteDeps]) -> QuoteDraft:
    parsed_items = ctx.deps.parsed_items
    inventory_decision = ctx.deps.inventory_decision
    request_text = ctx.deps.request_text
    job = ctx.deps.job
    event = ctx.deps.event

    if not inventory_decision.can_fulfill_order:
        unavailable = [item.item_name for item in inventory_decision.items if item.fulfillment_action in {"cannot_fulfill", "item_not_offered"}]
        explanation = (
            "We are sorry, but we cannot fulfill this order as requested. "
            f"The blocking items are: {', '.join(unavailable)}. "
            "At least one item is unavailable or cannot be restocked before the requested delivery date."
        )
        return QuoteDraft(total_amount=-1.0, quote_explanation=explanation, history_matches=0)

    history = search_quote_history(_extract_search_terms(parsed_items, request_text, job, event), limit=5)
    history_matches = len(history)
    bulk_discount_rate, loyalty_discount_rate = _compute_discount_rates(parsed_items, history_matches)

    line_text = []
    subtotal = 0.0
    for item in inventory_decision.items:
        line_total = item.quantity * item.unit_price
        subtotal += line_total
        line_text.append(f"{item.quantity} units of {item.item_name} at ${item.unit_price:.2f} each")

    discounted_total = subtotal * (1 - bulk_discount_rate) * (1 - loyalty_discount_rate)
    total_amount = round(discounted_total * (1 + SALES_COMMISSION_RATE), 2)

    explanation_parts = [
        f"Thank you for your order. We priced {'; '.join(line_text)}.",
        f"The subtotal is ${subtotal:.2f}.",
    ]
    if bulk_discount_rate > 0:
        explanation_parts.append(f"A bulk discount of {bulk_discount_rate * 100:.0f}% has been applied.")
    if loyalty_discount_rate > 0:
        explanation_parts.append(
            f"We also applied a loyalty discount of {loyalty_discount_rate * 100:.0f}% based on similar repeat order history."
        )
    if inventory_decision.needs_restock:
        explanation_parts.append("Some items require restocking, but they can still arrive before your requested delivery date.")
    if inventory_decision.deliver_by_date:
        explanation_parts.append(f"We can target delivery by {inventory_decision.deliver_by_date}.")
    explanation_parts.append(f"A 5% sales commission has been included in the final amount.")
    explanation_parts.append(f"Your quoted total is ${total_amount:.2f}.")

    return QuoteDraft(
        total_amount=total_amount,
        quote_explanation=" ".join(explanation_parts),
        bulk_discount_rate=bulk_discount_rate,
        loyalty_discount_rate=loyalty_discount_rate,
        history_matches=history_matches,
    )


fulfillment_agent = Agent(
    llm_model,
    system_prompt=(
        "You are Beaver's Choice fulfillment agent. Always call the finalize_order tool. "
        "If the order cannot be fulfilled, do not create any transactions."
    ),
    deps_type=FulfillmentDeps,
    output_type=PromptedOutput(FulfillmentResult),
)


@fulfillment_agent.tool
def finalize_order(ctx: RunContext[FulfillmentDeps]) -> FulfillmentResult:
    inventory_decision = ctx.deps.inventory_decision
    quote_total_amount = ctx.deps.quote_total_amount
    if not inventory_decision.can_fulfill_order or quote_total_amount < 0:
        return FulfillmentResult(
            status="cannot_fulfill",
            message="No transactions were created because the order cannot be fulfilled.",
            records=[],
        )

    sellable_items = [item for item in inventory_decision.items if item.fulfillment_action in {"sell_from_stock", "restock_then_sell"}]
    subtotal = sum(item.quantity * item.unit_price for item in sellable_items)
    sale_ratio = quote_total_amount / subtotal if subtotal else 0.0
    records: list[FulfillmentRecord] = []

    for item in sellable_items:
        if item.fulfillment_action == "restock_then_sell" and item.shortfall > 0:
            stock_price = round(item.shortfall * item.unit_price, 2)
            stock_txn_id = create_transaction(item.item_name, "stock_orders", item.shortfall, stock_price, inventory_decision.request_date)
            records.append(
                FulfillmentRecord(
                    item_name=item.item_name,
                    quantity=item.shortfall,
                    transaction_type="stock_orders",
                    total_price=stock_price,
                    transaction_id=stock_txn_id,
                )
            )

        sale_price = round(item.quantity * item.unit_price * sale_ratio, 2)
        sale_txn_id = create_transaction(item.item_name, "sales", item.quantity, sale_price, inventory_decision.request_date)
        records.append(
            FulfillmentRecord(
                item_name=item.item_name,
                quantity=item.quantity,
                transaction_type="sales",
                total_price=sale_price,
                transaction_id=sale_txn_id,
            )
        )

    return FulfillmentResult(
        status="fulfilled",
        message="Transactions were created successfully.",
        records=records,
    )


orchestrator_agent = Agent(
    llm_model,
    system_prompt=(
        "You are Beaver's Choice orchestrator agent. Delegate work to specialist agents using your tools. "
        "Use this order: run_request_parser, run_inventory_specialist, run_quote_specialist, "
        "run_fulfillment_specialist, then build_request_outcome. "
        "If a prerequisite result is missing, call the earlier specialist first."
    ),
    deps_type=OrchestratorDeps,
    output_type=PromptedOutput(RequestOutcome),
)


@orchestrator_agent.tool
async def run_request_parser(ctx: RunContext[OrchestratorDeps]) -> list[ItemMatch]:
    user_msg = f"{ctx.deps.request_text} (Date of request: {ctx.deps.request_date})"
    parsed_result = await request_parser_agent.run(user_msg)
    ctx.deps.parsed_items = parsed_result.output
    return ctx.deps.parsed_items


@orchestrator_agent.tool
async def run_inventory_specialist(ctx: RunContext[OrchestratorDeps]) -> InventoryDecision:
    parsed_items = ctx.deps.parsed_items
    if not parsed_items:
        raise ModelRetry("Call run_request_parser before run_inventory_specialist.")

    inventory_prompt = (
        "Analyze whether this order can be fulfilled. "
        "Use the inventory tools and return only the structured inventory decision."
    )
    inventory_result = await inventory_agent.run(
        inventory_prompt,
        deps=InventoryDeps(parsed_items=parsed_items),
    )
    ctx.deps.inventory_decision = inventory_result.output
    return ctx.deps.inventory_decision


@orchestrator_agent.tool
async def run_quote_specialist(ctx: RunContext[OrchestratorDeps]) -> QuoteDraft:
    parsed_items = ctx.deps.parsed_items
    inventory_decision = ctx.deps.inventory_decision
    if not parsed_items:
        raise ModelRetry("Call run_request_parser before run_quote_specialist.")
    if not inventory_decision:
        raise ModelRetry("Call run_inventory_specialist before run_quote_specialist.")

    quote_prompt = (
        "Build the customer quote for this request. "
        "Return only the structured quote draft."
    )
    quote_result = await quote_agent.run(
        quote_prompt,
        deps=QuoteDeps(
            parsed_items=parsed_items,
            inventory_decision=inventory_decision,
            request_text=ctx.deps.request_text,
            job=ctx.deps.job,
            event=ctx.deps.event,
        ),
    )
    ctx.deps.quote_draft = quote_result.output
    return ctx.deps.quote_draft


@orchestrator_agent.tool
async def run_fulfillment_specialist(ctx: RunContext[OrchestratorDeps]) -> FulfillmentResult:
    inventory_decision = ctx.deps.inventory_decision
    quote_draft = ctx.deps.quote_draft
    if not inventory_decision:
        raise ModelRetry("Call run_inventory_specialist before run_fulfillment_specialist.")
    if not quote_draft:
        raise ModelRetry("Call run_quote_specialist before run_fulfillment_specialist.")

    fulfillment_prompt = (
        "Finalize the order using the inventory decision and quoted amount. "
        "Return only the structured fulfillment result."
    )
    fulfillment_result = await fulfillment_agent.run(
        fulfillment_prompt,
        deps=FulfillmentDeps(
            inventory_decision=inventory_decision,
            quote_total_amount=quote_draft.total_amount,
        ),
    )
    ctx.deps.fulfillment = fulfillment_result.output
    return ctx.deps.fulfillment


@orchestrator_agent.tool
def build_request_outcome(ctx: RunContext[OrchestratorDeps]) -> RequestOutcome:
    if not ctx.deps.quote_draft:
        raise ModelRetry("Call run_quote_specialist before build_request_outcome.")
    if not ctx.deps.parsed_items:
        raise ModelRetry("Call run_request_parser before build_request_outcome.")
    if not ctx.deps.inventory_decision:
        raise ModelRetry("Call run_inventory_specialist before build_request_outcome.")
    if not ctx.deps.fulfillment:
        raise ModelRetry("Call run_fulfillment_specialist before build_request_outcome.")

    return RequestOutcome(
        total_amount=ctx.deps.quote_draft.total_amount,
        quote_explanation=ctx.deps.quote_draft.quote_explanation,
        request_metadata={
            "job_type": ctx.deps.job,
            "order_size": ctx.deps.need_size,
            "event_type": ctx.deps.event,
        },
        parsed_items=ctx.deps.parsed_items,
        inventory_decision=ctx.deps.inventory_decision,
        fulfillment=ctx.deps.fulfillment,
    )


@orchestrator_agent.tool_plain
def financial_report_tool(as_of_date: str) -> Dict[str, Any]:
    return generate_financial_report(as_of_date)


import asyncio


async def run_test_scenarios():
    init_database(db_engine)
    try:
        quote_requests_sample = pd.read_csv(PROJECT_DIR / "quote_requests_sample.csv")
        quote_requests_sample["request_date"] = [datetime.strptime(dt, "%m/%d/%y") for dt in quote_requests_sample["request_date"]]
        quote_requests_sample.dropna(subset=["request_date"], inplace=True)
        quote_requests_sample = quote_requests_sample.sort_values("request_date").reset_index(drop=True)
    except Exception as e:
        print(f"FATAL: Error loading test data: {e}")
        return

    initial_date = quote_requests_sample["request_date"].min().strftime("%Y-%m-%d")
    report = generate_financial_report(initial_date)
    current_cash = report["cash_balance"]
    current_inventory = report["inventory_value"]

    results = []

    for idx, row in quote_requests_sample.iterrows():
        request_date = row["request_date"].strftime("%Y-%m-%d")
        
        print(f"\n=== Request {idx+1} ===")
        print(f"Context: {row['job']} organizing {row['event']}")
        print(f"Request Date: {request_date}")
        print(f"Cash Balance: ${current_cash:.2f}")
        print(f"Inventory Value: ${current_inventory:.2f}")

        orchestrator_prompt = (
            "Process this customer request end to end by delegating to the specialist tools "
            "and then returning the final structured request outcome."
        )
        response = await orchestrator_agent.run(
            orchestrator_prompt,
            deps=OrchestratorDeps(
                request_text=row["request"],
                request_date=request_date,
                job=row["job"],
                event=row["event"],
                need_size=row["need_size"],
            ),
        )
        response_output = response.output
        
        report = generate_financial_report(request_date)
        current_cash = report["cash_balance"]
        current_inventory = report["inventory_value"]

        results.append(
            {
                "request_id": idx + 1,
                "request_date": request_date,
                "cash_balance": current_cash,
                "inventory_value": current_inventory,
                "response": json.dumps({
                    "fulfillment_status": response_output.fulfillment.status if response_output.fulfillment else None,
                    "summary_comment": response_output.inventory_decision.summary_comment if response_output.inventory_decision else None,
                    "total_amount": response_output.total_amount,
                    "quote_explanation": response_output.quote_explanation,
                }),
            }
        )

    # Final report
    final_date = quote_requests_sample["request_date"].max().strftime("%Y-%m-%d")
    final_report = generate_financial_report(final_date)
    print("\n===== FINAL FINANCIAL REPORT =====")
    print(f"Final Cash: ${final_report['cash_balance']:.2f}")
    print(f"Final Inventory: ${final_report['inventory_value']:.2f}")
    
    # Save results
    pd.DataFrame(results).to_csv(PROJECT_DIR / "test_results.csv", index=False)
    return results


if __name__ == "__main__":
    results = asyncio.run(run_test_scenarios())


#         print(result.output)
#         results.append(result.output)

#         report = generate_financial_report(req_date)
#         current_cash = report["cash_balance"]
#         current_inventory = report["inventory_value"]

#     return results


# outputs = asyncio.run(main())
# #outputs = await main()


# for rec in outputs:
#     print(rec)
#
    
