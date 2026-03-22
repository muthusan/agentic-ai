import os
from openai import OpenAI  # type: ignore
from dotenv import load_dotenv  # type: ignore

# Load environment variables and initialize OpenAI client
load_dotenv()
client = OpenAI(
    base_url="https://openai.vocareum.com/v1",
    #api_key=os.getenv("OPENAI_API_KEY"))
    api_key="voc-20861312521598744471837696bbc4c8e5255.20197599"
    )

def call_openai(system_prompt, user_prompt, model="gpt-3.5-turbo"):
    """Simple wrapper for OpenAI API calls"""
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        temperature=0
    )
    return response.choices[0].message.content

def feedstock_analyst_agent(feedstock_name="Light Sweet Crude"):
    # Analyze the hydrocarbon feed
    system_prompt = "You are a petrochemical expert analyzing hydrocarbon feedstocks. Provide a concise analysis of the given feedstock, highlighting its key components and general suitability for producing valuable refined products like gasoline, diesel, and kerosene."
    user_prompt =  f"Analyze the feedstock: {feedstock_name}"
    feedstock_analysis = call_openai(system_prompt, user_prompt)
    print(feed_stock_details)

    

def distillation_planner_agent(feedstock_analysis):
    # Allocate through distillation tower
    user_prompt= f"Provide estimates of major products  in % like gasonline, diesel and kerosene (e.g gasoline:10%, Diesel:50%, kerosne:5% and other products:35%) for the feedstock analysis given here: {feedstock_analysis}."
    system_prompt =  f"You are a refinery distillation tower operations planner. Based on the provided feedstock analysis, estimate the potential percentage yields for major products like gasoline, diesel, and kerosene. Be realistic."
    feed_stock_details = call_openai(system_prompt, user_prompt)
    print(feed_stock_details)
    
    

def market_analyst_agent(product_list):
    # Analyze market conditions
    system_prompt = "You are a petrochemical expert analyzing hydrocarbon feedstocks. Provide a concise analysis of the given feedstock, highlighting its key components and general suitability for producing valuable refined products like gasoline, diesel, and kerosene."
    user_prompt =  f"Analyze the feedstock: {feedstock_name}"
    feedstock_analysis = call_openai(system_prompt, user_prompt)
    print(feed_stock_details)


def production_optimizer_agent(distillation_plan, market_data):
    # Recommend a production plan
    ...
